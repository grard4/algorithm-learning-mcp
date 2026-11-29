"""只读适配本机 Codex rollout；格式变化时停止该文件并记录错误。"""
import argparse, io, json, os, re, time, math
from pathlib import Path
import zstandard
import sys
from kb import KB, KBError, ROOT, digest, dump, now
from archive_io import archive_path, publish
from sync_identity import source_key
from errors import error_response
import input_limits as limits
from zstd_frames import frames
from discovery import Boundary
from source_tree import SourceTree, identity

def discovery_cutoff():
    """Persist a one-time discovery boundary so watch mode does not reset per poll."""
    path=ROOT/'config'/'discovery_since.txt'
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open('x', encoding='utf-8') as f:
            f.write(str(time.time()))
    except FileExistsError:
        pass
    try:
        value=float(path.read_text(encoding='utf-8').strip())
    except (OSError, ValueError) as exc:
        raise KBError('INVALID_DISCOVERY_CUTOFF', 'config/discovery_since.txt must contain a Unix timestamp') from exc
    if not math.isfinite(value) or value < 0:
        raise KBError('INVALID_DISCOVERY_CUTOFF', 'discovery cutoff cannot be negative')
    return value


def configured_aliases():
    path=ROOT/'config'/'topic_aliases.json'
    if not path.exists(): return []
    try: data=json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError): return []
    rows=data.get('aliases',[]) if isinstance(data,dict) else []
    return [row for row in rows if isinstance(row,dict) and isinstance(row.get('name'),str) and isinstance(row.get('canonical'),str) and isinstance(row.get('aliases',[]),list)]
_scanned: dict[str, tuple[str, int, int, bool]] = {}

def discovery_exclusions():
    """Explicit local exclusions affect discovery only, never registered courses."""
    path=ROOT/'config'/'discovery_exclusions.json'
    if not path.exists(): return set()
    try:
        data=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data,list) or any(not isinstance(x,str) or not re.fullmatch(
                r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',x) for x in data):
            raise ValueError('invalid exclusion list')
    except (OSError,ValueError) as exc:
        raise KBError('INVALID_DISCOVERY_EXCLUSIONS','发现排除清单必须为聊天 UUID 字符串数组') from exc
    return set(data)

def read_bytes(path, tree=None, expected_id=None):
    path=Path(path)
    buffer=bytearray()
    with (tree.reader(path) if tree is not None else path.open('rb')) as source:
        if os.fstat(source.fileno()).st_size>limits.SOURCE_BYTES: limits.too_large('源文件超过字节预算')
        if expected_id is not None and path.suffix != '.zst':
            line = source.readline(limits.LINE_BYTES + 1)
            if parse(line)[0][1]['payload'].get('id') != expected_id:
                raise KBError('INVALID_DISCOVERY_BOUNDARY','来源声明的会话与登记项不一致')
            source.seek(0)
        while True:
            part=source.read(min(limits.CHUNK_BYTES,limits.SOURCE_BYTES-len(buffer)+1))
            if not part: break
            buffer.extend(part)
            if len(buffer)>limits.SOURCE_BYTES: limits.too_large('源文件超过字节预算')
    raw=bytes(buffer)
    if str(path).endswith('.zst'):
        if not raw: raise KBError('INVALID_LOG','压缩日志为空')
        budget=min(limits.DECOMPRESSED_BYTES,max(limits.RATIO_ALLOWANCE,len(raw)*limits.COMPRESSION_RATIO))
        output=bytearray()
        def check_header():
            if parse(bytes(output))[0][1]['payload'].get('id') != expected_id:
                raise KBError('INVALID_DISCOVERY_BOUNDARY','来源声明的会话与登记项不一致')
        try:
            # Check framing/count before decoding each frame. stream_reader bounds
            # output allocation; the slicer rejects incomplete frames at EOF.
            factory=zstandard.ZstdDecompressor(max_window_size=limits.WINDOW_BYTES)
            for frame in frames(raw):
                with factory.stream_reader(io.BytesIO(frame),read_across_frames=False) as reader:
                    with io.BufferedReader(reader) as stream:
                        while True:
                            size = min(limits.CHUNK_BYTES, budget-len(output)+1)
                            if expected_id is None:
                                part = stream.read(size)
                            else:
                                part = stream.readline(min(size, limits.LINE_BYTES-len(output)+1))
                            if not part: break
                            output.extend(part)
                            if len(output)>budget: limits.too_large('解压结果超过大小或压缩比预算')
                            if expected_id is not None:
                                if len(output)>limits.LINE_BYTES: limits.too_large('日志行超过字节预算')
                                if part.endswith(b'\n'):
                                    check_header()
                                    expected_id = None
            if expected_id is not None:
                check_header()
        except zstandard.ZstdError as exc:
            raise KBError('INVALID_LOG','压缩日志损坏或窗口超过预算') from exc
        return bytes(output)
    return raw

def parse(raw):
    if len(raw)>limits.DECOMPRESSED_BYTES: limits.too_large('日志超过字节预算')
    events=[];nodes=0;i=0;stream=io.BytesIO(raw)
    while True:
        line=stream.readline(limits.LINE_BYTES+1)
        if not line: break
        i+=1
        if i>limits.EVENTS: limits.too_large('日志事件超过数量预算')
        if len(line)>limits.LINE_BYTES: limits.too_large('日志行超过字节预算')
        limits.check_json_depth(line)
        try: e=json.loads(line)
        except (ValueError,UnicodeDecodeError):
            if not line.endswith(b'\n'):
                raise KBError('INCOMPLETE_LOG','尾行尚未完成，请稍后重试')
            raise KBError('INVALID_LOG',f'第 {i} 行无效')
        nodes+=limits.count_nodes(e,limits.JSON_NODES-nodes)
        if not isinstance(e,dict) or not isinstance(e.get('payload'),dict):
            raise KBError('INVALID_LOG',f'第 {i} 行事件结构无效')
        events.append((i,e))
    if not events or events[0][1].get('type')!='session_meta': raise KBError('INVALID_LOG','缺少 session_meta')
    return events

def visible(events):
    out=[]
    for line,e in events:
        p=e.get('payload',{})
        if e.get('type')=='response_item' and p.get('type')=='message' and p.get('role') in ('user','assistant'):
            content=p.get('content',[])
            if (not isinstance(content,list) or any(not isinstance(x,dict) or
                ('text' in x and not isinstance(x['text'],str)) for x in content)):
                raise KBError('INVALID_LOG',f'第 {line} 行消息内容结构无效')
            parts: list[str]=[];size=0
            for x in content:
                if x.get('type') in ('input_text','output_text','text'):
                    text=x.get('text','')
                    size+=limits.utf8_size(text,limits.MESSAGE_BYTES,'message')+(1 if parts else 0)
                    if size>limits.MESSAGE_BYTES: limits.too_large('单条消息超过字节预算')
                    parts.append(text)
            text='\n'.join(parts)
            if text:
                limits.timestamp(e.get('timestamp'))
                out.append(dict(seq=line,role=p['role'],timestamp=e['timestamp'],content=text,source_line=line))
    return out

def intent(messages):
    # 只读取用户明确的长期课程请求；混合领域留给代理确认。
    for m in messages:
        s=m['content']
        if m['role']!='user' or len(s)>16000 or 'AGENTS.md instructions' in s or 'environment_context' in s: continue
        if not re.search(r'(系统.{0,8}(学习|讲解)|完整.{0,8}知识体系|长期.{0,8}(学习|训练))',s): continue
        lead=s[:1600]
        if not re.search(r'算法竞赛|ICPC|CCPC|数据结构',lead,re.I): continue
        hits=[]
        for item in configured_aliases():
            terms=[item['name'],item['canonical'],*item.get('aliases',[])]
            if any(isinstance(term,str) and term and term.casefold() in lead.casefold() for term in terms):
                hits.append((item['name'],item['canonical']))
        first=lead.split('\n\n')[0]
        primary=[pair for pair in hits if pair[0].casefold() in first.casefold() or pair[1].casefold() in first.casefold()]
        if len(set(primary))==1: return primary[0]
        if len(set(hits))==1: return hits[0]
        # No publisher-specific topic catalogue: unresolved discovery remains pending.
        return ('ambiguous','ambiguous')
    return None
def candidates(kb,tid,cid,new_messages):
    for m in new_messages:
        s=m['content']
        if m['role']!='assistant' or len(s)<300 or not re.search(r'第.{1,8}课|结论|定理|复杂度|正确性|课程正文|知识点|学习进度',s): continue
        # 原文候选不声称定理正确或学生已掌握。
        heading=next((x.strip('# *') for x in s.splitlines() if x.strip()),'课程记录')[:160]
        ident=digest([cid,m['seq'],'excerpt'])
        tags=[tag for tag in ('分治','树状数组','扫描线','二分图','模运算','线性空间','动态规划','不变量','反例','卷积') if tag in s]
        # Bounded verbatim excerpt, NOT a generated semantic summary. Full proof remains in messages.
        excerpt=s[:900]
        data={'title':heading,'content':excerpt,'content_hash':digest(excerpt.strip()),'excerpt_only':len(s)>900,'status':'candidate','evidence_level':'assistant_statement','source_conversation':cid,'evidence':[m['id']],'tags':tags}
        same=kb.rows("SELECT id,data,version FROM knowledge_items WHERE topic_id=? AND json_extract(data,'$.content_hash')=?",(tid,data['content_hash']))
        if same:
            old=same[0];merged=json.loads(old['data'])
            if m['id'] not in merged.get('evidence',[]):
                merged['evidence']=list(dict.fromkeys(merged.get('evidence',[])+[m['id']]))
                kb.write('knowledge_items',old['id'],merged,'extract:'+ident,'local-extractor',cid,old['version'])
            continue
        kb.write('knowledge_items',ident,data,'extract:'+ident,'local-extractor',cid,topic_id=tid)
        for tag in tags:
            related=kb.search(tag,limit=10)
            for other in [x for x in related if x['topic_id']!=tid and tag in x['data'].get('tags',[])][:2]:
                a,b=sorted([ident,other['id']]);rid=digest([a,b,'candidate-related'])
                if not kb.rows('SELECT id FROM knowledge_relations WHERE id=?',(rid,)):
                    kb.write('knowledge_relations',rid,{'reason':'共享术语：'+tag,'status':'candidate','verification':'词汇关联，不代表证明或已掌握'},'auto-rel:'+rid,'local-extractor',cid,extra={'source_id':a,'target_id':b,'kind':'candidate-related'})
def finish_extraction(kb,tid,cid):
    for m in kb.rows("SELECT m.* FROM messages m LEFT JOIN extraction_seen e ON e.message_id=m.id WHERE m.conversation_id=? AND m.role='assistant' AND m.seq>0 AND e.message_id IS NULL",(cid,)):
        ident=digest([cid,m['seq'],'excerpt'])
        if not kb.rows('SELECT id FROM updates WHERE request_id=?',('extract:'+ident,)): candidates(kb,tid,cid,[m])
        with kb.connect() as c:
            c.execute('INSERT OR IGNORE INTO extraction_seen VALUES(?,?)',(m['id'],now()))
def sync_file(kb,path,title=None,name=None,canonical=None,allow_new=False,tree=None,expected_id=None):
    if allow_new:
        raise KBError('INVALID_DISCOVERY_BOUNDARY','未知来源必须显式登记')
    raw=read_bytes(path) if tree is None else read_bytes(path,tree,expected_id)
    events=parse(raw); meta=events[0][1]['payload']; cid=meta.get('id'); messages=visible(events)
    if expected_id is not None and cid != expected_id:
        raise KBError('INVALID_DISCOVERY_BOUNDARY','来源声明的会话与登记项不一致')
    if tree is not None:
        tree.check(path)
    sha=digest(raw)
    archive=archive_path(kb,cid,sha,'.jsonl')
    known=kb.rows('SELECT * FROM conversations WHERE id=?',(cid,))
    if not known:
        if not name:
            return {'ignored':cid}
        reg=kb.register(name,canonical or '',cid,title or name,meta.get('cwd',''),str(path)); tid=reg['topic_id']
    else:
        tid=known[0]['topic_id']
    kb.rows('SELECT * FROM sync_state WHERE conversation_id=?',(cid,))
    key=source_key(path)
    shard=kb.rows('SELECT * FROM sync_sources WHERE conversation_id=? AND source_key=?',(cid,key))
    if shard and shard[0]['source_hash']!=sha:
        previous_raw_path=archive_path(kb,cid,shard[0]['source_hash'],'.jsonl')
        try:
            previous_raw=previous_raw_path.read_bytes()
        except OSError as exc:
            raise KBError('ARCHIVE_CORRUPT','已登记分片的原始归档缺失，无法安全校验更新') from exc
        if digest(previous_raw)!=shard[0]['source_hash']:
            raise KBError('ARCHIVE_CORRUPT','已登记分片的原始归档校验失败')
        if len(raw)<len(previous_raw):
            raise KBError('SOURCE_TRUNCATED','已导入分片内容缩短，停止推进游标')
        if not raw.startswith(previous_raw):
            raise KBError('SOURCE_CHANGED','已导入分片的既有内容被改写，停止推进游标')
    # Even unchanged sources must not hide a missing or corrupt archive file.
    if shard and shard[0]['source_hash']==sha:
        publish(archive,raw)
        finish_extraction(kb,tid,cid)
        return {'conversation_id':cid,'unchanged':True}
    # 内容寻址归档只创建一次，重试验证内容而非覆盖。
    fresh=[]
    def fn(c,u):
        previous=c.execute('SELECT line_count,seq_offset FROM sync_sources WHERE conversation_id=? AND source_key=?',(cid,key)).fetchone()
        if previous and previous['line_count']>len(events):
            raise KBError('SOURCE_TRUNCATED','源日志行数减少，停止推进游标')
        if previous:
            offset=previous['seq_offset']
        else:
            cursor=c.execute('SELECT MAX(seq_offset+line_count) FROM sync_sources WHERE conversation_id=?',(cid,)).fetchone()[0]
            max_seq=c.execute('SELECT MAX(seq) FROM messages WHERE conversation_id=? AND seq>0',(cid,)).fetchone()[0]
            offset=max(cursor or 0,max_seq or 0)
        c.execute('INSERT OR IGNORE INTO archives VALUES(?,?,?,?,?,?)',(sha,cid,str(archive),str(path),len(raw),now()))
        for m in messages:
            m['seq']+=offset
            m['id']=digest([cid,m['seq']]); m['conversation_id']=cid; m['source_hash']=sha
            old=c.execute('SELECT * FROM messages WHERE id=?',(m['id'],)).fetchone()
            if old:
                fields=('id','conversation_id','seq','role','timestamp','content','source_line')
                if any(old[key]!=m[key] for key in fields): raise KBError('SOURCE_CHANGED','已有消息元数据或正文被改写，保留原档并停止导入')
            else:
                c.execute('INSERT INTO messages VALUES(?,?,?,?,?,?,?,?)',tuple(m[k] for k in ('id','conversation_id','seq','role','timestamp','content','source_hash','source_line'))); fresh.append(m)
        c.execute('INSERT OR REPLACE INTO sync_sources VALUES(?,?,?,?,?,?,?)',(cid,key,str(path),sha,len(events),offset,now()))
        conv=dict(c.execute('SELECT * FROM conversations WHERE id=?',(cid,)).fetchone())
        if conv['source_path']!=str(path):
            conv['source_path']=str(path)
            kb.change(c,u,'conversations',cid,conv)
        c.execute('INSERT OR REPLACE INTO sync_state VALUES(?,?,?,?,NULL)',(cid,sha,len(events),now()))
        publish(archive,raw)
        return {'conversation_id':cid,'imported':len(fresh),'archive_sha256':sha,'messages':len(messages)}
    result=kb.mutate('sync','sync:'+cid+':'+digest([key,sha]),'local-sync',cid,[key,sha],fn)
    # 即使上次在归档后中断，重新运行仍补齐提取；每条候选有稳定幂等键。
    finish_extraction(kb,tid,cid)
    return result
def sources(home):
    return SourceTree(home)
def report(kb):
    out=kb.path.parent/'reports'; out.mkdir(exist_ok=True)
    fingerprint=digest([kb.rows('SELECT MAX(change_id) v FROM context_events'),kb.rows('SELECT MAX(rowid) v FROM archives'),now()[:10]])
    stamp=out/'report.version'
    if stamp.exists() and stamp.read_text(encoding='utf-8')==fingerprint:return
    overview=kb.overview(); (out/'overview.json').write_text(json.dumps(overview,ensure_ascii=False,indent=2),encoding='utf-8')
    rows=['# 算法竞赛学习','',f'生成时间：{now()}（UTC）','', '逻辑会话树；原始聊天保持独立。','']
    for t in overview['topics']:
        p=t['progress']; rows.extend([f'## {t["name"]}','',f'阶段：{p.get("stage","未知")}','',f'掌握证据：{p.get("mastery","未知")}','',f'已讲解：{p.get("taught",[])}','',f'待学习：{p.get("pending",[])}',''])
    (out/'overview.md').write_text('\n'.join(rows),encoding='utf-8')
    daily=out/(now()[:10]+'.json')
    if not daily.exists():daily.write_text(json.dumps(overview,ensure_ascii=False,indent=2),encoding='utf-8')
    backup=kb.path.parent/'backups'/(now()[:10]+'.sqlite3')
    if not backup.exists():kb.backup(backup)
    stamp.write_text(fingerprint,encoding='utf-8')
def run(kb,home,discover=False,initial=False):
    paths=sources(home); results=[]
    initial_rows=json.loads((ROOT/'config'/'initial_threads.json').read_text(encoding='utf-8')) if initial else []
    for t in initial_rows:
        matches=[p for p in paths if t['id'] in p.name]
        if len(matches)!=1: raise KBError('SOURCE_AMBIGUOUS',t['id'])
        name=t.get('name') or t['title']
        results.append(sync_file(kb,matches[0],t['title'],name,t.get('canonical'),tree=paths,expected_id=t['id']))
    known={r['id'] for r in kb.rows('SELECT id FROM conversations')}
    excluded=set(); boundary=None
    if discover:
        try:
            excluded=discovery_exclusions()
            boundary=Boundary(ROOT/'config', home, paths, discovery_cutoff())
        except (KBError, OSError) as exc:
            # Fail closed for unknown sources without stopping registered chats.
            # Preserve the broken snapshot and emit a visible discovery error.
            results.append({**error_response(exc), 'scope':'discovery'})
    ambiguous_exclusions = 0
    for p in paths:
        # 未来发现只处理系统安装之后的新文件；不扩大到其他历史聊天。
        match = re.fullmatch(r'rollout-(?:\d{4}-\d\d-\d\dT\d\d-\d\d-\d\d-)?(.+?)\.jsonl(?:\.zst)?', p.name)
        source_id = match[1] if match else None
        is_known = source_id in known
        excluded_id=next((cid for cid in sorted(excluded) if cid in p.name),None)
        if not is_known and excluded_id:
            results.append({'excluded':excluded_id})
            continue
        if not is_known and not discover: continue
        try:
            # A witnessed historical object can be rejected before re-opening
            # its directory chain. Positive decisions still require a fresh check.
            if not is_known:
                if boundary is None:
                    continue
                if boundary.excluded(p,paths.files[p]):
                    ambiguous_exclusions += 1
                    continue
            stat=paths.check(p); signature=(identity(stat),stat.st_size,stat.st_mtime_ns,is_known)
            if not is_known and (boundary is None or not boundary.allows(p,stat)): continue
            if _scanned.get(str(p))==signature:continue
            if not is_known:
                match=re.search(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',p.name)
                candidate=match[0] if match else 'source:'+digest(str(p))
                with kb.connect() as c:
                    c.execute('INSERT OR IGNORE INTO discovery_candidates VALUES(?,?,?,?)',
                        (candidate,str(p),'新到达来源需显式登记后导入',now()))
                results.append({'source_id':digest(str(p)),'needs_registration':True})
                _scanned[str(p)]=signature
                continue
            # Filename matching is only a scan hint. The parsed session must
            # already be registered when taking the known-source bypass.
            result=sync_file(kb,p,tree=paths,expected_id=source_id)
            results.append(result)
            if result.get('conversation_id'):
                with kb.connect() as c:
                    c.execute('DELETE FROM discovery_candidates WHERE conversation_id=? OR source_path=?',
                        (result['conversation_id'],str(p)))
            _scanned[str(p)]=signature
        except Exception as e:
            # Opaque correlation key: diagnose a failed source without exposing its path.
            results.append({**error_response(e),'source_id':digest(str(p))})
    if ambiguous_exclusions and boundary is not None:
        results.append({'scope':'discovery', 'identity_status':boundary.identity_status,
                        'historical_matches':ambiguous_exclusions})
    report(kb); return results
def acquire_worker_lock(path):
    """One worker per database, using the platform's native advisory lock."""
    lock=Path(path).open('a+b')
    try:
        if sys.platform=='win32':
            import msvcrt
            if lock.seek(0,os.SEEK_END)==0:
                lock.write(b'0');lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError as exc:
        lock.close()
        import errno
        if exc.errno in (errno.EACCES,errno.EAGAIN,errno.EDEADLK):
            return None
        raise
    return lock


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--home',default=str(Path.home()/'.codex')); ap.add_argument('--initial',action='store_true'); ap.add_argument('--discover',action='store_true'); ap.add_argument('--watch',action='store_true'); ap.add_argument('--interval',type=int,default=120); a=ap.parse_args(); kb=KB()
    lock=None
    if a.watch:
        lock=acquire_worker_lock(kb.path.parent/'worker.lock')
        if lock is None:raise KBError('WORKER_RUNNING','已有同步进程持有数据库工作锁')
    while True:
        try:
            result=run(kb,Path(a.home),a.discover,a.initial)
            log=kb.path.parent/'sync.jsonl'
            with log.open('a',encoding='utf-8') as f: f.write(dump({'time':now(),'results':result})+'\n')
            if not a.watch: print(json.dumps(result,ensure_ascii=True,sort_keys=True))
        except Exception as e:
            with (kb.path.parent/'sync.jsonl').open('a',encoding='utf-8') as f: f.write(dump({'time':now(),**error_response(e)})+'\n')
            if not a.watch: return 1
        if not a.watch: break
        a.initial=False; time.sleep(max(30,a.interval))
if __name__=='__main__':
    import sys
    try: sys.exit(main())
    except Exception as exc:
        print(json.dumps(error_response(exc),ensure_ascii=True,sort_keys=True)); sys.exit(1)

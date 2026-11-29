"""Independent gate probes. Synthetic temporary data only; candidate is unchanged."""
import asyncio
import concurrent.futures
import contextlib
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time
import sqlite3
import zipfile
from types import SimpleNamespace
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = Path(os.environ.get('GATE_EVIDENCE_DIR', ROOT/'.release-audit/gate-remediation'))
EVIDENCE.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import discovery
import input_limits
import sync
import zstandard as zstd
from context import Context
from kb import KB, KBError, digest
from public_response import public_response
from zstd_frames import frames


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    for key in list(os.environ):
        if key.startswith('ALGORITHM_'):
            monkeypatch.delenv(key)
    monkeypatch.setenv('ALGORITHM_KB', str(tmp_path/'db.sqlite3'))
    monkeypatch.setenv('ALGORITHM_PREFERENCES', str(tmp_path/'preferences.md'))
    monkeypatch.setattr(sync, 'ROOT', tmp_path)
    monkeypatch.setattr(sync, '_scanned', {})


def test_a12_independent_decoder_differential():
    rng = random.Random(20261129)
    samples = []
    for size in [0, 1, 255, 256, 257, 65535, 65536, 131071, 131072, 131073]:
        for content_size in [False, True]:
            for checksum in [False, True]:
                payload = rng.randbytes(size) if size % 2 else b'q' * size
                encoded = zstd.ZstdCompressor(write_content_size=content_size,
                    write_checksum=checksum).compress(payload)
                samples.append(encoded)
                assert [bytes(x) for x in frames(encoded)] == [encoded]
                with zstd.ZstdDecompressor().stream_reader(encoded) as reader:
                    assert reader.read() == payload
    # Every skippable magic, including payloads that look like real frames.
    for n in range(16):
        payload = samples[n]
        skip = (0x184D2A50+n).to_bytes(4, 'little') + len(payload).to_bytes(4, 'little') + payload
        combo = samples[0] + skip + samples[-1]
        assert [bytes(x) for x in frames(combo)] == [samples[0], skip, samples[-1]]
        with zstd.ZstdDecompressor().stream_reader(combo, read_across_frames=True) as r:
            actual = r.read()
        parts = []
        for frame in frames(combo):
            with zstd.ZstdDecompressor().stream_reader(frame) as r:
                parts.append(r.read())
        assert b''.join(parts) == actual
    # Mutated valid frames: any accepted decoder stream must have identical boundaries.
    for _ in range(600):
        original = rng.choice(samples[:24])
        mutated = bytearray(original)
        pos = rng.randrange(len(mutated))
        mutated[pos] ^= 1 << rng.randrange(8)
        raw = bytes(mutated)
        dec = zstd.ZstdDecompressor().decompressobj()
        try:
            dec.decompress(raw)
        except zstd.ZstdError:
            continue
        if dec.eof and not dec.unused_data:
            assert [bytes(x) for x in frames(raw)] == [raw]


def test_a12_skippable_budget_and_truncation(monkeypatch):
    skip = bytes.fromhex('502a4d1800000000')
    data = zstd.ZstdCompressor().compress(b'gate')
    monkeypatch.setattr(input_limits, 'EVENTS', 2)
    it = frames(skip + data + skip)
    assert bytes(next(it)) == skip
    assert bytes(next(it)) == data
    with pytest.raises(KBError) as exc:
        next(it)
    assert exc.value.code == 'TOO_LARGE'
    for raw in [skip, data]:
        for end in range(1, len(raw)):
            with pytest.raises(KBError):
                list(frames(raw[:end]))


def test_a13_atomic_failure_retry_and_concurrent_publish(tmp_path):
    home = tmp_path/'home'
    home.mkdir()
    old = home/'old'
    old.write_text('synthetic')
    config = tmp_path/'config'
    for operation in ['fsync', 'link']:
        with patch.object(discovery.os, operation, side_effect=OSError('synthetic storage failure')):
            with pytest.raises(OSError):
                discovery.Boundary(config, home, [old], 0)
        assert not list(config.iterdir())
    def create(_):
        return discovery.Boundary(config, home, [old], 0)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(create, range(24)))
    assert len({b.path.read_bytes() for b in results}) == 1
    assert len(list(config.iterdir())) == 1
    assert all(not b.allows(old, old.stat()) for b in results)


def test_a13_native_rename_hardlink_root_replacement(tmp_path):
    home = tmp_path/'home'
    folder = home/'sessions'
    folder.mkdir(parents=True)
    old = folder/'rollout-old.jsonl'
    old.write_text('synthetic')
    b = discovery.Boundary(tmp_path/'config', home, [old], 0)
    renamed = folder/'rollout-renamed.jsonl'
    old.rename(renamed)
    alias = folder/'rollout-alias.jsonl'
    os.link(renamed, alias)
    b = discovery.Boundary(tmp_path/'config', home, sync.sources(home), 0)
    assert not b.allows(renamed, renamed.stat())
    assert not b.allows(alias, alias.stat())
    home.rename(tmp_path/'previous')
    home.mkdir()
    with pytest.raises(KBError) as exc:
        discovery.Boundary(tmp_path/'config', home, [], 0)
    assert exc.value.code == 'INVALID_DISCOVERY_BOUNDARY'


def test_a13_simulated_inode_reuse_is_conservative(tmp_path):
    home = tmp_path/'home'
    folder = home/'sessions'
    folder.mkdir(parents=True)
    old = folder/'rollout-old.jsonl'
    old.write_text('old')
    st = old.stat()
    b = discovery.Boundary(tmp_path/'config', home, [old], 0)
    new = folder/'rollout-new.jsonl'
    new.write_text('new')
    b = discovery.Boundary(tmp_path/'config', home, sync.sources(home), 0)
    reused = SimpleNamespace(st_dev=st.st_dev, st_ino=st.st_ino, st_birthtime=time.time())
    assert not b.allows(new, reused)


def test_a13_manual_registration_clears_candidate(tmp_path, monkeypatch):
    home=tmp_path/'home'
    (home/'sessions').mkdir(parents=True)
    kb=KB()
    sync.run(kb,home,discover=True)
    p=home/'sessions'/'rollout-manual.jsonl'
    p.write_text(json.dumps({'type':'session_meta','payload':{'id':'manual'}})+'\n')
    class NoBirth:
        name=p.name
        def __str__(self): return str(p)
        def resolve(self): return p.resolve()
        def is_symlink(self): return False
        def stat(self):
            s=p.stat()
            return SimpleNamespace(st_dev=s.st_dev,st_ino=s.st_ino,st_size=s.st_size,st_mtime_ns=s.st_mtime_ns)
    original=sync.SourceTree.check
    monkeypatch.setattr(sync.SourceTree,'check',lambda tree,path:
        NoBirth().stat() if original(tree,path) and path==p else original(tree,path))
    assert sync.run(kb,home,discover=True)[0]['needs_registration']
    assert len(kb.rows('SELECT * FROM discovery_candidates'))==1
    kb.register('Manual','','manual','Manual')
    monkeypatch.setattr(sync.SourceTree,'check',original)
    assert sync.run(kb,home,discover=True)[0]['conversation_id']=='manual'
    assert not kb.rows('SELECT * FROM discovery_candidates')


def test_a14_other_paths_nested_json_and_noise(tmp_path):
    for path in [r'D:\gate-private\lesson.md',r'\\server\gate-private\lesson.md',
                 '/opt/gate-private/lesson.md','file:///D:/gate-private/lesson.md']:
        text=json.dumps({'deep':json.dumps({'body':'stored at '+path,'cwd':path})})
        projected=public_response(text)
        assert 'gate-private' not in projected and 'cwd' not in projected
    nested={'body':r'D:\gate-private\lesson.md'}
    for _ in range(100): nested={'nested':nested}
    assert 'gate-private' not in json.dumps(public_response(nested))
    code="from public_response import public_text; s=('x:'+chr(92)+' / ')*100000; public_text(s); public_text('file://'+'/'*500000)"
    result=subprocess.run([sys.executable,'-c',code],cwd=ROOT,env=os.environ.copy(),capture_output=True,timeout=10)
    assert result.returncode==0


def test_a13_corrupt_snapshot_does_not_block_registered_sync(tmp_path):
    home = tmp_path/'home'
    (home/'sessions').mkdir(parents=True)
    p = home/'sessions'/'rollout-known.jsonl'
    p.write_text(json.dumps({'type':'session_meta','payload':{'id':'known'}})+'\n')
    kb = KB()
    kb.register('Gate', '', 'known', 'Gate')
    sync.run(kb, home, discover=True)
    snap = next((tmp_path/'config').glob('discovery-baseline-*'))
    snap.write_text('{broken')
    with p.open('a', encoding='utf-8') as f:
        f.write(json.dumps({'type':'response_item','timestamp':'2026-11-29T00:00:00Z',
            'payload':{'type':'message','role':'user','content':[{'type':'text','text':'pending registered message'}]}})+'\n')
    # Registered conversations should remain recoverable during discovery failure.
    sync._scanned.clear()
    try:
        result = sync.run(kb, home, discover=True)
    except KBError as exc:
        before = len(kb.rows('SELECT * FROM messages'))
        sync.sync_file(kb,p)
        (EVIDENCE/'discovery-reproduction.json').write_text(json.dumps({
            'worker_error':exc.code,'pending_source_messages':1,'messages_after_failed_scan':before,
            'messages_after_direct_explicit_sync':len(kb.rows('SELECT * FROM messages')),
            'corrupt_snapshot_preserved':snap.read_text()=='{broken'
        },indent=2),encoding='utf-8')
        raise
    assert any(r.get('conversation_id') == 'known' for r in result)


@pytest.mark.parametrize('text', [
    '文件位于/home/gate-private/secret.txt',
    '保存至/Users/gate-private/course.md',
    '配置在/etc/gate-private/settings.json',
])
def test_a14_adjacent_chinese_prose(text):
    projected = public_response({'body': text})
    assert 'gate-private' not in json.dumps(projected, ensure_ascii=False)


def test_a14_real_stdio_and_pagination(tmp_path):
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    kb = KB()
    p = tmp_path/'rollout-gate.jsonl'
    body = '文件位于/home/gate-private/secret.txt'
    p.write_text(json.dumps({'type':'session_meta','payload':{'id':'gate'}})+'\n'+
        json.dumps({'type':'response_item','timestamp':'2026-11-29T00:00:00Z','payload':{'type':'message','role':'user',
        'content':[{'type':'text','text':body}]}})+'\n', encoding='utf-8')
    sync.sync_file(kb, p, name='Gate')
    mid = kb.rows('SELECT id FROM messages')[0]['id']
    prefs = tmp_path/'preferences.md'
    prefs.write_text(body, encoding='utf-8')
    async def run():
        params = StdioServerParameters(command=sys.executable, args=[str(ROOT/'server.py')],
            cwd=str(ROOT), env={'ALGORITHM_KB':str(kb.path),'ALGORITHM_PREFERENCES':str(prefs)})
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool('get_learning_preferences', {})
                preference_text = ''.join(x.text for x in result.content)
                offset, combined, totals = 0, '', set()
                while offset is not None:
                    result = await session.call_tool('get_conversation_history', {
                        'conversation_id':'gate','message_id':mid,'offset':offset,'chars':4})
                    page = json.loads(result.content[0].text)['data']['message']
                    combined += page['content']
                    totals.add(page['total_chars'])
                    offset = page['next_offset']
                # Persist synthetic reproducer results even when the gate fails.
                (EVIDENCE/'path-reproduction.json').write_text(json.dumps({
                    'input':body,'preferences_response':preference_text,
                    'reassembled_history':combined,'total_chars':list(totals),
                    'raw_message_preserved':kb.rows('SELECT content FROM messages')[0]['content']==body
                }, ensure_ascii=False, indent=2), encoding='utf-8')
                assert 'gate-private' not in preference_text and 'gate-private' not in combined
                assert totals == {len(combined)}
    asyncio.run(run())


def snapshot(path):
    with contextlib.closing(sqlite3.connect(path)) as c:
        names = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {n: sorted(c.execute('SELECT * FROM "'+n+'"').fetchall(), key=repr) for n in names}


def test_upgrade_backup_restore_failure_retry(tmp_path, monkeypatch):
    import cli
    import notifications
    baseline = subprocess.check_output(['git','rev-parse','v0.2.1^{commit}'], cwd=ROOT, text=True).strip()
    assert baseline == 'df6c3401d5829cbf99b2734120b9440397acc633'
    raw = subprocess.check_output(['git','archive','--format=zip',baseline], cwd=ROOT)
    old = tmp_path/'v021'
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        z.extractall(old)
    seed = '''
import json
from pathlib import Path
from kb import KB
from context import Context
from sync import sync_file
k=KB()
p=k.path.parent/'rollout-upgrade.jsonl'
events=[{'type':'session_meta','payload':{'id':'upgrade'}},
{'type':'response_item','timestamp':'2026-11-29T00:00:00Z','payload':{'type':'message','role':'user','content':[{'type':'text','text':'synthetic proof'}]}}]
p.write_text(''.join(json.dumps(x)+'\\n' for x in events),encoding='utf-8')
sync_file(k,p,name='Upgrade gate')
ctx=Context(k); tid=k.rows('SELECT id FROM topics')[0]['id']; mid=k.rows('SELECT id FROM messages')[0]['id']
ctx.update(tid,'upgrade',ctx.version(tid)['topic_version'],'gate-knowledge',{'knowledge':[{'id':'gate-k','data':{'title':'Gate','content':'Synthetic','evidence':[mid]}}]})
'''
    subprocess.run([sys.executable,'-c',seed],cwd=old,env=os.environ.copy(),capture_output=True,check=True)
    db = Path(os.environ['ALGORITHM_KB'])
    before = snapshot(db)
    # Simulate a migration-stage write followed by failure; transaction must roll back.
    def fail(c):
        c.execute("UPDATE topics SET name='SHOULD ROLL BACK'")
        raise OSError('synthetic upgrade failure')
    with patch.object(notifications, 'install_transaction', side_effect=fail):
        with pytest.raises(OSError):
            KB(db)
    assert snapshot(db) == before
    kb = KB(db)
    assert snapshot(db) == before
    hashes = {r['path']: digest(Path(r['path']).read_bytes()) for r in kb.rows('SELECT * FROM archives')}
    assert all(hashes[r['path']] == r['sha256'] for r in kb.rows('SELECT * FROM archives'))
    backup = tmp_path/'backup.sqlite3'
    with patch('os.link', side_effect=OSError('synthetic backup publish failure')):
        with pytest.raises(OSError):
            kb.backup(backup)
    assert not backup.exists() and not list(tmp_path.glob('.backup-*'))
    assert snapshot(db) == before
    kb.backup(backup)
    assert snapshot(backup) == before
    target = tmp_path/'restored.sqlite3'
    monkeypatch.setattr(sys, 'argv', ['cli.py','restore',str(backup),str(target)])
    with patch('os.link', side_effect=OSError('synthetic restore publish failure')):
        with pytest.raises(OSError):
            cli.main()
    assert not target.exists() and not list(tmp_path.glob('.restore-*'))
    assert snapshot(db) == before and snapshot(backup) == before
    assert cli.main() == 0
    restored = snapshot(target)
    assert set(restored) == set(before)
    for name in before:
        if name != 'r3_meta':
            assert restored[name] == before[name], name
    with contextlib.closing(sqlite3.connect(target)) as c:
        assert c.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
        assert c.execute('PRAGMA foreign_key_check').fetchall() == []
        old_epoch = before['r3_meta'][0][1]
        assert c.execute('SELECT epoch FROM r3_meta').fetchone()[0] != old_epoch
    with pytest.raises(ValueError):
        cli.main()
    assert snapshot(target) == restored
    corrupt = tmp_path/'corrupt.bin'
    corrupt.write_bytes(b'not a sqlite database')
    monkeypatch.setattr(sys, 'argv', ['cli.py','restore',str(corrupt),str(tmp_path/'bad-restored.sqlite3')])
    with pytest.raises(sqlite3.DatabaseError):
        cli.main()
    assert not (tmp_path/'bad-restored.sqlite3').exists()
    assert not list(tmp_path.glob('.restore-*'))
    assert snapshot(db) == before
    assert all(digest(Path(p).read_bytes()) == sha for p,sha in hashes.items())


def test_synthetic_course_worker_and_mcp_restarts(tmp_path):
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    home = tmp_path/'home'
    (home/'sessions').mkdir(parents=True)
    p = home/'sessions'/'rollout-gate-course.jsonl'
    meta = {'type':'session_meta','payload':{'id':'gate-course'}}
    def message(text, seconds):
        return {'type':'response_item','timestamp':f'2026-11-29T00:00:{seconds:02d}Z',
            'payload':{'type':'message','role':'user','content':[{'type':'text','text':text}]}}
    p.write_text(json.dumps(meta)+'\n'+json.dumps(message('synthetic initial',0))+'\n')
    async def phase(first):
        params=StdioServerParameters(command=sys.executable,args=[str(ROOT/'server.py')],cwd=str(ROOT),
            env={'ALGORITHM_KB':os.environ['ALGORITHM_KB'],'ALGORITHM_PREFERENCES':os.environ['ALGORITHM_PREFERENCES']})
        async with stdio_client(params) as (read,write):
            async with ClientSession(read,write) as s:
                await s.initialize()
                assert len((await s.list_tools()).tools)==22
                async def call(name,args):
                    r=await s.call_tool(name,args)
                    assert not r.isError
                    data=json.loads(r.content[0].text)
                    assert data['ok'],data
                    return data['data']
                if first:
                    args={'name':'Gate Course','canonical':'','conversation_id':'gate-course','title':'Synthetic'}
                    reg=await call('register_conversation',args)
                    repeated=await call('register_conversation',args)
                    assert repeated['already_registered']
                    assert repeated['topic_id']==reg['topic_id']
                    assert repeated['conversation_id']==reg['conversation_id']
                manifest=await call('get_context_manifest',{'conversation_id':'gate-course'})
                tid=manifest['current']['topic_id']
                if not first:
                    topic=await call('get_topic_context',{'topic_id':tid,'full':True})
                    assert topic['progress']['stage']=='synthetic taught'
                    history=await call('get_conversation_history',{'conversation_id':'gate-course'})
                    assert history['message']
                    await call('get_update_history',{'full':True})
                return tid
    tid=asyncio.run(phase(True))
    def worker():
        # Real separate interpreter each time, with only explicit synthetic home/db.
        r=subprocess.run([sys.executable,str(ROOT/'sync.py'),'--home',str(home)],cwd=ROOT,
            env=os.environ.copy(),capture_output=True,timeout=30)
        assert r.returncode==0,r.stderr
        return json.loads(r.stdout)
    worker()
    kb=KB()
    assert len(kb.rows('SELECT * FROM messages'))==1
    with p.open('a') as f:
        f.write(json.dumps(message('synthetic increment',1))+'\n')
    worker()
    assert len(kb.rows('SELECT * FROM messages'))==2
    ctx=Context(kb)
    mid=kb.rows('SELECT id FROM messages ORDER BY seq')[0]['id']
    changes={'progress':{'set':{'stage':'synthetic taught','evidence':[mid]}},
        'knowledge':[{'id':'course-k','data':{'title':'Gate','content':'Synthetic content','evidence':[mid]}}],
        'tasks':[{'id':'course-t','data':{'title':'Synthetic exercise','status':'pending','evidence':[mid]}}]}
    version=ctx.version(tid)['topic_version']
    result=ctx.update(tid,'gate-course',version,'course-update',changes)
    assert ctx.update(tid,'gate-course',version,'course-update',changes)==result
    stable=snapshot(kb.path)
    worker()
    assert snapshot(kb.path)==stable
    original=p.read_bytes()
    p.write_bytes(original[:20])
    errors=worker()  # Per-source error is reported in JSON rather than process exit.
    assert any(r.get('ok') is False for r in errors), errors
    assert snapshot(kb.path)==stable
    p.write_bytes(original)
    worker()
    assert snapshot(kb.path)==stable
    assert asyncio.run(phase(False))==tid
    assert snapshot(kb.path)==stable
    assert len(kb.rows('SELECT * FROM conversations'))==1
    assert len(kb.rows('SELECT * FROM conversation_tree WHERE conversation_id IS NOT NULL'))==1
    assert kb.get('learning_tasks','course-t')['data']['status']=='pending'
    assert kb.get('knowledge_items','course-k')['data']['source_conversation']=='gate-course'
    assert kb.rows('PRAGMA integrity_check')==[{'integrity_check':'ok'}]
    assert not kb.rows('PRAGMA foreign_key_check')

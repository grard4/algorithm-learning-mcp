"""离线竞赛图论作图入口。"""
import argparse
import json
import sys
from pathlib import Path
import tempfile
import subprocess

sys.dont_write_bytecode=True
from model import normalize,read_text,check,encode
from solve import Run
from verify import supplied,import_trace
from render import Backend,dot,inspect,paint,derived,page


def generate(d,args,out):
    m,g,names,sha=normalize(d)
    algo=d.get('algorithm','graph')
    check('view' not in d or (d['view']=='tight' and algo in ('shortest','dijkstra','bellman')), 'view 只支持最短路的 tight 模式')
    trace=args.trace or args.frames is not None or bool(args.replay)
    check(not (args.replay and 'answer' in d),'外部轨迹和答案不能同时输入')
    check(not trace or len(g)+g.number_of_edges()<=350,'过程图请选取点边合计不超过 350 的示例')
    r=Run(m,g,names,d,trace)
    layout=d.get('layout','auto')
    if 'parents' in d:
        check(layout in ('forest','tree'),'父数组必须按树或森林核对')
    origin='原图' if algo=='graph' else '内置算法 · 输入边序'
    if algo=='prim':
        origin='NetworkX Prim · 起点由库选择'
    if args.replay:
        doc=json.loads(args.replay.read_text('utf-8-sig'))
        import_trace(r,doc,sha)
        origin='外部轨迹，仅核对结构 · '+doc['source']
        algo='replay'
    else:
        r.run(algo)
        if 'answer' in d:
            check(not trace,'给定终态不推测执行过程，请去除 --trace / --frames')
            supplied(r,algo,d['answer'])
            origin='用户给定结果 · 已核对'
    backend=Backend(args.wasm)
    engine='dot' if m['directed'] or r.layers else 'neato'
    def save(name,text):
        (out/name).write_text(text,encoding='utf8')
    def draw(name,model,layers,lay,f,eng):
        src=dot(model,layers,lay,f)
        svg=backend.render(src,eng)
        pos=inspect(svg,model)
        save(name+'.dot',src)
        save(name+'.svg',svg)
        return src,svg,pos
    blank=dict(chosen=[],focus=[],marked=[],values={})
    src,base,pos=draw('graph',m,r.layers,layout,blank,engine)
    last=r.frames[-1]
    if algo!='graph':
        src=dot(m,r.layers,layout,last)
        save('result.dot',src)
        if algo=='flow':
            # 预留分子和分母的最大宽度，所有过程帧复用同一份几何信息。
            pad=dict(blank,values={'flow':{e['id']:e['cap'] for e in m['edges']}})
            base=backend.render(dot(m,r.layers,layout,pad),engine)
            pos=inspect(base,m)
        result=paint(base,m,last)
        inspect(result,m)
        save('result.svg',result)
        if algo in ('scc','flow'):
            name,model=derived(m,last)
            save(name+'.json',encode(model))
            draw(name,model,[],'auto',blank,'dot')
    if args.png:
        (out/('graph.png' if algo=='graph' else 'result.png')).write_bytes(backend.render(src,engine,True))
    if trace:
        n=len(r.frames)
        picks={0,n//2,n-1} if args.frames is None else {int(i) for i in args.frames.split(',')}
        check(all(0<=i<n for i in picks),'帧号范围为 0 至 '+str(n-1))
        for i in sorted(picks):
            svg=paint(base,m,r.frames[i])
            inspect(svg,m)
            save(f'step-{i:04d}.svg',svg)
    for i,f in enumerate(r.frames):
        f['step']=i
    data=dict(graph=m,graphSha256=sha,source=origin,algorithm=algo,
              options={k:d[k] for k in ('source','target','left','roots','layout','view') if k in d},
              frames=r.frames,result=r.result,engine=engine,backend=backend.version,
              warnings=list(dict.fromkeys(backend.warnings)),title=d.get('title',''))
    save('run.json',encode(data))
    save('graph.json',encode(m))
    save('steps.txt','\n\n'.join([origin]+[str(f['step'])+' · '+f['text']+'\n'+encode(f['values']) for f in r.frames]))
    if args.html:
        save('index.html',page(data,pos))
    return {k:data[k] for k in ('backend','warnings','result','graphSha256')} | {'frames':len(r.frames)}


def main():
    p=argparse.ArgumentParser(description='竞赛图论作图 · JSON 或 n m 边表，输出至新目录')
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--algo',choices='graph shortest dijkstra bellman mst prim scc bridges flow matching bfs dfs topo'.split())
    p.add_argument('--layout',choices='auto tree forest dag bipartite'.split())
    pair=p.add_mutually_exclusive_group()
    pair.add_argument('--directed',dest='directed',action='store_true',default=None)
    pair.add_argument('--undirected',dest='directed',action='store_false')
    p.add_argument('--columns',help='边表附加列，如 w 或 cap,cost')
    p.add_argument('--base',type=int,default=1)
    for k in ('source','target','left','roots','frames'):
        p.add_argument('--'+k)
    for k in ('html','trace','png','wasm'):
        p.add_argument('--'+k,action='store_true')
    p.add_argument('--replay',type=Path)
    a=p.parse_args()
    text=a.input.read_text('utf-8-sig')
    if text.lstrip().startswith(('{','[')):
        check(a.directed is None and a.columns is None,'JSON 方向和列名在文件内定义')
        data=json.loads(text)
    else:
        data=read_text(text,a)
    dest=a.output.resolve()
    check(not dest.exists(),'目标已存在，请指定新的输出目录')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root=Path(tmp)/'bundle'
        root.mkdir()
        batch=isinstance(data,list)
        cases=data if batch else [data]
        check(cases and not (batch and a.replay),'批量输入不能为空，外部轨迹请逐个处理')
        summaries=[]
        for i,d in enumerate(cases,1):
            sub=root
            if batch:
                sub=root/f'case-{i:03d}'
                sub.mkdir()
            for k in ('layout','source','target','roots','left','algo'):
                val=getattr(a,k)
                if val is not None:
                    d['algorithm' if k=='algo' else k]=val.split(',') if k in ['roots','left'] else val
            summaries.append(generate(d,a,sub))
        root.rename(dest)
    print(encode(summaries))


if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.SubprocessError) as err:
        sys.exit('作图失败：'+str(err))

"""允许不同最优解；外部帧只检查结构，不宣称算法正确。"""
from model import check,nx,integer,exact


def supplied(r,algo,a):
    g,E,b=r.g,r.edges,r.result
    ids=a.get('edges',[])
    check(isinstance(ids,list) and len(set(ids))==len(ids) and set(ids)<=E.keys(),'所选边号重复或不存在')
    mark=[]
    if algo in ('shortest','dijkstra','bellman'):
        check(r.t is not None,'指定路径需要终点')
        u,w=r.s,0
        for k in ids:
            e=E[k]
            if e['u']==u:
                u=e['v']
            else:
                check(not g.is_directed() and u==e['v'],'给定路径不连续或方向错误')
                u=e['u']
            w+=e.get('w',1)
        check(u==r.t and w==b['dist'][u],'给定路径不是最短路')
    elif algo in ('mst','prim'):
        h=nx.MultiGraph()
        h.add_nodes_from(g)
        h.add_edges_from((E[k]['u'],E[k]['v']) for k in ids)
        check(nx.is_forest(h) and len(ids)==len(b['edges']) and sum(E[k]['w'] for k in ids)==b['total'],'不是最小生成森林')
    elif algo=='matching':
        check(len(ids)==b['size'] and len({E[k][p] for k in ids for p in ['u','v']})==2*len(ids),'不是最大匹配')
    elif algo=='scc':
        c=a['component']
        check(set(c)==set(g) and all(type(i) is int and i>0 for i in c.values()),'分量映射需覆盖所有点且使用正整数')
        check(all((c[u]==c[v])==(b['component'][u]==b['component'][v]) for u in g for v in g),'强连通分量不符')
    elif algo=='bridges':
        check(all(sorted(a[k])==sorted(b[k]) for k in ['bridges','cuts']),'桥或割点集合不符')
        ids,mark=a['bridges'],a['cuts']
    elif algo=='flow':
        f={k:integer(v) for k,v in a['flow'].items()}
        check(f.keys()==E.keys(),'流量表须覆盖原边')
        bal=dict.fromkeys(g,0)
        for k,e in E.items():
            check(0<=f[k]<=e['cap'],'流量超出容量')
            bal[e['u']]-=f[k]
            bal[e['v']]+=f[k]
        bal[r.s]+=b['total']
        bal[r.t]-=b['total']
        check(not any(bal.values()),'流量不守恒或未达到最大流')
        ids=[k for k in f if f[k]]
        a['flow']=f
    else:
        raise ValueError('该模式不支持外部答案')
    allowed={'scc':{'component'},'bridges':{'bridges','cuts'},'flow':{'flow'}}.get(algo,{'edges'})
    check(set(a)==allowed,'外部答案字段错误：'+str(allowed))
    b.update(a)
    r.frames=r.frames[:1]
    r.emit('end','给定结果已核对 · '+str(b.get('total',b.get('size',''))),ids,
           b.get('cut',[]),mark,**b)


def import_trace(r,doc,sha):
    check(doc['graphSha256']==sha,'轨迹与当前原图不一致')
    check(isinstance(doc['source'],str) and doc['source'].strip(),'轨迹缺少来源')
    frames=doc['frames']
    check(1<=len(frames)<=3000,'外部轨迹应有 1–3000 帧')
    r.trace=True
    prev={}
    for i,f in enumerate(frames):
        check(f.get('step',i)==i,'轨迹需要从第 0 帧连续编号')
        check(isinstance(f['text'],str) and isinstance(f['op'],str),'缺少事件说明')
        chosen,focus,marked=[f.get(k,[]) for k in ('chosen','focus','marked')]
        check(set(chosen)<=r.edges.keys() and set(marked)<=set(r.g) and
              set(focus)<=set(r.g)|r.edges.keys(),'帧中存在无效的点边编号')
        now=f['values']
        check(isinstance(now,dict),'values 应是完整状态对象')
        for key,pair in f.get('changes',{}).items():
            check(pair==[prev.get(key),now.get(key)],f'第 {i} 帧 {key} 新旧值不一致')
        r.emit(f['op'],f['text'],chosen,focus,marked,**now)
        prev=now
    check(exact(frames)[-1]['values']==r.frames[-1]['values'],'终态转换失败')
    r.result={'source':doc['source'],'verification':'structure-only'}

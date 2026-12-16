"""库负责结果核算；需要展示内部状态时记录不可变的教学帧。"""
from collections import deque
from heapq import heappush, heappop
from math import inf
from model import nx, check, integer, exact


def ranks(g,d):
    layout = d.get('layout','auto')
    check(layout in ('auto','dag','tree','forest','bipartite'), '未知布局')
    if layout == 'dag':
        check(g.is_directed(), 'DAG 必须是有向图')
        if not nx.is_directed_acyclic_graph(g):
            raise ValueError('有环：'+' → '.join(k for _,_,k in nx.find_cycle(g)))
        return list(nx.topological_generations(g))
    if layout in ('tree','forest'):
        check(nx.is_forest(g) and (layout=='forest' or nx.is_tree(g)), '不符合树或森林条件')
        h = g.to_undirected()
        roots = d.get('roots',[])
        check(set(roots)<=set(g), '指定根不存在')
        if g.is_directed():
            check(all(g.in_degree(u)<=1 for u in g),'有向树应从根向外')
            actual = [u for u in g if not g.in_degree(u)]
            check(not roots or set(roots)==set(actual),'根与箭头冲突')
            roots = actual
        layers = []
        for part in nx.connected_components(h):
            r = [u for u in roots if u in part]
            check(len(r)<=1,'每棵树至多一个根')
            for i,row in enumerate(nx.bfs_layers(h,r or [next(u for u in h if u in part)])):
                if len(layers)<=i:
                    layers.append([])
                layers[i].extend(row)
        return layers
    if layout=='bipartite':
        h = nx.Graph(g)
        if not nx.is_bipartite(h):
            cycle = next(c for c in nx.cycle_basis(h) if len(c)%2)
            raise ValueError('存在奇环：'+' — '.join(cycle+[cycle[0]]))
        colors = nx.bipartite.color(h)
        left = d.get('left',[u for u in h if colors[u]])
        check(set(left)<=set(h) and len(set(left))==len(left)
              and all((u in left)!=(v in left) for u,v in h.edges()),'左右分区不合法')
        return [left,[u for u in h if u not in left]]
    return []


class Run:
    def __init__(self,model,g,names,d,trace):
        self.g,self.names,self.d,self.trace = g,names,d,trace
        self.edges = {e['id']:e for e in model['edges']}
        self.adj = {u:[] for u in g}
        for k,e in self.edges.items():
            u,v = e['u'],e['v']
            self.adj[u].append((v,k))
            if not g.is_directed() and u!=v:
                self.adj[v].append((u,k))
        self.s,self.t = d.get('source'),d.get('target')
        if d.get('algorithm') in ('matching','topo'):
            d['layout']='dag' if d['algorithm']=='topo' else 'bipartite'
        self.layers = ranks(g,d)
        self.frames = []
        self.result = {}

    def emit(self,op,text,chosen=(),focus=(),marked=(),**values):
        if not self.trace and op not in ('start','end'):
            return
        check(len(self.frames)<3000,'轨迹超过 3000 帧，请缩小演示输入或只求结果')
        self.frames.append(exact(dict(op=op,text=text,chosen=list(chosen),focus=list(focus),
                                      marked=list(marked),values=values)))

    def shortest(self,algo):
        g,s,t = self.g,self.s,self.t
        check(s in g and (t is None or t in g),'请指定合法 source / target')
        w = {k:e.get('w',1) for k,e in self.edges.items()}
        check(not any('w' in e for e in self.edges.values()) or all('w' in e for e in self.edges.values()), '部分边缺权')
        check(not any('cap' in e and 'w' not in e for e in self.edges.values()), '容量不能当距离')
        neg = any(x<0 for x in w.values())
        check(not neg or algo!='dijkstra','Dijkstra 不允许负权')
        pre,dist,done,bad = {},{s:0},[],set()
        def show(op,msg,focus=(),selection=None):
            self.emit(op,msg,pre.values() if selection is None else selection,focus,done,
                      dist={x:('-∞' if x in bad else dist.get(x,'∞')) for x in g},pre=pre)
        if neg or algo=='bellman':
            self.result['method']='Bellman–Ford'
            for i in range(len(g)):
                changed = set()
                for u in g:
                    for v,k in self.adj[u]:
                        if u in dist and dist[u]+w[k]<dist.get(v,inf):
                            dist[v],pre[v] = dist[u]+w[k],k
                            changed.add(v)
                            if self.trace:
                                show('relax',f'第 {i+1} 轮 · {k} 更新 {v}',[v,k])
                if not changed:
                    break
            for u in changed:
                bad.update(nx.descendants(g,u)|{u})
            for u in bad:
                pre.pop(u,None)
        else:
            self.result['method']='Dijkstra'
            heap = [(0,0,s)]
            order = 0
            while heap:
                a,_,u = heappop(heap)
                if a!=dist[u]:
                    continue
                done.append(u)
                if self.trace:
                    show('settle',f'确定 {u} 的距离为 {a}',[u])
                for v,k in self.adj[u]:
                    b = a+w[k]
                    if b<dist.get(v,inf):
                        old=dist.get(v,'∞')
                        pre[v],dist[v]=k,b
                        order+=1
                        heappush(heap,(b,order,v))
                        if self.trace:
                            show('relax',f'{k} 松弛 {v} · {old} → {b}',[k,v])
        if not bad:
            ref = nx.single_source_bellman_ford_path_length if neg else nx.single_source_dijkstra_path_length
            check(dist==ref(g,s,weight='w'),'最短距离核对失败')
        path=[]
        if self.d.get('view')=='tight':
            check(t is None,'距离等式子图请省略 target')
            path=list(dict.fromkeys(k for u in g if u in dist and u not in bad
                                    for v,k in self.adj[u] if v not in bad and dist[u]+w[k]==dist[v]))
            msg='满足有限距离等式的边 · 可能含零权环'
        elif t is None:
            path=list(pre.values())
            msg='有限距离的前驱树'
        elif t in bad:
            msg='可达负环影响终点，距离无下界'
        elif t not in dist:
            msg='终点不可达'
        else:
            u=t
            while u!=s:
                k=pre[u]
                path.append(k)
                e=self.edges[k]
                u=e['u'] if e['v']==u else e['v']
            path.reverse()
            msg=f'最短距离 {dist[t]} · '+(' → '.join(path) or '起终点相同')
        self.result.update(dist={u:('-inf' if u in bad else dist.get(u,'unreachable')) for u in g},edges=path)
        done.clear()
        if t is not None and t in dist and t not in bad:
            done.extend(dict.fromkeys([s]+[self.edges[k][p] for k in path for p in ['u','v']]))
        show('end',msg,selection=path)

    def mst(self,prim=False):
        g=self.g
        check(not g.is_directed() and all('w' in e for e in self.edges.values()),'生成树需要无向带权图')
        uf=nx.utils.UnionFind(g)
        picked,total=[],0
        if prim:
            order=[(k,self.edges[k]) for _,_,k in nx.minimum_spanning_edges(
                g,algorithm='prim',weight='w',keys=True,data=False)]
        else:
            order=sorted(self.edges.items(),key=lambda it:it[1]['w'])
        for k,e in order:
            u,v=e['u'],e['v']
            ok=uf[u]!=uf[v]
            if ok:
                uf.union(u,v)
                picked.append(k)
                total+=e['w']
            if self.trace:
                self.emit('accept' if ok else 'reject',f'{k} · '+('连接两个分量' if ok else '成环，跳过'),
                          picked,[k],total=total,groups=[sorted(c) for c in uf.to_sets()])
        ref=nx.minimum_spanning_tree(g,weight='w',algorithm='kruskal' if prim else 'prim')
        check(sum(a['w'] for _,_,a in ref.edges(data=True))==total,'森林总权核对失败')
        self.result.update(edges=picked,total=total,components=len(g)-len(picked))
        self.emit('end',('最小生成树' if len(picked)==len(g)-1 else '最小生成森林')+f' · 总权 {total}',picked,total=total)

    def lowlink(self,scc):
        g=self.g
        check(g.is_directed()==scc,'SCC 需要有向图；桥与割点需要无向图')
        dfn,low,comp,stack,cuts,bridges,tree={},{},{},[],[],[],[]
        def show(op,text,focus=()):
            self.emit(op,text,tree if scc else bridges,focus,cuts,dfn=dfn,low=low,
                      **(dict(stack=stack,component=comp) if scc else dict(cuts=cuts,bridges=bridges)))
        def visit(u,parent=None):
            dfn[u]=low[u]=len(dfn)+1
            if scc:
                stack.append(u)
            show('enter',f'进入 {u} · dfn = {dfn[u]}',[u])
            children=0
            for v,k in self.adj[u]:
                if not scc and k==parent:
                    continue
                if v not in dfn:
                    tree.append(k)
                    children+=1
                    visit(v,k)
                    low[u]=min(low[u],low[v])
                    if not scc:
                        if low[v]>dfn[u]:
                            bridges.append(k)
                        if (parent is None and children>=2 or parent is not None and low[v]>=dfn[u]) and u not in cuts:
                            cuts.append(u)
                    show('low',f'沿 {k} 回溯 · low[{u}] = {low[u]}',[k,u])
                elif not scc or v not in comp:
                    low[u]=min(low[u],dfn[v])
                    show('low',f'{k} 指向'+('在栈点' if scc else '已访问点')+f' {v} · low[{u}] = {low[u]}',[k,v])
                else:
                    show('skip',f'{v} 已出栈，忽略 {k}',[k])
            if scc and low[u]==dfn[u]:
                c=len(set(comp.values()))+1
                while True:
                    v=stack.pop()
                    comp[v]=c
                    if v==u:
                        break
                show('pop',f'弹栈至 {u} · 形成 C{c}',[v for v in g if comp.get(v)==c])
        for u in g:
            if u not in dfn:
                visit(u)
        if scc:
            parts={frozenset(u for u in g if comp[u]==c) for c in set(comp.values())}
            check(parts==set(map(frozenset,nx.strongly_connected_components(g))),'强连通分量核对失败')
            self.result.update(component=comp)
            self.emit('end',f'{len(parts)} 个强连通分量',component=comp,dfn=dfn,low=low,stack=[])
        else:
            ref={next(iter(g[u][v])) for u,v in nx.bridges(g)}
            check(ref==set(bridges) and set(cuts)==set(nx.articulation_points(nx.Graph(g))),'桥或割点核对失败')
            self.result.update(bridges=bridges,cuts=cuts)
            show('end',f'{len(bridges)} 条桥 · {len(cuts)} 个割点')

    def matching(self):
        check(not self.g.is_directed(),'匹配输入使用无向图')
        left=self.layers[0]
        mate={}
        def search(u,seen):
            for v,k in self.adj[u]:
                if v in seen:
                    continue
                seen.add(v)
                old=mate.get(v)
                tail=[] if old is None else search(old[0],seen)
                if tail is not None:
                    return [(u,v,k)]+tail
            return None
        for u in left:
            aug=search(u,set())
            if aug:
                path=[]
                for a,b,k in aug:
                    path.append(k)
                    if b in mate:
                        path.append(mate[b][1])
                self.emit('path','增广路 · '+' → '.join(path),[k for a,k in mate.values()],path,match=mate)
                for a,b,k in aug:
                    mate[b]=(a,k)
                self.emit('flip',f'翻转后匹配数 {len(mate)}',[k for a,k in mate.values()],match=mate)
        ans=[k for a,k in mate.values()]
        check(len(nx.bipartite.maximum_matching(nx.Graph(self.g),top_nodes=set(left)))==2*len(ans),'匹配数核对失败')
        self.result.update(edges=ans,size=len(ans))
        self.emit('end',f'最大匹配 · {len(ans)} 对',ans,match=mate)

    def flow(self):
        s,t,g=self.s,self.t,self.g
        check(g.is_directed() and s in g and t in g and s!=t,'网络流须指定不同的源、汇及有向边')
        adj={u:[] for u in g}
        ref=nx.DiGraph()
        ref.add_nodes_from(g)
        f={k:0 for k in self.edges}
        for k,e in self.edges.items():
            u,v=e['u'],e['v']
            check('cap' in e,'每条弧需要 cap')
            adj[u].append((v,k,1))
            adj[v].append((u,k,-1))
            ref.add_edge(u,v,capacity=ref.get_edge_data(u,v,{}).get('capacity',0)+e['cap'])
        def room(k,a):
            return self.edges[k]['cap']-f[k] if a==1 else f[k]
        def push(u,b):
            if u==t:
                return b,[]
            while cur[u]<len(adj[u]):
                v,k,a=adj[u][cur[u]]
                r=room(k,a)
                if r and level.get(v)==level[u]+1:
                    x,path=push(v,min(b,r))
                    if x:
                        f[k]+=a*x
                        return x,[(k,a)]+path
                cur[u]+=1
            return 0,[]
        total=0
        while True:
            q=deque([s])
            level={s:0}
            cur=dict.fromkeys(g,0)
            while q:
                u=q.popleft()
                for v,k,a in adj[u]:
                    if v not in level and room(k,a)>0:
                        level[v]=level[u]+1
                        q.append(v)
            if t not in level:
                break
            self.emit('level',f'分层完成 · 汇点在第 {level[t]} 层', [k for k in f if f[k]],
                      flow=f,level=level,cur=cur,total=total)
            while True:
                x,path=push(s,inf)
                if not x:
                    break
                total+=x
                arcs=[k+('.fwd' if a>0 else '.rev') for k,a in path]
                self.emit('augment',f'增广 {x} · '+' → '.join(arcs),[k for k in f if f[k]],
                          [k for k,a in path],flow=f,level=level,cur=cur,total=total,arcs=arcs)
        cut=[k for k,e in self.edges.items() if e['u'] in level and e['v'] not in level]
        check(total==nx.maximum_flow_value(ref,s,t)==sum(self.edges[k]['cap'] for k in cut),'流割核对失败')
        self.result.update(flow=f,total=total,cut=cut)
        self.emit('end',f'最大流 = 最小割 = {total} · 橙线标割边',[k for k in f if f[k]],cut,level,
                  flow=f,level=level,total=total,cut=cut)

    def run(self,algo):
        self.emit('start','原图 · 按输入顺序编号')
        if algo in ('shortest','dijkstra','bellman'):
            self.shortest(algo)
        elif algo in ('mst','prim'):
            self.mst(algo=='prim')
        elif algo in ('scc','bridges'):
            self.lowlink(algo=='scc')
        elif algo=='matching':
            self.matching()
        elif algo=='flow':
            self.flow()
        elif algo in ('bfs','dfs'):
            check(self.s in self.g,'请指定遍历起点')
            walk=nx.bfs_edges if algo=='bfs' else nx.dfs_edges
            seen,tree=[self.s],[]
            self.emit('enter',f'从 {self.s} 出发',marked=seen,order=seen)
            for u,v in walk(self.g,self.s):
                k=next(iter(self.g[u][v]))
                seen.append(v)
                tree.append(k)
                self.emit('enter',f'经 {k} 发现 {v}',tree,[v,k],seen,order=seen)
            self.result.update(edges=tree,order=seen)
            self.emit('end',' → '.join(seen),tree,marked=seen,order=seen)
        elif algo=='topo':
            order=[]
            ind=dict(self.g.in_degree())
            for row in self.layers:
                for u in row:
                    order.append(u)
                    for v,k in self.adj[u]:
                        ind[v]-=1
                    self.emit('remove',f'取出 {u}',focus=[u],marked=order,indegree=ind,order=order)
            self.result.update(order=order)
            self.emit('end','一种拓扑序 · '+' → '.join(order),marked=order,order=order)
        else:
            check(algo=='graph','未知算法')

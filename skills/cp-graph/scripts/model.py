"""题目输入只在这里解释一次。"""
import hashlib
import json
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
sys.path.insert(0, str(ASSETS / 'networkx-3.5-py3-none-any.whl'))
import networkx as nx


def check(ok, message):
    if not ok:
        raise ValueError(message)


def integer(x):
    check(re.fullmatch(r'-?[0-9]+', str(x)), f'需要十进制整数：{x!r}')
    return int(x)


def exact(x):
    if type(x) is int and abs(x) >= 2**53:
        return str(x)
    if isinstance(x, dict):
        return {k: exact(v) for k, v in x.items()}
    if isinstance(x, (tuple, list)):
        return [exact(v) for v in x]
    return x


def encode(x):
    return json.dumps(exact(x), ensure_ascii=False, sort_keys=True, allow_nan=False)


def numbered(d, n):
    b = integer(d.get('base', 1))
    check(0 <= n <= 500, '单图上限 500 点，请明确选取局部图')
    return [{'id': f'v{i}', 'label': str(i)} for i in range(b, b+n)]


def read_text(text, args):
    check(args.directed is not None, '文本边表须指定 --directed 或 --undirected')
    lines = [s.split() for s in text.splitlines() if s.strip()]
    check(lines and len(lines[0]) == 2, '第一行应为 n m')
    n, m = map(integer, lines[0])
    check(len(lines) == m+1, '边数与 m 不符')
    names = ['u', 'v'] + (args.columns.split(',') if args.columns else [])
    check(set(names[2:]) <= {'w','cap','cost','id'} and len(set(names)) == len(names),
          '附加列只能是 w,cap,cost,id，且不能重复')
    d = dict(directed=args.directed, base=args.base, edges=[])
    d['nodes'] = numbered(d, n)
    for i, line in enumerate(lines[1:], 1):
        check(len(line) == len(names), f'第 {i} 条边列数不符，请检查 --columns')
        e = dict(zip(names, line))
        for k in ['u', 'v']:
            e[k] = 'v'+str(integer(e[k]))
        d['edges'].append(e)
    return d


def normalize(d):
    check(d.get('schema', 'cp-graph/v1') == 'cp-graph/v1', '未知图版本')
    check(type(d.get('directed')) is bool, '必须明确 directed')
    directed = d['directed']
    check(sum(k in d for k in ['edges','parents','matrix']) == 1, '只选一种输入格式')
    if 'parents' in d:
        a, marker = d['parents'], d['rootMarker']
        nodes = numbered(d, len(a))
        check(marker is None or str(marker) not in {v['label'] for v in nodes}, '根标记与点号冲突')
        edges = [{'u':f'v{integer(p)}','v':v['id']} for v,p in zip(nodes,a) if p != marker]
        d['roots'] = [v['id'] for v,p in zip(nodes,a) if p == marker]
        d.setdefault('layout', 'forest')
    elif 'matrix' in d:
        a, none = d['matrix'], d['absent']
        nodes, edges = numbered(d, len(a)), []
        check(all(len(row) == len(a) for row in a), '矩阵不是方阵')
        check(d.get('diagonal') in ['edge','ignore'], '请指定对角线 edge 或 ignore')
        for i,row in enumerate(a):
            for j,w in enumerate(row):
                if not directed and i > j:
                    check(a[j][i] == w, '无向矩阵必须对称')
                    continue
                if w != none and (i != j or d['diagonal'] == 'edge'):
                    edges.append(dict(u=nodes[i]['id'],v=nodes[j]['id'],w=w))
    else:
        nodes, edges = d['nodes'], d['edges']
    check(1 <= len(nodes) <= 500 and len(edges) <= 2000, '单图需 1–500 点、至多 2000 边，请明确分图范围')
    ids = set()
    for i,x in enumerate(nodes+edges):
        if i >= len(nodes):
            x.setdefault('id', f'e{i-len(nodes)+1}')
        k = x['id']
        check(isinstance(k,str) and re.fullmatch('[A-Za-z][A-Za-z0-9_]*', k)
              and k not in ('constructor','prototype','toString'), f'非法内部 ID：{k}')
        check(k not in ids, f'重复 ID：{k}')
        ids.add(k)
    names = {}
    for v in nodes:
        name = str(v.get('label',v['id']))
        check(name.strip() and len(name) <= 64 and name.isprintable(), '点名需为 1–64 个可打印字符')
        names[v['id']] = name
    g = nx.MultiDiGraph() if directed else nx.MultiGraph()
    g.add_nodes_from(names)
    clean = []
    for e in edges:
        k,u,v = e['id'],e['u'],e['v']
        check(u in names and v in names, f'{k} 端点不存在')
        data = {a:integer(e[a]) for a in ('w','cap','cost') if a in e}
        check(data.get('cap',0) >= 0, f'{k} 容量为负')
        clean.append(dict(id=k,u=u,v=v,**data))
        g.add_edge(u,v,key=k,**data)
    model = dict(schema='cp-graph/v1', directed=directed,
                 nodes=[dict(id=k,label=l) for k,l in names.items()], edges=clean)
    sha = hashlib.sha256(encode(model).encode()).hexdigest()
    return model,g,names,sha

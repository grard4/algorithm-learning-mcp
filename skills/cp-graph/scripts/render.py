import json
import os
import shutil
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET
from model import ASSETS,check,encode

ET.register_namespace('', 'http://www.w3.org/2000/svg')
COLORS=['#bdebe3','#ffdcaa','#cfdffc','#ead7fa','#f8cbd9','#d8e9b5']
INK,ACTIVE,HOT='#60788a','#00766b','#bd5009'


def color(k,f):
    return HOT if k in f['focus'] else ACTIVE if k in f['chosen'] or k in f['marked'] else INK


def fill(k,f):
    c=f['values'].get('component',{}).get(k)
    if c:
        return COLORS[(int(c)-1)%len(COLORS)]
    return '#ffedd5' if k in f['focus'] else '#d4f5ec' if k in f['marked'] else '#f6fafc'


def label(e,f):
    w=[str(e['w'])] if 'w' in e else []
    if 'cap' in e:
        flow=f['values'].get('flow')
        w.append(f"{flow[e['id']]}/{e['cap']}" if flow is not None else str(e['cap']))
    if 'cost' in e:
        w.append('c='+str(e['cost']))
    return ' : '.join([e['id']]+w)


def dot(m,layers,layout,f):
    directed=m['directed']
    join=' -> ' if directed else ' -- '
    font='Microsoft YaHei' if os.name=='nt' else 'sans-serif'
    lr=layout not in ('tree','forest')
    rows=[('digraph' if directed else 'graph')+' G {',
          'graph [id="cp-graph", rankdir='+('LR' if lr else 'TB')+', pad=0.28, nodesep=0.58, ranksep=1.05, bgcolor="#ffffff", outputorder=edgesfirst, splines=true, overlap=false, start=42];',
          f'node [shape=circle, fontname="{font}", fontsize=15, style=filled, width=0.58, margin=0.06, fontcolor="#123347"];',
          f'edge [fontname="{font}", fontsize=11, arrowsize=0.78];']
    level={u:i for i,row in enumerate(layers) for u in row}
    for row in layers:
        if row:
            rows.append('{rank=same; '+'; '.join(f'"{v}"' for v in row)+';}')
    for n in m['nodes']:
        k=n['id']
        c=color(k,f)
        rows.append(f'"{k}" [id="{k}", label={json.dumps(n["label"],ensure_ascii=False)}, color="{c}", fillcolor="{fill(k,f)}", penwidth={1.6 if c==INK else 3}];')
    for e in m['edges']:
        k,u,v=e['id'],e['u'],e['v']
        if not directed and level.get(u,0)>level.get(v,0):
            u,v=v,u
        c=color(k,f)
        rows.append(f'"{u}"{join}"{v}" [id="{k}",label="{label(e,f)}",color="{c}",fontcolor="{c}",penwidth={1.45 if c==INK else 3.4}];')
    return '\n'.join(rows+['}'])


def call(cmd,s=''):
    p=subprocess.run(cmd,input=s.encode(),capture_output=True,timeout=50)
    msg=p.stderr.decode('utf8','replace').strip()
    check(p.returncode==0,msg or f'{cmd[0]} 运行失败')
    return p.stdout,msg


def node(data):
    return json.loads(call(['node',str(Path(__file__).with_name('engine.cjs'))],encode(data))[0])


class Backend:
    def __init__(self,wasm):
        self.warnings=[]
        self.exe=None if wasm else shutil.which('dot')
        if not wasm and not self.exe and os.name=='nt':
            path=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Graphviz/bin/dot.exe'
            if path.is_file():
                self.exe=str(path)
        if self.exe:
            out,err=call([self.exe,'-V'])
            self.version=err or out.decode().strip()
        else:
            self.version='Viz.js'

    def render(self,src,engine,png=False):
        if self.exe:
            raw,err=call([self.exe,'-K'+engine,'-Tpng' if png else '-Tsvg'],src)
            if err:
                self.warnings.append(err)
            if png:
                check(raw.startswith(b'\x89PNG'), 'PNG 生成失败')
                return raw
            return raw.decode('utf8')
        check(not png,'PNG 需要原生 Graphviz；交互页也可导出 PNG')
        r=node(dict(dot=src,engine=engine))
        self.version='Viz.js / Graphviz '+r['version']
        self.warnings.extend(r['warnings'])
        return r['svg']


def inspect(svg,m):
    root=ET.fromstring(svg)
    pos={}
    for kind in ['node','edge']:
        groups=root.findall('.//{*}g[@class="'+kind+'"]')
        mapping={g.get('id'):g for g in groups}
        expected={x['id']:x for x in m[kind+'s']}
        check(len(groups)==len(expected) and mapping.keys()==expected.keys(),f'{kind} 标识不符')
        for k,g in mapping.items():
            title=g.find('{*}title').text
            if kind=='node':
                ellipse=g.find('{*}ellipse')
                check(title==k and ellipse is not None and g.find('{*}text').text==expected[k]['label'], '点标签或形状不符：'+k)
                pos[k]={a:float(ellipse.get('c'+a))*1.85 for a in 'xy'}
            else:
                e=expected[k]
                u,v=e['u'],e['v']
                check(title in ([u+'->'+v] if m['directed'] else [u+'--'+v,v+'--'+u]), '边方向不符：'+k)
                check((g.find('{*}polygon') is not None)==m['directed'],'箭头不符：'+k)
    return pos


def paint(svg,m,f):
    root=ET.fromstring(svg)
    edges={e['id']:e for e in m['edges']}
    for group in root.findall('.//{*}g'):
        k=group.get('id')
        if group.get('class') not in ('node','edge'):
            continue
        c=color(k,f)
        for a in group:
            kind=a.tag.split('}')[-1]
            if kind in ('path','polygon','ellipse'):
                a.set('stroke',c)
                a.set('stroke-width','1.6' if c==INK else '3.4')
                if kind=='ellipse':
                    a.set('fill',fill(k,f))
                elif kind=='polygon':
                    a.set('fill',c)
            elif kind=='text' and k in edges:
                a.set('fill',c)
                a.text=label(edges[k],f)
    return ET.tostring(root,encoding='unicode')


def derived(m,f):
    a=f['values']
    if 'component' in a:
        c=a['component']
        nodes=[dict(id=f'C{i}',label=f'C{i}') for i in sorted(set(c.values()))]
        edges=[dict(id='arc_'+e['id'],u='C'+str(c[e['u']]),v='C'+str(c[e['v']]),original=e['id'])
               for e in m['edges'] if c[e['u']]!=c[e['v']]]
        return 'condensation',dict(directed=True,nodes=nodes,edges=edges)
    if 'flow' in a:
        edges=[]
        for e in m['edges']:
            k,u,v=e['id'],e['u'],e['v']
            x=int(a['flow'][k])
            for p,q,r,s in [(u,v,int(e['cap'])-x,'fwd'),(v,u,x,'rev')]:
                if r>0:
                    edges.append(dict(id=k+'_'+s,u=p,v=q,cap=r,original=k))
        return 'residual',dict(directed=True,nodes=m['nodes'],edges=edges)
    return None,None


def page(data,pos):
    m=data['graph']
    items=node(m)
    check([e['data']['id'] for e in items]==[x['id'] for x in m['nodes']+m['edges']], '交互元素映射不符')
    for e in items:
        if e['group']=='nodes':
            e['position']=pos[e['data']['id']]
    text=(ASSETS/'viewer.html').read_text('utf8')
    lib=(ASSETS/'cytoscape.min.js').read_text('utf8')
    data=encode(dict(**data,elements=items,colors=COLORS)).replace('<',r'\u003c')
    return text.replace('/*CY*/',lib).replace('/*DATA*/',data)

"""Summarize gate test results and remove machine-specific paths from shared XML."""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
summary = {'date':'2026-11-29','timezone':'Asia/Shanghai',
    'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    'platform':platform.system(),'python':sys.version,
    'dependencies':{n:importlib.metadata.version(n) for n in ['zstandard','mcp','pytest']},
    'suites':{}}
for name in ['independent','existing-suite']:
    path=HERE/(name+'.xml')
    shutil.copyfile(path,ROOT/'.release-audit'/('final-gate-raw-'+name+'.xml'))
    raw=path.read_text(encoding='utf-8')
    for local, placeholder in [(str(ROOT),'<candidate>'),(str(Path.home()),'<user-home>')]:
        for variant in [local,local.replace('\\','/'),local.replace('\\','\\\\')]:
            raw=raw.replace(variant,placeholder)
    # XML remains well formed after placeholder escaping.
    raw=raw.replace('<candidate>','&lt;candidate&gt;').replace('<user-home>','&lt;user-home&gt;')
    path.write_text(raw,encoding='utf-8')
    root=ET.fromstring(raw)
    suites=list(root.iter('testsuite'))
    summary['suites'][name]={k:sum(int(s.get(k,0)) for s in suites) for k in ['tests','failures','errors','skipped']}
    summary['suites'][name]['cases']=[{'name':c.get('name'),'status':
        'FAILED' if c.find('failure') is not None else 'ERROR' if c.find('error') is not None else
        'SKIPPED' if c.find('skipped') is not None else 'PASSED'} for c in root.iter('testcase')]
(HERE/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.iterdir()
    if p.is_file() and p.name!='sha256.json'}
(HERE/'sha256.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:{n:v for n,v in d.items() if n!='cases'} for k,d in summary['suites'].items()}))

from pathlib import Path
import os
import json
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('code,rule', [('assert False\n','B011'),('try:\n    pass\nexcept:\n    pass\n','E722')])
def test_added_lints(tmp_path, code, rule):
    pytest.importorskip('ruff')
    sample = tmp_path/'fixture.py'
    sample.write_text(code)
    result = subprocess.run([sys.executable,'-m','ruff','check','--config',str(ROOT/'pyproject.toml'),
                             str(sample)],capture_output=True)
    assert result.returncode == 1 and rule.encode() in result.stdout


@pytest.mark.parametrize('case',['missing','corrupt','flag','zero','boolean','excluded','inconsistent'])
def test_bad_coverage_fails(tmp_path,case):
    (tmp_path/'core.py').touch()
    counts = dict(covered_branches=1,num_branches=1)
    report = dict(meta=dict(branch_coverage=True),totals=counts.copy(),files={'core.py':{'summary':counts}})
    if case == 'flag': report['meta']['branch_coverage']='false'
    if case == 'zero': report['totals']['num_branches']=0
    if case == 'boolean': report['totals']['covered_branches']=True
    if case == 'excluded': report['files']={}
    if case == 'inconsistent': counts['covered_branches']=0
    if case != 'missing':
        (tmp_path/'coverage.json').write_text('{' if case=='corrupt' else json.dumps(report))
    assert subprocess.run([sys.executable,str(ROOT/'scripts/check_branch_coverage.py'),'coverage.json'],
                          cwd=tmp_path,capture_output=True).returncode != 0


@pytest.mark.parametrize('tool,code', [('ruff','import math\n'),('mypy','answer: int = "bad"\n')])
def test_static_gate_failure_and_recovery(tmp_path, tool, code):
    pytest.importorskip(tool)
    sample = tmp_path/'fixture.py'
    args = ['check','--config'] if tool == 'ruff' else ['--config-file']
    cmd = [sys.executable,'-m',tool,*args,str(ROOT/'pyproject.toml'),str(sample)]
    sample.write_text(code)
    bad = subprocess.run(cmd,cwd=tmp_path,capture_output=True)
    assert bad.returncode == 1 and (b'F401' if tool == 'ruff' else b'[assignment]') in bad.stdout
    sample.write_text('answer: int = 42\n')
    subprocess.run(cmd,cwd=tmp_path,check=True)


def test_real_branch_floor_failure_and_recovery(tmp_path):
    pytest.importorskip('coverage')
    sample = tmp_path/'branch.py'
    sample.write_text('import sys\nif len(sys.argv) == 1:\n    print(1)\nelse:\n    print(2)\n')
    cov = [sys.executable,'-m','coverage']
    gate = [sys.executable,str(ROOT/'scripts/check_branch_coverage.py'),'coverage.json']
    env = {k: v for k, v in os.environ.items() if not k.startswith(("COVERAGE_", "COV_CORE_"))}
    for args, expected in [([],1), (['other'],0)]:
        subprocess.run([*cov,'run','--branch','--append','branch.py',*args],cwd=tmp_path,env=env,check=True)
        subprocess.run([*cov,'json'],cwd=tmp_path,env=env,check=True)
        assert subprocess.run(gate,cwd=tmp_path).returncode == expected

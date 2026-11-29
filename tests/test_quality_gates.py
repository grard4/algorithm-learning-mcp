from pathlib import Path
import os
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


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

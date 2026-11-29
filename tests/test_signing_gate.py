from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

VERIFY = Path(__file__).resolve().parents[1]/'scripts'/'verify_release.py'


@pytest.mark.parametrize('case', ['valid', 'lightweight', 'unsigned', 'unknown', 'edited', 'wrong-target',
                                  'unsigned-commit','missing-list','wrong-principal','wrong-pin','moved'])
def test_ssh_release_gate(tmp_path, case):
    def git(*args, data=None):
        return subprocess.check_output(['git', *args], cwd=tmp_path, input=data)
    with tempfile.TemporaryDirectory() as keys:
        key = Path(keys)/'test-only'
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key)], check=True)
        git('init', '-q')
        for name, value in [('user.name','Test only'), ('user.email','test@example.invalid'),
                            ('gpg.format','ssh'), ('user.signingkey',str(key))]:
            git('config', name, value)
        git('commit','-q','--no-gpg-sign' if case == 'unsigned-commit' else '-S','--allow-empty','-m','fixture')
        commit = git('rev-parse','HEAD').decode().strip()
        signers = tmp_path/'allowed'
        def allow(public):
            signers.write_text('test namespaces="git" '+' '.join(public.read_text().split()[:2]), encoding='ascii')
        allow(key.with_suffix('.pub'))
        pin = subprocess.check_output(['ssh-keygen','-lf',str(key.with_suffix('.pub'))]).decode().split()[1]
        tag = 'v0.0.1'
        if case == 'lightweight':
            git('tag', tag)
        else:
            git('tag','-a' if case == 'unsigned' else '-s',tag,'-m','fixture')
        if case == 'unknown':
            unknown = Path(keys)/'other'
            subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(unknown)],check=True)
            allow(unknown.with_suffix('.pub'))
        if case == 'missing-list':
            signers.unlink()
        if case == 'edited':
            raw = git('cat-file','tag',tag).replace(b'\nfixture\n', b'\nedited\n')
            oid = git('hash-object','-t','tag','-w','--stdin',data=raw).decode().strip()
            git('update-ref','refs/tags/'+tag,oid)
        result = subprocess.run([sys.executable,str(VERIFY),tag,
                                 '0'*40 if case == 'wrong-target' else commit,str(signers),
                                 'other' if case=='wrong-principal' else 'test',
                                 'wrong' if case=='wrong-pin' else pin,
                                 '0'*40 if case=='moved' else git('rev-parse',tag).decode().strip()],
                                cwd=tmp_path, capture_output=True)
        assert (result.returncode == 0) == (case == 'valid'), result.stderr
        if case == 'valid':
            receipt = tmp_path/'receipt.json'
            receipt.write_bytes(result.stdout)
            oid = git('rev-parse',tag).decode().strip()
            gate = [sys.executable,str(VERIFY.with_name('check_release_receipt.py')),str(receipt),tag,commit]
            for phase, state in [(0,'failure'),(1,'failure'),(2,'failure'),(3,'skipped'),(3,'cancelled')]:
                jobs = ['success'] * 4
                jobs[phase] = state
                assert subprocess.run([*gate,oid,*jobs],capture_output=True).returncode != 0
            subprocess.run([*gate,oid,*['success']*4],check=True)
            assert subprocess.run([*gate,'0'*40,*['success']*4],capture_output=True).returncode != 0

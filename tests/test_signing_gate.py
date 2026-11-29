from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

VERIFY = Path(__file__).resolve().parents[1]/'scripts'/'verify_release.py'


@pytest.mark.parametrize('case', ['valid', 'lightweight', 'unsigned', 'unknown', 'edited', 'wrong-target'])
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
        git('commit','-q','-S','--allow-empty','-m','fixture')
        commit = git('rev-parse','HEAD').decode().strip()
        signers = tmp_path/'allowed'
        signers.write_text('test '+key.with_suffix('.pub').read_text(), encoding='utf-8')
        tag = 'v0.0.1'
        if case == 'lightweight':
            git('tag', tag)
        else:
            git('tag','-a' if case == 'unsigned' else '-s',tag,'-m','fixture')
        if case == 'unknown':
            unknown = Path(keys)/'other'
            subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(unknown)],check=True)
            signers.write_text('other '+unknown.with_suffix('.pub').read_text(),encoding='utf-8')
        if case == 'edited':
            raw = git('cat-file','tag',tag).replace(b'\nfixture\n', b'\nedited\n')
            oid = git('hash-object','-t','tag','-w','--stdin',data=raw).decode().strip()
            git('update-ref','refs/tags/'+tag,oid)
        result = subprocess.run([sys.executable,str(VERIFY),tag,
                                 '0'*40 if case == 'wrong-target' else commit,str(signers)],
                                cwd=tmp_path, capture_output=True)
        assert (result.returncode == 0) == (case == 'valid'), result.stderr

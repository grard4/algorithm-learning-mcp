"""Verify an SSH-signed annotated version tag and its approved signed commit."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def verify(tag: str, approved: str, signers: Path, principal: str, fingerprint: str, tag_oid: str) -> None:
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("expected a release version")
    if not all(re.fullmatch(r"[a-f0-9]{40}", oid) for oid in (approved, tag_oid)):
        raise ValueError("expected approved object IDs")
    if signers.is_symlink() or not signers.is_file() or not re.fullmatch(r"[\w.@+-]+", principal, re.ASCII):
        raise ValueError("trusted signers and an independently approved commit are required")
    fields = signers.read_text(encoding="ascii").strip().split()
    if len(fields) != 4 or fields[:3] != [principal, 'namespaces="git"', "ssh-ed25519"]:
        raise ValueError("expected one pinned SSH signer")
    key = base64.b64decode(fields[3], validate=True)
    actual = base64.b64encode(hashlib.sha256(key).digest()).decode().rstrip("=")
    if fingerprint != "SHA256:" + actual:
        raise ValueError("unapproved key fingerprint")
    executable = shutil.which("git")
    ssh = shutil.which("ssh-keygen")
    if not executable or not ssh:
        raise ValueError("Git and OpenSSH required")
    if os.name == "nt":
        bundled = Path(executable).resolve().parents[1]/"usr/bin/ssh-keygen.exe"
        if bundled.is_file():
            ssh = bundled.as_posix()
    env = {k:v for k,v in os.environ.items() if k.upper() in
           {"PATH","SYSTEMROOT","WINDIR","TMP","TEMP","TMPDIR"}}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, LC_ALL="C")
    def git(*args: str, cwd=None, data=None) -> bytes:
        return subprocess.check_output([executable, "--no-replace-objects", *args], cwd=cwd, env=env, input=data)
    obj = git("rev-parse", "--verify", f"refs/tags/{tag}").strip().decode("ascii")
    if obj != tag_oid or git("cat-file", "-t", obj).strip() != b"tag":
        raise ValueError("expected an annotated tag")
    raw_tag = git("cat-file", "tag", obj)
    header, _, payload = raw_tag.partition(b"\n\n")
    if header.splitlines()[:3] != [f"object {approved}".encode(), b"type commit", f"tag {tag}".encode()]:
        raise ValueError("signed tag name or target does not match approval")
    if not payload.rstrip().endswith(b"-----END SSH SIGNATURE-----"):
        raise ValueError("expected an SSH tag signature")
    raw_commit = git("cat-file", "commit", approved)
    commit_header = raw_commit.split(b"\n\n", 1)[0]
    if b"gpgsig -----BEGIN SSH SIGNATURE-----" not in commit_header.splitlines():
        raise ValueError("expected an SSH commit signature")
    # Copy only the approved objects. Signature verification uses a fresh
    # repository without the candidate checkout's configuration or alternates.
    with tempfile.TemporaryDirectory() as folder:
        dest = Path(folder)
        git("init", "--bare", "--template=", "--quiet", cwd=dest)
        allowed = dest/"trusted"
        allowed.write_text(" ".join(fields)+"\n", encoding="ascii")
        for kind, oid, raw in (("commit",approved,raw_commit), ("tag",obj,raw_tag)):
            if git("hash-object","-w","-t",kind,"--stdin",cwd=dest,data=raw).decode().strip() != oid:
                raise ValueError("object digest mismatch")
        for command, oid in (("verify-commit",approved), ("verify-tag",obj)):
            git("-c","gpg.format=ssh","-c",f"gpg.ssh.program={ssh}",
                "-c",f"gpg.ssh.allowedSignersFile={allowed}", command, oid, cwd=dest)
    print(json.dumps(dict(tag=tag, tag_oid=obj, commit=approved, principal=principal, fingerprint=fingerprint)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    parser.add_argument("commit")
    parser.add_argument("signers", type=Path)
    parser.add_argument("principal")
    parser.add_argument("fingerprint")
    parser.add_argument("tag_oid")
    args = parser.parse_args()
    verify(args.tag, args.commit, args.signers, args.principal, args.fingerprint, args.tag_oid)

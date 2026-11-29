"""Verify an SSH-signed annotated version tag and its approved signed commit."""
import argparse
from pathlib import Path
import re
import subprocess


def verify(tag: str, approved: str, signers: Path) -> None:
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("expected a release version")
    if not re.fullmatch(r"[a-f0-9]{40}", approved) or not signers.is_file():
        raise ValueError("trusted signers and an independently approved commit are required")
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", "--no-replace-objects", "-c", "gpg.format=ssh",
                                       "-c", f"gpg.ssh.allowedSignersFile={signers.resolve()}", *args])
    obj = git("rev-parse", "--verify", f"refs/tags/{tag}").strip().decode("ascii")
    if git("cat-file", "-t", obj).strip() != b"tag":
        raise ValueError("expected an annotated tag")
    header, _, payload = git("cat-file", "tag", obj).partition(b"\n\n")
    if header.splitlines()[:3] != [f"object {approved}".encode(), b"type commit", f"tag {tag}".encode()]:
        raise ValueError("signed tag name or target does not match approval")
    if not payload.rstrip().endswith(b"-----END SSH SIGNATURE-----"):
        raise ValueError("expected an SSH tag signature")
    git("verify-tag", obj)
    commit_header = git("cat-file", "commit", approved).split(b"\n\n", 1)[0]
    if b"gpgsig -----BEGIN SSH SIGNATURE-----" not in commit_header.splitlines():
        raise ValueError("expected an SSH commit signature")
    git("verify-commit", approved)
    print(f"verified {tag} {obj} -> {approved}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    parser.add_argument("commit")
    parser.add_argument("signers", type=Path)
    args = parser.parse_args()
    verify(args.tag, args.commit, args.signers)

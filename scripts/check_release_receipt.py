"""Check the handoff between verification and publication."""
import argparse
import json
from pathlib import Path
import re


def check(receipt, tag, commit, remote_oid, jobs):
    if jobs != ["success"] * 4:
        raise ValueError("quality, tests, audit and verification must all succeed")
    if (not re.fullmatch(r"v\d+\.\d+\.\d+", tag, re.ASCII)
            or not all(re.fullmatch(r"[a-f0-9]{40}", oid) for oid in (commit, remote_oid))
            or (receipt["tag"], receipt["commit"], receipt["tag_oid"]) != (tag, commit, remote_oid)):
        raise ValueError("approved release target has changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt", type=Path)
    parser.add_argument("tag")
    parser.add_argument("commit")
    parser.add_argument("remote_oid")
    parser.add_argument("jobs", nargs=4)
    args = parser.parse_args()
    check(json.loads(args.receipt.read_bytes()), args.tag, args.commit, args.remote_oid, args.jobs)

"""Immutable discovery inventory and local, explicit legacy confirmation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

from kb import KBError, digest
from source_tree import ROOTS, SourceTree

MAX_BYTES = 8 * 1024 * 1024


def invalid():
    return KBError('INVALID_DISCOVERY_BOUNDARY', '发现快照需人工核验')


def read(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise invalid()
    return data


def decode(raw):
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError('duplicate key')
        return obj
    return json.loads(raw, object_pairs_hook=unique)


def publish(path, raw):
    if len(raw) > MAX_BYTES:
        raise invalid()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.discovery-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            pass
        if os.name == 'posix':
            directory = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        os.unlink(temp)
    return read(path)


def locations(config, tree):
    base = 'discovery-baseline-' + digest(str(tree.canonical))
    return config/(base + '.json'), config/(base + '.v3.json')


def observation(tree):
    roles = {}
    for name in ('home', *ROOTS):
        parts = () if name == 'home' else (name,)
        if parts not in tree.dirs:
            roles[name] = None
            continue
        with tree.chain(parts) as (_, fd):
            info = os.fstat(fd)
            roles[name] = dict(device=str(info.st_dev), inode=str(info.st_ino),
                               generation=getattr(info, 'st_gen', None),
                               birth_ns=getattr(info, 'st_birthtime_ns', None))
    tree.validate_roots()
    return dict(policy=1, provider='explicit-registration-only', platform=sys.platform,
                home=str(tree.canonical), roles=roles)


def proposal(tree, raw):
    try:
        version = decode(raw)['version']
        if type(version) is not int:
            version = None
    except (KeyError, TypeError, ValueError, RecursionError):
        version = None
    return dict(old_version=version, new_version=3, original_sha256=hashlib.sha256(raw).hexdigest(),
                identity=observation(tree))


def migration(config, home, confirm=None):
    from discovery import Boundary
    tree = SourceTree(home)
    legacy, target = locations(config, tree)
    raw = read(legacy)
    plan = proposal(tree, raw)
    token = digest(plan)
    if confirm is None:
        return dict(plan=plan, confirmation=token)
    if token != confirm:
        raise invalid()
    backup = config/(legacy.name + '.' + plan['original_sha256'] + '.bak')
    if publish(backup, raw) != raw:
        raise invalid()
    receipt = dict(plan=plan, confirmation=token)
    snapshot = Boundary(config, home, tree, time.time(), receipt=receipt)
    if snapshot.receipt != receipt or read(legacy) != raw:
        raise invalid()
    return dict(result='explicit-registration-only', snapshot=str(target), backup=str(backup), **receipt)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('inspect', 'confirm'))
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--home', type=Path, required=True)
    parser.add_argument('--confirmation')
    args = parser.parse_args()
    if (args.action == 'confirm') != bool(args.confirmation):
        parser.error('confirm requires the exact token returned by inspect')
    print(json.dumps(migration(args.config, args.home, args.confirmation), indent=2, ensure_ascii=True))

"""Immutable discovery inventory and local, explicit legacy confirmation."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time

from kb import KBError, digest
from source_tree import ROOTS, SourceTree, MAX_FILES, generation, identity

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


def publish(path, raw, checkpoint=None):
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
            if checkpoint is not None:
                checkpoint()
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
    roles: dict[str, dict[str, str | int | None] | None] = {}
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


def audit_legacy(raw):
    counts = dict(valid=0, invalid=0, missing=0, duplicate=0)
    try:
        data = decode(raw)
    except (ValueError, RecursionError):
        data = None
    if not isinstance(data, dict):
        counts['invalid'] += 1
        data = {}
    version = data.get('version')
    required = {'version','root','since','paths','identities'}
    if version == 2:
        required.add('roots')
    counts['missing'] = len(required - data.keys())
    counts['invalid'] += len(data.keys() - required)

    def valid_hash(x):
        return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)

    if type(version) is not int or version not in (1,2) or not valid_hash(data.get('root')):
        counts['invalid'] += 1
    since = data.get('since')
    if not isinstance(since, (int,float)) or type(since) not in (int,float) or not 0 <= since <= sys.float_info.max or not math.isfinite(since):
        counts['invalid'] += 1
    if version == 2:
        roots = data.get('roots')
        if (not isinstance(roots,dict) or set(roots)!=set(ROOTS)
                or any(v is not None and not valid_hash(v) for v in roots.values())):
            counts['invalid'] += 1
    sizes = {}
    for field in ('paths','identities'):
        values = data.get(field)
        if not isinstance(values,list) or len(values)>MAX_FILES:
            counts['invalid'] += int(field in data)
            continue
        seen = set()
        for value in values:
            if not valid_hash(value):
                counts['invalid'] += 1
            elif value in seen:
                counts['duplicate'] += 1
            else:
                counts['valid'] += 1
                seen.add(value)
        sizes[field] = len(seen)
    # Vanished paths and hard links can legitimately leave fewer distinct IDs.
    if sizes.get('identities',0) > sizes.get('paths',0):
        counts['invalid'] += 1
    if any(counts[k] for k in ('invalid','missing','duplicate')):
        raise KBError('INVALID_LEGACY_INVENTORY', json.dumps(counts,sort_keys=True))
    return data, counts


def inventory(tree):
    files = []
    for p in tree:
        tree.budget.checkpoint()
        s = tree.check(p)
        files.append((tree.parts(p), identity(s), generation(s)))
    dirs = [(parts, key, tree.generations[parts]) for parts,key in tree.dirs.items()]
    tree.validate_roots()
    return dict(format=1, files=len(files), directories=len(dirs), strength='weak',
                sha256=digest([sorted(dirs), sorted(files)]))


def proposal(tree, raw):
    old, audit = audit_legacy(raw)
    return dict(old_version=old['version'], new_version=3, original_sha256=hashlib.sha256(raw).hexdigest(),
                identity=observation(tree), audit=audit, inventory=inventory(tree))


def migration(config, home, confirm=None):
    from discovery import Boundary
    tree = SourceTree(home)
    legacy, target = locations(config, tree)
    raw = read(legacy)
    plan = proposal(tree, raw)
    token = digest(plan)
    tree.budget.checkpoint()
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

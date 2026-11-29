import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import pytest

import discovery
import discovery_snapshot as snapshots
import sync
from kb import KB, KBError
from source_tree import SourceTree


@pytest.fixture
def layout(tmp_path):
    home = tmp_path/'home'
    for role in ('sessions', 'archived_sessions'):
        (home/role).mkdir(parents=True)
    config = tmp_path/'config'
    config.mkdir()
    return home, config


@pytest.mark.parametrize('version', [1,2])
def test_explicit_upgrade_retries_after_interruption(layout, version, monkeypatch):
    home, config = layout
    tree = SourceTree(home)
    legacy, current = snapshots.locations(config, tree)
    data = dict(version=version,root=tree.home_id,since=0,paths=[],identities=[])
    if version==2:
        data['roots']=tree.roots
    raw=json.dumps(data).encode()
    legacy.write_bytes(raw)
    with pytest.raises(KBError):
        discovery.Boundary(config, home, [], 0)
    plan = snapshots.migration(config, home)
    with pytest.raises(KBError):
        snapshots.migration(config, home, 'stale')
    with monkeypatch.context() as m:
        def interrupted(*args):
            raise OSError('synthetic interruption before commit')
        m.setattr(discovery, 'publish', interrupted)
        with pytest.raises(OSError):
            snapshots.migration(config, home, plan['confirmation'])
    assert not current.exists() and legacy.read_bytes() == raw
    assert next(config.glob('*.bak')).read_bytes() == raw
    command = [sys.executable, str(Path(snapshots.__file__)), 'confirm', '--home', str(home),
               '--config', str(config), '--confirmation', plan['confirmation']]
    with ThreadPoolExecutor(2) as pool:
        receipts = list(pool.map(lambda _: json.loads(subprocess.check_output(command)), range(2)))
    assert receipts[0] == receipts[1]
    assert discovery.Boundary(config, home, [], 0).receipt == plan
    assert legacy.read_bytes() == raw
    next(config.glob('*.bak')).unlink()
    with pytest.raises(KBError):
        discovery.Boundary(config, home, [], 0)


@pytest.mark.parametrize('change', ['missing', 'volume', 'platform', 'provider'])
def test_incomplete_or_foreign_observation(layout, change):
    home, config = layout
    current = discovery.Boundary(config, home, [], 0).path
    payload = json.loads(current.read_bytes())
    obs = payload['identity']
    if change == 'missing':
        del obs['roles']['sessions']['generation']
    elif change == 'volume':
        obs['roles']['archived_sessions']['device'] = 'different'
    else:
        obs[change] = 'different'
    current.write_text(json.dumps(payload))
    with pytest.raises(KBError):
        discovery.Boundary(config, home, [], 0)


@pytest.mark.parametrize('role', ['sessions', 'archived_sessions'])
def test_injected_weak_collision_never_opens_unknown(layout, monkeypatch, role):
    home, config = layout
    monkeypatch.setattr(sync, 'ROOT', config.parent)
    db = KB(config.parent/'synthetic.db')
    (home/role/'rollout-unknown.jsonl').touch()
    first = SourceTree(home)
    original = snapshots.observation(first)
    discovery.Boundary(config, home, first, 0)
    folder = home/role
    (folder/'rollout-unknown.jsonl').unlink()
    folder.rmdir()
    folder.mkdir()
    (folder/'rollout-unknown.jsonl').write_bytes(b'fixture')
    # Only the directory replacement is real. Force both persisted comparisons to collide.
    monkeypatch.setattr(discovery, 'observation', lambda tree: original)
    tree = SourceTree(home)
    tree.roots = first.roots.copy()
    monkeypatch.setattr(sync, 'sources', lambda _: tree)
    monkeypatch.setattr(sync, 'read_bytes', lambda *args: pytest.fail('opened unknown body'))
    results = sync.run(db, home, discover=True)
    assert discovery.Boundary(config,home,tree,0).identity_status == 'RECONFIRM_REQUIRED'
    assert results == [dict(scope='discovery',identity_status='RECONFIRM_REQUIRED',historical_matches=1)]
    assert db.rows('SELECT * FROM conversations') == []


def test_real_inode_reuse_sample(layout, monkeypatch):
    home, config = layout
    role = home/'sessions'
    initial = role.stat()
    original_path = role/'rollout-unknown.jsonl'
    original_path.touch()
    db = KB(config.parent/'sample.db')
    monkeypatch.setattr(sync, 'ROOT', config.parent)
    sync.run(db, home, discover=True)
    original_path.unlink()
    for _ in range(1024):
        role.rmdir()
        role.mkdir()
        current = os.stat(role)
        if (initial.st_dev, initial.st_ino) == (current.st_dev, current.st_ino):
            break
    else:
        pytest.skip('actual sampled root ID was not reused in 1024 attempts')
    (role/'rollout-unknown.jsonl').write_bytes(b'synthetic')
    monkeypatch.setattr(sync, 'read_bytes', lambda *a: pytest.fail('opened after actual reuse'))
    result = sync.run(db, home, discover=True)
    if snapshots.observation(SourceTree(home))['roles']['sessions']['birth_ns'] != getattr(initial,'st_birthtime_ns',None) or getattr(current,'st_gen',None) != getattr(initial,'st_gen',None):
        assert result[0]['error']['code'] == 'INVALID_DISCOVERY_BOUNDARY'
    else:
        assert result == [dict(scope='discovery',identity_status='RECONFIRM_REQUIRED',historical_matches=1)]
    assert not db.rows('SELECT id FROM conversations')

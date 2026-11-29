import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import source_tree
import sync
from discovery import Boundary
from kb import KB, KBError
from source_tree import ROOTS, SourceTree, ordinary


@pytest.fixture
def layout(tmp_path):
    home = tmp_path / 'home'
    for name in ROOTS:
        (home/name).mkdir(parents=True)
    return home


def link(path, target, directory):
    try:
        path.symlink_to(target, target_is_directory=directory)
    except OSError as exc:
        if getattr(exc, 'winerror', None) == 1314:
            pytest.skip('Windows symlink privilege unavailable')
        raise


@pytest.mark.parametrize('name', ROOTS, ids=['T01', 'T02'])
def test_root_link_denied(layout, tmp_path, name):
    base = layout/name
    base.rmdir()
    link(base, tmp_path, True)
    if os.name == 'nt':
        assert base.lstat().st_reparse_tag == 0xA000000C  # native symlink, not a junction
    with pytest.raises((KBError, OSError)):
        SourceTree(layout)


@pytest.mark.skipif(os.name != 'nt', reason='Windows junction')
@pytest.mark.parametrize('name', ROOTS)
def test_T03_native_junction(layout, tmp_path, name):
    import _winapi
    base = layout/name
    base.rmdir()
    _winapi.CreateJunction(str(tmp_path), str(base))
    try:
        assert base.lstat().st_reparse_tag == 0xA0000003
        with pytest.raises((KBError, OSError)):
            SourceTree(layout)
    finally:
        base.rmdir()


@pytest.mark.skipif(os.name != 'nt', reason='Windows attribute policy')
def test_T04_simulated_reparse_and_missing_attributes(layout):
    import stat
    for directory, mode in ((True, stat.S_IFDIR), (False, stat.S_IFREG)):
        for tag in (0x9000001A, 0x80000013, 0x80000000):
            assert not ordinary(SimpleNamespace(st_mode=mode, st_file_attributes=1024,
                                                st_reparse_tag=tag), directory)
        assert not ordinary(SimpleNamespace(st_mode=mode), directory)


@pytest.mark.skipif(os.name != 'nt', reason='Windows Overlay Filter')
def test_native_wof_file_excluded(layout):
    """Inventory must omit a WOF-compressed rollout."""
    compact = shutil.which('compact.exe')
    if not compact:
        pytest.skip('compact.exe unavailable')
    path = layout/'sessions'/'rollout-compressed.jsonl'
    path.write_bytes(b'synthetic fixture\n' * 16384)
    run = subprocess.run([compact, '/C', '/EXE:LZX', str(path)], capture_output=True)
    if run.returncode or path.lstat().st_reparse_tag != 0x80000017:
        pytest.skip('volume or OS did not expose an actual WOF reparse tag')
    assert path not in SourceTree(layout)


@pytest.mark.parametrize('directory', [True, False], ids=['T05', 'T06'])
def test_child_link_not_in_inventory(layout, tmp_path, directory):
    target = tmp_path/'outside'
    target.mkdir()
    source = target/'rollout-synthetic.jsonl'
    source.touch()
    link(layout/'sessions'/('sub' if directory else source.name), target if directory else source, directory)
    assert SourceTree(layout) == []


@pytest.mark.parametrize('stage', ['start', 'nested'], ids=['T07','T08'])
def test_scan_detects_stale_directory_identity(layout, monkeypatch, stage):
    folder = layout/'sessions'
    if stage == 'nested':
        folder = folder/'nested'
        folder.mkdir()
    original = SourceTree.chain
    changed = False

    def checkpoint(tree, parts):
        nonlocal changed
        if not changed and tuple(folder.relative_to(layout).parts) == parts:
            folder.rename(layout/'retired')
            folder.mkdir()
            changed = True
        return original(tree, parts)
    monkeypatch.setattr(SourceTree, 'chain', checkpoint)
    with pytest.raises((KBError, OSError)):
        SourceTree(layout)
    assert changed


@pytest.mark.parametrize('parent', [True, False], ids=['T09', 'T10'])
def test_read_rejects_stale_scan_ticket(layout, parent):
    folder = layout/'sessions'/'sub'
    folder.mkdir()
    path = folder/'rollout-known.jsonl'
    path.touch()
    tree = SourceTree(layout)
    if parent:
        folder.rename(layout/'retired')
        folder.mkdir()
    else:
        path.rename(folder/'retired')
    path.touch()
    with pytest.raises((KBError, OSError)):
        sync.read_bytes(path, tree)


def test_reader_revalidates_after_successful_first_check(layout, tmp_path, monkeypatch):
    """A real directory identity changes after the precheck releases its handles."""
    folder = layout/'sessions'/'unit'
    folder.mkdir()
    path = folder/'rollout-fixture.jsonl'
    path.touch()
    tree = SourceTree(layout)
    original = tree.check
    checks = []
    replacement = tmp_path/'new-directory'
    replacement.mkdir()
    (replacement/path.name).write_bytes(b'synthetic fixture')

    def checkpoint(p):
        observed = original(p)
        checks.append(observed)
        folder.rename(tmp_path/'original-directory')
        replacement.rename(folder)
        return observed

    monkeypatch.setattr(tree, 'check', checkpoint)
    original_open = source_tree.opened
    leaf_attempts = []

    def observe_open(path, parent, directory, expected=None):
        if not directory:
            leaf_attempts.append(path)
        return original_open(path, parent, directory, expected)

    monkeypatch.setattr(source_tree, 'opened', observe_open)
    entered = False
    with pytest.raises((KBError, OSError)):
        with tree.reader(path):
            entered = True
    assert len(checks) == 1 and not entered and not leaf_attempts
    # The ticket works again once the original directory is restored.
    folder.rename(replacement)
    (tmp_path/'original-directory').rename(folder)
    monkeypatch.setattr(tree, 'check', original)
    with tree.reader(path) as stream:
        assert stream.read() == b''


@pytest.mark.parametrize('name', ROOTS, ids=['T15-T18-sessions', 'T15-T18-archive'])
def test_changed_root_preserves_snapshot(layout, tmp_path, name):
    config = tmp_path/'config'
    b = Boundary(config, layout, SourceTree(layout), 0)
    before = b.path.read_bytes()
    (layout/name).rename(layout/'retired')
    (layout/name).mkdir()
    with pytest.raises(KBError, match='快照'):
        Boundary(config, layout, SourceTree(layout), 0)
    assert b.path.read_bytes() == before


def test_T16_untrusted_names(layout, tmp_path):
    p = layout/'sessions'/'rollout-file.jsonl'
    Boundary(tmp_path/'config', layout, SourceTree(layout), 0)
    p.touch()
    b = Boundary(tmp_path/'config', layout, SourceTree(layout), 0)
    current = p.stat()
    no_birth = SimpleNamespace(st_dev=current.st_dev, st_ino=current.st_ino)
    assert b.allows(p, no_birth)
    variants = [Path('sessions')/p.name, layout/'sessions'/'..'/'sessions'/p.name,
                layout.parent/'home-other'/'sessions'/p.name, layout/'SESSIONS'/p.name]
    if os.name == 'nt':
        variants.extend([Path(r'\\invalid.invalid\share')/p.name, Path('Z:')/p.name])
    for v in variants:
        assert not b.allows(v, no_birth)


def test_inventory_must_match_configured_home(layout, tmp_path):
    other = tmp_path/'other'
    other.mkdir()
    with pytest.raises(KBError):
        Boundary(tmp_path/'config', other, SourceTree(layout), 0)
    assert not (tmp_path/'config').exists()


def test_T17_missing_root_never_auto_enrolled(layout, tmp_path):
    base = layout/'archived_sessions'
    base.rmdir()
    b = Boundary(tmp_path/'config', layout, SourceTree(layout), 0)
    assert json.loads(b.path.read_bytes())['roots']['archived_sessions'] is None
    base.mkdir()
    with pytest.raises(KBError):
        Boundary(tmp_path/'config', layout, SourceTree(layout), 0)


def test_v1_preserved_registered_source_continues(layout, tmp_path, monkeypatch):
    monkeypatch.setattr(sync, 'ROOT', tmp_path)
    monkeypatch.setattr(sync, '_scanned', {})
    kb = KB(tmp_path/'db.sqlite3')
    kb.register('Synthetic', '', 'known', 'Synthetic')
    b = Boundary(tmp_path/'config', layout, SourceTree(layout), 0)
    data = json.loads(b.path.read_bytes())
    data['version'] = 1
    del data['roots']
    b.path.write_text(json.dumps(data))
    before = b.path.read_bytes()
    for cid in ('known', 'other'):
        (layout/'sessions'/f'rollout-{cid}.jsonl').write_text(
            json.dumps({'type':'session_meta','payload':{'id':cid}})+'\n')
    result = sync.run(kb, layout, discover=True)
    assert any(r.get('scope')=='discovery' for r in result)
    assert any(r.get('conversation_id')=='known' for r in result)
    assert kb.rows('SELECT id FROM conversations') == [{'id':'known'}]
    assert b.path.read_bytes() == before

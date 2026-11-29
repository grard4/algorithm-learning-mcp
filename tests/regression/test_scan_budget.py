import pytest

import source_tree as st
from kb import KBError
from discovery import Boundary


@pytest.mark.parametrize('kind', ['ordinary', '.hidden', 'empty-directory'])
def test_shared_entry_budget(tmp_path, monkeypatch, kind):
    for role in st.ROOTS:
        root = tmp_path / role
        root.mkdir()
        for i in range(3):
            p = root / f'{kind}{i}'
            p.mkdir() if kind == 'empty-directory' else p.touch()
    monkeypatch.setattr(st, 'MAX_ENTRIES', 6)
    assert st.SourceTree(tmp_path).budget.entries == 6
    monkeypatch.setattr(st, 'MAX_ENTRIES', 5)
    with pytest.raises(KBError, match='目录项'):
        st.SourceTree(tmp_path)


def test_depth_includes_empty_children(tmp_path, monkeypatch):
    nested = tmp_path/'sessions'/'one'/'two'
    nested.mkdir(parents=True)
    (nested/'rollout-x.jsonl').touch()
    monkeypatch.setattr(st, 'MAX_DEPTH', 2)
    assert len(st.SourceTree(tmp_path)) == 1
    (nested/'three').mkdir()
    with pytest.raises(KBError, match='深度'):
        st.SourceTree(tmp_path)


def test_clock_expires_in_child(tmp_path, monkeypatch):
    (tmp_path/'sessions'/'child').mkdir(parents=True)
    now = [0]
    budget = st.ScanBudget(lambda: now[0])
    scandir = st.os.scandir
    def advance(path):
        if budget.entries:
            now[0] = budget.deadline
        return scandir(path)
    monkeypatch.setattr(st.os, 'scandir', advance)
    with pytest.raises(KBError) as exc:
        st.SourceTree(tmp_path, budget)
    assert exc.value.code == 'SCAN_TIMEOUT'


def test_timeout_at_publication(tmp_path, monkeypatch):
    tree = st.SourceTree(tmp_path)
    config = tmp_path/'config'
    now = [0]
    tree.budget.clock = lambda: now[0]
    import discovery_snapshot as snap
    fsync = snap.os.fsync
    def advance(fd):
        fsync(fd)
        now[0] = tree.budget.deadline
    with monkeypatch.context() as m:
        m.setattr(snap.os, 'fsync', advance)
        with pytest.raises(KBError) as exc:
            Boundary(config, tmp_path, tree, 0)
    assert exc.value.code == 'SCAN_TIMEOUT' and not list(config.iterdir())
    assert Boundary(config, tmp_path, st.SourceTree(tmp_path), 0).path.exists()

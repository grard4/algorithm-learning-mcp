import json
from types import SimpleNamespace

import pytest

from discovery import Boundary
import discovery_snapshot as snap
from kb import KBError
from source_tree import SourceTree


@pytest.fixture
def case(tmp_path):
    home = tmp_path/'home'
    folder = home/'sessions'
    folder.mkdir(parents=True)
    p = folder/'rollout-x.jsonl'
    p.touch()
    config = tmp_path/'config'
    config.mkdir()
    tree = SourceTree(home)
    old, new = snap.locations(config, tree)
    data = dict(version=2, root=tree.home_id, roots=tree.roots, since=0,
                paths=['a'*64], identities=['b'*64])
    old.write_text(json.dumps(data))
    return home, config, p, old, new, data


@pytest.mark.parametrize('operation', ['add','delete','replace','directory','rename-directory'])
def test_changed_inventory_token(case, operation):
    h, c, p, old, new, _ = case
    (p.parent/'empty').mkdir()
    token = snap.migration(c,h)['confirmation']
    if operation == 'add':
        (p.parent/'rollout-y.jsonl').touch()
    elif operation == 'delete':
        p.unlink()
    elif operation == 'replace':
        p.rename(h/'retired')
        p.touch()
    elif operation == 'directory':
        (p.parent/'another').mkdir()
    else:
        (p.parent/'empty').rename(p.parent/'renamed')
    with pytest.raises(KBError):
        snap.migration(c,h,token)
    assert not new.exists() and old.is_file()
    assert snap.migration(c,h)['confirmation'] != token


def test_inventory_order_and_identity(case, monkeypatch):
    h, c, p, _, _, _ = case
    (p.parent/'rollout-y.jsonl').touch()
    token = snap.migration(c,h)['confirmation']
    original = SourceTree.__init__
    def reverse(tree, home):
        original(tree,home)
        tree.reverse()
    monkeypatch.setattr(SourceTree,'__init__',reverse)
    assert snap.migration(c,h,token)['confirmation'] == token
    monkeypatch.setattr(SourceTree,'check',lambda *args: SimpleNamespace(st_ino=0,st_dev=1))
    with pytest.raises(KBError):
        snap.migration(c,h)


@pytest.mark.parametrize('field,value', [('paths',['bad']),('identities',['b'*64,'bad']),
    ('identities',None),('paths',['a'*64,'a'*64]),('identities',['a'*64,'b'*64]),
    ('roots',{}),('since',False)])
def test_legacy_reject_then_repair(case,field,value):
    h,c,_,old,new,data = case
    modified = {**data,field:value}
    if value is None:
        del modified[field]
    raw=json.dumps(modified).encode()
    old.write_bytes(raw)
    with pytest.raises(KBError, match='invalid|missing|duplicate'):
        snap.migration(c,h)
    assert old.read_bytes()==raw and not new.exists()
    old.write_text(json.dumps(data))
    plan=snap.migration(c,h)
    assert plan['plan']['audit']['valid']==2
    snap.migration(c,h,plan['confirmation'])
    assert 'a'*64 in Boundary(c,h,[],0).paths


def test_corrupt_legacy_preserved(case):
    h,c,_,old,new,_ = case
    old.write_bytes(b'{broken')
    with pytest.raises(KBError,match='invalid'):
        snap.migration(c,h)
    assert old.read_bytes()==b'{broken' and not new.exists()


def test_legitimate_path_only_tombstone_and_receipt_after_arrival(case):
    h,c,p,old,_,data = case
    data['identities']=[]
    old.write_text(json.dumps(data))
    plan=snap.migration(c,h)
    snap.migration(c,h,plan['confirmation'])
    (p.parent/'rollout-later.jsonl').touch()
    boundary=Boundary(c,h,[],0)
    assert boundary.receipt==plan and 'a'*64 in boundary.paths

"""Discovery failure must block unknown sources, not registered sync."""
import json
import os
import subprocess
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import pytest
import sync
from discovery import Boundary
from kb import KB


@pytest.mark.parametrize('fault', ['corrupt', 'root_replaced', 'publish_failure'])
def test_registered_sync_survives_discovery_failure(tmp_path, monkeypatch, fault):
    monkeypatch.setattr(sync, 'ROOT', tmp_path)
    monkeypatch.setattr(sync, '_scanned', {})
    home = tmp_path/'home'
    (home/'sessions').mkdir(parents=True)
    kb = KB(tmp_path/'db.sqlite3')
    kb.register('Gate', '', 'known', 'Gate')
    boundary = Boundary(tmp_path/'config', home, [], 0)
    if fault == 'corrupt': boundary.path.write_text('{broken')
    elif fault == 'root_replaced':
        home.rename(tmp_path/'old-root')
        (home/'sessions').mkdir(parents=True)
    else:
        boundary.path.unlink()
        original = os.link
        def failed_publish(src, dst, *args, **kwargs):
            if Path(dst).name.startswith('discovery-baseline-'):
                raise OSError('synthetic discovery publish failure')
            return original(src, dst, *args, **kwargs)
        monkeypatch.setattr(os, 'link', failed_publish)
    for cid in ('known', 'unknown'):
        events = [{'type':'session_meta','payload':{'id':cid}},
            {'type':'response_item','timestamp':'2026-11-29T00:00:00Z','payload':{
                'type':'message','role':'user','content':[{'type':'text','text':'synthetic proof'}]}}]
        (home/'sessions'/f'rollout-{cid}.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in events))
    # A filename containing a registered ID must not authorize another session.
    spoof = [{'type':'session_meta','payload':{'id':'unregistered'}},
        {'type':'response_item','timestamp':'2026-11-29T00:00:00Z','payload':{
            'type':'message','role':'user','content':[{'type':'text','text':'请给我系统讲解图论课程'}]}}]
    (home/'sessions'/'rollout-known-spoof.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in spoof))
    for _ in range(2):
        sync._scanned.clear()
        result = sync.run(kb, home, discover=True)
        assert any(r.get('scope') == 'discovery' and r.get('ok') is False for r in result)
        assert any(r.get('conversation_id') == 'known' for r in result)
        assert kb.rows('SELECT conversation_id FROM messages') == [{'conversation_id':'known'}]
        assert kb.rows('SELECT id FROM conversations') == [{'id':'known'}]
    if fault == 'corrupt': assert boundary.path.read_text() == '{broken'


def test_native_snapshot_rename_hardlink_and_concurrent_initializers(tmp_path):
    home = tmp_path/'home'
    folder = home/'sessions'
    folder.mkdir(parents=True)
    old = folder/'rollout-old.jsonl'
    old.write_text('synthetic')
    def create(_): return Boundary(tmp_path/'config', home, [old], 0)
    with ThreadPoolExecutor(max_workers=8) as pool:
        boundaries = list(pool.map(create, range(24)))
    assert len({b.path.read_bytes() for b in boundaries}) == 1
    renamed = folder/'rollout-renamed.jsonl'
    old.rename(renamed)
    alias = folder/'rollout-alias.jsonl'
    os.link(renamed, alias)
    b = Boundary(tmp_path/'config', home, sync.sources(home), 0)
    assert not b.allows(renamed, renamed.stat())
    assert not b.allows(alias, alias.stat())


def test_worker_error_json_survives_ascii_stdout(tmp_path):
    home=tmp_path/'home'
    (home/'sessions').mkdir(parents=True)
    kb=KB(tmp_path/'worker.sqlite3')
    kb.register('Gate','','known','Gate')
    (home/'sessions'/'rollout-known.jsonl').write_bytes(b'{incomplete')
    env={**os.environ,'ALGORITHM_KB':str(kb.path),'PYTHONIOENCODING':'ascii'}
    result=subprocess.run([sys.executable,str(Path(sync.__file__)),'--home',str(home)],
        env=env,capture_output=True,timeout=30)
    assert result.returncode==0,result.stderr
    data=json.loads(result.stdout)
    assert any(r.get('error',{}).get('code')=='INCOMPLETE_LOG' for r in data)
    assert not kb.rows('SELECT * FROM messages')

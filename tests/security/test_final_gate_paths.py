"""Regressions from the independent v0.2.2 gate, through real MCP pagination."""
import asyncio
import json
import sys
from pathlib import Path

import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from public_response import public_response

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize('prefix', ['文件位于', '保存至', '配置在', '目录：', '📁'])
def test_prose_adjacent_posix_path(prefix):
    text = prefix + '/home/gate-private/secret.txt'
    assert 'gate-private' not in public_response(text)


@pytest.mark.parametrize('separator',['，','。','；','！','？','、',',',';'])
def test_inline_slash_cannot_consume_later_clauses(separator):
    # Deliberately retain conservative masking of the ambiguous first slash.
    # A later slash must not make it swallow intervening, unrelated prose.
    text='排名/严格前驱后继'+separator+'查询结果保持不变'+separator+'官方/补充样例通过'
    projected=public_response(text)
    assert separator+'查询结果保持不变'+separator in projected
    assert projected.count('[local-path:')==2
    assert 'secret' not in public_response('文件位于/home/secret.txt'+separator+'摘要保持完整')
    assert public_response('文件位于/home/secret.txt'+separator+'摘要保持完整').endswith(separator+'摘要保持完整')


def test_real_stdio_pages_equal_full_projection(linked, tmp_path):
    kb, _, _ = linked
    samples = ['文件位于/home/gate-private/secret.txt',
               'https://example.org/one/two?q=value',
               json.dumps({'body': '路径/Users/gate-private/course.md', 'safe': 'kept'}),
               'prefix "quoted" /opt/gate-private/x suffix',
               '排名/严格前驱后继，查询结果保持不变；官方/补充样例通过']
    prefs = tmp_path/'prefs.md'
    prefs.write_text(samples[0], encoding='utf-8')

    async def run():
        params = StdioServerParameters(command=sys.executable, args=[str(ROOT/'server.py')],
            cwd=str(ROOT), env={'ALGORITHM_KB': str(kb.path), 'ALGORITHM_PREFERENCES': str(prefs)})
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                pref = await session.call_tool('get_learning_preferences', {})
                assert 'gate-private' not in pref.content[0].text
                stamp='2026-11-29T00:36:50.3173215+00:00'
                imported=await session.call_tool('record_conversation_update',{
                    'conversation_id':'chat','messages':[{
                        'role':'user','content':'synthetic precision check','timestamp':stamp}],
                    'request_id':'seven-digit-stdio'})
                assert not imported.isError and json.loads(imported.content[0].text)['ok']
                assert kb.rows('SELECT timestamp FROM messages WHERE content=?',
                    ('synthetic precision check',))[0]['timestamp']==stamp
                for value in samples:
                    with kb.connect() as c:
                        c.execute('UPDATE messages SET content=?', (value,))
                        data = json.loads(c.execute("SELECT data FROM knowledge_items WHERE id='k'").fetchone()[0])
                        data['content'] = value
                        c.execute("UPDATE knowledge_items SET data=? WHERE id='k'", (json.dumps(data),))
                    expected = public_response(value)
                    for name, args, field in [
                        ('get_conversation_history', {'conversation_id':'chat','message_id':'msg'}, 'content'),
                        ('read_knowledge', {'knowledge_id':'k'}, 'text')]:
                        for size in (1, 4, 11):
                            offset, pieces = 0, []
                            while offset is not None:
                                response = await session.call_tool(name, dict(args, offset=offset, chars=size))
                                assert not response.isError
                                page = json.loads(response.content[0].text)['data']
                                if name == 'get_conversation_history': page = page['message']
                                assert page['offset'] == offset
                                assert page['total_chars'] == len(expected)
                                assert page[field] == expected[offset:offset+size]
                                pieces.append(page[field])
                                offset = page['next_offset']
                            assert ''.join(pieces) == expected
                    assert kb.rows('SELECT content FROM messages')[0]['content'] == value
    asyncio.run(run())

import asyncio, json, os, socket, subprocess, time, sys
from pathlib import Path
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

ROOT=Path(__file__).resolve().parents[1]
PYTHON=sys.executable

def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        return sock.getsockname()[1]

def test_streamable_http_initialization_and_tools(tmp_path):
    port=free_port()
    env=os.environ.copy()
    env.update(ALGORITHM_MCP_TRANSPORT="streamable-http",ALGORITHM_MCP_HOST="127.0.0.1",
        ALGORITHM_MCP_PORT=str(port),ALGORITHM_KB=str(tmp_path/"http.sqlite3"))
    proc=subprocess.Popen([str(PYTHON),str(ROOT/"server.py")],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    async def run():
        try:
            last=None
            for _ in range(60):
                try:
                    async with streamable_http_client(f"http://127.0.0.1:{port}/mcp") as (read,write,_):
                        async with ClientSession(read,write) as session:
                            init=await session.initialize()
                            assert init.serverInfo.name=="algorithm-learning"
                            from course_rules import COURSE_RULES_TEXT, read_course_rules
                            assert COURSE_RULES_TEXT in init.instructions
                            names={t.name for t in (await session.list_tools()).tools}
                            assert "get_learning_preferences" in names
                            pref=await session.call_tool("get_learning_preferences",{})
                            assert json.loads(pref.content[0].text)["ok"]
                            rules=await session.call_tool('get_course_rules',{})
                            assert json.loads(rules.content[0].text)['data']==read_course_rules()
                            async def call(name,args):
                                result=await session.call_tool(name,args)
                                value=json.loads(result.content[0].text)
                                assert value['ok'],value
                                return value['data']
                            guides=await call('get_diagram_skill',{})
                            assert len(guides['skills'])==6
                            scene=await call('render_teaching_diagram',dict(skill='cp-computational-geometry',
                                data={'kind':'orientation','points':[[0,0],[2,0],[1,3]]}))
                            assert scene['frame']['cross']==6
                            reg=await call('register_conversation',dict(conversation_id='http-chat',name='Synthetic HTTP'))
                            archive=await call('record_conversation_update',dict(conversation_id='http-chat',request_id='http-source',
                                messages=[dict(role='user',content='Synthetic HTTP source',timestamp='2026-01-01T00:00:00Z')]))
                            tid=reg['topic_id']
                            version=await call('get_topic_version',dict(topic_id=tid))
                            receipt=await call('update_learning',dict(topic_id=tid,conversation_id='http-chat',
                                request_id='http-update',expected_version=version['topic_version'],
                                changes={'knowledge':[{'id':'http-k','data':{'title':'HTTP synthetic','content':'HTTP synthetic knowledge',
                                    'evidence':archive['message_ids']}}]}))
                            found=await call('search_knowledge',dict(query='synthetic',topic_id=tid))
                            assert found['items'][0]['id']=='http-k'
                            replay=await call('update_learning',dict(topic_id=tid,conversation_id='http-chat',
                                request_id='http-update',expected_version=version['topic_version'],
                                changes={'knowledge':[{'id':'http-k','data':{'title':'HTTP synthetic','content':'HTTP synthetic knowledge',
                                    'evidence':archive['message_ids']}}]}))
                            assert replay==receipt
                            await call('rollback_update',dict(update_id=receipt['update_id'],request_id='http-rollback'))
                            return
                except Exception as exc:
                    last=exc
                    await asyncio.sleep(.15)
            raise AssertionError(f"Streamable HTTP startup/handshake failed: {last}")
        finally:
            proc.terminate()
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired: proc.kill()
    asyncio.run(run())

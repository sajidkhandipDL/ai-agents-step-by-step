"""Same three stubs, but each ask() gets its own httpx client."""
import asyncio, sys, threading, time
sys.path.insert(0, r"C:\Books\ai-agents-book\code")
import httpx, uvicorn
from starlette.applications import Starlette
from a2a.client import ClientConfig, create_client
from a2a.helpers import get_artifact_text, new_text_message
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import Role, SendMessageRequest
import ch08_agent, ch14_researcher

PORTS = [(9881, 0.0), (9882, 3.0), (9883, 25.0)]

def make_research(d):
    def r(q):
        time.sleep(d); ch08_agent.sources.append(f"Source for {q[:20]}")
        return f"Answer after {d} s"
    return r

def serve(port, delay):
    card = ch14_researcher.card(f"stub-{port}", f"http://127.0.0.1:{port}")
    h = DefaultRequestHandler(
        agent_executor=ch14_researcher.Researcher(f"s{port}", make_research(delay)),
        task_store=InMemoryTaskStore(), agent_card=card)
    routes = create_agent_card_routes(card) + create_jsonrpc_routes(h, "/")
    uvicorn.run(Starlette(routes=routes), host="127.0.0.1", port=port, log_level="error")

async def ask(url, q):
    async with httpx.AsyncClient(timeout=1800) as http:
        client = await create_client(url, ClientConfig(streaming=False, httpx_client=http))
        req = SendMessageRequest(message=new_text_message(q, role=Role.ROLE_USER))
        found = {}
        try:
            async for ev in client.send_message(req):
                if ev.HasField("artifact_update"):
                    a = ev.artifact_update.artifact; found[a.name] = get_artifact_text(a)
                elif ev.HasField("task"):
                    for a in ev.task.artifacts: found[a.name] = get_artifact_text(a)
        finally:
            await client.close()
    return found

async def main():
    res = await asyncio.gather(*(ask(f"http://127.0.0.1:{p}", f"q{p}") for p, _ in PORTS),
                               return_exceptions=True)
    for (p, d), r in zip(PORTS, res):
        if isinstance(r, BaseException):
            print(f"  {p} (delay {d}s) FAILED {type(r).__name__}: {r!r}")
        else:
            print(f"  {p} (delay {d}s) ok, artifacts {sorted(r)}, answer {len(r.get('answer',''))} chars")

for p, d in PORTS:
    threading.Thread(target=serve, args=(p, d), daemon=True).start()
time.sleep(5)
print("=== one httpx client per ask ===")
asyncio.run(main())

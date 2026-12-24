"""Three researchers at once, stubbed, to find the real A2A error.

No model call. One stub answers instantly, one after 3 s, one after 25 s,
which is the shape of the real run: two fast researchers and one that
burns its whole step budget.
"""
import asyncio
import sys
import threading
import time
import traceback

CODE = r"C:\Books\ai-agents-book\code"
sys.path.insert(0, CODE)

import httpx
import uvicorn
from starlette.applications import Starlette
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore

import ch08_agent
import ch14_agent
import ch14_researcher

PORTS = [(9891, 0.0), (9892, 3.0), (9893, 25.0)]


def make_research(delay):
    def research(question):
        time.sleep(delay)
        ch08_agent.sources.append(f"Source for {question[:30]}")
        return f"Answer after {delay} s to: {question[:40]}"
    return research


def serve(port, delay):
    name = f"stub-{port}"
    card = ch14_researcher.card(name, f"http://127.0.0.1:{port}")
    handler = DefaultRequestHandler(
        agent_executor=ch14_researcher.Researcher(
            name, make_research(delay)),
        task_store=InMemoryTaskStore(), agent_card=card)
    routes = create_agent_card_routes(card)
    routes += create_jsonrpc_routes(handler, "/")
    uvicorn.run(Starlette(routes=routes), host="127.0.0.1", port=port,
                log_level="error")


async def try_config(label, **config_kwargs):
    """Ask all three at once with one ClientConfig, report each result."""
    from a2a.client import ClientConfig, create_client
    from a2a.helpers import get_artifact_text, new_text_message
    from a2a.types import Role, SendMessageRequest

    async def ask(http, url, question):
        client = await create_client(
            url, ClientConfig(httpx_client=http, **config_kwargs))
        request = SendMessageRequest(
            message=new_text_message(question, role=Role.ROLE_USER))
        found = {}
        try:
            async for event in client.send_message(request):
                if event.HasField("artifact_update"):
                    a = event.artifact_update.artifact
                    found[a.name] = get_artifact_text(a)
                elif event.HasField("task"):
                    for a in event.task.artifacts:
                        found[a.name] = get_artifact_text(a)
        finally:
            await client.close()
        return found

    print(f"\n=== {label}: {config_kwargs} ===")
    async with httpx.AsyncClient(timeout=1800) as http:
        results = await asyncio.gather(
            *(ask(http, f"http://127.0.0.1:{p}", f"question for {p}")
              for p, _ in PORTS),
            return_exceptions=True)
    for (port, delay), result in zip(PORTS, results):
        if isinstance(result, BaseException):
            print(f"  {port} (delay {delay}s) FAILED "
                  f"{type(result).__name__}: {result!r}")
            cause = result.__cause__
            depth = 0
            while cause is not None and depth < 5:
                print(f"      caused by {type(cause).__name__}: "
                      f"{cause!r}")
                cause = cause.__cause__
                depth += 1
        else:
            print(f"  {port} (delay {delay}s) ok, artifacts "
                  f"{sorted(result)}, answer "
                  f"{len(result.get('answer',''))} chars")


async def main():
    await try_config("as shipped now", streaming=False)
    await try_config("client preference honoured", streaming=False,
                     use_client_preference=True)
    await try_config("streaming", streaming=True)


for port, delay in PORTS:
    threading.Thread(target=serve, args=(port, delay),
                     daemon=True).start()
time.sleep(5)
try:
    asyncio.run(main())
except Exception:
    traceback.print_exc()

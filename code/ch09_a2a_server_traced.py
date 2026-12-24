# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""ch09_a2a_server.py with version 3's printout on and the question's exact
text logged, to find why answers over A2A differ from direct runs."""
import starlette.applications
import uvicorn

import ch08_agent
from ch09_a2a_server import CARD, ResearchExecutor, assistant
from ch09_server_path_check import loud
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore

ch08_agent.quiet = loud
if __name__ == "__main__":
    with assistant() as research:
        def traced(question):
            print("QUESTION AS RECEIVED:", repr(question), flush=True)
            return research(question)
        handler = DefaultRequestHandler(
            agent_executor=ResearchExecutor(traced),
            task_store=InMemoryTaskStore(), agent_card=CARD)
        routes = create_agent_card_routes(CARD) + create_jsonrpc_routes(handler, "/")
        uvicorn.run(starlette.applications.Starlette(routes=routes),
                    host="127.0.0.1", port=9999)

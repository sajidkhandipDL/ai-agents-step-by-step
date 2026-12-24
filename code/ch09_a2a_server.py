# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The research assistant (version 5) as an A2A agent.

Other agents find it through its Agent Card, served at
/.well-known/agent-card.json, and send it questions as A2A messages. Each
question becomes a task that moves from submitted to working to completed,
with the answer attached as an artifact.
"""
import anyio
import uvicorn
from starlette.applications import Starlette

from a2a.helpers import (get_message_text, new_task_from_user_message,
                         new_text_message, new_text_part)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (AgentCapabilities, AgentCard, AgentInterface,
                       AgentSkill, TaskState)
from ch09_agent import assistant

URL = "http://127.0.0.1:9999"
CARD = AgentCard(
    name="Research Assistant",
    description="Answers factual questions from Wikipedia and arXiv, "
                "and removes any sentence its sources don't support.",
    version="5.0",
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    capabilities=AgentCapabilities(streaming=True),
    supported_interfaces=[AgentInterface(
        protocol_binding="JSONRPC", url=URL, protocol_version="1.0")],
    skills=[AgentSkill(
        id="research", name="Research a question",
        description="Searches Wikipedia and arXiv, drafts an answer, and "
                    "checks each sentence against what the searches "
                    "returned.",
        tags=["research", "wikipedia", "arxiv"],
        examples=["Who scored Uzbekistan's first goal at a FIFA World Cup?"])])


class ResearchExecutor(AgentExecutor):
    def __init__(self, research):
        self.research = research

    async def execute(self, context: RequestContext, event_queue: EventQueue):
        task = context.current_task
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue=event_queue, task_id=task.id,
                              context_id=task.context_id)
        await updater.update_status(state=TaskState.TASK_STATE_WORKING,
                                    message=new_text_message("Researching"))
        question = get_message_text(context.message)
        answer = await anyio.to_thread.run_sync(self.research, question)
        await updater.add_artifact(parts=[new_text_part(
            text=answer, media_type="text/plain")], name="answer")
        await updater.complete()

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        raise NotImplementedError("Cancelling is not supported.")


if __name__ == "__main__":
    with assistant() as research:
        handler = DefaultRequestHandler(
            agent_executor=ResearchExecutor(research),
            task_store=InMemoryTaskStore(), agent_card=CARD)
        routes = create_agent_card_routes(CARD)
        routes += create_jsonrpc_routes(handler, "/")
        uvicorn.run(Starlette(routes=routes), host="127.0.0.1", port=9999)

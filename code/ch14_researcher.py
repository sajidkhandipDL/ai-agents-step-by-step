# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""One researcher of version 7's team, served to the others over A2A.

A researcher is Chapter 6's loop with Chapter 9's tools: it searches, it
reads, it answers one question, and it does not write the final answer and
does not judge anything. Chapter 14 calls that a reader, and Section 14.9
says why every published account of teams that work ends up with many
readers and one writer.

It answers with two artifacts, not one:

  answer    the two or three sentences it arrived at
  evidence  every tool result it saw on the way

The second one is the part a single-process agent never needs. Chapter 8's
check compares a sentence against the sources the run actually fetched, and
in a team those sources are in another process. They have to be carried
back, and Section 14.4 shows that carrying them is most of what a team
costs.

Install steps for the book's own environment are in **Appendix C**;
nothing new is installed for this chapter.

Start one from code\\, with its port and its name:

  ..\\.venv\\Scripts\\python.exe -X utf8 ch14_researcher.py 9997 researcher-1

Add --meter to send its model calls through ch14_meter.py instead of
straight to Ollama, which is how Section 14.4 counts them.
"""
import contextlib
import sys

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

import ch05_agent
import ch06_agent
import ch08_agent
import ch14_brevity
import ch14_server
from ch09_agent import assistant


def card(name, url):
    """What the planner reads to decide this agent can take the job."""
    return AgentCard(
        name=name,
        description="Answers one factual question from Wikipedia and "
                    "arXiv, and returns the sources it read with it.",
        version="7.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=True),
        supported_interfaces=[AgentInterface(
            protocol_binding="JSONRPC", url=url, protocol_version="1.0")],
        skills=[AgentSkill(
            id="research-one", name="Research one question",
            description="Searches Wikipedia and arXiv for one question "
                        "and answers it in two or three sentences, with "
                        "every tool result it saw.",
            tags=["research", "wikipedia", "arxiv", "read-only"],
            examples=["Who scored Uzbekistan's first goal at a FIFA "
                      "World Cup?"])])


class Researcher(AgentExecutor):
    """Chapter 6's loop behind an A2A task."""

    def __init__(self, name, research):
        self.name = name
        self.research = research

    def answer(self, question):
        """One question, answered; the evidence comes back with it."""
        ch08_agent.sources.clear()
        answer = self.research(question)
        return answer, "\n\n".join(ch08_agent.sources)

    async def execute(self, context: RequestContext,
                      event_queue: EventQueue):
        task = context.current_task
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue=event_queue, task_id=task.id,
                              context_id=task.context_id)
        await updater.update_status(
            state=TaskState.TASK_STATE_WORKING,
            message=new_text_message(f"{self.name} researching"))
        question = get_message_text(context.message)
        print(f"[{self.name}] question: {question}", flush=True)
        answer, evidence = await anyio.to_thread.run_sync(
            self.answer, question)
        await updater.add_artifact(
            parts=[new_text_part(text=answer, media_type="text/plain")],
            name="answer")
        await updater.add_artifact(
            parts=[new_text_part(text=evidence, media_type="text/plain")],
            name="evidence")
        print(f"[{self.name}] answered in {len(answer)} characters, "
              f"{len(evidence)} characters of evidence", flush=True)
        await updater.complete()

    async def cancel(self, context: RequestContext,
                     event_queue: EventQueue):
        raise NotImplementedError("Cancelling is not supported.")


def serve(port, name, servers=None):
    """Run one researcher until it is stopped."""
    url = f"http://127.0.0.1:{port}"
    # ch14_server.servers() is Chapter 9's list unless CH14_PASSAGES
    # is set, which Section 14.6's sweep uses to grow the evidence.
    with assistant(servers or ch14_server.servers(),
                   check=False) as research:
        print(f"[{name}] tools from MCP: "
              f"{[t['function']['name'] for t in ch06_agent.TOOLS]}",
              flush=True)
        agent_card = card(name, url)
        handler = DefaultRequestHandler(
            agent_executor=Researcher(name, research),
            task_store=InMemoryTaskStore(), agent_card=agent_card)
        routes = create_agent_card_routes(agent_card)
        routes += create_jsonrpc_routes(handler, "/")
        uvicorn.run(Starlette(routes=routes), host="127.0.0.1", port=port,
                    log_level="warning")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9997
    name = sys.argv[2] if len(sys.argv) > 2 else f"researcher-{port}"
    if "--meter" in sys.argv:
        from ch14_meter import through_meter
        print(f"[{name}] model calls go through {through_meter(name)}",
              flush=True)
    # One line, and only when Section 14.5's dial is set: the length
    # clause the researcher inherits from Chapter 3. Unset, the prompt
    # is the one Chapter 3 prints.
    if ch14_brevity.apply_findings():
        print(f"[{name}] long findings: {ch05_agent.V0_SYSTEM}",
              flush=True)
    serve(port, name)

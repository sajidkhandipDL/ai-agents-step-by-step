# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 3: an "Uzbek editor" agent. The model gets the alphabet tool from
Project 2's MCP server (over HTTP) and is served to other agents over A2A
on port 9998."""
import contextlib
import json

import anyio
import uvicorn
from starlette.applications import Starlette

from a2a.helpers import (get_message_text, new_task_from_user_message,
                         new_text_message, new_text_part)
from a2a.server.agent_execution import AgentExecutor
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (AgentCapabilities, AgentCard, AgentInterface,
                       AgentSkill, TaskState)
from ch03_client import chat
from ch09_agent import connect

URL = "http://127.0.0.1:9998"
SYSTEM = ("You are an editor for Uzbek text. Rewrite the user's text in the "
          "2026 Uzbek Latin alphabet by calling to_new_alphabet with the "
          "whole text. Then reply with the tool's result exactly, adding "
          "nothing.")
CARD = AgentCard(
    name="Uzbek Editor",
    description="Rewrites Uzbek text from the 1995 Latin alphabet in the "
                "Latin alphabet signed into law on October 21, 2026.",
    version="1.0",
    default_input_modes=["text/plain"], default_output_modes=["text/plain"],
    capabilities=AgentCapabilities(streaming=True),
    supported_interfaces=[AgentInterface(
        protocol_binding="JSONRPC", url=URL, protocol_version="1.0")],
    skills=[AgentSkill(
        id="new-alphabet", name="Rewrite in the 2026 alphabet",
        description="Oʻ to Ö, Gʻ to Ğ, Sh to Ş, Ch to Ç.",
        tags=["uzbek", "alphabet"], examples=["Toshkent shahri"])])


def edit(text, tools, run):
    """One model call that should end in a tool call, then the reply."""
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": text}]
    for _ in range(3):
        reply, _ = chat(messages, tools)
        messages.append(reply)
        if not reply.get("tool_calls"):
            return reply["content"]
        for call in reply["tool_calls"]:
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            print("tool call:", json.dumps({"name": name, "arguments": args},
                                           ensure_ascii=False), flush=True)
            messages.append({"role": "tool", "tool_name": name,
                             "content": run[name](**args)})
    return "Stopped after 3 steps without an answer."


class EditorExecutor(AgentExecutor):
    def __init__(self, tools, run):
        self.tools, self.run = tools, run

    async def execute(self, context, event_queue):
        task = context.current_task
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue=event_queue, task_id=task.id,
                              context_id=task.context_id)
        await updater.update_status(state=TaskState.TASK_STATE_WORKING,
                                    message=new_text_message("Editing"))
        text = get_message_text(context.message)
        result = await anyio.to_thread.run_sync(edit, text, self.tools,
                                                self.run)
        await updater.add_artifact(parts=[new_text_part(
            text=result, media_type="text/plain")], name="edited")
        await updater.complete()

    async def cancel(self, context, event_queue):
        raise NotImplementedError("Cancelling is not supported.")


if __name__ == "__main__":
    with contextlib.ExitStack() as stack:
        tools, run = connect({"alphabet": "http://127.0.0.1:8000/mcp"}, stack)
        handler = DefaultRequestHandler(
            agent_executor=EditorExecutor(tools, run),
            task_store=InMemoryTaskStore(), agent_card=CARD)
        routes = create_agent_card_routes(CARD)
        routes += create_jsonrpc_routes(handler, "/")
        uvicorn.run(Starlette(routes=routes), host="127.0.0.1", port=9998)

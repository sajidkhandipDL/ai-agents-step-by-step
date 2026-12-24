# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Another program finds the research assistant through its Agent Card and
hands it a question as an A2A task."""
import asyncio
import json

import httpx

from a2a.client import ClientConfig, create_client
from a2a.helpers import get_stream_response_text, new_text_message
from a2a.types import Role, SendMessageRequest, TaskState

URL = "http://127.0.0.1:9999"
QUESTION = "Who scored Uzbekistan's first goal at a FIFA World Cup?"


async def main():
    async with httpx.AsyncClient(timeout=900) as http:
        card = (await http.get(f"{URL}/.well-known/agent-card.json")).json()
        print("Agent Card:", card["name"], "|", card["description"])
        print("Skills:", [s["id"] for s in card["skills"]])
        client = await create_client(
            URL, ClientConfig(streaming=True, httpx_client=http))
        request = SendMessageRequest(
            message=new_text_message(QUESTION, role=Role.ROLE_USER))
        async for event in client.send_message(request):
            kind = next(f for f in ("task", "message", "status_update",
                                    "artifact_update") if event.HasField(f))
            state = (TaskState.Name(event.status_update.status.state)
                     if kind == "status_update" else
                     TaskState.Name(event.task.status.state)
                     if kind == "task" else "")
            text = get_stream_response_text(event)
            print(f"{kind:14} {state:22} {text[:240]}")
        await client.close()


asyncio.run(main())

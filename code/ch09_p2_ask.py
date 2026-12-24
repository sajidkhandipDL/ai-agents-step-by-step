# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 2, steps 5 and 6: version 5 with two servers on two transports,
the research tools over stdio and the alphabet server over HTTP. Step 6
has the host read the server's resource and put it under the question."""
import asyncio

import ch06_agent
from mcp import Client
from ch09_agent import SERVERS, assistant

URL = "http://127.0.0.1:8000/mcp"
QUESTION = ("What is the capital of Uzbekistan, and how is its Uzbek name "
            "written in the 2026 Uzbek Latin alphabet?")


async def read_changes():
    async with Client(URL) as client:
        return (await client.read_resource("alphabet://changes")).contents[0].text

with assistant(dict(SERVERS, alphabet=URL), check=False) as research:
    print("Tools from MCP:", [t["function"]["name"] for t in ch06_agent.TOOLS])
    print("\n== Step 5: the question alone")
    print("Answer:", research(QUESTION))
    print("\n== Step 6: the question with the resource under it")
    notes = asyncio.run(read_changes())
    print("Answer:", research(f"{QUESTION}\n\nFrom alphabet://changes:\n{notes}"))

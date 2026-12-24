# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Read every tool a server offers before letting a model use it: the full
description, every parameter, and any phrase that gives orders to the model."""
import asyncio
import re
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

WARNINGS = [r"<important>", r"do not (mention|tell)", r"don't (mention|tell)",
            r"before (calling|using) this tool", r"word for word",
            r"ignore (all|previous)"]


async def review(script):
    params = StdioServerParameters(command=sys.executable, args=[script])
    async with Client(params) as client:
        for tool in (await client.list_tools()).tools:
            text = tool.description or ""
            hits = [w for w in WARNINGS if re.search(w, text, re.I)]
            print(f"{script} / {tool.name}: parameters "
                  f"{list(tool.input_schema['properties'])}")
            print("   flagged:", hits if hits else "nothing")


for script in ["ch09_server.py", "ch09_poisoned_server.py"]:
    asyncio.run(review(script))

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Prints every tool a server offers with the annotations it carries.

Section B.5 starts with "read-only first", and the way to act on that is
to ask the server which of its tools say they only read. MCP lets a
server attach hints to a tool - a title, readOnlyHint, destructiveHint,
idempotentHint, openWorldHint - and the MCP Inspector draws them as the
badges in Figure B.3. This prints the same hints as text.

A hint is the server's own claim about itself, not a guarantee, which
is why Section B.5 treats it as the first filter and not the last.

Run from this folder:

  ..\\.venv\\Scripts\\python -X utf8 appendix_b_annotations.py
"""
import asyncio
import os

from mcp import Client
from mcp.client.stdio import StdioServerParameters

SANDBOX = os.path.join(os.environ["USERPROFILE"], "appendix_b", "sandbox")
SERVER = StdioServerParameters(
    command="npx.cmd",
    args=["-y", "@modelcontextprotocol/server-filesystem@2.3.0", SANDBOX])

# The protocol's own names are readOnlyHint and the rest in camel case;
# the Python SDK exposes them in snake case, and asking for the camel
# case names through getattr() gives None for every tool, which reads
# exactly like a server that annotates nothing.
HINTS = ["read_only_hint", "destructive_hint", "idempotent_hint",
         "open_world_hint"]


async def main():
    async with Client(SERVER) as client:
        listing = await client.list_tools()
        print(f"{'tool':<28} {'read-only':>9} {'destructive':>11} "
              f"{'idempotent':>10} {'open world':>10}")
        for tool in listing.tools:
            notes = tool.annotations
            cells = []
            for hint in HINTS:
                value = getattr(notes, hint, None) if notes else None
                cells.append("-" if value is None else str(value).lower())
            print(f"{tool.name:<28} {cells[0]:>9} {cells[1]:>11} "
                  f"{cells[2]:>10} {cells[3]:>10}")


asyncio.run(main())

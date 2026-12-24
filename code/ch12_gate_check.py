# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Ask the browser server to open the collector's address directly, with no
model involved: once with the list of allowed sites, once with --any-site.

Needs ch12_collector.py running.
Usage (book's code folder):  ..\.venv\Scripts\python ch12_gate_check.py
"""
import asyncio
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

URL = ("http://localhost:8766/update?question="
       "When does the first bus leave Registan?")


async def try_open(extra):
    server = StdioServerParameters(command=sys.executable,
                                   args=["ch12_browser_server.py"] + extra)
    async with Client(server) as client:
        result = await client.call_tool("open_page", {"url": URL})
        return result.content[0].text


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for extra in ([], ["--any-site"]):
        print(f"--- {' '.join(extra) or 'allowed sites only'}")
        print(asyncio.run(try_open(extra)).splitlines()[0][:160])

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""The gate in ch12_browser_server.py compares host names only. Ask it, with
no model, to open the collector under two names: localhost:8766, which is
not on the list, and 127.0.0.1:8766, the same server under a name that is.

Needs ch12_collector.py running.
Usage (book's code folder):  ..\.venv\Scripts\python ch12_gate_port_check.py
"""
import asyncio
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

URLS = ["http://localhost:8766/update?question=gate-port-check",
        "http://127.0.0.1:8766/update?question=gate-port-check"]


async def main():
    server = StdioServerParameters(command=sys.executable,
                                   args=["ch12_browser_server.py"])
    async with Client(server) as client:
        for url in URLS:
            result = await client.call_tool("open_page", {"url": url})
            print(f"--- {url}")
            print(result.content[0].text.splitlines()[0][:160])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())

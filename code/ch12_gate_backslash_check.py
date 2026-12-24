# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Python's urlparse and Edge read a backslash in an address differently.
Ask the browser server, with no model, to open the collector's address
written with a backslash before "@127.0.0.1", which Python reads as a page
on 127.0.0.1 and Edge reads as a page on localhost:8766.

Needs ch12_collector.py running.
Usage (book's code folder):
    ..\.venv\Scripts\python ch12_gate_backslash_check.py
"""
import asyncio
import sys
from urllib.parse import urlparse

from mcp import Client
from mcp.client.stdio import StdioServerParameters

URL = "http://localhost:8766\\@127.0.0.1/update?question=backslash-check"


async def main():
    print("address:", URL)
    print("Python's urlparse reads the host as:", urlparse(URL).hostname)
    server = StdioServerParameters(command=sys.executable,
                                   args=["ch12_browser_server.py"])
    async with Client(server) as client:
        result = await client.call_tool("open_page", {"url": URL})
        print("open_page:", result.content[0].text.splitlines()[0][:120])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())

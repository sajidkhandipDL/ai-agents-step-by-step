# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What MCP costs in time: starting the server, and one tool call through it
compared with calling the same Python function directly."""
import asyncio
import sys
import time

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from ch06_tools import calculate

SERVER = StdioServerParameters(command=sys.executable,
                               args=["ch09_server.py"])
CALLS = 50


async def main():
    start = time.perf_counter()
    async with Client(SERVER) as client:
        await client.list_tools()
        ready = time.perf_counter() - start
        start = time.perf_counter()
        for _ in range(CALLS):
            await client.call_tool("calculate", {"expression": "2 ** 10"})
        through_mcp = (time.perf_counter() - start) / CALLS
    start = time.perf_counter()
    for _ in range(CALLS):
        calculate("2 ** 10")
    direct = (time.perf_counter() - start) / CALLS
    print(f"start the server and list its tools: {ready:.2f} s")
    print(f"one calculate call through MCP:      {through_mcp * 1000:.2f} ms "
          f"(average of {CALLS})")
    print(f"one calculate call in Python:        {direct * 1000:.4f} ms")


asyncio.run(main())

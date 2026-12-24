# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""An MCP client in Python: start the server, list its tools, call one."""
import asyncio
import json
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

SERVER = StdioServerParameters(command=sys.executable,
                               args=["ch09_server.py"])


async def main():
    async with Client(SERVER) as client:
        listing = await client.list_tools()
        for tool in listing.tools:
            print(f"{tool.name}: {tool.description[:60]}...")
        print("calculate's inputSchema:",
              json.dumps(listing.tools[2].input_schema))
        result = await client.call_tool(
            "calculate", {"expression": "30000 * 0.0002057 * 11838.92"})
        print("calculate returned:", result.content[0].text)


asyncio.run(main())

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What the official time server offers, with --local-timezone set."""
import asyncio
import json
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

TIME = StdioServerParameters(command=sys.executable, args=[
    "-m", "mcp_server_time", "--local-timezone", "Asia/Tashkent"])


async def main():
    async with Client(TIME) as client:
        for tool in (await client.list_tools()).tools:
            print(f"{tool.name}: {tool.description}")
            for name, prop in tool.input_schema["properties"].items():
                print(f"   {name}: {prop.get('description', '')}")


asyncio.run(main())

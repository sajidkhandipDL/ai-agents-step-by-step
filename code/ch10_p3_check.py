# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 3, step 4: n8n as an MCP server. List its tools and call one
from Python, with the MCP client from Chapter 9."""
import asyncio

from mcp import Client

URL = "http://localhost:5678/mcp/tashkent-weather-2"


async def main():
    async with Client(URL) as client:
        tools = (await client.list_tools()).tools
        for tool in tools:
            print(f"{tool.name}: {tool.description}")
            print("   inputSchema:", tool.input_schema)
        result = await client.call_tool(tools[0].name, {})
        print("Result:", result.content[0].text[:600])


asyncio.run(main())

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 1, step 3: test the server before any model touches it."""
import asyncio
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

SERVER = StdioServerParameters(command=sys.executable,
                               args=["ch09_p1_alphabet_server.py"])
WORDS = ["Oʻzbekiston", "Toshkent", "Chirchiq", "gʻalaba", "SHAHAR",
         "O'zbekiston", "maʼno"]


async def main():
    async with Client(SERVER) as client:
        tools = (await client.list_tools()).tools
        print("Tools:", [t.name for t in tools])
        for word in WORDS:
            result = await client.call_tool("to_new_alphabet",
                                            {"text": word})
            print(f"{word:12} -> {result.content[0].text}")


asyncio.run(main())

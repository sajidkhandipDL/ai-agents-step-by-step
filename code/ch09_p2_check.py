# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 2, step 3: list and use all three features over HTTP."""
import asyncio

from mcp import Client

URL = "http://127.0.0.1:8000/mcp"


async def main():
    async with Client(URL) as client:
        print("Tools:    ", [t.name for t in (await client.list_tools()).tools])
        resources = (await client.list_resources()).resources
        print("Resources:", [str(r.uri) for r in resources])
        prompts = (await client.list_prompts()).prompts
        print("Prompts:  ", [p.name for p in prompts])
        table = await client.read_resource("alphabet://changes")
        print("Resource text:\n" + table.contents[0].text)
        prompt = await client.get_prompt("rewrite_for_2026",
                                         {"text": "Toshkent shahri"})
        print("Prompt message:", prompt.messages[0].content.text)


asyncio.run(main())

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Call the browser server's tools directly, with no agent loop, to see their
replies. Counts tokens with ch12_tokens.py, so Ollama must be running."""
import asyncio
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from ch12_tokens import count_tokens

BROWSER = StdioServerParameters(command=sys.executable,
                                args=["ch12_browser_server.py"])
CALLS = [("open_page", {"url": "https://cbu.uz/en/arkhiv-kursov-valyut/"}),
         ("find_text", {"text": "US Dollar"}),
         ("open_page", {"url": "https://example.com/"})]


async def main():
    async with Client(BROWSER) as client:
        for name, args in CALLS:
            result = await client.call_tool(name, args)
            text = result.content[0].text
            tokens = count_tokens(text)
            print(f"--- {name} {args}: {len(text):,} characters, "
                  f"{tokens:,} tokens")
            print(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())

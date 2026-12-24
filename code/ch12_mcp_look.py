# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Start Microsoft's Playwright MCP server, list its tools, open one page, and
measure what a model would be sent: the tool descriptions, what comes back
from browser_navigate, and the page snapshot from browser_snapshot.

Usage (book's code folder):  ..\.venv\Scripts\python ch12_mcp_look.py
"""
import asyncio
import json
import pathlib
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

PLAYWRIGHT = StdioServerParameters(
    command="npx.cmd",
    args=["-y", "@playwright/mcp@0.0.83", "--browser", "msedge",
          "--headless", "--isolated", "--user-agent",
          "AIAgentsStepByStep-example-bot/1.0 (book example; low volume) "
          "playwright-mcp/0.0.83"])
URL = "https://en.wikipedia.org/wiki/Tashkent"
OUT = pathlib.Path("outputs/ch12/views")          # both texts are saved here


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    async with Client(PLAYWRIGHT) as client:
        tools = (await client.list_tools()).tools
        described = json.dumps([{"name": t.name, "description": t.description,
                                 "parameters": t.input_schema} for t in tools])
        (OUT / "mcp_tools.json").write_text(described, encoding="utf-8")
        print(f"{len(tools)} tools; their descriptions take "
              f"{len(described):,} characters")
        print(", ".join(t.name for t in tools))
        result = await client.call_tool("browser_navigate", {"url": URL})
        text = "\n".join(p.text for p in result.content if p.type == "text")
        print(f"browser_navigate returned {len(text):,} characters; "
              "the first lines:")
        print("\n".join(text.splitlines()[:14]))
        result = await client.call_tool("browser_snapshot", {})
        text = "\n".join(p.text for p in result.content if p.type == "text")
        (OUT / "mcp_snapshot.txt").write_text(text, encoding="utf-8")
        print(f"browser_snapshot returned {len(text):,} characters; "
              "lines 10 to 16:")
        print("\n".join(line[:100] for line in text.splitlines()[9:16]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())

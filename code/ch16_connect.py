# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Connect to any MCP server given as a command, and call one tool.

Chapter 9's client (`ch09_client.py`) knew its server: the command was
written into the file. A connector's command comes from outside, so
this one takes it on the command line, which is also what lets the tap
sit in front of it:

  py -X utf8 ch16_connect.py --tool read_text_file \\
      --args '{"path": "C:/Users/<name>/ch16/sandbox/notes.md"}' \\
      -- npx.cmd -y @modelcontextprotocol/server-filesystem@2.3.0 \\
         C:/Users/<name>/ch16/sandbox

With no `--tool` it lists what the server offers and stops, which is
the read-only way to meet a server you have just been handed.
"""
import argparse
import asyncio
import json
import sys
import time

from mcp import Client
from mcp.client.stdio import StdioServerParameters


def first_line(text):
    return (text or "").strip().splitlines()[0] if text else ""


async def run(command, tool, arguments, cut):
    server = StdioServerParameters(command=command[0], args=command[1:])
    started = time.perf_counter()
    async with Client(server) as client:
        ready = time.perf_counter()
        info = client.server_info
        print(f"server: {info.name} {info.version}")
        print(f"start and handshake: {ready - started:.2f} s")
        listing = await client.list_tools()
        print(f"tools ({len(listing.tools)}):")
        for item in listing.tools:
            print(f"  {item.name}: {first_line(item.description)[:60]}")
        if not tool:
            return
        print(f"call: {tool} {json.dumps(arguments)}")
        called = time.perf_counter()
        result = await client.call_tool(tool, arguments)
        print(f"took: {time.perf_counter() - called:.2f} s")
        print(f"is_error: {bool(getattr(result, 'is_error', False))}")
        text = result.content[0].text if result.content else ""
        print("result:")
        for line in text.splitlines()[:12]:
            print(f"  {line[:cut]}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tool")
    parser.add_argument("--args", default="{}")
    parser.add_argument("--cut", type=int, default=72)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    command = options.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        raise SystemExit("usage: ch16_connect.py [--tool T --args J] "
                         "-- <server command>")
    asyncio.run(run(command, options.tool, json.loads(options.args),
                    options.cut))


if __name__ == "__main__":
    sys.exit(main())

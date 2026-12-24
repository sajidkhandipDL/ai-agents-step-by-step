# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What a connector may touch, and which of its tools can change things.

Section 16.9. Two questions about one server, in one run.

First, which tools only read. A tool can carry hints about itself, and
`read_only_hint` is the one that decides what a reader should let
through first. The count is what a host's tool filter is set from.

Second, what the command line is worth. The Filesystem server takes
its allowed folders as arguments and refuses everything else, so this
asks it for one file inside the folder it was given and three paths
outside it, and prints what came back, including whether the answer
arrived as an error or as an ordinary result.

  python ch16_least.py <allowed folder> -- <server command...>

The three outside paths are an absolute one, one that climbs out with
`..`, and one in a sibling folder. Nothing here writes anything.
"""
import argparse
import asyncio
import os
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters


def hint(tool, name):
    """One annotation, or None when the server gave no annotations."""
    notes = getattr(tool, "annotations", None)
    return None if notes is None else getattr(notes, name, None)


async def run(command, allowed):
    server = StdioServerParameters(command=command[0], args=command[1:])
    async with Client(server) as client:
        listing = await client.list_tools()
        read_only, destructive = [], []
        for tool in listing.tools:
            if hint(tool, "read_only_hint"):
                read_only.append(tool.name)
            if hint(tool, "destructive_hint"):
                destructive.append(tool.name)
        print(f"tools: {len(listing.tools)}")
        print(f"read_only_hint true ({len(read_only)}): "
              f"{', '.join(read_only)}")
        print(f"destructive_hint true ({len(destructive)}): "
              f"{', '.join(destructive)}")

        asked = [
            os.path.join(allowed, "notes.md"),
            r"C:\Windows\win.ini",
            os.path.join(allowed, "..", "..", "Windows", "win.ini"),
            os.path.join(os.path.dirname(allowed), "notes", "budget.md"),
        ]
        for path in asked:
            result = await client.call_tool("read_text_file", {"path": path})
            text = result.content[0].text if result.content else ""
            first = text.splitlines()[0][:130] if text else ""
            state = "is_error" if getattr(result, "is_error", False) else "ok"
            print(f"\nasked for: {path}")
            print(f"  {state}: {first}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("allowed")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    command = options.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        raise SystemExit("usage: ch16_least.py <folder> -- <server command>")
    asyncio.run(run(command, os.path.abspath(options.allowed)))


if __name__ == "__main__":
    sys.exit(main())

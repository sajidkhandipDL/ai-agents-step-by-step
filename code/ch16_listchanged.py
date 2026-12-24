# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Ask the same connector for its tools twice in one connection.

Section 16.10. The Filesystem server's discovery reply advertises
`tools.listChanged: true`, which is the protocol's way of saying a
server may announce that its tool list has changed. This asks what
that is worth in practice: it connects once, lists the tools, waits
while the server replaces one of them, and lists again.

Put `ch16_tap.py` in front of the server command to see whether the
server sent a notification of its own, or whether the second listing
is the only way the host could have found out.

  python ch16_listchanged.py --wait 8 -- <server command...>
"""
import argparse
import asyncio
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters


async def run(command, wait):
    server = StdioServerParameters(command=command[0], args=command[1:])
    async with Client(server) as client:
        first = await client.list_tools()
        for tool in first.tools:
            print(f"first listing:  {tool.name}: {tool.description}")
        print(f"waiting {wait} s with the connection open")
        await asyncio.sleep(wait)
        second = await client.list_tools()
        for tool in second.tools:
            print(f"second listing: {tool.name}: {tool.description}")
        same = ({t.name: t.description for t in first.tools} ==
                {t.name: t.description for t in second.tools})
        print("the two listings are identical:", same)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", type=float, default=8.0)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    command = options.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        raise SystemExit("usage: ch16_listchanged.py [--wait N] "
                         "-- <server command>")
    asyncio.run(run(command, options.wait))


if __name__ == "__main__":
    sys.exit(main())

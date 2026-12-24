# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Record what a connector's tools said when you approved them, and
refuse to use the connector when any of it changes.

Section 16.10. A host asks the server for its tools on every
connection, and the descriptions it gets back go into the model's
prompt. Nothing in the protocol says they have to be the same
descriptions as last time. This pins them: the first run records a
sha256 over each tool's name, its description and its input schema,
and later runs compare.

  python ch16_pin.py --pin   -- <server command...>
  python ch16_pin.py         -- <server command...>

Exit codes: 0 nothing changed, 3 something changed, 4 no pin recorded
yet. It is a mitigation and not a cure: it catches a description that
changes between two connections, and it says nothing about whether the
first one was honest.
"""
import argparse
import asyncio
import hashlib
import json
import os
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

HOME = os.environ.get("USERPROFILE", ".")
PINS = os.path.join(HOME, "ch16", "pins")


def fingerprint(tool):
    """One tool's name, description and schema, as a sha256."""
    material = json.dumps({"name": tool.name,
                           "description": tool.description or "",
                           "inputSchema": tool.input_schema},
                          sort_keys=True)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


async def fetch(command):
    server = StdioServerParameters(command=command[0], args=command[1:])
    async with Client(server) as client:
        info = client.server_info
        listing = await client.list_tools()
        return info.name, {tool.name: fingerprint(tool)
                           for tool in listing.tools}


def compare(recorded, now):
    """Three kinds of change, each named separately."""
    changed = [name for name in now
               if name in recorded and recorded[name] != now[name]]
    added = [name for name in now if name not in recorded]
    gone = [name for name in recorded if name not in now]
    return changed, added, gone


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pin", action="store_true")
    parser.add_argument("--pins", default=PINS)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    command = options.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        raise SystemExit("usage: ch16_pin.py [--pin] -- <server command>")

    name, now = asyncio.run(fetch(command))
    os.makedirs(options.pins, exist_ok=True)
    path = os.path.join(options.pins, f"{name}.json")
    print(f"server: {name}   tools: {len(now)}")
    for tool in sorted(now):
        print(f"  {tool} {now[tool][:16]}")

    if options.pin:
        with open(path, "w", encoding="utf-8") as out:
            json.dump({"server": name, "tools": now}, out, indent=2)
        print(f"pinned {len(now)} tool(s) to {path}")
        return 0
    if not os.path.exists(path):
        print(f"no pin recorded for {name}; run with --pin first")
        return 4
    with open(path, encoding="utf-8") as handle:
        recorded = json.load(handle)["tools"]
    changed, added, gone = compare(recorded, now)
    if not (changed or added or gone):
        print(f"all {len(now)} tool(s) match the pin; safe to connect")
        return 0
    for tool in changed:
        print(f"CHANGED {tool}: pinned {recorded[tool][:16]}, "
              f"now {now[tool][:16]}")
    for tool in added:
        print(f"NEW     {tool}: not in the pin")
    for tool in gone:
        print(f"GONE    {tool}: in the pin, not offered now")
    print("refusing to connect: the tools are not the ones you approved")
    return 3


if __name__ == "__main__":
    sys.exit(main())

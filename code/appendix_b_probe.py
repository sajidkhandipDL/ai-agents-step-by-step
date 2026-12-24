# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Connects to one local MCP server, lists its tools, and calls one.

Appendix B's entries are checked with this. It is Chapter 9's client
(ch09_client.py) with three things added: a table of servers to pick
from on the command line, a timer around the start and another around
the call, as in ch09_overhead.py, and a cut on each printed line so a
long description or a long reply does not fill the page.

Run from this folder, one server per run:

  ..\\.venv\\Scripts\\python -X utf8 appendix_b_probe.py filesystem

Each run prints the server's own version line, every tool it offers,
and the result of one call. Save it:

  ... appendix_b_probe.py filesystem > outputs/appendix_b/filesystem.txt
"""
import asyncio
import os
import sys
import time

from mcp import Client
from mcp.client.stdio import StdioServerParameters

# The Python servers live in a virtual environment of their own, so
# nothing this appendix installs can change the version of a package
# the book's own .venv holds. Chapter 12 separated browser-use the
# same way.
HOME = os.environ["USERPROFILE"]
WORK = os.path.join(HOME, "appendix_b")
PY = os.path.join(WORK, "venv", "Scripts", "python.exe")
SANDBOX = os.path.join(WORK, "sandbox")
REPO = os.path.join(WORK, "demo-repo")

# Each entry: how to start the server, then the one call to make.
SERVERS = {
    "filesystem": (
        StdioServerParameters(
            command="npx.cmd",
            args=["-y", "@modelcontextprotocol/server-filesystem@2.3.0",
                  SANDBOX]),
        "read_text_file", {"path": os.path.join(SANDBOX, "notes.md")}),
    "fetch": (
        StdioServerParameters(command=PY, args=["-m", "mcp_server_fetch"]),
        "fetch", {"url": "https://modelcontextprotocol.io/llms.txt",
                  "max_length": 400}),
    "git": (
        StdioServerParameters(command=PY, args=["-m", "mcp_server_git",
                                                "--repository", REPO]),
        "git_log", {"repo_path": REPO, "max_count": 2}),
    "memory": (
        StdioServerParameters(
            command="npx.cmd",
            args=["-y", "@modelcontextprotocol/server-memory@2.1.1"],
            env=dict(os.environ,
                     MEMORY_FILE_PATH=os.path.join(WORK, "memory.json"))),
        "create_entities",
        {"entities": [{"name": "Appendix B", "entityType": "appendix",
                       "observations": ["Lists free connectors",
                                        "Checked on 2026-11-18"]}]}),
    "sequential-thinking": (
        StdioServerParameters(
            command="npx.cmd",
            args=["-y",
                  "@modelcontextprotocol/server-sequential-thinking@2.1.1"]),
        "sequentialthinking",
        {"thought": "Count the servers that need no account.",
         "thoughtNumber": 1, "totalThoughts": 2, "nextThoughtNeeded": True}),
    "everything": (
        StdioServerParameters(
            command="npx.cmd",
            args=["-y", "@modelcontextprotocol/server-everything@2.3.0"]),
        "get-sum", {"a": 2026, "b": 11}),
    "markitdown": (
        StdioServerParameters(command=PY, args=["-m", "markitdown_mcp"]),
        "convert_to_markdown",
        {"uri": "file:///" + os.path.join(SANDBOX, "prices.csv")
                .replace("\\", "/")}),
}


def first_line(text):
    """A tool's description can run to a paragraph; print its first line."""
    return (text or "").strip().splitlines()[0] if text else ""


async def probe(name):
    server, tool_name, arguments = SERVERS[name]
    started = time.perf_counter()
    async with Client(server) as client:
        ready = time.perf_counter()
        info = client.server_info
        print(f"server: {info.name} {info.version}")
        print(f"start and handshake: {ready - started:.2f} s")
        listing = await client.list_tools()
        print(f"tools ({len(listing.tools)}):")
        for tool in listing.tools:
            print(f"  {tool.name}: {first_line(tool.description)[:60]}")
        print(f"call: {tool_name} {arguments}")
        called = time.perf_counter()
        result = await client.call_tool(tool_name, arguments)
        text = result.content[0].text if result.content else ""
        print(f"took: {time.perf_counter() - called:.2f} s")
        print("result:")
        for line in text.splitlines()[:12]:
            print(f"  {line[:72]}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in SERVERS:
        print("usage: appendix_b_probe.py " + "|".join(SERVERS))
        raise SystemExit(2)
    asyncio.run(probe(sys.argv[1]))

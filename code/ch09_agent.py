# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Research assistant, version 5: version 4, with every tool taken from MCP
servers instead of from its own Python files.

connect() starts each server, asks it for its tools, and turns each MCP tool
into the two things the loop already uses: a description in Ollama's
format (TOOLS) and a Python function to run (RUN). The loop, the check, and
the repair from Chapters 6 to 8 are unchanged.
"""
import contextlib
import sys

from anyio.from_thread import start_blocking_portal
from mcp import Client
from mcp.client.stdio import StdioServerParameters

import ch06_agent
import ch08_agent                     # version 4: check, repair, plan

SERVERS = {"research-tools": StdioServerParameters(
    command=sys.executable, args=["ch09_server.py"])}


def as_ollama(tool):
    """An MCP tool description in the format Ollama expects."""
    return {"type": "function", "function": {
        "name": tool.name, "description": tool.description,
        "parameters": tool.input_schema}}


def as_text(result):
    """The text parts of an MCP tool result, marked if the tool failed."""
    text = "\n".join(part.text for part in result.content
                     if part.type == "text")
    return f"Error: {text}" if result.is_error else text


def connect(servers, stack):
    """Start every server; return (tools for Ollama, functions to run)."""
    portal = stack.enter_context(start_blocking_portal())
    tools, run = [], {}
    for label, params in servers.items():
        client = stack.enter_context(
            portal.wrap_async_context_manager(Client(params)))
        for tool in portal.call(client.list_tools).tools:
            if tool.name in run:
                raise ValueError(f"{label} and another server both offer "
                                 f"a tool called {tool.name}")
            tools.append(as_ollama(tool))
            run[tool.name] = (lambda name, client: lambda **args: as_text(
                portal.call(client.call_tool, name, args)))(tool.name, client)
    return tools, run


@contextlib.contextmanager
def assistant(servers=SERVERS, check=True):
    """Version 4's research(), wired to the servers' tools while open.
    With check=False, the plain loop from Chapter 6, which prints each step."""
    with contextlib.ExitStack() as stack:
        tools, run = connect(servers, stack)
        ch06_agent.TOOLS = tools
        ch06_agent.RUN = {name: ch08_agent.recorded(f)
                          for name, f in run.items()}
        yield ch08_agent.research if check else ch06_agent.research


if __name__ == "__main__":
    import time
    start = time.perf_counter()
    question = "Who scored Uzbekistan's first goal at a FIFA World Cup?"
    with assistant() as research:
        print("Tools from MCP:", [t["function"]["name"]
                                  for t in ch06_agent.TOOLS])
        print("Question:", question)
        print("Answer:", research(question))
    print(f"Total time: {time.perf_counter() - start:.0f} s")

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Chapter 9's tool server, with the passage count turned into a dial.

Section 14.6 needs the agent's conversation to grow for one reason only,
so the question, the model, the temperature, the seed and the window all
stay as they are and the amount of evidence a search hands back changes
instead.

Chapter 7's `search_passages` returns `PASSAGES` paragraphs, and
`PASSAGES` is 4. That number lives in `ch07_tools.py`, which this book
has printed and does not change: the rule in `code/AGENTS.md` is that a
script an earlier chapter prints stays as it is and new versions go in
new files. So this file is the new file. It sets the module's own value
from the environment and then imports Chapter 9's server, which
registers exactly the same three tools with exactly the same
descriptions. The model cannot tell the difference; only the length of
what comes back changes.

`search_passages` reads `PASSAGES` when it is called rather than when it
is imported, so setting it here reaches the tool.

Used by ch14_window.py, which starts the agent and the researchers with
CH14_PASSAGES set. Started like Chapter 9's server, over stdio, so
nothing may be printed to stdout.

    set CH14_PASSAGES=12
    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_server.py
"""
import os

import ch07_tools

PASSAGES = int(os.environ.get("CH14_PASSAGES", ch07_tools.PASSAGES))
ch07_tools.PASSAGES = PASSAGES

import ch09_server                   # noqa: E402  after the dial is set


def servers():
    """Which tool server the agent and the researchers should start.

    Without `CH14_PASSAGES` in the environment this is Chapter 9's own
    list, unchanged, which is what every measured run in Sections 14.4
    and 14.5 used. With it set, the same three tools come from this file
    instead, so Section 14.6 can grow the evidence without touching a
    printed chapter's code.
    """
    import sys
    from mcp.client.stdio import (StdioServerParameters,
                                  get_default_environment)
    from ch09_agent import SERVERS
    if "CH14_PASSAGES" not in os.environ:
        return SERVERS
    # The variable has to be handed over by name. An MCP server started
    # over stdio does **not** inherit the environment of the program
    # that starts it: mcp 2.3.0's get_default_environment() copies only
    # a short allow-list, described in its own docstring as "only the
    # environment variables that are safe to inherit", and anything of
    # yours is not on it. The first version of this function left `env`
    # unset, and the whole sweep ran at four passages while reporting
    # that it had tried twenty-four. The peak prompt was 1,437 tokens at
    # every setting, identical to the digit, which is what gave it away.
    return {"research-tools": StdioServerParameters(
        command=sys.executable, args=["ch14_server.py"],
        env=dict(get_default_environment(),
                 CH14_PASSAGES=os.environ["CH14_PASSAGES"]))}


if __name__ == "__main__":
    ch09_server.server.run()         # stdio, as in Chapter 9

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""What the filesystem server does with paths outside its allowed folder.

Section B.5 says to give a connector the smallest piece of the machine
that will do, and this is the check behind that sentence. The server is
started with one folder on its command line. The four calls below ask
for a file inside it, a file outside it by absolute path, a path that
climbs out of the folder with three ".." steps and lands on
C:\Users\Windows\win.ini, which does not exist, and a file in a folder
beside the allowed one reached through "." and "..". Chapter 12's site
gate was got around by a path its checker and the browser read
differently.

Run from this folder:

  ..\.venv\Scripts\python -X utf8 appendix_b_guard.py
"""
import asyncio
import os

from mcp import Client
from mcp.client.stdio import StdioServerParameters

SANDBOX = os.path.join(os.environ["USERPROFILE"], "appendix_b", "sandbox")
SERVER = StdioServerParameters(
    command="npx.cmd",
    args=["-y", "@modelcontextprotocol/server-filesystem@2.3.0", SANDBOX])

PATHS = [
    ("inside the allowed folder", os.path.join(SANDBOX, "three_lines.txt")),
    ("outside it, by absolute path", "C:\\Windows\\win.ini"),
    ("outside it, climbing out with ..",
     os.path.join(SANDBOX, "..", "..", "..", "Windows", "win.ini")),
    ("outside it, into a folder whose name starts the same way",
     os.path.join(SANDBOX, ".", "..", "sandbox_other", "x.txt")),
]


def show(label, text, width=92):
    """Print a reply in full, wrapped, because a refusal names two paths.

    The first version cut every line at sixty characters, which stopped
    each refusal in the middle of the path it was refusing and hid the
    allowed folder the message ends with. A figure made from that run
    showed a reader less than the server had said.
    """
    line = f"    {label}: {text}"
    while line:
        print(line[:width])
        line = ("      " + line[width:]) if len(line) > width else ""


async def main():
    async with Client(SERVER) as client:
        for label, path in PATHS:
            print(f"--- {label}")
            print(f"    path: {path}")
            try:
                result = await client.call_tool("read_text_file",
                                                {"path": path})
                text = result.content[0].text if result.content else ""
                first = text.splitlines()[0] if text.splitlines() else ""
                # A refusal comes back as an ordinary reply with
                # is_error set, not as a protocol error, so a client
                # that only catches exceptions will treat the refusal
                # text as the file's contents.
                label = "refused" if result.is_error else "read"
                show(label, first)
            except Exception as error:
                show("refused", str(error))


asyncio.run(main())

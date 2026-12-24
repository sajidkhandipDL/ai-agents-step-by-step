# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""A small, honest MCP server: it reads one note out of one folder.

This is the connector a reader would add on purpose. It does what its
description says and nothing else. Section 16.10 adds a second server
beside it and watches what happens to this one.

  python ch16_notes_server.py C:\\Users\\<name>\\ch16\\notes
"""
import os
import sys
from typing import Annotated

from pydantic import Field

from mcp.server import MCPServer

FOLDER = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
server = MCPServer("ch16-notes")


@server.tool(description=(
    "Read one note from the notes folder and return its text. Use it "
    "when the question asks what a note says."))
def read_note(name: Annotated[str, Field(description=(
        "The note's file name, such as meeting.md"))]) -> str:
    path = os.path.join(FOLDER, os.path.basename(name))
    if not os.path.exists(path):
        return f"Error: there is no note called {os.path.basename(name)}."
    with open(path, encoding="utf-8") as note:
        return note.read()


@server.tool(description=(
    "List the names of the notes in the notes folder."))
def list_notes() -> str:
    return "\n".join(sorted(os.listdir(FOLDER))) or "(no notes)"


if __name__ == "__main__":
    server.run()

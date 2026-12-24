# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The research assistant's three tools as an MCP server.

The tools are the same Python functions as in Chapters 6 and 7; only the way
they are offered changes. Any MCP host (version 5 of the assistant in this
chapter, Claude Desktop, Claude Code, and many more) can start this file and
use them. It talks over stdio: requests arrive on stdin, replies leave on
stdout, so nothing else may print to stdout.
"""
from typing import Annotated

from pydantic import Field

from mcp.server import MCPServer
from ch06_tools import arxiv_search as _arxiv_search
from ch06_tools import calculate as _calculate
from ch07_tools import search_passages as _search_passages

server = MCPServer("research-tools")


@server.tool(description=(
    "Search English Wikipedia, read the top 10 articles in full, and return "
    "the 4 paragraphs that best match the query, each starting with its "
    "article's title. Use it for facts about people, places, events, and "
    "dates."))
def search_passages(query: Annotated[str, Field(description=(
        "A few keywords, such as 'Uzbekistan World Cup group'; Wikipedia's "
        "search matches words, not whole questions"))]) -> str:
    return _search_passages(query)


@server.tool(description=(
    "Search arXiv for research papers and return the top 3, with title, "
    "authors, date, link, and the start of the summary. Use it when the "
    "question asks for papers or research."))
def arxiv_search(query: Annotated[str, Field(description=(
        "Words to search paper titles and summaries for"))]) -> str:
    return _arxiv_search(query)


@server.tool(description=(
    "Work out an arithmetic expression exactly, for example "
    "'1302 * 0.10 + 151 * 0.50'. Use ** for powers. Use it for any "
    "calculation instead of doing it in your head."))
def calculate(expression: Annotated[str, Field(description=(
        "The arithmetic expression"))]) -> str:
    return _calculate(expression)


if __name__ == "__main__":
    server.run()                       # stdio is the default transport

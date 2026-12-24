# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Version 5 with two servers: the book's research-tools and the official
reference time server, which neither this book nor its SDK version wrote."""
import sys

from mcp.client.stdio import StdioServerParameters

import ch06_agent
from ch09_agent import SERVERS, assistant

SERVERS_PLUS_TIME = dict(SERVERS, time=StdioServerParameters(
    command=sys.executable,
    args=["-m", "mcp_server_time", "--local-timezone", "Asia/Tashkent"]))

if __name__ == "__main__":
    question = ("What time is it in Tashkent right now, and what time is it "
                "in New York at that moment?")
    with assistant(SERVERS_PLUS_TIME) as research:
        print("Tools from MCP:", [t["function"]["name"]
                                  for t in ch06_agent.TOOLS])
        print("Question:", question)
        print("Answer:", research(question))

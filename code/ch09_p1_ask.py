# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 1, steps 4 and 5: first the model on its own, then version 5 of
the research assistant with the new server added to its list."""
import sys

from mcp.client.stdio import StdioServerParameters

import ch06_agent
from ch03_client import chat
from ch09_agent import SERVERS, assistant

QUESTION = ("Write Oʻzbekiston, Toshkent, and Chirchiq in Uzbekistan's 2026 "
            "Latin alphabet.")
RULE = (" In that alphabet, signed into law on October 21, 2026, Oʻ becomes "
        "Ö, Gʻ becomes Ğ, Sh becomes Ş, and Ch becomes Ç.")

for label, question in [("no tool, no rule", QUESTION),
                        ("no tool, rule given", QUESTION + RULE)]:
    reply, _ = chat([{"role": "user", "content": question}])
    print(f"== Model alone, {label}:\n{reply['content']}\n")

ALPHABET = StdioServerParameters(command=sys.executable,
                                 args=["ch09_p1_alphabet_server.py"])
with assistant(dict(SERVERS, alphabet=ALPHABET), check=False) as research:
    print("Tools from MCP:", [t["function"]["name"] for t in ch06_agent.TOOLS])
    print("Answer:", research(QUESTION))

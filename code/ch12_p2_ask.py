# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Project 2: ask research assistant version 6 a question of your own.

Version 6's changes (ch12_agent.py) apply as soon as it is imported. Add
--no-check to see each step of the plain loop instead of the checked answer.

Usage (book's code folder):
    ..\.venv\Scripts\python ch12_p2_ask.py "Open https://... and ..."
    ..\.venv\Scripts\python ch12_p2_ask.py "Open https://... and ..." --no-check
"""
import sys
import time

import ch06_agent
from ch09_agent import assistant
from ch12_agent import SERVERS_PLUS_BROWSER

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    question = next(a for a in sys.argv[1:] if not a.startswith("--"))
    start = time.perf_counter()
    check = "--no-check" not in sys.argv
    with assistant(SERVERS_PLUS_BROWSER, check=check) as research:
        print("Tools from MCP:",
              [t["function"]["name"] for t in ch06_agent.TOOLS])
        print("Question:", question)
        print("Answer:", research(question))
    print(f"Total time: {time.perf_counter() - start:.0f} s")

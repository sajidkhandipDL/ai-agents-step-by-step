# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Where the guard goes wrong: a question with a number written as a word."""
import contextlib
import io

import ch03_agent
from ch06_arithmetic import ANSWER_ONLY
from ch06_guard import guarded
from ch06_tools import RUN, TOOLS

QUESTION = "What is a fifth of 300?"
sent = []
ch03_agent.SYSTEM = "Use the calculate tool. " + ANSWER_ONLY
ch03_agent.TOOLS = [t for t in TOOLS if t["function"]["name"] == "calculate"]
ch03_agent.RUN = dict(RUN, calculate=guarded(QUESTION, sent))
with contextlib.redirect_stdout(io.StringIO()):
    answer = ch03_agent.research(QUESTION)
print("Question:", QUESTION)
print("Sent to the tool:", " -> ".join(sent))
print("Answer:", answer)

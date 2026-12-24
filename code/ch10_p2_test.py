# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 2, step 6: two messages to the Uzbek alphabet chat agent, in one
session, followed by n8n's record of each run."""
from ch10_chat import ask
from ch10_runs import runs

MESSAGES = ["Oʻzbekiston Respublikasining poytaxti Toshkent shahri.",
            "Endi buni ham yozing: Chorsu bozori va Choʻlpon koʻchasi."]

for message in MESSAGES:
    reply, seconds = ask("ch10-p2-uzbek-alphabet-agent", "p2-1", message)
    print(f"You:   {message}")
    print(f"Agent: {reply.get('output', reply)}")
    print(f"({seconds:.1f} s over HTTP)")
    runs("Ch10 P2 Uzbek alphabet agent", 1)
    print()

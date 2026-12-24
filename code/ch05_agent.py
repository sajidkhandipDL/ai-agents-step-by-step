# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Research assistant, version 1: version 0 plus today's date in its prompt.

The loop, the check, and the tool are version 0's, from ch03_agent.py.
"""
from datetime import date

import ch03_agent

V0_SYSTEM = ch03_agent.SYSTEM


def build_system_prompt(today):
    """Version 0's instructions plus one sentence: today's date."""
    return f"{V0_SYSTEM} Today's date is {today:%B} {today.day}, {today.year}."


def research(question, today=None):
    ch03_agent.SYSTEM = build_system_prompt(today or date.today())
    return ch03_agent.research(question)


if __name__ == "__main__":
    question = "Who won the 2026 FIFA World Cup?"
    print("System prompt:", build_system_prompt(date.today()))
    print("Question:", question)
    print("Answer:", research(question))

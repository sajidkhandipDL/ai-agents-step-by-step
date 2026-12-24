# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project: a fourth tool for version 2, which counts days between dates."""
from datetime import date

import ch06_agent


def days_between(start, end):
    """Whole days from start to end, both written YYYY-MM-DD."""
    try:
        days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    except ValueError as error:
        return f"Error: {error}. Write both dates as YYYY-MM-DD."
    return f"{days} days from {start} to {end}"


DAYS_BETWEEN = {"type": "function", "function": {
    "name": "days_between",
    "description": "Count the days between two dates. Use it whenever a "
                   "question asks how much time passed between two dates.",
    "parameters": {
        "type": "object",
        "properties": {
            "start": {"type": "string",
                      "description": "The first date, as YYYY-MM-DD"},
            "end": {"type": "string",
                    "description": "The second date, as YYYY-MM-DD"}},
        "required": ["start", "end"]}}}

ch06_agent.TOOLS = ch06_agent.TOOLS + [DAYS_BETWEEN]
ch06_agent.RUN = dict(ch06_agent.RUN, days_between=days_between)

if __name__ == "__main__":
    question = "How many days are there from June 5, 2025 to July 19, 2026?"
    print("Question:", question)
    print("Answer:", ch06_agent.research(question))

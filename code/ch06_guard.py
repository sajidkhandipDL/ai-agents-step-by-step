# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The calculator with a guard: every number in the expression must appear
in the question. If one doesn't, the tool refuses and says which, and the
model gets a chance to send the expression again.
"""
import contextlib
import io
import re

import ch03_agent
from ch06_arithmetic import ANSWER_ONLY, PROBLEMS, last_number, right
from ch06_tools import RUN, TOOLS, calculate


def numbers(text):
    return re.findall(r"\d+(?:\.\d+)?", text)


def guarded(question, sent):
    """A calculate function that checks its numbers against the question."""
    def calculate_checked(expression):
        sent.append(expression)
        extra = [n for n in numbers(expression) if n not in numbers(question)]
        if extra:
            return (f"Error: the expression uses {', '.join(extra)}, which "
                    f"are not in the question. Copy the numbers exactly.")
        return calculate(expression)
    return calculate_checked


if __name__ == "__main__":
    ch03_agent.SYSTEM = "Use the calculate tool. " + ANSWER_ONLY
    ch03_agent.TOOLS = [t for t in TOOLS
                        if t["function"]["name"] == "calculate"]
    correct = 0
    for question, expression in PROBLEMS:
        sent = []
        ch03_agent.RUN = dict(RUN, calculate=guarded(question, sent))
        with contextlib.redirect_stdout(io.StringIO()):
            answer = ch03_agent.research(question)
        ok = right(answer, float(calculate(expression)))
        correct += ok
        print(question)
        print(f"   sent: {' -> '.join(sent)}")
        print(f"   answer: {last_number(answer)}{'' if ok else '  WRONG'}")
    print(f"Right with the guard: {correct} of 5")

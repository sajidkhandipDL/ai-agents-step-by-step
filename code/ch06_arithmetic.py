# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Five calculations from earlier chapters: in the model's head, then with
the calculate tool. Right means within 0.1% of the exact value.
Every expression the model sends to the tool is recorded.
"""
import contextlib
import io
import json
import re

import ch03_agent
from ch03_client import chat
from ch06_tools import RUN, TOOLS, calculate

PROBLEMS = [                        # (question, expression for the answer)
    ("What is 1302 * 0.10 + 151 * 0.50?", "1302 * 0.10 + 151 * 0.50"),
    ("What is 0.9 to the power of 20?", "0.9 ** 20"),
    ("What is 30000 * 0.0002057 * 11838.92?", "30000 * 0.0002057 * 11838.92"),
    ("What is (807 - 283) / 1302 * 100?", "(807 - 283) / 1302 * 100"),
    ("What is 2016 - 1966?", "2016 - 1966"),
]
ANSWER_ONLY = "Answer with the number only."
sent = []                           # expressions the model passed to the tool


def calculate_and_record(expression):
    sent.append(expression)
    return calculate(expression)


def last_number(text):
    found = re.findall(r"-?\d[\d,]*\.?\d*(?:[eE]-?\d+)?", text)
    return float(found[-1].replace(",", "")) if found else None


def right(text, exact):
    value = last_number(text)
    return value is not None and abs(value - exact) <= abs(exact) * 0.001


def in_its_head(question):
    reply, _ = chat([{"role": "system", "content": ANSWER_ONLY},
                     {"role": "user", "content": question}])
    return reply["content"].strip()


def with_calculator(question):
    ch03_agent.SYSTEM = "Use the calculate tool. " + ANSWER_ONLY
    ch03_agent.TOOLS = [t for t in TOOLS
                        if t["function"]["name"] == "calculate"]
    ch03_agent.RUN = dict(RUN, calculate=calculate_and_record)
    sent.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        answer = ch03_agent.research(question).strip()
    return answer, list(sent)


if __name__ == "__main__":
    score = {"head": 0, "tool": 0}
    record = []
    for question, expression in PROBLEMS:
        exact = float(calculate(expression))
        head = in_its_head(question)
        tool, expressions = with_calculator(question)
        score["head"] += right(head, exact)
        score["tool"] += right(tool, exact)
        record.append({"question": question, "exact": exact, "head": head,
                       "tool": tool, "sent_to_tool": expressions})
        print(question, f"(exact {exact:.6g})")
        print(f"   in its head: {last_number(head)}"
              f"{'' if right(head, exact) else '  WRONG'}")
        print(f"   with calculate: {last_number(tool)}"
              f"{'' if right(tool, exact) else '  WRONG'}"
              f"   sent: {'; '.join(expressions)}")
    print(f"Right: in its head {score['head']} of 5, "
          f"with calculate {score['tool']} of 5")
    with open("outputs/ch06_arithmetic_answers.json", "w",
              encoding="utf-8") as f:
        json.dump(record, f, indent=1, ensure_ascii=False)

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""A fact that sits deep inside two articles: who scored Uzbekistan's first
goal at a FIFA World Cup? Five runs on version 2 (article openings only) and
five on version 3 (whole articles, best paragraphs). Each run is scored
twice: did any tool result contain the name, and did the answer?
"""
import contextlib
import io
import json

import ch06_agent
from ch06_tools import RUN, TOOLS
from ch07_tools import SEARCH_PASSAGES, search_passages

QUESTION = "Who scored Uzbekistan's first goal at a FIFA World Cup?"
NAME = "Fayzullaev"
VERSIONS = {
    "version 2": (TOOLS, RUN),
    "version 3": ([SEARCH_PASSAGES] + [t for t in TOOLS
                                       if t["function"]["name"]
                                       != "wikipedia_search"],
                  dict(RUN, search_passages=search_passages)),
}
results = []                        # every tool result in the current run


def recorded(function):
    def wrapper(**args):
        result = function(**args)
        results.append(result)
        return result
    return wrapper


record = {}
for version, (tools, run) in VERSIONS.items():
    ch06_agent.TOOLS = tools
    ch06_agent.RUN = {name: recorded(f) for name, f in run.items()}
    found = right = 0
    record[version] = []
    for _ in range(5):
        results.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            answer = ch06_agent.research(QUESTION)
        in_results = any(NAME in r for r in results)
        found += in_results
        right += NAME in answer
        record[version].append({"answer": answer,
                                "name_in_tool_results": in_results})
    print(f"{version}: name in tool results {found} of 5, "
          f"in the answer {right} of 5", flush=True)

with open("outputs/ch07_first_goal_answers.json", "w",
          encoding="utf-8") as f:
    json.dump(record, f, indent=1, ensure_ascii=False)

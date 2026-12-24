# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Does the order of the tool descriptions change the answer?

The three agents of Section 13.6 sent Ollama the same model, the same
system message, the same question, the same three tools and the same
options. One thing differed: Agno sorts the tool descriptions by name,
so arxiv_search comes first, while Chapter 6's list and LangGraph keep
the order they were written in.

This script sends the request three times in each of the two orders,
changing nothing else, and prints the query the model asks each time.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_tool_order.py
"""
import json
import sys
import urllib.request
from datetime import date

from ch03_client import MODEL, OLLAMA_URL
from ch05_agent import build_system_prompt
from ch06_tools import TOOLS

QUESTION = ("Find two recent arXiv papers on language model agents in "
            "agent-based simulation. Give their titles, authors, and "
            "dates.")
TODAY = date(2026, 11, 13)
RUNS = 3                              # same request, three times over


def ask(tools):
    """One request, Chapter 3's settings, the given tool order."""
    system = build_system_prompt(TODAY).replace(
        "with the wikipedia_search tool", "with your tools")
    body = {"model": MODEL, "stream": False, "tools": tools,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": QUESTION}],
            "options": {"temperature": 0, "seed": 42, "num_ctx": 4096}}
    request = urllib.request.Request(
        OLLAMA_URL, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as reply:
        answer = json.load(reply)
    call = answer["message"]["tool_calls"][0]["function"]
    return answer["prompt_eval_count"], call["name"], call["arguments"]


ORDERS = [
    ("as Chapter 6 wrote them", TOOLS),
    ("sorted by name, as Agno sends them",
     sorted(TOOLS, key=lambda t: t["function"]["name"])),
]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Model {MODEL}, temperature 0, seed 42, num_ctx 4096, "
          f"{RUNS} runs each\n")
    for label, tools in ORDERS:
        print(label)
        print("  tools sent:", [t["function"]["name"] for t in tools])
        for run in range(1, RUNS + 1):
            read, name, args = ask(tools)
            print(f"  run {run}: read {read} tokens, called {name} with "
                  f"{json.dumps(args)}")
        print()

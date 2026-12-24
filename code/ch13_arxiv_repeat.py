# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Does arXiv send back the same papers every time?

Section 13.7 rules out three explanations for the same request getting
two different replies. This is the run behind the first of them. If
arXiv answered differently from one call to the next, the second step's
prompt would carry different papers and the reply could hardly be the
same, so the question has to be settled before the other two matter.

The query is the one the agents ask, taken from the chapter's own arXiv
question, and `ch06_tools.arxiv_search` is the tool they call, waiting
three seconds between requests as arXiv asks.

It needs no model, only the network, and runs from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_arxiv_repeat.py
"""
import hashlib
import sys

import ch06_tools

QUERY = "language model agents agent-based simulation"
CALLS = 4

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    shas = []
    for call in range(1, CALLS + 1):
        text = ch06_tools.arxiv_search(QUERY)
        sha = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        shas.append(sha)
        first = text.splitlines()[0][:60] if text else "(nothing)"
        print(f"call {call}: sha {sha}  first paper: {first}")
    print()
    print(f"all {CALLS} identical: {len(set(shas)) == 1}")

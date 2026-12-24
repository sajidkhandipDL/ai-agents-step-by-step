# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Run the research assistant five times on the same question and score it.

The model settings are fixed (temperature 0, seed 42), but Wikipedia's search
results can change from one call to the next, so the runs can differ.
"""
import contextlib
import io

import ch03_agent

QUESTION = "Who won the 2026 FIFA World Cup?"
RUNS = 5

search = ch03_agent.RUN["wikipedia_search"]
titles_seen = []


def search_and_record(query):
    """Same search, but remember which article titles came back."""
    result = search(query)
    titles_seen.append([block.split(":")[0] for block in result.split("\n\n")])
    return result


ch03_agent.RUN["wikipedia_search"] = search_and_record

correct = 0
for run in range(1, RUNS + 1):
    titles_seen.clear()
    with contextlib.redirect_stdout(io.StringIO()):   # hide step-by-step lines
        answer = ch03_agent.research(QUESTION)
    # Right means: names Spain, and doesn't claim the Cup hasn't happened yet.
    right = "Spain" in answer and "not yet" not in answer
    correct += right
    articles = "; ".join(titles_seen[0]) if titles_seen else "no search"
    print(f"run {run}: {'RIGHT' if right else 'WRONG'}  articles: {articles}")
print(f"{correct} of {RUNS} runs gave the right winner")

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 1's answer: read a timed run and fill the table in.

Project 1 asks for three numbers per agent and then for the cold-start
cost, which is run 1's model seconds minus run 3's. Doing that by eye
over eighteen rows invites mistakes, so this reads the saved run and
works them out. Point it at your own file to compare.

Run:  python ch13_p1_table.py [outputs/ch13/compare_run.txt]
It needs no model and no network.
"""
import re
import sys
from pathlib import Path

ROW = re.compile(r"^(hand loop|LangGraph|Agno)\s+(\d+)\s+(\d+)\s+(\d+)"
                 r"\s+(\d+)\s+([\d.]+)\s+([\d.]+)$")
DEFAULT = Path(__file__).parent / "outputs" / "ch13" / "compare_run.txt"


def read(path):
    """Every timed row, as (question, agent, run, read, model seconds)."""
    question, rows = None, []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("====="):
            question = line.strip("= ").strip()
        found = ROW.match(line.strip())
        if found and question:
            agent, run, _steps, tokens, _wrote, model, _wall = \
                found.groups()
            rows.append((question, agent, int(run), int(tokens),
                         float(model)))
    return rows


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    rows = read(path)
    if not rows:
        raise SystemExit(f"No timed rows found in {path}. Is it the "
                         f"output of ch13_compare.py?")
    print(f"From {path.name}: {len(rows)} rows\n")
    print(f"{'question':<12} {'agent':<11} {'prompt':>7} {'run 1 s':>8} "
          f"{'run 3 s':>8} {'cold start':>11}")
    questions = sorted({q for q, *_ in rows}, reverse=True)
    moved = []
    for question in questions:
        for agent in ("hand loop", "LangGraph", "Agno"):
            runs = {r: (tokens, model) for q, a, r, tokens, model in rows
                    if q == question and a == agent}
            if not runs:
                continue
            tokens = runs[1][0]
            if len({prompt for prompt, _seconds in runs.values()}) > 1:
                moved.append((question, agent, runs))
            first, last = runs[1][1], runs[max(runs)][1]
            print(f"{question:<12} {agent:<11} {tokens:>7,} {first:>8.1f} "
                  f"{last:>8.1f} {first - last:>11.1f}")
    if moved:
        print(f"\nThe prompt column is run 1's, and in these rows the "
              f"runs read different numbers of tokens:")
        for question, agent, runs in moved:
            each = ", ".join(f"{runs[r][0]:,}" for r in sorted(runs))
            print(f"  {question} {agent}: {each}")
    else:
        print(f"\nEvery agent's prompt is the same in all three of its runs, "
              f"so one column covers it.")
    print(f"The cold start is the last column: run 1's model seconds "
          f"minus run 3's.")

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Reads every saved run in outputs/ch15 and prints the ladder's tables.

Correctness on the three Uzbekistan questions is scored by Chapter 14's
`ch14_score.py`, imported rather than rewritten, so Chapter 15's numbers
sit beside Chapter 14's and mean the same thing. Its key was written
before any of Chapter 14's runs and has its own self-test.

Arithmetic is scored here, because Chapter 14 did not use it: the right
answer is a number this book's own `calculate` tool returns, and the
question appears in Chapter 13's comparison.

arXiv is not scored for correctness at all, for the reason Chapter 14
gives in `ch14_team_run.py`: "recent" on arXiv changes every day, so
there is no stable right answer and no reader could reproduce a score
on it. It is here because it makes the model choose a tool.

    py -X utf8 ch15_report.py
"""
import glob
import argparse
import json
import os
import re

from ch14_score import score

OUT = os.path.join("outputs", "ch15")
# 30000 * 0.0002057 * 11838.92, worked out by ch06_tools.calculate.
ARITHMETIC = "73057.97532"
ARITHMETIC_OK = re.compile(r"73[,\s]?057\.9(7|8)")


def score_any(key, answer):
    """One verdict shape for every question, scored or not."""
    if key in ("qualify", "firstgoal", "twopart"):
        return score(key, answer)
    if key == "arithmetic":
        hit = bool(ARITHMETIC_OK.search(answer))
        return {"question": key, "facts_wanted": 1,
                "facts_found": [ARITHMETIC] if hit else [],
                "facts_missing": [] if hit else [ARITHMETIC],
                "contradictions": [], "right": hit, "no_answer": False,
                "coverage": None}
    return {"question": key, "facts_wanted": 0, "facts_found": [],
            "facts_missing": [], "contradictions": [], "right": None,
            "no_answer": False, "coverage": None}


def load():
    """Every saved arm, newest files last, with its numbers added up."""
    rows = []
    for path in sorted(glob.glob(os.path.join(OUT, "bench_*.json"))):
        with open(path, encoding="utf-8") as handle:
            run = json.load(handle)
        steps = run["steps"]
        first = steps[0]["usage"] if steps else {}
        loaded = steps[0].get("loaded") if steps else None
        entry = loaded[0] if isinstance(loaded, list) and loaded else {}
        rows.append({
            "file": os.path.basename(path),
            "model": run["model"], "wire": run["wire"],
            "question": run["question_key"], "tag": run["tag"],
            "think": run.get("think"),
            "tools": run.get("tools", "easy"),
            "steps": len(steps),
            "prompt_tokens": sum(s["usage"]["prompt_tokens"]
                                 for s in steps),
            "output_tokens": sum(s["usage"]["output_tokens"]
                                 for s in steps),
            "model_seconds": sum(s["usage"]["seconds"] for s in steps),
            "wall_seconds": run["wall_seconds"],
            "load_seconds": first.get("load_seconds", 0),
            "prompt_per_second": first.get("prompt_per_second", 0),
            "write_per_second": first.get("write_per_second", 0),
            "calls": run["tool_calls_attempted"],
            "usable": run["tool_calls_usable"],
            "push_backs": sum(1 for s in steps if s["pushed_back"]),
            "prose_calls": sum(1 for s in steps
                               if s["prose_looks_like_a_call"]),
            "missing_arguments": [m for s in steps for c in s["calls"]
                                  for m in c.get("missing", [])],
            "wrong_types": [m for s in steps for c in s["calls"]
                            for m in c.get("wrong_type", [])],
            "size": entry.get("size"), "size_vram": entry.get("size_vram"),
            "context": entry.get("context"),
            "answer": run["answer"],
            "score": score_any(run["question_key"], run["answer"]),
        })
    return rows


def mib(value):
    return "-" if not value else f"{value / 1048576:.0f}"


def rate(row, field, places):
    """A dash where the wire reports nothing, rather than a zero.

    Ollama's own wire returns five durations with every reply. The
    OpenAI-compatible wire returns none, so `ch15_client.openai_usage`
    fills them with zeroes, and a zero printed in a speed column reads
    as a model that loaded instantly and wrote nothing.
    """
    value = row.get(field) or 0
    if not value:
        return "-"
    return f"{value:.{places}f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--question", default="",
                        help="one question key, e.g. arithmetic")
    parser.add_argument("--tools", default="",
                        choices=["", "easy", "hard"])
    args = parser.parse_args()
    rows = load()
    total = len(rows)
    if args.question:
        rows = [r for r in rows if r["question"] == args.question]
    if args.tools:
        rows = [r for r in rows if r["tools"] == args.tools]
    picked = ""
    if len(rows) != total:             # never a silent filter
        picked = (f", of which {len(rows)} shown: "
                  f"{args.question or 'every question'}, "
                  f"{args.tools or 'both tool sets'}")
    print(f"{total} saved arms in {OUT}{picked}\n")
    print("SPEED AND MEMORY (first call of each arm, cold)")
    print(f"{'model':30} {'q':11} {'set':5} {'r':3} {'load s':>7} "
          f"{'prompt t/s':>10} {'write t/s':>10} {'MiB':>7} "
          f"{'VRAM MiB':>9} {'ctx':>6}")
    for row in rows:
        print(f"{row['model']:30} {row['question']:11} "
              f"{row['tools']:5} {row['tag']:3} "
              f"{rate(row, 'load_seconds', 2):>7} "
              f"{rate(row, 'prompt_per_second', 1):>10} "
              f"{rate(row, 'write_per_second', 1):>10} "
              f"{mib(row['size']):>7} "
              f"{mib(row['size_vram']):>9} {str(row['context']):>6}")
    print("\nAGENT WORK (the whole run)")
    print(f"{'model':30} {'q':11} {'set':5} {'r':8} {'steps':>5} "
          f"{'calls':>5} {'usable':>6} {'prose':>5} {'push':>4} "
          f"{'prompt':>7} {'model s':>8} {'wall s':>7} {'facts':>6} "
          f"right")
    for row in rows:
        verdict = row["score"]
        facts = (f"{len(verdict['facts_found'])}/{verdict['facts_wanted']}"
                 if verdict["facts_wanted"] else "-")
        print(f"{row['model']:30} {row['question']:11} "
              f"{row['tools']:5} {row['tag']:8} "
              f"{row['steps']:5} {row['calls']:5} {row['usable']:6} "
              f"{row['prose_calls']:5} {row['push_backs']:4} "
              f"{row['prompt_tokens']:7} {row['model_seconds']:8.1f} "
              f"{row['wall_seconds']:7.1f} {facts:>6} "
              f"{verdict['right']}")
        if verdict["facts_missing"]:
            print(f"{'':44} missing: "
                  f"{', '.join(verdict['facts_missing'])}")
        if verdict["contradictions"]:
            print(f"{'':44} wrong:   "
                  f"{', '.join(verdict['contradictions'])}")
    print("\nTOOL CALLS BY MODEL AND TOOL SET: usable of attempted")
    print(f"{'model':30} {'easy':>9} {'hard':>9}   "
          f"which arguments the hard set left out")
    for model in sorted({r["model"] for r in rows}):
        cells, missed = [], []
        for which in ("easy", "hard"):
            arms = [r for r in rows if r["model"] == model
                    and r["tools"] == which]
            attempted = sum(r["calls"] for r in arms)
            usable = sum(r["usable"] for r in arms)
            cells.append(f"{usable}/{attempted}" if arms else "-")
        for row in rows:
            if row["model"] == model and row["tools"] == "hard":
                missed += row["missing_arguments"]
        counts = {}
        for name in missed:
            counts[name] = counts.get(name, 0) + 1
        order = sorted(counts.items(), key=lambda pair: -pair[1])
        print(f"{model:30} {cells[0]:>9} {cells[1]:>9}   "
              + ", ".join(f"{name} x{n}" for name, n in order))
    print("\nANSWERS, in full, so a verdict can be read rather than "
          "trusted")
    for row in rows:
        print(f"\n--- {row['file']}")
        print(" ".join(row["answer"].split())[:600])


if __name__ == "__main__":
    main()

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same two questions, three ways, timed.

Chapter 6's loop, the LangGraph graph and the Agno agent answer the
same questions with the same three tools, the same model, temperature
0, seed 42 and num_ctx 4096. For each one this script reports the
steps, the tokens the model read and wrote, the seconds Ollama spent
generating, and the wall clock.

Model seconds and wall clock are kept apart on purpose. The wall clock
also holds arXiv, and arXiv's own rule of one request
every three seconds (ch06_tools.py), so it says more about the network
than about the agent.

The model is unloaded before each agent's first run, so run 1 is a
cold start and runs 2 and 3 are not.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_compare.py
"""
import contextlib
import io
import json
import re
import sys
import time
import urllib.request
from datetime import date

TODAY = date(2026, 11, 13)
RUNS = 3
STEP = re.compile(r"step (\d+): read (\d+) tokens, wrote (\d+), ([\d.]+) s")
QUESTIONS = [
    ("arXiv", "Find two recent arXiv papers on language model agents in "
              "agent-based simulation. Give their titles, authors, and "
              "dates."),
    ("Arithmetic", "What is 30000 * 0.0002057 * 11838.92?"),
]


def unload(model="qwen3:4b-instruct"):
    """Drop the model from memory, so the next run starts cold."""
    request = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=json.dumps({"model": model, "keep_alive": 0}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120):
        pass
    time.sleep(2)


def hand_loop(question):
    import ch06_agent
    return ch06_agent.research(question, TODAY)


def langgraph(question):
    import ch13_langgraph_agent
    return ch13_langgraph_agent.research(question, TODAY)


def agno(question):
    import ch13_agno_agent
    return ch13_agno_agent.research(question, TODAY)


AGENTS = [("hand loop", hand_loop), ("LangGraph", langgraph),
          ("Agno", agno)]


def timed(run, question):
    """One run: its printed steps, its model seconds, its wall clock."""
    printed = io.StringIO()
    start = time.perf_counter()
    with contextlib.redirect_stdout(printed):
        answer = run(question)
    clock = time.perf_counter() - start
    steps = STEP.findall(printed.getvalue())
    return {"steps": len(steps),
            "read": sum(int(s[1]) for s in steps),
            "wrote": sum(int(s[2]) for s in steps),
            "model seconds": sum(float(s[3]) for s in steps),
            "wall clock": clock,
            "answer": (answer or "").strip()}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{RUNS} runs each, {TODAY:%B %d, %Y}. Run 1 of each agent "
          f"starts with the model unloaded.\n")
    answers = {}
    for title, question in QUESTIONS:
        print(f"===== {title} =====")
        print(f"{'agent':<11} {'run':>3} {'steps':>5} {'read':>6} "
              f"{'wrote':>6} {'model s':>8} {'wall s':>7}")
        for name, run in AGENTS:
            unload()
            for number in range(1, RUNS + 1):
                result = timed(run, question)
                print(f"{name:<11} {number:>3} {result['steps']:>5} "
                      f"{result['read']:>6} {result['wrote']:>6} "
                      f"{result['model seconds']:>8.1f} "
                      f"{result['wall clock']:>7.1f}")
                answers.setdefault((title, name), []).append(
                    result["answer"])
        print()
    print("===== did the three runs agree with each other? =====")
    for (title, name), given in answers.items():
        same = "yes" if len(set(given)) == 1 else "NO"
        print(f"{title:<12} {name:<11} {same}")
    print("\n===== the answers, first run of each =====")
    for (title, name), given in answers.items():
        print(f"\n--- {title}, {name} ---")
        print(given[0][:400].replace("\n", " "))
    unload()

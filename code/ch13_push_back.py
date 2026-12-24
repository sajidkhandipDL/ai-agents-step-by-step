# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Who still pushes back when the model answers from memory?

Chapter 6's loop refuses an answer that arrives before any tool has
run: it appends PUSH_BACK ("You have not used a tool yet...") and asks
again. The rule exists because Ollama ignores tool_choice, so there is
no way to make the model call a tool. Section 13.7.

This script puts four of the book's own questions to all three agents
and reports, for each, whether a tool was called and whether the loop
had to ask twice.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_push_back.py
"""
import contextlib
import io
import sys
from datetime import date

TODAY = date(2026, 11, 13)
QUESTIONS = [
    ("World Cup", "Who won the 2026 FIFA World Cup?"),
    ("Uzbekistan", "Who scored Uzbekistan's first goal at a FIFA "
                   "World Cup?"),
    ("arXiv", "Find two recent arXiv papers on language model agents "
              "in agent-based simulation. Give their titles, authors, "
              "and dates."),
    ("Arithmetic", "What is 30000 * 0.0002057 * 11838.92?"),
]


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


def watch(run, question):
    """Run one agent, keeping what it printed, and read it back."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        answer = run(question)
    log = printed.getvalue()
    return {"tool": "tool call:" in log,
            "pushed back": "answered without" in log,
            "steps": log.count("step "), "answer": (answer or "").strip(),
            "log": log}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Four questions, three agents, {TODAY:%B %d, %Y}\n")
    print(f"{'Question':<12} {'Agent':<11} {'Tool?':<6} "
          f"{'Asked twice?':<13} Steps")
    detail = []
    for title, question in QUESTIONS:
        for name, run in AGENTS:
            result = watch(run, question)
            print(f"{title:<12} {name:<11} "
                  f"{'yes' if result['tool'] else 'NO':<6} "
                  f"{'yes' if result['pushed back'] else 'no':<13} "
                  f"{result['steps']}")
            detail.append((title, name, result))
    # The two questions where a tool was called went the same way for all
    # three; what is worth printing in full is the two where none did.
    shown = {title for title, _, result in detail if not result["tool"]}
    print(f"\n\n===== what each run printed, for the questions where no "
          f"tool was called =====")
    for title, name, result in detail:
        if title not in shown:
            continue
        print(f"\n--- {title}, {name} ---")
        print(result["log"].rstrip())
        print("Answer:", result["answer"][:300].replace("\n", " "))

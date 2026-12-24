# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The chapter's question through CrewAI 1.15.41, with and without the
book's own retrieval.

Two agents and two tasks, sequential, on the question version 7 answers
in Section 14.4, with the same `qwen3:4b-instruct` behind both roles.

**Why there are two arms.** The first version of this file gave the
crew no tools, on the reasoning that CrewAI cannot reach this book's
MCP servers: it requires `mcp<2` against the book's 2.3.0, which
Section 14.8 measures. That reasoning conflated two different things.
CrewAI cannot use the book's MCP *servers*, which is true and
measured. It can call the book's retrieval *function* directly,
because `ch07_tools.search_passages` is ordinary Python and imports
cleanly in this environment. So a crew with the same retrieval the
book's own researchers use is possible, and a comparison without it
measures a model answering from memory rather than anything about
CrewAI.

    --tools     give the researcher ch07_tools.search_passages
    --repeats N how many times to run each arm (default 3)

Telemetry is off the way Section 14.8 measures it must be: the
variable set before the process starts, which this file does for
itself by re-launching once. Section 14.8's environment has to be
installed first.

    ..\\.venv-ch14\\Scripts\\python.exe -X utf8 ch14_crewai_team.py --tools
"""
import os
import subprocess
import sys
import time
import warnings

QUESTION = "Who scored Uzbekistan's first goal at a FIFA World Cup?"
MODEL = "ollama/qwen3:4b-instruct"
BASE = "http://127.0.0.1:11434"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "outputs", "ch14")

if os.environ.get("CREWAI_DISABLE_TELEMETRY") != "true":
    # Section 14.8: the variable is read when CrewAI's telemetry
    # module is first imported, so setting it here would be too late.
    os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
    raise SystemExit(subprocess.run(
        [sys.executable, "-X", "utf8", __file__] + sys.argv[1:],
        env=dict(os.environ)).returncode)

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ch14_score                                   # noqa: E402
from crewai import Agent, Crew, LLM, Process, Task  # noqa: E402
from crewai.tools import tool                       # noqa: E402

SEARCHES = []


@tool("search_passages")
def search_passages(query: str) -> str:
    """Search Wikipedia and return the paragraphs that match a query.

    This is Chapter 7's own tool, imported rather than rewritten, so
    the crew reads what this book's researchers read.
    """
    import ch07_tools
    SEARCHES.append(query)
    return ch07_tools.search_passages(query)


def keep(path):
    """Refuse to overwrite another run's output. See code/AGENTS.md."""
    try:
        return open(path, "x", encoding="utf-8")
    except FileExistsError:
        raise SystemExit(
            f"{os.path.basename(path)} already holds another run's "
            "output. Give this run a name of its own.") from None


def one(with_tools, repeat):
    SEARCHES.clear()
    llm = LLM(model=MODEL, base_url=BASE, temperature=0, seed=42,
              context_window_size=4096)
    researcher = Agent(
        role="researcher",
        goal="Find out the answer to one football question.",
        backstory="You answer in one or two sentences and name the "
                  "article you used.",
        tools=[search_passages] if with_tools else [],
        llm=llm, verbose=False, allow_delegation=False)
    writer = Agent(
        role="writer",
        goal="Write the final answer from the researcher's finding.",
        backstory="You answer in two or three sentences and add "
                  "nothing the finding does not say.",
        llm=llm, verbose=False, allow_delegation=False)
    find = Task(description=QUESTION,
                expected_output="One or two sentences.",
                agent=researcher)
    draft = Task(description=f"Answer this from the finding: {QUESTION}",
                 expected_output="Two or three sentences.",
                 agent=writer, context=[find])
    crew = Crew(agents=[researcher, writer], tasks=[find, draft],
                process=Process.sequential, verbose=False)
    arm = "tools" if with_tools else "no_tools"
    start = time.perf_counter()
    try:
        answer = str(crew.kickoff())
        failure = None
    except Exception as error:              # printed, never hidden
        answer, failure = "", f"{type(error).__name__}: {error}"
    seconds = time.perf_counter() - start
    usage = getattr(crew, "usage_metrics", None)
    score = ch14_score.score("firstgoal", answer)
    name = f"crewai_{arm}_r{repeat}.txt"
    with keep(os.path.join(OUT, name)) as saved:
        saved.write(f"arm: {arm}\nrepeat: {repeat}\n"
                    f"question: {QUESTION}\nmodel: {MODEL}\n"
                    f"tools given: "
                    f"{[t.name for t in (researcher.tools or [])]}\n"
                    f"searches the tool actually ran: {SEARCHES}\n"
                    f"seconds: {seconds:.0f}\nusage: {usage}\n"
                    f"facts: {score['facts_found']}\n"
                    f"right: {score['right']}\n\nanswer:\n{answer}\n")
        if failure:
            saved.write(f"\nfailed: {failure}\n")
    print(f"  {arm:8} r{repeat}: {seconds:5.0f}s  "
          f"searches {len(SEARCHES)}  "
          f"prompt {getattr(usage, 'prompt_tokens', '?'):<6} "
          f"calls {getattr(usage, 'successful_requests', '?'):<3} "
          f"facts {len(score['facts_found'])}/3  "
          f"{'RIGHT' if score['right'] else 'wrong'}"
          + (f"  FAILED: {failure}" if failure else ""), flush=True)
    return {"arm": arm, "repeat": repeat, "seconds": round(seconds),
            "searches": list(SEARCHES), "score": score,
            "printout": name,
            "prompt_tokens": getattr(usage, "prompt_tokens", None),
            "calls": getattr(usage, "successful_requests", None)}


if __name__ == "__main__":
    import json

    repeats = 3
    for i, arg in enumerate(sys.argv):
        if arg == "--repeats" and i + 1 < len(sys.argv):
            repeats = int(sys.argv[i + 1])
    arms = [True] if "--tools" in sys.argv else [False]
    if "--both" in sys.argv:
        arms = [False, True]
    print(f"question: {QUESTION}")
    print(f"model: {MODEL} at {BASE}, context_window_size=4096")
    rows = []
    for with_tools in arms:
        print(f"\n--- {'with' if with_tools else 'without'} the "
              f"book's search_passages ---")
        for repeat in range(1, repeats + 1):
            rows.append(one(with_tools, repeat))
    where = os.path.join(OUT, "crewai_runs.json")
    with open(where, "w", encoding="utf-8") as saved:
        json.dump(rows, saved, indent=1)
    print(f"\n{sum(1 for r in rows if r['score']['right'])} of "
          f"{len(rows)} runs right. Every number is in "
          f"{os.path.basename(where)}")

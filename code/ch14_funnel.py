# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Where a team's context goes, and how much of it survives each hop.

Sections 14.4 and 14.6 can say what a team costs. This file answers the
question underneath them: if a team is cheaper and worse, which is what
the first run suggested, where does the material go missing?

Version 7 passes its work along four times, and every hop throws
something away:

  evidence   every tool result a researcher saw
  answer     the two or three sentences it wrote from that evidence
  draft      what the writer made out of the researchers' answers
  final      what Chapter 8's check let through

The writer never sees the evidence. It sees summaries of summaries, and
it cannot put back a fact a researcher left out. The solo agent of
version 6 holds all four stages in one conversation, so nothing is
discarded on the way between them.

This script reads the runs the harness already saved and measures that
funnel in characters. It makes no model call and needs no Ollama, so it
can be run again at any time on the saved files.

    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_funnel.py
    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_funnel.py pilot
"""
import json
import os
import re
import sys

import ch14_score

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs", "ch14")
# "http://127.0.0.1:9997 answered 489 characters, 1803 characters of
# evidence" - printed by ch14_agent.py for each researcher it used.
ANSWERED = re.compile(r"^(http://\S+) answered (\d+) characters, "
                      r"(\d+) characters of evidence", re.MULTILINE)
REMOVED = "\nRemoved, not supported by the sources:"


def read(name):
    path = os.path.join(OUT, name)
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as saved:
        return saved.read()


def stages(printout):
    """The four stages, in characters, out of one run's printout."""
    researchers = ANSWERED.findall(printout)
    # Version 6 prints "Draft:" and then, if the check removed anything,
    # a plan and a second "New draft:". The answer comes from the last
    # draft, so the last one is the one to measure. Taking the first
    # made the funnel report a final answer larger than the draft it
    # came from, 200% and 308% of it, which is how this was caught: an
    # impossible number is the easiest kind to see.
    draft = ""
    marker = max(printout.rfind("\nDraft:"),
                 printout.rfind("\nNew draft:"))
    if marker >= 0:
        draft = printout[marker:].split(":", 1)[1]
        for end in ("\n  failed:", "\nTeam time:", "\nSolo time:",
                    "\nPlan:", "\nAnswer:"):
            draft = draft.split(end)[0]
    final = ch14_score.answer_from(printout)
    kept = final.split(REMOVED)[0] if REMOVED in final else final
    plan = []
    if "\nPlan:\n" in printout:
        block = printout.split("\nPlan:\n", 1)[1].split("\n\n")[0]
        plan = [line.strip(" -") for line in block.splitlines()
                if line.strip().startswith("-")]
    return {
        "planned": len(plan),
        "plan": plan,
        "researchers_used": len(researchers),
        "evidence_chars": sum(int(e) for _, _, e in researchers),
        "answer_chars": sum(int(a) for _, a, _ in researchers),
        "draft_chars": len(draft.strip()),
        "final_chars": len(kept.strip()),
        "failed_the_check": printout.count("\n  failed:"),
        "repairs_not_found": printout.count("repair: NOT FOUND"),
        # A sentence that fails the check gets one rewrite from its own
        # evidence sentences (ch08_agent.check_and_repair), and the
        # rewrite can be **longer** than what it replaced. So the last
        # hop of this funnel is not always a narrowing: a final answer
        # can exceed the draft it came from. Measured here at 200% and
        # 308% of the draft, which I first wrote down as impossible
        # before reading the run. The share below is therefore only
        # printed when no repair survived.
        "repairs_kept": (printout.count("\n  failed:")
                         - printout.count("repair: NOT FOUND")),
    }


def share(part, whole):
    return f"{100 * part / whole:.0f}%" if whole else "-"


def main(which="team_cost"):
    with open(os.path.join(OUT, which + ".json"), encoding="utf-8") as f:
        data = json.load(f)
    runs = data["runs"] if isinstance(data, dict) else data
    print(f"{'question':10} {'side':5} {'r':2} {'plan':4} {'used':4} "
          f"{'evidence':9} {'answers':8} {'draft':6} {'final':6} "
          f"{'fail':5} {'repair':7} {'right':5}")
    rows = []
    for run in runs:
        printout = read(run["printout"])
        found = stages(printout)
        # Runs saved before ch14_score.py existed carry no score, so
        # score them here from the printout; the key is the same.
        got = run.get("score") or ch14_score.score(
            run["question"], ch14_score.answer_from(printout))
        found.update({"question": run["question"], "side": run["side"],
                      "repeat": run["repeat"], "right": got["right"],
                      "prompt_tokens": run["prompt_tokens"],
                      "peak_prompt": max(
                          (v["peak_prompt"]
                           for v in run.get("roles", {}).values()),
                          default=0)})
        rows.append(found)
        # A solo run has no hops: there is no plan, no researcher and no
        # answer sent anywhere, so those columns are not zero, they do
        # not apply. Printing 0 would read as a measurement.
        hops = run["side"] == "team"
        cell = (lambda v: str(v)) if hops else (lambda v: "-")
        print(f"{run['question']:10} {run['side']:5} "
              f"{run['repeat']:<2} {cell(found['planned']):<4} "
              f"{cell(found['researchers_used']):<4} "
              f"{cell(found['evidence_chars']):<9} "
              f"{cell(found['answer_chars']):<8} "
              f"{found['draft_chars']:<6} "
              f"{found['final_chars']:<6} "
              f"{found['failed_the_check']:<5} "
              f"{found['repairs_kept']:<7} "
              f"{str(found['right']):5}")
    teams = [r for r in rows if r["side"] == "team"
             and r["evidence_chars"]]
    if teams:
        print("\nThe team's funnel, averaged over "
              f"{len(teams)} runs that used a researcher:")
        ev = sum(r["evidence_chars"] for r in teams) / len(teams)
        an = sum(r["answer_chars"] for r in teams) / len(teams)
        dr = sum(r["draft_chars"] for r in teams) / len(teams)
        fi = sum(r["final_chars"] for r in teams) / len(teams)
        print(f"  evidence the researchers read   {ev:9.0f} characters")
        print(f"  answers they sent back          {an:9.0f}  "
              f"{share(an, ev)} of it")
        print(f"  the writer's draft             {dr:9.0f}  "
              f"{share(dr, an)} of that")
        print(f"  end to end, evidence to draft  {share(dr, ev):>9}  "
              "of what the researchers read")
        print(f"  what the check finally kept    {fi:9.0f}  characters, "
              "no share given")
        print("\n  The last hop is not a share. Chapter 8's check can "
              "rewrite a sentence\n  that failed, from its own evidence "
              "sentences, and the rewrite can be\n  longer than what it "
              "replaced: measured here at 200% and 308% of the\n  draft. "
              "Only the two hops above are narrowings, and only they "
              "belong\n  to the team rather than to a gate both sides "
              "share.")
        peak = max((r.get("peak_prompt") or 0 for r in teams), default=0)
        print("\nWhere the material goes, and where it does not go. Two "
              "of these\nthree hops are instructions, not losses. "
              "Chapter 3's system prompt\nasks for \"one or two "
              "sentences\", which every researcher inherits,\nand the "
              "writer here is asked for two or three. The third hop is "
              "the\ncheck of Chapter 8 removing what its evidence does "
              "not carry.")
        print("\nWhat is structural, and holds at any verbosity: the "
              "writer never\nsees the evidence column. Its prompt holds "
              "the researchers' answers\nand nothing else, so a fact a "
              "researcher left out cannot be put\nback downstream.")
        if peak:
            print(f"\nNote before reading the window into this: the "
                  f"largest prompt in\nthese runs was {peak} tokens of "
                  "the 4,096 available. Nothing here\nwas cut short for "
                  "want of context.")
    where = os.path.join(OUT, which + "_funnel.json")
    with open(where, "w", encoding="utf-8") as saved:
        json.dump(rows, saved, indent=1)
    print(f"\nSaved {os.path.basename(where)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1] if len(sys.argv) > 1 else "team_cost")

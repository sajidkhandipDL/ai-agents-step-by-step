# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Does a team lose its evidence, or was it told to be brief?

Section 14.5 measured the team's funnel and found 8 percent of the
evidence the researchers read surviving into the writer's draft. Read
as an architecture result, that says passing work between agents throws
it away. The audit said it was more likely the prompts: Chapter 3 asks
every researcher for "one or two sentences", version 7 asks its writer
for "two or three", and nothing in the path was short of context.

This file settles it. Four arms, the same questions in the same order,
the same model, temperature, seed and window, the only difference being
which of those two sentences is relaxed:

  as shipped      both as the book prints them
  long findings   the researchers may write at length
  long draft      the writer may write at length
  both long       neither one is held short

If evidence survival moves sharply, the funnel was measuring this
book's own instructions and the chapter says so. If it barely moves,
the loss is in the hops themselves and the architecture owns it.

Only the team runs here. A single agent has no hops: its evidence, its
reasoning and its answer are one conversation, so there is no survival
to measure, and ch14_team_run.py already has its cost.

The researchers are restarted for each arm, because the dial travels as
an environment variable and they are separate processes. Section 14.6
learned twice over what happens when a setting does not reach that far.

Takes the heavy compute lock, like every model run in this chapter.

    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_brevity_run.py
    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_brevity_run.py 3
"""
import json
import os
import subprocess
import sys
import time

import ch14_brevity
import ch14_funnel
import ch14_meter
import ch14_score
import ch14_team_run as harness

# The two multi-part questions. The one-part question is left out on
# purpose: there is nothing for a plan to divide, and across the six
# runs of Section 14.4 the team answered it with nothing at all, so it
# measures a planner that found no work rather than a funnel.
ASKED = ["qualify", "twopart"]
ARMS = [("as shipped", {}),
        ("long findings", {"CH14_LONG_FINDINGS": "1"}),
        ("long draft", {"CH14_LONG_DRAFT": "1"}),
        ("both long", {"CH14_LONG_FINDINGS": "1",
                       "CH14_LONG_DRAFT": "1"})]
OUT = harness.OUT
# Every file a run writes carries this. The sensitivity mode and the
# arms both wrote brevity_shipped_firstgoal_r1.txt, so the arms
# overwrote the sensitivity run's team printouts and sensitivity.json
# was left pointing at a different run than the one it scored. The
# window sweep lost a run to the same mistake. A mode that writes
# files gets a name of its own.
TAG = ""


def peaks(name):
    """The largest prompt each role sent to the chat model in one run.

    Chat calls only. The embedding model of Chapter 7 answers on
    /api/embed, carries no options object and has a context of its own,
    and pooling the two once put a 4,107-token embedding prompt in a
    column headed "of 4,096". Section 14.6 has that story.
    """
    path = os.path.join(OUT, "meter", name + ".jsonl")
    found = {}
    if not os.path.exists(path):
        return found
    for call in ch14_meter.read(path):
        if not call["path"].endswith("/api/chat"):
            continue
        role = call["role"]
        found[role] = max(found.get(role, 0),
                          call.get("prompt_tokens", 0))
    return found


def one(arm, flags, key, question, repeat, side="team"):
    """One run under one arm, its printout and meter log kept."""
    name = f"brevity_{flags_slug(flags)}_{key}_r{repeat}{TAG}"
    if side != "team":
        name += "_" + side
    log = ch14_meter.rotate(os.path.join(OUT, "meter", name + ".jsonl"))
    cold = harness.unload()
    environment = dict(os.environ, **flags)
    command = [harness.PYTHON, "-X", "utf8", "ch14_agent.py", "--meter"]
    if side == "solo":
        command.append("--solo")
    command.append(question)
    start = time.perf_counter()
    done = subprocess.run(
        command, cwd=harness.HERE, env=environment,
        capture_output=True, text=True, encoding="utf-8",
        errors="replace")
    seconds = time.perf_counter() - start
    printout = done.stdout or ""
    # harness.keep refuses to overwrite another run's output, per
    # code/AGENTS.md. A run that cannot write its printout stops.
    with harness.keep(os.path.join(OUT, name + ".txt")) as saved:
        saved.write(printout)
        if done.returncode:
            saved.write(f"\n[exit {done.returncode}]\n")
            saved.write(done.stderr or "")
    totals = ch14_meter.totals(ch14_meter.read(log))
    stages = ch14_funnel.stages(printout)
    role_peaks = peaks(name)
    score = ch14_score.score(key, ch14_score.answer_from(printout))
    row = {"arm": arm, "question": key, "repeat": repeat, "side": side,
           "flags": flags, "started_cold": cold, "exit": done.returncode,
           "wall_clock_seconds": round(seconds, 1),
           "prompt_tokens": totals["prompt_tokens"],
           "calls": totals["calls"], "peaks": role_peaks,
           "peak_prompt": max(role_peaks.values(), default=0),
           "score": score, "printout": name + ".txt"}
    row.update({k: stages[k] for k in (
        "planned", "researchers_used", "evidence_chars", "answer_chars",
        "draft_chars", "final_chars", "failed_the_check",
        "repairs_kept")})
    verdict = ("right" if score["right"] else
               "no answer" if score["no_answer"] else "wrong")
    print(f"  {arm:14} {side:5} {key:9} r{repeat}: evidence "
          f"{row['evidence_chars']:<6} answers {row['answer_chars']:<5} "
          f"draft {row['draft_chars']:<5} peak {row['peak_prompt']:<5} "
          f"{verdict}"
          + ("  OVER THE WINDOW" if row["peak_prompt"] >= 4096 else "")
          + ("" if cold["cold"] else "  NOT COLD, excluded")
          + ("" if not done.returncode else "  CRASHED, excluded"),
          flush=True)
    return row


def flags_slug(flags):
    return ("f" if "CH14_LONG_FINDINGS" in flags else "") + \
           ("d" if "CH14_LONG_DRAFT" in flags else "") or "shipped"


def share(part, whole):
    return f"{100 * part / whole:.0f}%" if whole else "-"


def report(rows):
    usable = [r for r in rows if not r["exit"]
              and r["started_cold"]["cold"] and r["evidence_chars"]]
    print("\n" + "=" * 72)
    print(f"{len(usable)} of {len(rows)} runs answered with a "
          "researcher's evidence behind them.")
    print("\nEvery number below is the team's, averaged over the runs in "
          "that cell.\nThe only difference between the arms is which "
          "length sentence was relaxed.")
    print(f"\n{'arm':14} {'n':2} {'evidence':9} {'answers':16} "
          f"{'draft':16} {'survived':9} {'peak':6} {'right':6}")
    for arm, flags in ARMS:
        here = [r for r in usable if r["arm"] == arm]
        if not here:
            print(f"{arm:14} {'0':2}  no usable run")
            continue
        n = len(here)
        ev = sum(r["evidence_chars"] for r in here) / n
        an = sum(r["answer_chars"] for r in here) / n
        dr = sum(r["draft_chars"] for r in here) / n
        peak = max(r["peak_prompt"] for r in here)
        right = sum(1 for r in here if r["score"]["right"])
        print(f"{arm:14} {n:<2} {ev:<9.0f} "
              f"{f'{an:.0f} ({share(an, ev)} of it)':16} "
              f"{f'{dr:.0f} ({share(dr, an)} of that)':16} "
              f"{share(dr, ev):>9} {peak:<6} {f'{right}/{n}':6}")
    print("\n  evidence   characters of tool results the researchers saw")
    print("  answers    what they sent back, as a share of that")
    print("  draft      what the writer wrote, as a share of the answers")
    print("  survived   evidence to draft, end to end")
    print("  peak       largest single chat prompt in the arm, of 4,096")
    base = [r for r in usable if r["arm"] == "as shipped"]
    both = [r for r in usable if r["arm"] == "both long"]
    if base and both:
        was = (sum(r["draft_chars"] for r in base)
               / max(sum(r["evidence_chars"] for r in base), 1))
        now = (sum(r["draft_chars"] for r in both)
               / max(sum(r["evidence_chars"] for r in both), 1))
        print(f"\nEnd to end, evidence into draft: {100 * was:.0f}% as "
              f"the book ships the prompts,\n{100 * now:.0f}% with both "
              "length sentences relaxed. Everything else about the two "
              "arms\nis the same file, the same tools and the same "
              "question.")
        print("\nWhat no arm can change: the writer never sees the "
              "evidence column. A fact a\nresearcher left out cannot be "
              "put back downstream, whatever either prompt says.")
    # The filename carries which questions were asked. Running the
    # arms on the one-part question overwrote the multi-part batch's
    # file, which held 16 rows; the printouts survived and the JSON
    # did not. Fourth time a filename collision has cost this chapter
    # something, so the name says what is in it.
    asked = "-".join(sorted({r["question"] for r in rows})) or "none"
    where = os.path.join(OUT, f"brevity_arms_{asked}.json")
    with open(where, "w", encoding="utf-8") as saved:
        json.dump(rows, saved, indent=1)
    print(f"\nEvery number above is in {os.path.basename(where)}")


def sensitivity(repeats=2):
    """Can this harness register a right answer at all?

    Sixteen runs of the four arms produced no right answer. That is
    consistent with two different worlds, and the sixteen runs cannot
    tell them apart: either more evidence genuinely does not make this
    model's answers right, which is the finding, or these questions are
    beyond qwen3:4b-instruct however it is configured, in which case
    every comparison in Section 14.5 is insensitive rather than
    negative and the section has to say so.

    A floor effect is not disproved by arguing about it. It is
    disproved by a question the model does get right, scored by the
    same code, through the same harness: same cold start, same meter
    proxy on port 11435, same ch14_score.score over the same saved
    printout. This runs the one-part question for that, on both sides.

    The two dials do not reach a single agent, by the way, and that is
    worth knowing before reading the table: only ch14_researcher.py
    applies the findings clause, and only version 7's writer reads the
    draft clause. A solo run is therefore the same run in all four
    arms, so one cell is enough for it.
    """
    print("\nSensitivity: can the harness score a right answer?")
    rows = []
    started = harness.start_researchers(suffix="_bsens")
    try:
        harness.wait_for_cards(started)
        for repeat in range(1, repeats + 1):
            for side in ("solo", "team"):      # the order is fixed
                rows.append(one("as shipped", {}, "firstgoal",
                                dict(harness.QUESTIONS)["firstgoal"],
                                repeat, side=side))
    finally:
        harness.stop_researchers(started)
    print(f"\n{'question':10} {'architecture':13} {'facts':6} "
          f"{'correct':8}")
    for row in rows:
        score = row["score"]
        facts = f"{len(score['facts_found'])}/{score['facts_wanted']}"
        print(f"{row['question']:10} {row['side']:13} {facts:6} "
              f"{'yes' if score['right'] else 'no':8}")
    right = [r for r in rows if r["score"]["right"]]
    if right:
        print(f"\n{len(right)} of {len(rows)} runs scored correct, so "
              "the harness registers a right\nanswer when one occurs. "
              "The zeros in the four arms are about the answers,\nnot "
              "about the instrument.")
    else:
        print("\nNo run scored correct. Until that changes, nothing in "
              "Section 14.5 can be\nread as a negative result: an "
              "instrument that has never registered a win\ncannot be "
              "used to report the absence of one.")
    where = os.path.join(OUT, "sensitivity.json")
    with open(where, "w", encoding="utf-8") as saved:
        json.dump(rows, saved, indent=1)
    print(f"\nEvery number above is in {os.path.basename(where)}")
    return rows


def main(repeats=2, asked=None):
    """The four arms. `asked` overrides which questions are put.

    The first batch used the two multi-part questions, and re-scoring
    every saved run afterwards showed why that was not enough:
    `qualify` has never been answered correctly by anything in this
    chapter, under any configuration, so a lever that changed nothing
    about correctness there changed nothing that could have changed.
    The one-part question is the only one where a right answer is
    established as reliably attainable - the single agent gets it right
    6 times out of 6 - so the proxy-metric finding has to be asked
    there as well, where an improvement had somewhere to go.
    """
    asked = asked or ASKED
    os.makedirs(os.path.join(OUT, "meter"), exist_ok=True)
    print("Server settings: " + ", ".join(
        f"{k}={v}" for k, v in harness.server_settings().items()))
    print("Researcher prompt, as shipped: " + ch14_brevity.SHORT_FINDING
          + " -> " + ch14_brevity.LONG_FINDING)
    print("Writer prompt, as shipped:     "
          + ch14_brevity.SHORT_DRAFT.strip() + " -> "
          + ch14_brevity.LONG_DRAFT.strip())
    ch14_meter.start(os.path.join(OUT, "meter", "unused.jsonl"))
    rows = []
    for arm, flags in ARMS:                       # the order is fixed
        environment = dict(os.environ, **flags)
        started = harness.start_researchers(
            env=environment, suffix=f"_b{flags_slug(flags)}")
        try:
            print(f"\n--- {arm}: researchers restarted with "
                  f"{flags or 'the prompts as printed'} ---")
            harness.wait_for_cards(started)
            for repeat in range(1, repeats + 1):
                for key in asked:
                    question = dict(harness.QUESTIONS)[key]
                    rows.append(one(arm, flags, key, question, repeat))
        finally:
            harness.stop_researchers(started)
    report(rows)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    numbers = [a for a in sys.argv[1:] if not a.startswith("--")]
    repeats = int(numbers[0]) if numbers else 2
    if "--sensitivity" in sys.argv:
        TAG = "_sens"
        ch14_meter.start(os.path.join(OUT, "meter", "unused.jsonl"))
        sensitivity(repeats)
    else:
        named = [a[2:] for a in sys.argv[1:] if a.startswith("--")
                 and a[2:] in dict(harness.QUESTIONS)]
        main(repeats, named or None)

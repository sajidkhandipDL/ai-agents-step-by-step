# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Where the 4,096-token window starts to bind, if it ever does.

Section 14.6 nearly claimed that the context window is what separates a
team from one agent. The chapter's own numbers said otherwise: the
largest prompt in the first runs was 1,426 tokens of the 4,096
available, so nothing was short of room and the window explained
nothing. The claim was dropped. This file replaces it with the
measurement it should have had.

The question stays the same and the evidence grows. Chapter 7's
search_passages hands back `PASSAGES` paragraphs out of `ARTICLES`
articles read in full, and `PASSAGES` is 4. Raising it makes every tool
result longer without touching the question, the model, the temperature,
the seed or the window, so the agent's conversation grows for one reason
only.

For each setting this file records, for one agent and for the team: the
largest prompt either of them sent, whether any prompt passed 4,096, and
whether the answer was still right against the key in ch14_score.py.

Three outcomes, and the chapter prints whichever happens:

  * one agent's prompt reaches the window and its answers start to fail,
    while the team's researchers, each holding a narrower conversation,
    keep answering. That is the original claim, earned.
  * both fail at the same point, which says the window is not what
    separates them.
  * one agent never overflows at all. That is the strongest form of what
    this chapter actually found: the limit you were told to design
    around never arrives, and your prompts decide everything.

Run ch14_overflow.py first. This sweep cannot be read without knowing
what Ollama does at the boundary.

Takes the heavy compute lock, like every model run in this chapter.

    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_window.py
"""
import json
import os
import subprocess
import sys
import time

import ch14_meter
import ch14_score
import ch14_team_run as harness

PASSAGE_COUNTS = [4, 8, 12, 16, 24]
QUESTION = "qualify"          # the two-part one, so the team has work
OUT = harness.OUT


def one(side, passages, repeat):
    """One run with search_passages handing back `passages` paragraphs.

    The setting travels as an environment variable because the agent and
    the researchers are separate processes. ch07_tools.py reads it at
    import; nothing in Chapters 1 to 13 is changed.
    """
    name = f"window_{passages}_{side}_r{repeat}"
    log = ch14_meter.rotate(os.path.join(OUT, "meter", name + ".jsonl"))
    cold = harness.unload()
    environment = dict(os.environ, CH14_PASSAGES=str(passages))
    command = [harness.PYTHON, "-X", "utf8", "ch14_agent.py", "--meter"]
    if side == "solo":
        command.append("--solo")
    command.append(dict(harness.QUESTIONS)[QUESTION])
    start = time.perf_counter()
    done = subprocess.run(command, cwd=harness.HERE, env=environment,
                          capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    seconds = time.perf_counter() - start
    # harness.keep refuses to overwrite another run's output, per
    # code/AGENTS.md. A run that cannot write its printout stops.
    with harness.keep(os.path.join(OUT, name + ".txt")) as saved:
        saved.write(done.stdout or "")
        if done.returncode:
            saved.write(f"\n[exit {done.returncode}]\n")
            saved.write(done.stderr or "")
    totals = ch14_meter.totals(ch14_meter.read(log))
    answer = ch14_score.answer_from(done.stdout or "")
    peak = max((v["peak_prompt"] for v in totals["roles"].values()),
               default=0)
    row = {"passages": passages, "side": side, "repeat": repeat,
           "peak_prompt": peak, "over_window": peak >= 4096,
           "prompt_tokens": totals["prompt_tokens"],
           "calls": totals["calls"],
           "wall_clock_seconds": round(seconds, 1),
           "started_cold": cold, "exit": done.returncode,
           "score": ch14_score.score(QUESTION, answer),
           "printout": name + ".txt"}
    verdict = ("right" if row["score"]["right"] else
               "no answer" if row["score"]["no_answer"] else "wrong")
    print(f"  passages {passages:<3} {side:4} r{repeat}: peak prompt "
          f"{peak:<5} of 4096, {totals['prompt_tokens']:<6} total, "
          f"{verdict}"
          + ("  OVER THE WINDOW" if row["over_window"] else "")
          + ("" if cold["cold"] else "  NOT COLD, excluded")
          + ("" if not done.returncode else "  CRASHED, excluded"),
          flush=True)
    return row


def main(repeats=2):
    os.makedirs(os.path.join(OUT, "meter"), exist_ok=True)
    print("Server settings: " + ", ".join(
        f"{k}={v}" for k, v in harness.server_settings().items()))
    ch14_meter.start(os.path.join(OUT, "meter", "unused.jsonl"))
    print(f"\n{QUESTION}: {dict(harness.QUESTIONS)[QUESTION]}")
    rows = []
    # The researchers are restarted for every setting, because each one
    # starts its own MCP server and the passage count has to reach that
    # server. Starting them once, before the sweep, gave the single
    # agent the larger evidence and left the team on Chapter 7's four.
    for passages in PASSAGE_COUNTS:
        environment = dict(os.environ, CH14_PASSAGES=str(passages))
        started = harness.start_researchers(env=environment,
                                            suffix=f"_p{passages}")
        try:
            print(f"\n--- {passages} passages a search: researchers "
                  f"restarted with the setting ---")
            harness.wait_for_cards(started)
            for repeat in range(1, repeats + 1):
                for side in ("solo", "team"):   # the order is fixed
                    rows.append(one(side, passages, repeat))
        finally:
            harness.stop_researchers(started)
    report(rows)
    where = os.path.join(OUT, "window_sweep.json")
    with open(where, "w", encoding="utf-8") as saved:
        json.dump(rows, saved, indent=1)
    print(f"\nEvery number above is in {os.path.basename(where)}")


def chat_peak(name):
    """The largest prompt sent to the **chat** model in one run.

    Only `/api/chat` carries this book's options object, so only those
    requests are subject to `num_ctx` 4096. The embedding model of
    Chapter 7 is a different model on `/api/embed` with a context of its
    own, and the meter records no options for it at all.

    Pooling the two was a real error and nearly a printed one: at eight
    passages a search the largest request in the solo run was 4,107
    tokens, which crossed 4,096 and was flagged "OVER THE WINDOW". It
    was an embedding call. Every one of that run's 28 requests returned
    200, so nothing had been refused and nothing was near the chat
    window. Section 14.6 would have reported the single agent
    overflowing where it had not.
    """
    path = os.path.join(OUT, "meter", name + ".jsonl")
    if not os.path.exists(path):
        return 0, 0
    chat = [c for c in ch14_meter.read(path)
            if c["path"].endswith("/api/chat")]
    return (max((c.get("prompt_tokens", 0) for c in chat), default=0),
            len(chat))


def overflowed(row):
    """Did this run die because a request did not fit the window?

    ch14_overflow.py established what Ollama 0.40.16 does when a prompt
    is too long: it refuses with HTTP 400 and the message "request (N
    tokens) exceeds the available context size (4096 tokens)". It does
    not truncate and it does not quietly answer from what fitted. So a
    run that hits the window does not come back with a worse answer; it
    comes back with no answer and a traceback. That makes a crash here
    the measurement rather than a lost row.
    """
    path = os.path.join(OUT, row["printout"])
    if not row["exit"] or not os.path.exists(path):
        return False
    with open(path, encoding="utf-8") as saved:
        return "exceeds the available context size" in saved.read()


def report(rows):
    for row in rows:
        row["hit_the_window"] = overflowed(row)
        # Recomputed from the saved log, chat calls only. The live line
        # printed during the run pooled the embedding model with the
        # chat model; this is the number the section uses.
        name = row["printout"][:-4]
        row["peak_prompt"], row["chat_calls"] = chat_peak(name)
        row["over_window"] = row["peak_prompt"] >= 4096
    usable = [r for r in rows if not r["exit"]
              and r["started_cold"]["cold"]]
    hit = [r for r in rows if r["hit_the_window"]]
    print("\n" + "=" * 72)
    print(f"{len(usable)} of {len(rows)} runs answered. Peak prompt is "
          "the largest single request\nany role in that run sent, "
          "against the 4,096-token window.")
    if hit:
        print(f"\n{len(hit)} run(s) were refused by Ollama for exceeding "
              "the window, which is\nwhat overflow looks like here: "
              "HTTP 400, no answer, not a truncated one.")
        for r in sorted(hit, key=lambda r: (r["passages"], r["side"])):
            print(f"   {r['passages']:>3} passages, {r['side']:4} "
                  f"r{r['repeat']}: refused")
    print(f"\n{'passages':9} {'side':5} {'peak prompt':>12} "
          f"{'over 4096':>10} {'right':>6}")
    for passages in PASSAGE_COUNTS:
        for side in ("solo", "team"):
            here = [r for r in usable if r["passages"] == passages
                    and r["side"] == side]
            if not here:
                continue
            peaks = sorted(r["peak_prompt"] for r in here)
            right = sum(1 for r in here if r["score"]["right"])
            print(f"{passages:<9} {side:5} "
                  f"{f'{peaks[0]}-{peaks[-1]}':>12} "
                  f"{str(any(r['over_window'] for r in here)):>10} "
                  f"{f'{right}/{len(here)}':>6}")
    reached = [r for r in rows if r["over_window"] or r["hit_the_window"]]
    if not reached:
        top = max(usable, key=lambda r: r["peak_prompt"], default=None)
        biggest = top["peak_prompt"] if top else 0
        where = top["passages"] if top else 0
        most = max(PASSAGE_COUNTS)
        print(f"\nNo run reached the window. The largest chat prompt in "
              f"the whole sweep was\n{biggest} tokens of 4,096, by the "
              f"{top['side'] if top else '?'} agent at {where} passages "
              f"a search.\nThe sweep went to {most} passages, "
              f"{most // 4} times what Chapter 7 hands back\nby "
              "default. On this hardware, with these questions, the "
              "context limit\nnever arrives.")
    else:
        first = min(r["passages"] for r in reached)
        sides = sorted({r["side"] for r in reached
                        if r["passages"] == first})
        print(f"\nThe window is first reached at {first} passages a "
              f"search, by: {', '.join(sides)}.")
        for side in ("solo", "team"):
            mine = [r["passages"] for r in reached if r["side"] == side]
            print(f"   {side:4}: "
                  + (f"first at {min(mine)} passages" if mine
                     else "never reached it in this sweep"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)

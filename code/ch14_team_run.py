# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Run one agent and the team on the same questions, and count everything.

This is the instrument behind Sections 14.4 to 14.6. It exists because of
what Chapter 13 measured: a request whose bytes never change can get a
different reply depending on what the server was asked just before it,
with temperature 0 and seed 42 set. A team changes exactly that. So a
comparison that runs version 6 once and version 7 once would be measuring
the order of the requests as much as the architecture.

What this script holds still:

  * the order. Every repeat runs solo first, then the team. Never the
    reverse, and never interleaved.
  * the model's state at the start of each run. Both models are unloaded
    before every run, and the script waits until Ollama says it holds
    nothing, so each run begins from a cold load. A run that begins with
    a model still resident is recorded as such and not used.
  * the process. Each run is a fresh `ch14_agent.py`, so nothing carries
    over in memory from the run before it.
  * the question list, in the order given.

What it reports is the spread across repeats, not one number, and it
makes no claim of statistical significance: three repeats of three
questions cannot separate an architecture from this kind of noise.

What it records rather than controls, because these decide the answer and
a chapter that left them out would be printing a default as a property of
the hardware:

  * `OLLAMA_NUM_PARALLEL`, `OLLAMA_MAX_LOADED_MODELS` and
    `OLLAMA_MAX_QUEUE`, including when they are unset. Ollama's own FAQ
    gives the default of the first as 1, so two agents asking at once are
    served one after another unless somebody changes it.
  * what Ollama holds in memory during the run, sampled while it is in
    flight rather than before it, and whether both models were ever
    resident at the same time. Ollama's FAQ says Windows with Radeon
    GPUs defaults to one model maximum, and this PC is that platform.

The researchers are started here as child processes and stopped at the
end. The meter (ch14_meter.py) runs inside this process, and its log is
rotated so every run has a file of its own.

From code\\, with the book's environment (**Appendix C**):

  ..\\.venv\\Scripts\\python.exe -X utf8 ch14_team_run.py --repeats 3

Add --calibrate to measure the meter's own cost first, so the seconds
below are not a measurement of this file.
"""
import argparse
import ctypes
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

import ch14_meter
import ch14_score

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs", "ch14")
PYTHON = sys.executable
MODELS = ["qwen3:4b-instruct", "qwen3-embedding:0.6b"]
RESEARCHERS = [(9997, "researcher-1"), (9996, "researcher-2"),
               (9995, "researcher-3")]
SETTINGS = ["OLLAMA_NUM_PARALLEL", "OLLAMA_MAX_LOADED_MODELS",
            "OLLAMA_MAX_QUEUE", "OLLAMA_CONTEXT_LENGTH"]
# Scored against the answer key in ch14_score.py, `KEY`. The arXiv
# question of earlier chapters is deliberately not here: "recent" on
# arXiv changes every day, so it has no stable right answer and no
# reader could reproduce a score on it. It appears in the chapter where
# tokens and seconds are the measurement, not correctness.
QUESTIONS = [
    ("qualify", "When did Uzbekistan first qualify for a FIFA World Cup, "
                "and who were its group opponents?"),
    ("firstgoal", "Who scored Uzbekistan's first goal at a FIFA World "
                  "Cup?"),
    ("twopart", "Who won the 2026 FIFA World Cup, and who scored "
                "Uzbekistan's first goal in that tournament?"),
]


class Memory(threading.Thread):
    """What Ollama holds while a run is in flight, sampled every 1.5 s."""

    def __init__(self):
        super().__init__(daemon=True)
        self.stop = threading.Event()
        self.samples = []
        self.both_resident = False

    def run(self):
        while not self.stop.is_set():
            models = ps()
            if len(models) > 1:
                self.both_resident = True
            self.samples.append({
                "at": round(time.time(), 1),
                "models": [m.get("name") for m in models],
                "size": sum(m.get("size", 0) for m in models),
                "size_vram": sum(m.get("size_vram", 0) for m in models),
                "free_physical": free_physical()})
            self.stop.wait(1.5)

    def summary(self):
        if not self.samples:
            return {"samples": 0}
        return {
            "samples": len(self.samples),
            "peak_size_mib": round(
                max(s["size"] for s in self.samples) / 1048576),
            "peak_vram_mib": round(
                max(s["size_vram"] for s in self.samples) / 1048576),
            "least_free_physical_mib": round(
                min(s["free_physical"] for s in self.samples) / 1048576),
            "most_models_resident": max(
                len(s["models"]) for s in self.samples),
            "both_models_resident_at_once": self.both_resident}


class MemoryStatus(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def free_physical():
    """Bytes of physical memory Windows says are free."""
    status = MemoryStatus()
    status.dwLength = ctypes.sizeof(MemoryStatus)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.ullAvailPhys


def ps():
    """What Ollama says it currently holds, with sizes."""
    try:
        with urllib.request.urlopen(
                "http://127.0.0.1:11434/api/ps", timeout=10) as reply:
            return json.load(reply)["models"]
    except (urllib.error.URLError, OSError, ValueError, KeyError):
        return []


def unload(seconds=60):
    """Both models out, and wait until Ollama says it holds nothing.

    The first version of this function called `ollama stop` and returned
    at once, so a run could begin while the last one's model was still
    unloading, which is the very thing the cold load is meant to fix.
    """
    for model in MODELS:
        subprocess.run(["ollama", "stop", model], capture_output=True)
    deadline = time.time() + seconds
    while time.time() < deadline:
        held = [m.get("name") for m in ps()]
        if not held:
            return {"cold": True, "held": [], "waited": None}
        time.sleep(1.5)
    return {"cold": False, "held": [m.get("name") for m in ps()],
            "waited": seconds}


class Collision(Exception):
    """A run tried to write over another run's saved output."""


def keep(path):
    """Open a file for a run's output, refusing to overwrite one.

    `code/outputs/` holds real runs and `code/AGENTS.md` says they are
    never edited. A filename collision edits them by deletion, and
    this chapter met four of them. The worst destroyed the 16 rows of
    one batch's results file when a later batch wrote the same name;
    those rows came back only because the console printout had been
    saved separately, and the rebuild matching the original report is
    the only reason the numbers are trustworthy.

    So the mode is 'x'. A run that cannot write its output stops, and
    says which file and which run already holds the name, instead of
    replacing evidence and reporting success.
    """
    try:
        return open(path, "x", encoding="utf-8")
    except FileExistsError:
        raise Collision(
            f"{os.path.basename(path)} already exists and holds "
            "another run's output. Give this run a name of its own "
            "(question, side, variant, repeat) rather than replacing "
            "what is there; see code/AGENTS.md.") from None


def expected(folder, pattern, count):
    """Check a batch wrote as many files as it had arms.

    Sixteen arms that produce twelve files still total plausibly, so
    the count is checked rather than assumed.
    """
    found = sorted(f for f in os.listdir(folder)
                   if re.match(pattern, f))
    if len(found) != count:
        print(f"  WARNING: {len(found)} files match {pattern}, "
              f"expected {count}. Missing or overwritten: "
              f"{count - len(found)}", flush=True)
    return found


def server_settings():
    """The three variables that decide whether agents run at once."""
    found = {}
    for name in SETTINGS:
        value = os.environ.get(name)
        found[name] = value if value is not None else "unset"
    return found


def start_researchers(env=None, suffix=""):
    """One process per researcher, each with its model calls metered.

    `env` is passed through because a researcher's tools live in an MCP
    server it starts itself, and settings have to reach that far. The
    window sweep of Section 14.6 learned this the hard way twice: once
    because an MCP server inherits almost nothing from its parent, and
    once because these processes were started before the setting was
    applied, so the single agent saw the larger evidence and the team
    did not.
    """
    started = []
    for port, name in RESEARCHERS:
        log = open(os.path.join(OUT, f"{name}{suffix}_log.txt"), "w",
                   encoding="utf-8")
        process = subprocess.Popen(
            [PYTHON, "-X", "utf8", "ch14_researcher.py", str(port), name,
             "--meter"], cwd=HERE, stdout=log, stderr=subprocess.STDOUT,
            env=env)
        started.append((process, log, port, name))
    return started


def wait_for_cards(started, seconds=180):
    """Each researcher is ready when it serves its Agent Card."""
    deadline = time.time() + seconds
    waiting = [(port, name) for _, _, port, name in started]
    while waiting and time.time() < deadline:
        port, name = waiting[0]
        try:
            url = (f"http://127.0.0.1:{port}"
                   "/.well-known/agent-card.json")
            with urllib.request.urlopen(url, timeout=5) as reply:
                card = json.load(reply)
            print(f"  {name} on {port}: {card['name']}, skill "
                  f"{card['skills'][0]['id']}", flush=True)
            waiting.pop(0)
        except (urllib.error.URLError, OSError, ValueError):
            time.sleep(2)
    if waiting:
        raise SystemExit(f"researchers never answered: {waiting}")


def stop_researchers(started):
    for process, log, _, name in started:
        process.terminate()
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            process.kill()
        log.close()


def one_run(side, key, question, repeat, arm="cold"):
    """One fresh process, its own meter log, its printout kept.

    `arm` decides what the server has been asked before this run, which
    Chapter 13 measured to be part of the input. In the **cold** arm both
    models are unloaded first, so every run starts from nothing. In the
    **warm** arm nothing is unloaded, so each run begins with whatever
    the run before it left in the server. Holding only the cold
    condition would make zero variation between repeats a property of
    the condition rather than of the architectures, which is why both
    arms exist.
    """
    name = f"{key}_{side}_r{repeat}" + ("" if arm == "cold" else "_warm")
    log = ch14_meter.rotate(os.path.join(OUT, "meter", name + ".jsonl"))
    cold = (unload() if arm == "cold" else
            {"cold": False, "held": [m.get("name") for m in ps()],
             "waited": None})
    watcher = Memory()
    watcher.start()
    command = [PYTHON, "-X", "utf8", "ch14_agent.py", "--meter"]
    if side == "solo":
        command.append("--solo")
    command.append(question)
    start = time.perf_counter()
    done = subprocess.run(command, cwd=HERE, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    seconds = time.perf_counter() - start
    watcher.stop.set()
    watcher.join(timeout=5)
    printout = os.path.join(OUT, name + ".txt")
    # keep() refuses to overwrite another run's output, per
    # code/AGENTS.md. A run that cannot write its printout stops.
    with keep(printout) as saved:
        saved.write(done.stdout or "")
        if done.returncode:
            saved.write(f"\n[exit {done.returncode}]\n")
            saved.write(done.stderr or "")
    totals = ch14_meter.totals(ch14_meter.read(log))
    answer = ch14_score.answer_from(done.stdout or "")
    totals.update({"side": side, "question": key, "repeat": repeat,
                   "arm": arm,
                   "wall_clock_seconds": round(seconds, 1),
                   "started_cold": cold, "memory": watcher.summary(),
                   "server_settings": server_settings(),
                   "exit": done.returncode, "answer": answer,
                   "score": ch14_score.score(key, answer),
                   "printout": os.path.basename(printout)})
    # A cold-arm run that did not start cold is a broken run and is
    # excluded. A warm-arm run is meant not to be cold, so it is not.
    flag = ("" if cold["cold"] or arm == "warm"
            else "  NOT COLD, excluded")
    if done.returncode:
        flag = f"  CRASHED (exit {done.returncode}), excluded"
    peak = max((r["peak_prompt"] for r in totals["roles"].values()),
               default=0)
    got = totals["score"]
    verdict = ("right" if got["right"] else
               "no answer" if got["no_answer"] else "wrong")
    print(f"  {side:4} r{repeat}: {totals['calls']} calls, "
          f"{totals['prompt_tokens']} prompt tokens, "
          f"{totals['output_tokens']} written, peak prompt {peak}, "
          f"{totals['wall_clock_seconds']} s wall, "
          f"overlap {totals['overlap_seconds']} s, "
          f"{len(got['facts_found'])}/{got['facts_wanted']} facts, "
          f"{verdict}{flag}", flush=True)
    return totals


def calibrate(question):
    """What the meter itself costs, so the seconds mean something."""
    import ch03_client
    straight = "http://127.0.0.1:11434/api/chat"
    through = f"http://127.0.0.1:{ch14_meter.PORT}/calibration/api/chat"
    ch14_meter.rotate(os.path.join(OUT, "meter", "calibration.jsonl"))
    body = [{"role": "user", "content": question}]
    timings = {}
    for label, url in (("straight", straight), ("through_meter", through)):
        unload()
        ch03_client.OLLAMA_URL = url
        start = time.perf_counter()
        _, usage = ch03_client.chat(body)
        timings[label] = {
            "wall_seconds": round(time.perf_counter() - start, 3),
            "model_seconds": round(usage["seconds"], 3),
            "prompt_tokens": usage["prompt_tokens"],
            "output_tokens": usage["output_tokens"]}
    cost = (timings["through_meter"]["wall_seconds"]
            - timings["straight"]["wall_seconds"])
    timings["meter_cost_seconds"] = round(cost, 3)
    print("Calibration, one identical request each way:")
    for label in ("straight", "through_meter"):
        t = timings[label]
        print(f"  {label:14} {t['wall_seconds']:6.3f} s wall, "
              f"{t['model_seconds']:6.3f} s model, "
              f"{t['prompt_tokens']} prompt tokens, "
              f"{t['output_tokens']} written")
    print(f"  the meter's own cost: {cost:+.3f} s on this request")
    return timings


def spread(rows, field):
    """min to max across repeats, with the middle value."""
    values = sorted(row[field] for row in rows)
    if not values:
        return "-"
    if len(values) == 1:
        return str(values[0])
    middle = values[len(values) // 2]
    return f"{values[0]}-{values[-1]} (mid {middle})"


def report(results, arm="cold"):
    """One table per question: the spread, never a single number.

    Every cost column carries the completion count in the same row. A
    cost per question with no completion beside it is worse than no
    number: on these runs the cheapest column belonged to the side that
    answered nothing, and a benchmark that reports cost without
    completion will always prefer the system that does least.
    """
    rows_in_arm = [r for r in results if r.get("arm", "cold") == arm]
    usable = [r for r in rows_in_arm if not r["exit"]
              and (r["started_cold"]["cold"] or arm == "warm")]
    print("\n" + "=" * 72)
    condition = ("started from a cold load, both models unloaded first"
                 if arm == "cold" else
                 "ran warm, nothing unloaded between runs")
    print(f"{arm.upper()} ARM: {len(usable)} of {len(rows_in_arm)} runs "
          f"finished and {condition}.")
    settings = results[0]["server_settings"] if results else {}
    print("Server settings during these runs: "
          + ", ".join(f"{k}={v}" for k, v in settings.items()))
    print("Three repeats cannot separate an architecture from this "
          "noise, so these are spreads, not significance tests.")
    for key, question in QUESTIONS:
        if not any(r["question"] == key for r in usable):
            continue
        print(f"\n{key}: {question}")
        print(f"{'':12} {'right':>7} {'facts':>7} {'prompt tokens':>20} "
              f"{'per right answer':>17} {'wall s':>18}")
        for side in ("solo", "team"):
            rows = [r for r in usable if r["question"] == key
                    and r["side"] == side]
            if not rows:
                print(f"{side:12} no usable run")
                continue
            for row in rows:
                row["peak"] = max(
                    (x["peak_prompt"] for x in row["roles"].values()),
                    default=0)
            right = [r for r in rows if r["score"]["right"]]
            per = (str(round(sum(r["prompt_tokens"] for r in right)
                             / len(right))) if right else "none right")
            facts = (f"{min(len(r['score']['facts_found']) for r in rows)}"
                     f"-{max(len(r['score']['facts_found']) for r in rows)}"
                     f"/{rows[0]['score']['facts_wanted']}")
            print(f"{side:12} {f'{len(right)}/{len(rows)}':>7} "
                  f"{facts:>7} {spread(rows, 'prompt_tokens'):>20} "
                  f"{per:>17} "
                  f"{spread(rows, 'wall_clock_seconds'):>18}")
            for row in rows:
                missing = row["score"]["facts_missing"]
                wrong = row["score"]["contradictions"]
                # Runs saved before coverage() existed carry no coverage.
                cover = row["score"].get("coverage")
                parts = (f"parts {len(cover['parts_addressed'])}/"
                         f"{cover['parts']}, " if cover else "")
                if missing or wrong:
                    print(f"{'':14} r{row['repeat']} {parts}missing "
                          f"{missing or 'nothing'}, wrong "
                          f"{wrong or 'nothing'}")
        team = [r for r in usable if r["question"] == key
                and r["side"] == "team"]
        if team:
            both = any(r["memory"]["both_models_resident_at_once"]
                       for r in team)
            print(f"{'outstanding':12} "
                  f"{spread(team, 'overlap_seconds'):>20}"
                  "   s with two calls in the air, queued or generating")
            print(f"{'2 models':12} {str(both):>20}"
                  "   chat and embedding resident together")
    print("\nA cost column with no completion beside it would prefer "
          "whichever side\ndid least. On these runs that was the side "
          "that answered nothing.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--only", help="one question key")
    parser.add_argument("--calibrate", action="store_true")
    parser.add_argument("--arms", default="cold",
                        help="cold, warm, or both")
    parser.add_argument("--out", default="team_cost")
    args = parser.parse_args()
    arms = ["cold", "warm"] if args.arms == "both" else [args.arms]

    os.makedirs(os.path.join(OUT, "meter"), exist_ok=True)
    questions = [(k, q) for k, q in QUESTIONS if args.only in (None, k)]
    print("Server settings: "
          + ", ".join(f"{k}={v}" for k, v in server_settings().items()))
    print(f"Ollama holds {[m.get('name') for m in ps()]} to begin with")
    ch14_meter.start(os.path.join(OUT, "meter", "unused.jsonl"))
    print(f"Meter on port {ch14_meter.PORT}")
    calibration = calibrate("Reply with the single word ready.") \
        if args.calibrate else None
    started = start_researchers()
    results = []
    try:
        print("Waiting for the researchers' Agent Cards:")
        wait_for_cards(started)
        for arm in arms:
            if arm == "warm":
                # One unload to begin, then nothing is unloaded again,
                # so every run after the first meets a server that has
                # already been asked something.
                print(f"\n--- WARM ARM: unloading once, then leaving "
                      f"the server alone ---")
                unload()
            for key, question in questions:
                print(f"\n{key} ({arm}): {question}")
                for repeat in range(1, args.repeats + 1):
                    for side in ("solo", "team"):   # the order is fixed
                        results.append(
                            one_run(side, key, question, repeat, arm))
    finally:
        stop_researchers(started)
    for arm in arms:
        report(results, arm)
    where = os.path.join(OUT, args.out + ".json")
    with open(where, "w", encoding="utf-8") as saved:
        json.dump({"calibration": calibration, "runs": results}, saved,
                  indent=1)
    print(f"\nEvery number above is in {os.path.basename(where)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

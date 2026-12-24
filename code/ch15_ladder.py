# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Runs one rung of the ladder after another, and saves both records.

Each arm is a separate process, so one model is loaded at a time and the
arm that crashes does not take the batch with it. For every arm this
writes two files into `outputs/ch15/`: the JSON that `ch15_bench.py`
saves, and the console printout beside it. Chapter 14 lost sixteen saved
runs to a filename collision and recovered them only from printouts kept
separately, so both are kept here and neither is overwritten.

    py -X utf8 ch15_ladder.py --ladder quant --questions arithmetic
    py -X utf8 ch15_ladder.py --ladder size --questions firstgoal,qualify

Before every arm it checks free physical memory and stops if there is
less than 4 GiB, which is the memory rule this book has followed since
October 29, 2026.
"""
import argparse
import os
import subprocess
import sys
import time

OUT = os.path.join("outputs", "ch15")
FREE_FLOOR_MIB = 4096
# Same weights, three quantizations: Qwen3-4B-Instruct-2507, Apache 2.0.
QUANT = ["qwen3:4b-instruct-2507-q4_K_M", "qwen3:4b-instruct-2507-q8_0",
         "qwen3:4b-instruct-2507-fp16"]
# Five sizes at q4_K_M. These are the hybrid models, not the 2507
# instruct release, so they are run with thinking switched off.
SIZE = ["qwen3:0.6b", "qwen3:1.7b", "qwen3:4b", "qwen3:8b-q4_K_M",
        "qwen3:14b-q4_K_M"]


def on_disk():
    """Which tags `ollama list` has, so a missing one is skipped aloud."""
    done = subprocess.run(["ollama", "list"], capture_output=True,
                          text=True)
    return {line.split()[0] for line in done.stdout.splitlines()[1:]
            if line.strip()}


def free_mib():
    """Free physical memory, straight from Windows, in MiB."""
    command = ["powershell", "-NoProfile", "-Command",
               "(Get-CimInstance Win32_OperatingSystem)."
               "FreePhysicalMemory"]
    done = subprocess.run(command, capture_output=True, text=True)
    try:
        return int(done.stdout.strip()) // 1024
    except ValueError:
        return -1


def arm(model, question, tag, think, tools="easy", extra=()):
    """Run one arm in its own process and save what it printed."""
    slug = model.lower()
    for bad in ":.@/":
        slug = slug.replace(bad, "_")
    suffix = "" if tools == "easy" else "_hard"
    name = f"ladder_{question}_{slug}{suffix}_{tag}"
    log = os.path.join(OUT, name + ".txt")
    if os.path.exists(log):
        print("skip, printout exists:", log)
        return None
    command = [sys.executable, "-X", "utf8", "ch15_bench.py",
               "--model", model, "--question", question, "--tag", tag,
               "--cold", "--think", think, "--tools", tools, *extra]
    started = time.perf_counter()
    done = subprocess.run(command, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    seconds = time.perf_counter() - started
    text = (f"$ {' '.join(command[1:])}\n{done.stdout}"
            f"{done.stderr}\nexit: {done.returncode}  "
            f"batch seconds: {seconds:.1f}\n")
    with open(log, "x", encoding="utf-8") as handle:
        handle.write(text)
    head = [line for line in done.stdout.splitlines()
            if line.startswith(("Answer:", "tool calls:", "wall:"))]
    print(f"  exit {done.returncode}, {seconds:.1f} s")
    for line in head:
        print("   ", line[:160])
    if done.returncode != 0:
        print("    stderr:", done.stderr.strip().splitlines()[-1:])
    return done.returncode


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ladder", default="quant",
                        choices=["quant", "size", "both"])
    parser.add_argument("--questions", default="arithmetic")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--first-tag", type=int, default=1)
    parser.add_argument("--tools", default="easy",
                        choices=["easy", "hard"])
    args = parser.parse_args()
    os.makedirs(OUT, exist_ok=True)
    plan = []
    if args.ladder in ("quant", "both"):
        plan += [(m, "unset") for m in QUANT]
    if args.ladder in ("size", "both"):
        plan += [(m, "false") for m in SIZE]
    questions = args.questions.split(",")
    here = on_disk()
    missing = [m for m, _ in plan if m not in here]
    if missing:                 # said out loud, never silently dropped
        print("not on disk, skipped:", ", ".join(missing))
    plan = [(m, t) for m, t in plan if m in here]
    for question in questions:
        for model, think in plan:
            for repeat in range(args.first_tag,
                                args.first_tag + args.repeats):
                free = free_mib()
                if free != -1 and free < FREE_FLOOR_MIB:
                    sys.exit(f"stopping: only {free} MiB free")
                print(f"[{question}] {model} (think={think}) r{repeat}, "
                      f"{free} MiB free")
                arm(model, question, f"r{repeat}", think, args.tools)
    print("done")


if __name__ == "__main__":
    main()

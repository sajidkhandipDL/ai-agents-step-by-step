# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Pulls a list of models, retrying, and writes down what each attempt got.

`ollama pull` on this PC's connection stalls part-way through a large
blob and then gives up with "max retries exceeded". It keeps what it
already has, though: the partly-written blob stays in
`~/.ollama/models/blobs` as a `-partial` file, and running the same pull
again carries on from there. So this walks a list of tags, retries each
one until it appears in `ollama list`, and records every attempt - the
seconds it ran, its exit code, and how many bytes the blob folder gained
- so the chapter can report what downloading a ladder of models actually
took rather than guessing.

    py -X utf8 ch15_pull.py                      # the chapter's list
    py -X utf8 ch15_pull.py qwen3:0.6b --tries 8

It writes `outputs/ch15/pull_attempts_1.json`, counting the number
up so an earlier record is never overwritten, and prints one line per
attempt. Nothing here loads a model, so it needs no turn on this
machine's heavy-compute lock; only the runs do.
"""
import argparse
import json
import os
import subprocess
import sys
import time

OUT = os.path.join("outputs", "ch15")
BLOBS = os.path.join(os.path.expanduser("~"), ".ollama", "models", "blobs")
# Smallest first, so a slow connection yields something usable early.
LADDER = ["qwen3:0.6b", "qwen3:1.7b", "qwen3:4b-instruct-2507-q8_0",
          "qwen3:8b-q4_K_M", "qwen3:4b-instruct-2507-fp16",
          "qwen3:14b-q4_K_M"]


def blob_bytes():
    """Everything Ollama has on disk, partial downloads included."""
    total = 0
    for name in os.listdir(BLOBS):
        path = os.path.join(BLOBS, name)
        if os.path.isfile(path):
            total += os.path.getsize(path)
    return total


def have(tag):
    """Is the tag complete? `ollama list` only shows finished models."""
    done = subprocess.run(["ollama", "list"], capture_output=True,
                          text=True)
    return any(line.split()[0] == tag
               for line in done.stdout.splitlines()[1:] if line.strip())


def pull_once(tag):
    """One attempt. Ollama's own progress bar is dropped; the tail is
    kept, because the error message is the interesting part."""
    started = time.perf_counter()
    done = subprocess.run(["ollama", "pull", tag], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    seconds = time.perf_counter() - started
    text = (done.stdout + done.stderr).replace("\r", "\n")
    lines = [line.strip() for line in text.splitlines()
             if line.strip() and "pulling manifest" not in line
             and "%" not in line]
    return done.returncode, seconds, lines[-3:]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tags", nargs="*", default=None)
    parser.add_argument("--tries", type=int, default=6)
    args = parser.parse_args()
    os.makedirs(OUT, exist_ok=True)
    attempts = []
    for tag in (args.tags or LADDER):
        for attempt in range(1, args.tries + 1):
            if have(tag):
                print(f"{tag}: already here")
                break
            before = blob_bytes()
            code, seconds, tail = pull_once(tag)
            gained = blob_bytes() - before
            row = {"tag": tag, "attempt": attempt, "exit": code,
                   "seconds": round(seconds, 1),
                   "bytes_gained": gained,
                   "mib_per_second": round(gained / 1048576 / seconds, 2)
                   if seconds else 0,
                   "complete": have(tag), "tail": tail}
            attempts.append(row)
            print(f"{tag} attempt {attempt}: exit {code}, "
                  f"{seconds:.0f} s, "
                  f"{gained / 1048576:.0f} MiB gained "
                  f"({row['mib_per_second']} MiB/s), "
                  f"complete={row['complete']}")
            for line in tail:
                print("   ", line[:200])
            if row["complete"]:
                break
    number = 1                   # never overwrite an earlier record
    while os.path.exists(os.path.join(OUT, f"pull_attempts_{number}.json")):
        number += 1
    path = os.path.join(OUT, f"pull_attempts_{number}.json")
    with open(path, "x", encoding="utf-8") as handle:
        json.dump(attempts, handle, indent=1)
    print("wrote", path)
    missing = [t for t in (args.tags or LADDER) if not have(t)]
    if missing:
        print("still missing:", ", ".join(missing))
        sys.exit(1)


if __name__ == "__main__":
    main()

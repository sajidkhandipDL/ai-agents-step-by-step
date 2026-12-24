# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Measures the same answer twice: once on the card, once on the cores.

Section 15.8 asks what the graphics card is actually buying. One Ollama
option answers it. `num_gpu` is the number of model layers to put on the
GPU, and setting it to 0 keeps every layer on the processor, so the same
model, the same prompt and the same settings run on each in turn and the
only difference is where the arithmetic happened.

The prompt asks for counting rather than prose, and `num_predict`
stops every arm at the same number of tokens. Both of those are needed.
The 4B model counts to 120 in the same 372 tokens every time, but the
0.6B model does not: asked the same thing at temperature 0 and seed 42 it
wrote 98 tokens on one day and 771 on another, and once ran to 40,960
before something other than the window stopped it - 40,960 is ten
times the 4,096 it was loaded with, which this chapter measured and
cannot explain. That is Chapter 13's finding about
reproducibility turning up in an instrument. Tokens a second falls as the
window fills, so arms that write different numbers of tokens cannot be
compared. Capping them makes the column mean one thing.

    py -X utf8 ch15_cpu_floor.py
    py -X utf8 ch15_cpu_floor.py --models qwen3:0.6b,qwen3:1.7b \\
        --out cpu_floor_small.json

The first command writes `outputs/ch15/cpu_floor.json`, the 4B model's
two arms. The second writes the two smaller rungs into a second file,
with a `model` field on every row because that file holds more than one.
Both refuse to overwrite a file that exists, as everything in this
chapter does. Ollama's install steps are in Appendix C.
"""
import argparse
import json
import os
import subprocess
import time

import ch15_bench
import ch15_client

OUT = os.path.join("outputs", "ch15")
PROMPT = ("Count from 1 to 120. Put each number on its own line, with "
          "nothing else on the line and no commentary.")


def unload(model):
    """Send the model away, so the next arm pays its own load cost."""
    subprocess.run(["ollama", "stop", model], capture_output=True)
    time.sleep(2)


def one_arm(model, num_gpu, tokens):
    """One answer, timed, with what the server held while it ran."""
    options = {"temperature": 0, "seed": 42, "num_ctx": 4096,
               "num_predict": tokens}
    if num_gpu is not None:
        options["num_gpu"] = num_gpu
    started = time.perf_counter()
    _, usage = ch15_client.chat([{"role": "user", "content": PROMPT}],
                                model=model, options=options)
    wall = time.perf_counter() - started
    held = [{"name": m.get("name"), "size": m.get("size"),
             "size_vram": m.get("size_vram")}
            for m in ch15_bench.loaded()]
    return {"arm": "cpu" if num_gpu == 0 else "gpu",
            "repeat": 0, "num_gpu": num_gpu,
            "wall_seconds": round(wall, 2),
            "output_tokens": usage["output_tokens"],
            "write_per_second": round(usage["write_per_second"], 2),
            "load_seconds": round(usage["load_seconds"], 2),
            "prompt_per_second": round(usage["prompt_per_second"], 1),
            "loaded": held}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="qwen3:4b-instruct")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--tokens", type=int, default=372,
                        help="num_predict: every arm writes this many")
    parser.add_argument("--out", default="cpu_floor.json")
    args = parser.parse_args()
    models = args.models.split(",")
    rows = []
    for model in models:
        for num_gpu in (None, 0):          # the card, then the cores
            for repeat in range(1, args.repeats + 1):
                unload(model)              # every arm starts cold
                row = one_arm(model, num_gpu, args.tokens)
                row["repeat"] = repeat
                if len(models) > 1:
                    row = {"model": model, **row}
                rows.append(row)
                short = ("" if row["output_tokens"] == args.tokens
                         else "  <- NOT the capped length")
                print(f"{model} {row['arm']} r{repeat}: "
                      f"{row['write_per_second']} tokens/s, "
                      f"{row['output_tokens']} tokens, "
                      f"{row['wall_seconds']} s wall{short}")
        unload(model)                      # one model loaded at a time
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, args.out)
    with open(path, "x", encoding="utf-8") as handle:
        json.dump({"prompt": PROMPT, "num_predict": args.tokens,
                   "rows": rows}, handle, indent=1)
    print("wrote", path)
    for model in models:
        for arm in ("gpu", "cpu"):
            rate = [r["write_per_second"] for r in rows
                    if r["arm"] == arm
                    and r.get("model", model) == model]
            if rate:
                print(f"{model} {arm}: {min(rate)} to {max(rate)} "
                      f"tokens a second")


if __name__ == "__main__":
    main()

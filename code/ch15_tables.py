# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The three tables Chapter 15 prints, built from the saved runs.

`ch15_report.py` prints everything, one line per arm, which is what you
read while the runs are going on. This prints the three tables the
chapter uses, each small enough to put on a page, and nothing else.

    py -X utf8 ch15_tables.py

Every number comes from a file under `outputs/ch15/`. Nothing is typed
in here, so a reader who re-runs the ladder gets their own tables from
their own runs by running this again.
"""
import glob
import json
import os

from ch15_report import load

OUT = os.path.join("outputs", "ch15")
# The order the ladder is read in: two sizes, then the book's own model,
# then the same model at a finer quantization, then the larger sizes.
ORDER = ["qwen3:0.6b", "qwen3:1.7b", "qwen3:4b-instruct-2507-q4_K_M",
         "qwen3:8b-q4_K_M", "qwen3:14b-q4_K_M",
         "qwen3:4b-instruct-2507-q8_0", "qwen3:4b-instruct-2507-fp16"]


def rank(model):
    return ORDER.index(model) if model in ORDER else len(ORDER)


def spread(values, places=0):
    """One number if they agree, a range if they do not."""
    if not values:
        return "-"
    low, high = min(values), max(values)
    if round(low, places) == round(high, places):
        return f"{low:.{places}f}"
    return f"{low:.{places}f}-{high:.{places}f}"


def speed_table(rows):
    print("WHAT EACH RUNG COSTS TO LOAD AND TO RUN")
    print("Cold start, num_ctx 4096, temperature 0, seed 42. Memory is "
          "what Ollama's")
    split = [r for r in rows if r["size"] and r["size"] != r["size_vram"]]
    if split:                              # a reader's card may differ
        print(f"/api/ps reports. {len(split)} of {len(rows)} rows were "
              f"split with the processor:")
        for row in split:
            print(f"  {row['model']}: {row['size_vram'] / 1048576:.0f} of "
                  f"{row['size'] / 1048576:.0f} MiB in video memory")
    else:
        print("/api/ps reports; every row had it all in video memory.")
    print(f"{'model':30} {'arms':>4} {'MiB':>6} {'load s':>8} "
          f"{'prompt t/s':>12} {'write t/s':>11}")
    for model in sorted({r["model"] for r in rows}, key=rank):
        arms = [r for r in rows if r["model"] == model]
        print(f"{model:30} {len(arms):>4} "
              f"{spread([r['size'] / 1048576 for r in arms if r['size']]):>6} "
              f"{spread([r['load_seconds'] for r in arms], 2):>8} "
              f"{spread([r['prompt_per_second'] for r in arms]):>12} "
              f"{spread([r['write_per_second'] for r in arms], 1):>11}")


def calls_table(rows):
    print("\nCAN IT FILL IN THE FORM? usable tool calls of attempted")
    print("easy: Chapter 6's three tools, one string argument each.")
    print("hard: ch15_hard_tools.py, the same three asking three "
          "or four required arguments.")
    print(f"{'model':30} {'easy':>9} {'hard':>9}   "
          f"arguments left out of the hard calls")
    for model in sorted({r["model"] for r in rows}, key=rank):
        cells, missed = [], []
        for which in ("easy", "hard"):
            arms = [r for r in rows if r["model"] == model
                    and r["tools"] == which]
            if not arms:
                cells.append("-")
                continue
            cells.append(f"{sum(r['usable'] for r in arms)}"
                         f"/{sum(r['calls'] for r in arms)}")
        for row in rows:
            if row["model"] == model and row["tools"] == "hard":
                missed += row["missing_arguments"]
        counts = {}
        for name in missed:
            counts[name] = counts.get(name, 0) + 1
        # A model that never ran the hard schema gets a dash, not a
        # verdict on a schema it was never given.
        if cells[1] == "-":
            note = "not run on this schema"
        else:
            note = (", ".join(f"{name} x{n}" for name, n in
                              sorted(counts.items(), key=lambda p: -p[1]))
                    or "none")
        print(f"{model:30} {cells[0]:>9} {cells[1]:>9}   " + note)


def servers_table():
    print("\nONE GGUF FILE, THREE WAYS TO RUN IT ON ONE CARD")
    files = sorted(glob.glob(os.path.join(OUT, "two_servers_*.json")))
    if not files:
        print("no two_servers_*.json yet")
        return
    print(f"{'file':22} {'server':9} {'state':5} {'runs':>4} "
          f"{'out tok':>8} {'wall s':>11} {'its own t/s':>13}")
    for path in files:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        rows = data["rows"]
        name = os.path.basename(path).replace("two_servers_", "")
        name = name.replace(".json", "")
        for server in ("ollama", "lmstudio"):
            for cold in (True, False):
                arms = [r for r in rows if r["server"] == server
                        and r["cold"] == cold]
                if not arms:
                    continue
                own = [r["own_write_per_second"] for r in arms]
                print(f"{name:22} {server:9} "
                      f"{'cold' if cold else 'warm':5} {len(arms):>4} "
                      f"{arms[0]['output_tokens']:>8} "
                      f"{spread([r['wall_seconds'] for r in arms], 2):>11}"
                      f" {spread(own, 1):>13}")


def cpu_table():
    path = os.path.join(OUT, "cpu_floor.json")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as handle:
        rows = json.load(handle)["rows"]
    print("\nTHE SAME MODEL WITH THE GPU TURNED OFF (num_gpu 0)")
    print(f"{'arm':6} {'runs':>4} {'out tok':>8} {'wall s':>11} "
          f"{'prompt t/s':>12} {'write t/s':>11} {'load s':>8} VRAM")
    for arm in ("gpu", "cpu"):
        these = [r for r in rows if r["arm"] == arm]
        if not these:
            continue
        vram = these[0]["loaded"][0]["size_vram"] if these[0]["loaded"] \
            else 0
        print(f"{arm:6} {len(these):>4} {these[0]['output_tokens']:>8} "
              f"{spread([r['wall_seconds'] for r in these], 2):>11} "
              f"{spread([r['prompt_per_second'] for r in these]):>12} "
              f"{spread([r['write_per_second'] for r in these], 1):>11} "
              f"{spread([r['load_seconds'] for r in these], 2):>8} "
              f"{vram / 1048576:.0f} MiB")
    small = os.path.join(OUT, "cpu_floor_small.json")
    if not os.path.exists(small):
        return
    with open(small, encoding="utf-8") as handle:
        rows = rows + json.load(handle)["rows"]
    print("\nTHE CARD AGAINST THE CORES, BY RUNG")
    print("Every arm writes the same number of tokens, because tokens a")
    print("second falls as the window fills.")
    print(f"{'model':20} {'out tok':>8} {'card t/s':>18} "
          f"{'cores t/s':>18} {'times faster':>13}")
    for model in ("qwen3:0.6b", "qwen3:1.7b", "qwen3:4b-instruct"):
        mine = [r for r in rows if r.get("model", "qwen3:4b-instruct")
                == model]
        card = [r["write_per_second"] for r in mine if r["arm"] == "gpu"]
        core = [r["write_per_second"] for r in mine if r["arm"] == "cpu"]
        if not card or not core:
            continue
        mean_card = sum(card) / len(card)
        mean_core = sum(core) / len(core)
        tokens = {r["output_tokens"] for r in mine}
        print(f"{model:20} "
              f"{(str(tokens.pop()) if len(tokens) == 1 else 'mixed'):>8} "
              f"{spread(card, 2):>18} {spread(core, 2):>18} "
              f"{mean_card / mean_core:>12.1f}x")


def main(only=None):
    # The two ladder tables are Ollama's native wire only. The arms run
    # through LM Studio's OpenAI-compatible wire belong to Project 2 and
    # report no durations, so they would arrive here as zeroes; the
    # smoke test that checked this script is left out the same way.
    everything = load()
    rows = [r for r in everything
            if r["tag"] != "smoke" and r["wire"] == "ollama"]
    left_out = len(everything) - len(rows)
    # Two tags can be one model: the book's own tag and its explicit
    # quantization tag share a blob, so count both ways and say so.
    tags = {r["model"] for r in rows}
    blobs = {r["size"] for r in rows if r["size"]}
    print(f"{len(rows)} arms on Ollama's wire under {OUT}, over {len(tags)} "
          f"tags and {len(blobs)} distinct models. {left_out} arms left out: "
          f"other wires, and the smoke test\n")
    speed_table(rows)
    calls_table(rows)
    if only == "ladder":        # the two the chapter opens on
        return
    servers_table()
    cpu_table()


if __name__ == "__main__":
    import sys
    main("ladder" if "--ladder-only" in sys.argv else None)

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Pulls each model's memory breakdown out of Ollama's own server log.

Ollama prints one line per load saying where the memory went: weights,
context and compute buffer, against the card's total. Section 15.3 uses
those lines, and they are the server's words rather than this book's
arithmetic, which is the point of quoting them.

The lines themselves do not say which model they belong to, so this walks
the log in order: it remembers the blob each `using llama-server for
model` line names, and the context length from the command line beside
it, and attaches them to the next breakdown line it meets. The blob is
matched back to a tag through Ollama's own manifests, so a load from
another chapter - Chapter 14's embedding model, for one, which sits in
the same log - is named rather than being quietly printed as an eighth
rung.

    py -X utf8 ch15_memory_log.py --tags qwen3:0.6b,qwen3:1.7b
    py -X utf8 ch15_memory_log.py --out ollama_memory_breakdowns.txt

With no `--tags` it prints every model it finds. It refuses to overwrite
an existing output file. Ollama's install steps are in Appendix A.
"""
import argparse
import glob
import json
import os
import re

OUT = os.path.join("outputs", "ch15")
LOG = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Ollama",
                   "server.log")
MANIFESTS = os.path.join(os.path.expanduser("~"), ".ollama", "models",
                         "manifests", "registry.ollama.ai", "library")
USING = re.compile(r"using llama-server for model\" model=.*sha256-"
                   r"([0-9a-f]{64})")
CTX = re.compile(r"llama-server.*?-c (\d+)")
# The three numbers the cache arithmetic needs, as the server
# prints them. Quoted in Section 15.3, so they are saved here.
SHAPE = re.compile(r"(n_layer|n_head_kv|n_embd_head_k)\s+= (\d+)")
BREAK = re.compile(r"common_memory_breakdown_print: \|\s+- (\S+).*?\|\s+"
                   r"(\d+) = (\d+) \+ \(\s*(\d+) =\s*(\d+) \+\s*(\d+) "
                   r"\+\s*(\d+)\)")


def tags_by_blob():
    """Ollama's manifests, read for the model layer of every tag."""
    found = {}
    for path in glob.glob(os.path.join(MANIFESTS, "*", "*")):
        try:
            with open(path, encoding="utf-8") as handle:
                manifest = json.load(handle)
        except (OSError, ValueError):
            continue
        tag = (os.path.basename(os.path.dirname(path)) + ":"
               + os.path.basename(path))
        for layer in manifest.get("layers", []):
            if layer.get("mediaType", "").endswith(".model"):
                found.setdefault(layer["digest"][7:], []).append(tag)
    return found


def loads(path):
    """Every breakdown line in the log, with the model that caused it.

    The server prints a load in pieces and not in one order: the memory
    breakdown comes from the scheduler, before llama-server has started,
    and the shape lines come from llama-server afterwards. So this walks
    the file in blocks, one block to a `using llama-server for model`
    line, and takes whatever that block holds. Reading forward from the
    breakdown line alone attaches the previous load's shape to it, which
    is a quiet way to print a 0.6B model with 36 layers.
    """
    names = tags_by_blob()
    out, block, blob = [], [], None

    def finish(lines, digest):
        if not digest:
            return
        text = "".join(lines)
        hit = BREAK.search(text)
        if not hit:
            return
        # Keep the server's whole line, not the part the pattern
        # matched: the `unaccounted` column sits past the closing
        # bracket, and Section 15.3 reads it.
        whole = next((ln.rstrip() for ln in lines if BREAK.search(ln)),
                     hit.group(0))
        found = CTX.search(text)
        shape, shape_lines = {}, {}
        for line in lines:
            got = SHAPE.search(line)
            if got:
                shape.setdefault(got.group(1), int(got.group(2)))
                shape_lines.setdefault(got.group(1), line.rstrip())
        out.append({"tags": names.get(digest, ["(no tag on disk)"]),
                    "blob": digest[:12],
                    "context": int(found.group(1)) if found else None,
                    "embedding": "--embedding" in text,
                    "shape": shape, "shape_lines": shape_lines,
                    "device": hit.group(1),
                    "total": int(hit.group(2)), "free": int(hit.group(3)),
                    "self": int(hit.group(4)),
                    "weights": int(hit.group(5)),
                    "cache": int(hit.group(6)),
                    "compute": int(hit.group(7)),
                    "line": whole})

    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            using = USING.search(line)
            if using:
                finish(block, blob)
                block, blob = [], using.group(1)
            block.append(line)
    finish(block, blob)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default=LOG)
    parser.add_argument("--tags", default="")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    local = os.environ.get("LOCALAPPDATA", "")
    rows = loads(args.log)
    wanted = [t for t in args.tags.split(",") if t]
    seen, keep = set(), []
    for row in rows:                       # one row per distinct load
        if wanted and not any(t in wanted for t in row["tags"]):
            continue
        key = (row["tags"][0], row["context"], row["self"])
        if key in seen:
            continue
        seen.add(key)
        keep.append(row)
    keep.sort(key=lambda r: r["self"])
    report = [f"Memory breakdowns printed by Ollama while this chapter's "
              f"runs loaded each model. Read out of",
              args.log.replace(local, "%LOCALAPPDATA%")
              + " by ch15_memory_log.py, which attaches each line to the",
              "model that was loading when the server printed it. Nothing "
              "is edited.", "",
              "  total = free + (self = weights + context + compute) + "
              "unaccounted", ""]
    width = max(len(r["tags"][0]) for r in keep) if keep else 10
    report.append(f"{'model':{width}} {'num_ctx':>7} {'self':>6} "
                  f"{'weights':>8} {'context':>8} {'compute':>8} "
                  f"{'layers':>7} {'kv':>3} {'head':>5}")
    for row in keep:
        sh = row.get("shape") or {}
        report.append(f"{row['tags'][0]:{width}} "
                      f"{str(row['context']):>7} {row['self']:>6} "
                      f"{row['weights']:>8} {row['cache']:>8} "
                      f"{row['compute']:>8} "
                      f"{str(sh.get('n_layer', '-')):>7} "
                      f"{str(sh.get('n_head_kv', '-')):>3} "
                      f"{str(sh.get('n_embd_head_k', '-')):>5}")
    report.append("")
    report.append("The server's own lines, in the same order:")
    for row in keep:
        report.append("  " + row["line"].strip())
    report.append("")
    report.append("And the shape lines each of those loads printed, which "
                  "the cache")
    report.append("arithmetic uses. The log rotates, so they are kept "
                  "here rather than")
    report.append("left in it:")
    for row in keep:
        lines = row.get("shape_lines") or {}
        if not lines:
            continue
        report.append(f"  {row['tags'][0]} at num_ctx {row['context']}:")
        for name in ("n_layer", "n_head_kv", "n_embd_head_k"):
            if name in lines:
                report.append("    " + lines[name].strip())
    text = "\n".join(report) + "\n"
    if args.out:
        path = os.path.join(OUT, args.out)
        with open(path, "x", encoding="utf-8") as handle:
            handle.write(text)
        print("wrote", path)
    print(text)


if __name__ == "__main__":
    main()

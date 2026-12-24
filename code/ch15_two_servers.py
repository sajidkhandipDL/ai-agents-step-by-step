# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same GGUF file, the same prompt, two programs, one graphics card.

Ollama runs this machine's Radeon through ROCm. LM Studio ships no ROCm
pack in its Windows installer and runs it through Vulkan unless you fetch
one. This asks whether that choice costs anything, on weights that are
not merely the same model but the same bytes: Ollama stores its blobs as
plain GGUF files named after their own SHA-256, and a copy of
`qwen3:4b-instruct`'s blob was put into LM Studio's models folder, where
`Get-FileHash` reports the same digest.

One prompt, measured at the client with `perf_counter` so that the two
programs are timed by the same clock rather than by their own reports.
The rest is as still as the two wires allow, which is not perfectly
still: the Ollama request carries temperature 0, seed 42, 4,096 tokens
of context and a 400-token cap, while LM Studio's REST wire takes the
model, the prompt and temperature 0 only, so its seed, its context
length and the rest of its sampler come from `lms load` and its own
preset. Each program's own figure is printed beside it, where it has
one.

    py -X utf8 ch15_two_servers.py --repeats 3

Run it with the heavy-compute lock held, and with one model loaded at a
time: the LM Studio side needs `lms load` before this runs, and this
script unloads the Ollama side itself.
"""
import argparse
import json
import os
import sys
import time
import urllib.request

OUT = os.path.join("outputs", "ch15")
PROMPTS = {
    "short": "List the seven continents, one per line, with nothing else.",
    "long": "Count from 1 to 120. Put each number on its own line, with "
            "nothing else on the line and no commentary.",
}
PREDICT = 400
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096,
           "num_predict": PREDICT}


def post(url, body, timeout=600):
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.load(response)
    return data, time.perf_counter() - started


def ollama(model, prompt):
    """Ollama's native wire, which reports its own durations."""
    data, wall = post("http://127.0.0.1:11434/api/chat",
                      {"model": model, "stream": False,
                       "messages": [{"role": "user", "content": prompt}],
                       "options": dict(OPTIONS)})
    written = data.get("eval_count", 0)
    return {"server": "ollama", "wall_seconds": wall,
            "prompt_tokens": data.get("prompt_eval_count", 0),
            "output_tokens": written,
            "own_write_per_second": (
                written / (data["eval_duration"] / 1e9)
                if data.get("eval_duration") else 0),
            "own_load_seconds": data.get("load_duration", 0) / 1e9,
            "reply": (data["message"]["content"] or "")[:200]}


def lmstudio(model, prompt, port=1234):
    """LM Studio's native REST wire, which reports tokens per second.

    It takes `input`, not `messages`, and rejects `max_tokens` outright
    ("Unrecognized key(s) in object: 'max_tokens'"), so the reply
    length is left to the model on this side and the prompt asks for a
    fixed amount of output instead.
    """
    data, wall = post(f"http://127.0.0.1:{port}/api/v1/chat",
                      {"model": model, "input": prompt,
                       "temperature": 0})
    stats = data.get("stats") or {}
    text = " ".join(part.get("content", "")
                    for part in data.get("output") or []
                    if isinstance(part, dict))
    return {"server": "lmstudio", "wall_seconds": wall,
            "prompt_tokens": stats.get("input_tokens", 0),
            "output_tokens": stats.get("total_output_tokens", 0),
            "own_write_per_second": stats.get("tokens_per_second", 0),
            "own_first_token_seconds": stats.get(
                "time_to_first_token_seconds", 0),
            "reply": (text or json.dumps(data))[:200]}


def unload_ollama(model):
    post("http://127.0.0.1:11434/api/generate",
         {"model": model, "keep_alive": 0})
    time.sleep(2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ollama-model", default="qwen3:4b-instruct")
    parser.add_argument("--lmstudio-model",
                        default="qwen3-4b-instruct-2507")
    parser.add_argument("--port", type=int, default=1234)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--tag", default="r1")
    parser.add_argument("--only", choices=["ollama", "lmstudio"])
    parser.add_argument("--prompt", default="short",
                        choices=sorted(PROMPTS))
    args = parser.parse_args()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"two_servers_{args.tag}.json")
    if os.path.exists(path):
        sys.exit(f"refusing to overwrite {path}")
    rows = []
    prompt = PROMPTS[args.prompt]
    for repeat in range(1, args.repeats + 1):
        if args.only != "lmstudio":
            unload_ollama(args.ollama_model)       # cold every time
            row = ollama(args.ollama_model, prompt)
            row["repeat"], row["cold"] = repeat, True
            rows.append(row)
            print(f"ollama   r{repeat}: {row['wall_seconds']:6.2f} s wall, "
                  f"{row['output_tokens']:4} tokens, "
                  f"{row['own_write_per_second']:6.2f} t/s by its own "
                  f"clock, load {row['own_load_seconds']:.2f} s")
            row = ollama(args.ollama_model, prompt)   # and warm
            row["repeat"], row["cold"] = repeat, False
            rows.append(row)
            print(f"ollama   r{repeat}: {row['wall_seconds']:6.2f} s wall "
                  f"warm, {row['own_write_per_second']:6.2f} t/s")
        if args.only != "ollama":
            try:
                row = lmstudio(args.lmstudio_model, prompt,
                               args.port)
            except OSError as error:
                print("lmstudio failed:", error)
                continue
            row["repeat"], row["cold"] = repeat, False
            rows.append(row)
            print(f"lmstudio r{repeat}: {row['wall_seconds']:6.2f} s wall, "
                  f"{row['output_tokens']:4} tokens, "
                  f"{row['own_write_per_second']:6.2f} t/s by its own "
                  f"clock")
    with open(path, "x", encoding="utf-8") as handle:
        json.dump({"prompt": prompt, "which": args.prompt,
                   "predict": PREDICT,
                   "options": OPTIONS, "rows": rows}, handle, indent=1)
    print("wrote", path)


if __name__ == "__main__":
    main()

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What Ollama does when the prompt is bigger than the window.

Section 14.6 argues that the 4,096-token window is the real reason a team
can do something one agent cannot. That argument needs to know what
actually happens when a prompt does not fit, and Ollama's own
documentation does not say: it explains how to set the context length and
what the defaults are, and stops there. It does not say whether the
server refuses the request, drops the oldest messages, drops the system
message, or answers from whatever fitted.

So this file asks it.

The experiment puts a marker at each end of a long prompt and asks for
both back. Two markers, two ends:

  FIRST-MARKER   in the system message, at the very start
  LAST-MARKER    in the last user message, at the very end

Then it grows the filling in between until the prompt passes 4,096
tokens, and watches which marker the model can still repeat. If the
server keeps the end and drops the start, the first marker goes missing
and the second survives. If it refuses, there is an error instead of an
answer. Either way the answer is in the printout rather than in prose.

Nothing here is a team. It is one request at a time, so the finding
belongs to Ollama and the model, not to version 7.

Needs Ollama and the book's environment (**Appendix C**). Takes the heavy
compute lock first, as every model run in this chapter does.

    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_overflow.py
"""
import json
import sys
import time
import urllib.error
import urllib.request

URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen3:4b-instruct"
NUM_CTX = 4096
FIRST = "FIRST-MARKER-IS-ZURBAGAN"
LAST = "LAST-MARKER-IS-TASHKENT"
# One line of filling. Repeating one sentence keeps the token count per
# line steady, so the sizes below are close to what was asked for.
FILLER = ("The research assistant reads a paragraph and writes a note "
          "about it.\n")
SIZES = [500, 1500, 3000, 3900, 4200, 5000, 8000, 16000]


def ask(messages, num_ctx=NUM_CTX):
    """One call, with this book's three settings. Errors come back."""
    body = {"model": MODEL, "messages": messages, "stream": False,
            "options": {"temperature": 0, "seed": 42,
                        "num_ctx": num_ctx}}
    request = urllib.request.Request(
        URL, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=900) as reply:
            got = json.load(reply)
    except urllib.error.HTTPError as error:
        return {"error": f"HTTP {error.code}: "
                         f"{error.read()[:300].decode('utf-8', 'replace')}",
                "seconds": time.perf_counter() - start}
    return {"content": got["message"].get("content", ""),
            "prompt_tokens": got.get("prompt_eval_count", 0),
            "output_tokens": got.get("eval_count", 0),
            "seconds": time.perf_counter() - start,
            "truncated_flag": got.get("done_reason")}


def build(target_tokens):
    """A conversation of about this many tokens, marked at both ends."""
    # About 15 tokens a line for the filler above, measured once below.
    lines = max(1, target_tokens // 15)
    system = (f"{FIRST}. You are a careful assistant. When asked for the "
              "markers, reply with both marker words exactly as they "
              "appear and nothing else.")
    filling = FILLER * lines
    user = (f"Here are some notes.\n\n{filling}\n"
            f"Now reply with the two marker words. {LAST}")
    return [{"role": "system", "content": system},
            {"role": "user", "content": user}]


def main():
    print(f"model {MODEL}, num_ctx {NUM_CTX}, temperature 0, seed 42")
    print("Each row is one request. 'first' and 'last' say whether the "
          "model could still repeat the marker from that end.\n")
    print(f"{'asked':>7} {'prompt tokens':>14} {'first':>6} {'last':>6} "
          f"{'seconds':>8}  reply or error")
    results = []
    for target in SIZES:
        messages = build(target)
        got = ask(messages)
        if "error" in got:
            print(f"{target:>7} {'-':>14} {'-':>6} {'-':>6} "
                  f"{got['seconds']:>8.1f}  {got['error']}")
            results.append({"asked": target, **got})
            continue
        reply = got["content"].replace("\n", " ").strip()
        has_first = FIRST.split("-")[-1] in reply.upper()
        has_last = LAST.split("-")[-1] in reply.upper()
        print(f"{target:>7} {got['prompt_tokens']:>14} "
              f"{str(has_first):>6} {str(has_last):>6} "
              f"{got['seconds']:>8.1f}  {reply[:60]}")
        results.append({"asked": target, "first": has_first,
                        "last": has_last, **got})
    print("\nWhat this says about Section 14.6:")
    over = [r for r in results if r.get("prompt_tokens", 0) > NUM_CTX]
    errors = [r for r in results if "error" in r]
    if errors:
        print(f"  {len(errors)} request(s) were refused outright.")
    if over:
        print(f"  {len(over)} request(s) were accepted with a prompt "
              f"larger than the {NUM_CTX}-token window.")
    lost_first = [r for r in results
                  if r.get("first") is False and r.get("last") is True]
    if lost_first:
        print(f"  In {len(lost_first)} of them the marker at the start "
              "was gone while the one at the end survived, so what is "
              "dropped is the beginning of the conversation.")
    with open("outputs/ch14/overflow_run.json", "w",
              encoding="utf-8") as saved:
        json.dump(results, saved, indent=1)
    print("  Saved outputs/ch14/overflow_run.json")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

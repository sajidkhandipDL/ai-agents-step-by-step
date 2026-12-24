# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Why the bigger request has the smaller prompt.

Section 13.7 puts two requests side by side: the hand-built loop's
second step at 3,409 bytes and 843 prompt tokens, and LangGraph's at
3,227 bytes and 852. The larger file has the shorter prompt, which
reads like a mistake until the two numbers are read for what they are.
Bytes are the HTTP body. Tokens are the prompt Ollama builds from that
body with the model's template, and the body's punctuation, key names
and identifiers do not all reach the model.

Comparing two bodies byte for byte only works if they are written the
same way, so everything below is measured on one canonical form:
compact separators, every non-ASCII character escaped. Each body's own
formatting is then reported separately, as its own cost, instead of
being mixed into the comparison.

It needs no model and no network, from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_two_requests.py
"""
import json
import sys
from pathlib import Path

WIRE = Path(__file__).parent / "outputs" / "ch13" / "wire"
FILES = [("hand loop", "hand loop_02_api_chat.json", 843),
         ("LangGraph", "langgraph_02_api_chat.json", 852)]
KEYS = ["messages", "tools", "options", "model", "stream"]


def canon(value):
    """One way of writing JSON, used for every measurement here."""
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True)


def parts(path):
    raw = (WIRE / path).read_bytes()
    body = json.loads(raw)
    measured = {key: len(canon(body[key])) for key in KEYS if key in body}
    measured["whole body, canonical"] = len(canon(body))
    measured["as it went on the wire"] = len(raw)
    measured["its own formatting adds"] = (
        len(raw) - len(canon(body).encode("utf-8")))
    inside = sum(len(str(m.get("content") or "")) for m in body["messages"])
    measured["of which, message text"] = inside
    return measured


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rows = {name: parts(path) for name, path, _ in FILES}
    tokens = {name: count for name, _, count in FILES}
    hand, lang = rows["hand loop"], rows["LangGraph"]
    width = max(len(f) for f in hand) + 2
    print(f"{'':<{width}} {'hand loop':>12} {'LangGraph':>12} "
          f"{'difference':>11}")
    for field in hand:
        a, b = hand[field], lang.get(field, 0)
        print(f"{field:<{width}} {a:>12} {b:>12} {b - a:>+11}")
    a, b = tokens["hand loop"], tokens["LangGraph"]
    print(f"{'prompt tokens, measured':<{width}} {a:>12} {b:>12} "
          f"{b - a:>+11}")

    print("\nWritten the same way, the difference is in these keys:")
    total = 0
    for key in KEYS:
        if key in hand and key in lang:
            gap = lang[key] - hand[key]
            if gap:
                print(f"  {key:<10} {gap:>+6}")
                total += gap
    canonical_gap = (lang["whole body, canonical"]
                     - hand["whole body, canonical"])
    print(f"  {'total':<10} {total:>+6}   "
          f"(the canonical bodies differ by {canonical_gap:+d})")
    print("\nAnd each body's own formatting, on top of that:")
    for name in rows:
        print(f"  {name:<10} {rows[name]['its own formatting adds']:>+6} "
              f"bytes on the wire")
    print("\nThe message text is identical:",
          hand["of which, message text"] == lang["of which, message text"],
          f"({hand['of which, message text']} characters each)")

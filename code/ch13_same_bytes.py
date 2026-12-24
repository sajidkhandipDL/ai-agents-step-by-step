# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same bytes, twice, and two different answers.

Running the LangGraph agent three times sent Ollama byte-identical
requests each time (ch13_wire.py saved them; the SHA-256 of all three
second requests matched), with temperature 0 and seed 42. The first
run's reply was 194 tokens, the other two 177.

This script takes that one saved request and sends it on its own, and
then again straight after the request that came before it in the
conversation. Nothing else changes. If the reply depends on what the
server was asked just before, the two groups disagree.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_same_bytes.py
"""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

WIRE = Path(__file__).parent / "outputs" / "ch13" / "wire"
FIRST = WIRE / "langgraph_01_api_chat.json"   # step 1 of the conversation
SECOND = WIRE / "langgraph_02_api_chat.json"  # step 2, the one under test
OTHER = WIRE / "hand loop_02_api_chat.json"   # the same step, other agent
HOST = "http://localhost:11434"
ROUNDS = 3


def send(body):
    """Send one saved body, streamed or not, and collect the reply."""
    request = urllib.request.Request(
        HOST + "/api/chat", data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    text, wrote, read = "", None, None
    with urllib.request.urlopen(request, timeout=600) as reply:
        for line in reply:
            if not line.strip():
                continue
            piece = json.loads(line)
            text += piece.get("message", {}).get("content", "")
            if piece.get("done"):
                wrote = piece.get("eval_count")
                read = piece.get("prompt_eval_count")
    return {"read": read, "wrote": wrote, "text": text,
            "sha": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]}


def unload(model):
    urllib.request.urlopen(urllib.request.Request(
        HOST + "/api/generate",
        data=json.dumps({"model": model, "keep_alive": 0}).encode("utf-8"),
        headers={"Content-Type": "application/json"}), timeout=120).read()
    time.sleep(2)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    first = json.loads(FIRST.read_text(encoding="utf-8"))
    second = json.loads(SECOND.read_text(encoding="utf-8"))
    raw = SECOND.read_bytes()
    print(f"The request under test: {SECOND.name}, {len(raw)} bytes, "
          f"sha {hashlib.sha256(raw).hexdigest()[:16]}")
    print(f"model {second['model']}, options {second['options']}, "
          f"stream {second.get('stream')}\n")
    print(f"{'what came before':<28} {'round':>5} {'read':>6} "
          f"{'wrote':>6}  sha256 of the reply")
    groups = {}
    for label, warm_up in [("nothing, model just unloaded", None),
                           ("the step 1 request", first)]:
        for round_number in range(1, ROUNDS + 1):
            unload(second["model"])
            if warm_up is not None:
                send(warm_up)
            result = send(second)
            print(f"{label:<28} {round_number:>5} {result['read']:>6} "
                  f"{result['wrote']:>6}  {result['sha']}")
            groups.setdefault(label, []).append(result["sha"])
    labels = list(groups)
    print(f"\neach group repeatable: "
          f"{[len(set(groups[name])) == 1 for name in labels]}")
    print(f"the two groups agree:  "
          f"{set(groups[labels[0]]) == set(groups[labels[1]])}")

    # The other half of the surprise: the hand loop's step 2 is a
    # different request, 3,409 bytes against 3,227, because the two
    # write the tool call, the tool result and their JSON differently
    # (Section 13.7 takes it apart).
    # Asked on its own, does it come back with a different answer?
    other = json.loads(OTHER.read_text(encoding="utf-8"))
    print(f"\n\nTwo different requests, each asked with nothing before "
          f"it:\n")
    print(f"{'request':<34} {'bytes':>6} {'read':>6} {'wrote':>6}  "
          f"sha256 of the reply")
    alone = {}
    for path, body in [(SECOND, second), (OTHER, other)]:
        name, raw_size = path.name, len(path.read_bytes())
        unload(body["model"])
        result = send(body)
        alone[name] = result["sha"]
        print(f"{name:<34} {raw_size:>6} {result['read']:>6} "
              f"{result['wrote']:>6}  {result['sha']}")
    same = len(set(alone.values())) == 1
    print(f"\nsame reply from both: {same}")
    unload(second["model"])

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Does a freshly loaded model answer the same as a warm one?

In the timed comparison (ch13_compare.py) the first run of two of the
three agents differed from their next two runs, on the question whose
second request is long. Each agent's three short-question runs agreed,
and ch06_tools.arxiv_search returns the same bytes every time
(outputs/ch13/arxiv_repeat_run.txt), so neither the tool nor the
network explains it.

This script sends one real request, saved from the wire by
ch13_wire.py, several times: once with the model just unloaded, then
again while it stays in memory. Everything else is fixed, including
seed 42 and temperature 0.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_cold_start.py
"""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
BODY = HERE / "outputs" / "ch13" / "wire" / "hand loop_02_api_chat.json"
HOST = "http://localhost:11434"
ROUNDS = 3


def post(path, body):
    request = urllib.request.Request(
        HOST + path, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as reply:
        return json.load(reply)


def unload(model):
    post("/api/generate", {"model": model, "keep_alive": 0})
    time.sleep(2)


def ask(body):
    answer = post("/api/chat", body)
    text = answer["message"].get("content", "")
    return {"read": answer.get("prompt_eval_count"),
            "wrote": answer.get("eval_count"),
            "seconds": answer.get("total_duration", 0) / 1e9,
            "sha": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
            "text": text}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    body = json.loads(BODY.read_text(encoding="utf-8"))
    print(f"One saved request, {BODY.name}, sent {ROUNDS} times cold "
          f"and {ROUNDS} times warm.")
    print(f"model {body['model']}, options {body['options']}\n")
    print(f"{'load':<6} {'round':>5} {'read':>6} {'wrote':>6} "
          f"{'s':>6}  sha256 of the reply")
    results = {}
    for load in ("cold", "warm"):
        for round_number in range(1, ROUNDS + 1):
            if load == "cold":
                unload(body["model"])
            result = ask(body)
            print(f"{load:<6} {round_number:>5} {result['read']:>6} "
                  f"{result['wrote']:>6} {result['seconds']:>6.1f}  "
                  f"{result['sha']}")
            results.setdefault(load, []).append(result)
    cold = {r["sha"] for r in results["cold"]}
    warm = {r["sha"] for r in results["warm"]}
    print(f"\ncold replies all the same: {len(cold) == 1}")
    print(f"warm replies all the same: {len(warm) == 1}")
    print(f"cold and warm agree:       {cold == warm}")
    unload(body["model"])

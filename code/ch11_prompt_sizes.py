# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""How big is each request an agent sends? Read Ollama's server log and print,
for every chat request, how many tokens the prompt had, how many tokens the
window held when the reply ended, whether the window filled up so that Ollama
dropped older tokens to keep going, and how long the request took.

Ollama's log on Windows: %LOCALAPPDATA%\\Ollama\\server.log
The lines read here are worded as in Ollama 0.40.11; if another version words
them differently, the size columns show "-".
Usage:  python ch11_prompt_sizes.py <server.log or a saved excerpt> [from HH:MM:SS]
The start time is a 24-hour time with two digits, such as 01:46:00.
"""
import re
import sys

PROMPT = re.compile(r"task (\d+) \| new prompt, n_ctx_slot = (\d+).*task\.n_tokens = (\d+)")
DONE = re.compile(r"task (\d+) \| stop processing: n_tokens = (\d+), truncated = (\d)")
REQUEST = re.compile(r"\[GIN\] \S+ - (\S+) \| (\d+) \|\s+(\S+) \|.*POST\s+\"(\S+)\"")
CHAT = ("/api/chat", "/v1/chat/completions")
USES_MODEL = CHAT + ("/api/generate", "/v1/completions", "/api/embed", "/v1/embeddings")


def requests(lines):
    tasks, rows, latest = {}, [], None
    for line in lines:
        if m := PROMPT.search(line):          # a prompt reached the model
            latest = tasks[m[1]] = {"window": int(m[2]), "prompt": int(m[3])}
        elif m := DONE.search(line):          # the slot finished; may come after the reply
            if m[1] in tasks:                 # task numbers start again at 0 when a model loads
                tasks[m[1]].update(final=int(m[2]), truncated=m[3] == "1")
        elif (m := REQUEST.search(line)) and m[4] in USES_MODEL:
            if m[4] in CHAT:                  # Ollama logs a request when it ends, after its prompt
                rows.append({"time": m[1], "status": m[2], "took": m[3], "size": latest or {}})
            latest = None
    for row in rows:                          # sizes are complete once every line is read
        size = row.pop("size")
        yield {**row, **size}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
        rows = list(requests(f))
    if len(sys.argv) > 2:                     # skip requests before the session began
        rows = [r for r in rows if r["time"] >= sys.argv[2]]
    print(f"{'time':9} {'status':6} {'took':>9} {'window':>7} {'prompt':>7} {'at end':>7}  full?")
    for r in rows:
        print(f"{r['time']:9} {r['status']:6} {r['took']:>9} {r.get('window', '-'):>7} "
              f"{r.get('prompt', '-'):>7} {r.get('final', '-'):>7}  "
              f"{'yes' if r.get('truncated') else ''}")

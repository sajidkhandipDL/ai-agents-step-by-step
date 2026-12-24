# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The meter: one proxy that records every model call a team makes.

Chapter 13 put a proxy in front of Ollama to see what each framework sent
(ch13_wire.py). This one counts instead of saving. Every process in the
team sends its model calls to this one address, with its own role as the
first part of the path:

    http://127.0.0.1:11435/writer/api/chat

The proxy takes the role off the front, passes the rest to Ollama
unchanged, and writes one line of JSON per call: the role, the path, when
the request arrived, when the reply left, and the token counts Ollama
reports. Nothing is changed on the way through.

That log is the only place that sees every call. A wrapper around chat()
in ch03_client.py would miss two kinds of call: the judge of Chapter 8,
which builds its own request in ch08_check.chat_json, and the embedding
model of Chapter 7, which is a different model on a different path.

Two lines whose times overlap are how Section 14.4 answers whether two
agents sharing one Ollama really run at the same time. The server is
threaded for that reason: a single-threaded proxy would serialize the
requests itself and the answer would be about the proxy.

    python -X utf8 ch14_meter.py outputs/ch14/<name>_meter.jsonl
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 11435
OLLAMA = "http://127.0.0.1:11434"
START = time.time()                   # one clock for every role
log_path = None
log_lock = threading.Lock()


def record(entry):
    """One line of JSON per model call, flushed at once."""
    with log_lock:
        with open(log_path, "a", encoding="utf-8") as log:
            log.write(json.dumps(entry) + "\n")
            log.flush()


def split_role(path):
    """"/writer/api/chat" becomes ("writer", "/api/chat")."""
    parts = path.split("/", 2)
    if len(parts) < 3:
        return "unknown", path
    return parts[1], "/" + parts[2]


def kind_of(path, entry):
    """Which of the book's five kinds of model call this is.

    Section 14.4 needs this because a total is not an explanation. All
    five go to the same model, and all five are the same program's doing,
    but they are not the same work: the loop searches, the judge of
    Chapter 8 passes one sentence at a time, and Chapter 7's embedding
    model is not even the same model.
    """
    if path.endswith("/api/embed"):
        return "embed"
    if entry.get("tools"):
        return "loop"
    keys = entry.get("format_keys") or []
    if "supported" in keys:
        return "judge"
    if "questions" in keys or "steps" in keys:
        return "plan"
    return "draft"


class Meter(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        role, path = split_role(self.path)
        body = self.rfile.read(int(self.headers["Content-Length"]))
        arrived = time.time() - START
        status, answer = 200, b"{}"
        try:
            request = urllib.request.Request(
                OLLAMA + path, data=body,
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=900) as reply:
                answer = reply.read()
        except urllib.error.HTTPError as error:
            status, answer = error.code, error.read()
        finished = time.time() - START
        self.save(role, path, body, answer, arrived, finished, status)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)

    def save(self, role, path, body, answer, arrived, finished, status):
        """What Ollama reported, plus what was asked of it."""
        entry = {"role": role, "path": path, "status": status,
                 "arrived": round(arrived, 3),
                 "finished": round(finished, 3),
                 "wall_seconds": round(finished - arrived, 3),
                 "request_bytes": len(body)}
        try:
            sent = json.loads(body)
            entry["model"] = sent.get("model")
            entry["options"] = sent.get("options")
            entry["tools"] = len(sent.get("tools") or [])
            entry["messages"] = len(sent.get("messages") or [])
            schema = sent.get("format")
            entry["format_keys"] = sorted(
                (schema.get("properties") or {}).keys()
            ) if isinstance(schema, dict) else []
            entry["kind"] = kind_of(path, entry)
        except ValueError:
            pass
        try:
            got = json.loads(answer)
            entry["prompt_tokens"] = got.get("prompt_eval_count", 0)
            entry["output_tokens"] = got.get("eval_count", 0)
            entry["model_seconds"] = round(
                got.get("total_duration", 0) / 1e9, 3)
        except ValueError:
            pass
        record(entry)

    def log_message(self, *args):
        pass                          # the log file is the record


def start(path, port=PORT):
    """Start the meter in this process; returns the server."""
    global log_path
    log_path = path
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    open(path, "w", encoding="utf-8").close()
    server = ThreadingHTTPServer(("127.0.0.1", port), Meter)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def rotate(path):
    """Send the next calls to a new log file.

    The meter runs inside the measuring program, so one assignment gives
    each run of Section 14.4 a log of its own, with the researchers'
    processes still up and still pointing at the same port.
    """
    global log_path
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with log_lock:
        open(path, "w", encoding="utf-8").close()
        log_path = path
    return path


def read(path):
    """The log back as a list of calls."""
    with open(path, encoding="utf-8") as log:
        return [json.loads(line) for line in log if line.strip()]


def group(calls, field):
    """Sum the tokens and seconds under one field, such as role or kind."""
    out = {}
    for call in calls:
        row = out.setdefault(call.get(field, "unknown"), {
            "calls": 0, "prompt_tokens": 0, "output_tokens": 0,
            "peak_prompt": 0, "model_seconds": 0.0})
        row["calls"] += 1
        row["prompt_tokens"] += call.get("prompt_tokens", 0)
        row["output_tokens"] += call.get("output_tokens", 0)
        row["peak_prompt"] = max(row["peak_prompt"],
                                 call.get("prompt_tokens", 0))
        row["model_seconds"] = round(
            row["model_seconds"] + call.get("model_seconds", 0.0), 2)
    return out


def totals(calls):
    """Per-role and per-kind totals, and how much of it overlapped."""
    roles = group(calls, "role")
    return {"roles": roles, "kinds": group(calls, "kind"),
            "overlap_seconds": overlap(calls),
            "calls": len(calls),
            "prompt_tokens": sum(r["prompt_tokens"]
                                 for r in roles.values()),
            "output_tokens": sum(r["output_tokens"]
                                 for r in roles.values()),
            "wall_seconds": round(
                max((c["finished"] for c in calls), default=0)
                - min((c["arrived"] for c in calls), default=0), 1)}


def overlap(calls):
    """Seconds during which two or more calls were outstanding at once.

    Read this carefully, because the obvious reading is wrong. The proxy
    knows when a request arrived and when its reply left, so a request
    waiting in Ollama's queue counts as outstanding. A non-zero number
    therefore does **not** mean two requests were being generated at the
    same time; it means two were in the air, one of them possibly just
    queued.

    To tell generation from queueing, compare the model time Ollama
    reports for those calls against the length of the window: if two
    were really generating at once, the model time inside the window
    exceeds the window. Section 14.4 does that, and on this PC the ratio
    came out at 0.50 to 0.72, so they were queued and not parallel.
    """
    edges = []
    for call in calls:
        edges.append((call["arrived"], 1))
        edges.append((call["finished"], -1))
    edges.sort()
    busy, seconds, since = 0, 0.0, None
    for when, change in edges:
        if busy >= 2 and since is not None:
            seconds += when - since
        busy += change
        since = when
    return round(seconds, 3)


def chat_json_at(url):
    """Chapter 8's chat_json, sent to `url` instead of straight to Ollama.

    ch08_check.py writes its address into the function, so there is no
    constant to change. This is the same function with one line different,
    and Section 14.4 says why it has to exist: the judge is a model call
    too, and a chapter that leaves it out of the team's bill is wrong.
    """
    def chat_json(system, user, schema):
        import ch08_check
        body = {"model": ch08_check.MODEL, "stream": False,
                "options": ch08_check.OPTIONS, "format": schema,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}]}
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=900) as response:
            return json.loads(json.load(response)["message"]["content"])
    return chat_json


def through_meter(role, port=PORT):
    """Point every model call this process makes at the meter.

    Three addresses and one function, which between them cover all four
    kinds of call the team makes: the loop's chat() of Chapter 3, the
    embedding model of Chapter 7, the judge of Chapter 8, and Chapter 8's
    planner and drafter, which go through chat() as well.
    """
    import ch03_client
    import ch07_embeddings
    import ch08_agent
    import ch08_check
    base = f"http://127.0.0.1:{port}/{role}"
    ch03_client.OLLAMA_URL = base + "/api/chat"
    ch07_embeddings.EMBED_URL = base + "/api/embed"
    ch08_check.chat_json = chat_json_at(base + "/api/chat")
    ch08_agent.chat_json = ch08_check.chat_json
    return base


if __name__ == "__main__":
    where = sys.argv[1] if len(sys.argv) > 1 else "outputs/ch14/meter.jsonl"
    start(where)
    print(f"Meter on http://127.0.0.1:{PORT}/<role>/api/chat")
    print(f"Writing {where}. Ctrl+C to stop.")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        print("stopped")

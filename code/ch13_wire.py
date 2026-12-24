# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What each of the three really sends to Ollama.

A small proxy sits between the agent and Ollama on port 11435. It saves
every request body to outputs/ch13/wire/ and passes it on unchanged, so
the files are what the model actually received: the system message, the
tool descriptions and the options object.

The three agents answer the same question with the same tools, the same
model, temperature 0 and seed 42. The bytes saved here are what each one
sent; Section 13.7 shows they are not the whole of the input.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_wire.py
"""
import json
import os
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PROXY_PORT = 11435
OLLAMA = "http://localhost:11434"
HERE = os.path.dirname(os.path.abspath(__file__))
WIRE = os.path.join(HERE, "outputs", "ch13", "wire")
label = "unlabelled"
seen = []


class Relay(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        seen.append((self.path, body))
        name = f"{label}_{len(seen):02d}{self.path.replace('/', '_')}.json"
        with open(os.path.join(WIRE, name), "wb") as saved:
            saved.write(body)
        request = urllib.request.Request(
            OLLAMA + self.path, data=body,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=600) as reply:
            answer = reply.read()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)

    def log_message(self, *args):
        pass                      # the saved files are the record


def start_proxy():
    server = ThreadingHTTPServer(("127.0.0.1", PROXY_PORT), Relay)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def through_proxy(name, run):
    """Run one agent with its Ollama address pointed at the proxy."""
    global label, seen
    label, seen = name, []
    run()
    return seen


def hand_loop(question):
    """Chapter 6's loop, with only the address changed."""
    import ch03_client
    import ch06_agent
    ch03_client.OLLAMA_URL = f"http://127.0.0.1:{PROXY_PORT}/api/chat"
    return ch06_agent.research(question)


def langgraph(question):
    import ch13_langgraph_agent
    ch13_langgraph_agent.HOST = f"http://127.0.0.1:{PROXY_PORT}"
    return ch13_langgraph_agent.research(question)


def agno(question):
    import ch13_agno_agent
    ch13_agno_agent.HOST = f"http://127.0.0.1:{PROXY_PORT}"
    return ch13_agno_agent.research(question)


def summarise(name, bodies):
    """One row: what the first request to the model contained."""
    path, body = bodies[0]
    sent = json.loads(body)
    messages = sent.get("messages", [])
    system = next((m["content"] for m in messages
                   if m.get("role") == "system"), "")
    tools = sent.get("tools") or []
    options = sent.get("options", {})
    return {"agent": name, "path": path, "requests": len(bodies),
            "system chars": len(system), "tools": len(tools),
            "tool schema chars": len(json.dumps(tools)),
            "options": json.dumps(options, sort_keys=True),
            "whole body chars": len(body)}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(WIRE, exist_ok=True)
    start_proxy()
    question = ("Find two recent arXiv papers on language model agents in "
                "agent-based simulation. Give their titles, authors, and "
                "dates.")
    rows = []
    for name, run in [("hand loop", hand_loop), ("langgraph", langgraph),
                      ("agno", agno)]:
        print(f"\n===== {name} =====")
        bodies = through_proxy(name, lambda: print(
            "Answer:", run(question)[:200].replace("\n", " "), "..."))
        rows.append(summarise(name, bodies))
    print("\nWhat the first request carried:\n")
    columns = list(rows[0])
    print(" | ".join(f"{c}" for c in columns))
    for row in rows:
        print(" | ".join(str(row[c]) for c in columns))

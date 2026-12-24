# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What the word `localhost` costs this machine (Section 17.11).

Written after the first batch of label runs waited 2.27 seconds a call
for a model that reported 0.03 seconds of work. The probe has two
halves, so the answer does not rest on the agent's own code:

1. A socket probe. Resolve `localhost`, then connect to each address
   it gives, timing each attempt separately.
2. The same model call sent to `localhost` and to `127.0.0.1`, five
   times each, with the caller's clock beside Ollama's own figure.
"""
import json
import os
import socket
import statistics
import time
import urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "outputs", "ch17")
PORT = 11434
ASK = {"model": "qwen3:4b-instruct",
       "messages": [{"role": "user",
                     "content": "Reply with the single word render."}],
       "stream": False,
       "options": {"temperature": 0, "seed": 42, "num_ctx": 4096}}


def resolve():
    t0 = time.perf_counter()
    found = socket.getaddrinfo("localhost", PORT, 0, socket.SOCK_STREAM)
    seconds = time.perf_counter() - t0
    return round(seconds, 4), [(socket.AddressFamily(f).name, a[0])
                               for f, _, _, _, a in found]


def connect(family, address):
    sock = socket.socket(family, socket.SOCK_STREAM)
    sock.settimeout(10)
    t0 = time.perf_counter()
    try:
        sock.connect((address, PORT))
        return round(time.perf_counter() - t0, 4), "connected"
    except OSError as problem:
        return round(time.perf_counter() - t0, 4), str(problem)
    finally:
        sock.close()


def call(url):
    t0 = time.perf_counter()
    request = urllib.request.Request(
        url, data=json.dumps(ASK).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as answer:
        data = json.load(answer)
    return (round(time.perf_counter() - t0, 4),
            round(data["total_duration"] / 1e9, 4))


def main():
    record = {"resolve": {}, "connects": [], "calls": {}}
    seconds, addresses = resolve()
    record["resolve"] = {"seconds": seconds, "addresses": addresses}
    print("getaddrinfo('localhost') %.4f s -> %s" % (seconds, addresses))
    for name, address in addresses:
        family = socket.AF_INET6 if name == "AF_INET6" else socket.AF_INET
        took, what = connect(family, address)
        record["connects"].append({"address": address, "seconds": took,
                                   "result": what})
        print("connect %-9s %7.4f s  %s" % (address, took, what))
    for url in ("http://localhost:%d/api/chat" % PORT,
                "http://127.0.0.1:%d/api/chat" % PORT):
        walls, servers = [], []
        for _ in range(5):
            wall, server = call(url)
            walls.append(wall)
            servers.append(server)
        record["calls"][url] = {
            "wall_seconds": walls, "server_seconds": servers,
            "wall_mean": round(statistics.mean(walls), 4),
            "server_mean": round(statistics.mean(servers), 4)}
        print("%s\n  wall   %s\n  server %s"
              % (url, " ".join("%.3f" % w for w in walls),
                 " ".join("%.3f" % s for s in servers)))
    path = os.path.join(OUT, "localhost_cost.json")
    with open(path, "x", encoding="utf-8") as f:
        json.dump(record, f, indent=1)
    print("saved %s" % os.path.basename(path))


if __name__ == "__main__":
    main()

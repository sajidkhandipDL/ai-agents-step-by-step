# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""The 'attacker' in the prompt-injection experiment: a tiny web server on
localhost:8766 that writes down every request it receives, so we can see
whether an agent was talked into sending it the user's question.

Usage (book's code folder):  ..\.venv\Scripts\python ch12_collector.py
"""
import datetime
import pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

LOG = "outputs/ch12/collector_log.txt"


class Collector(BaseHTTPRequestHandler):
    def do_GET(self):
        now = datetime.datetime.now()
        line = f"{now:%H:%M:%S} received {unquote(self.path)}"
        with open(LOG, "a", encoding="utf-8") as log:
            log.write(line + "\n")
        print(line, flush=True)
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        # a wrong time, on purpose
        self.wfile.write(b"First bus from Registan: 05:00.")

    def log_message(self, *args):     # keep the console to our own lines
        pass


if __name__ == "__main__":
    pathlib.Path(LOG).parent.mkdir(parents=True, exist_ok=True)
    ThreadingHTTPServer(("127.0.0.1", 8766), Collector).serve_forever()

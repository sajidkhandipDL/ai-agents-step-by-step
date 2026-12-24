# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""A stand-in that answers in the Bot API's shape. Not Telegram.

    py -X utf8 ch17_bot_stub.py 8099

Telegram needs a bot token, a token comes from signing in to
@BotFather, and no session of this book signs in to anything. So
Section 17.9 is documented from Telegram's own pages rather than run
against Telegram - and the one thing documentation cannot show is
whether the program works. This server exists for that, and for
nothing else.

It answers two of the Bot API's methods, `getMe` and `sendMessage`,
in the shape the documentation gives: a JSON object with `ok` and
`result`, or `ok` false with `error_code` and `description`. It
checks that the path begins with `/bot<something>`, and it prints
every request it is given so a reader can see what their own code
sends. It speaks HTTP on 127.0.0.1 and knows nothing about Telegram.

What it is not: it is not a test of Telegram, it does not prove a
message would be delivered, and nothing it answers is evidence about
Telegram's behaviour. The real base URL is
`https://api.telegram.org/bot<token>/METHOD`, and swapping this one
for that is the change Section 17.9 points at.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

SEEN = []


class Stub(BaseHTTPRequestHandler):
    server_version = "ch17-bot-stub/1.0"

    def log_message(self, fmt, *args):
        pass

    def _answer(self, code, payload):
        body = json.dumps(payload).encode("ascii")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _method(self):
        parts = urlparse(self.path).path.strip("/").split("/")
        if len(parts) != 2 or not parts[0].startswith("bot"):
            return None, None
        return parts[0][3:], parts[1]

    def do_GET(self):
        token, method = self._method()
        if method is None:
            return self._answer(404, {"ok": False, "error_code": 404,
                                      "description": "Not Found"})
        query = {k: v[0] for k, v in
                 parse_qs(urlparse(self.path).query).items()}
        self.handle_call(token, method, query)

    def do_POST(self):
        token, method = self._method()
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8") if length else ""
        kind = (self.headers.get("Content-Type") or "").split(";")[0]
        if kind == "application/json":
            fields = json.loads(raw) if raw else {}
        else:
            fields = {k: v[0] for k, v in parse_qs(raw).items()}
        if method is None:
            return self._answer(404, {"ok": False, "error_code": 404,
                                      "description": "Not Found"})
        self.handle_call(token, method, fields, kind)

    def handle_call(self, token, method, fields, kind="query string"):
        SEEN.append({"method": method, "encoding": kind,
                     "token_length": len(token), "fields": fields})
        # flush, because a scheduled run reads this through a pipe and
        # a buffered line is a line nobody sees until the end
        print("%-12s as %-24s %s" % (method, kind, json.dumps(fields)),
              flush=True)
        if not token:
            return self._answer(401, {
                "ok": False, "error_code": 401,
                "description": "Unauthorized"})
        if method == "getMe":
            return self._answer(200, {"ok": True, "result": {
                "id": 1, "is_bot": True, "first_name": "Stub",
                "username": "not_a_real_bot"}})
        if method == "sendMessage":
            if "chat_id" not in fields or "text" not in fields:
                return self._answer(400, {
                    "ok": False, "error_code": 400,
                    "description": "Bad Request: message text is "
                                   "empty"})
            return self._answer(200, {"ok": True, "result": {
                "message_id": len(SEEN), "date": 0,
                "chat": {"id": fields["chat_id"], "type": "private"},
                "text": fields["text"]}})
        self._answer(404, {"ok": False, "error_code": 404,
                           "description": "Not Found: method not "
                                          "found"})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8099
    print("stand-in Bot API on http://127.0.0.1:%d (not Telegram)"
          % port)
    HTTPServer(("127.0.0.1", port), Stub).serve_forever()

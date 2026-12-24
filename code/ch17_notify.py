# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Send the run's report to a chat, in the Bot API's own shape.

    py -X utf8 ch17_notify.py "one line of report"

Telegram's documentation, read on November 20, 2026, gives the form
of every call as `https://api.telegram.org/bot<token>/METHOD_NAME`,
accepts GET and POST, and lists four ways of passing parameters: the
query string, `application/x-www-form-urlencoded`,
`application/json`, and `multipart/form-data` for files.

The token goes in exactly one place - the path, straight after the
letters `bot` - and nowhere else: no header, no parameter, no body
field. That is the credential wall for this automation, and it is one
line of one URL.

So `BASE` is the only thing that changes between what this chapter
can run and what a reader runs:

    here      http://127.0.0.1:8099/bot<anything>   (ch17_bot_stub.py)
    a reader  https://api.telegram.org/bot<token>

`CH17_TELEGRAM_BASE` sets it, and this file refuses to send to
api.telegram.org, because supplying a real token is a person's job
and a program that would use one if it found one is not a program
that respects the rule.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("CH17_TELEGRAM_BASE",
                      "http://127.0.0.1:8099/botSTAND-IN-NO-TOKEN")
CHAT = os.environ.get("CH17_TELEGRAM_CHAT", "100200300")


def call(method, fields, base=None, as_json=True, timeout=20):
    """One Bot API call: POST <base>/<method> with the fields."""
    base = base or BASE
    if "api.telegram.org" in base:
        raise SystemExit(
            "this file does not talk to Telegram: a real call needs "
            "a bot token, and getting one means signing in")
    url = "%s/%s" % (base.rstrip("/"), method)
    if as_json:
        data = json.dumps(fields).encode("utf-8")
        headers = {"Content-Type": "application/json"}
    else:
        data = urllib.parse.urlencode(fields).encode("ascii")
        headers = {"Content-Type":
                   "application/x-www-form-urlencoded"}
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as a:
            return a.status, json.load(a)
    except urllib.error.HTTPError as refused:
        return refused.code, json.load(refused)


def notify(text, chat=CHAT, base=None):
    """What an automation sends at the end of a run."""
    return call("sendMessage", {"chat_id": chat, "text": text[:4096],
                                "disable_notification": False},
                base=base)


if __name__ == "__main__":
    line = sys.argv[1] if len(sys.argv) > 1 else "Run finished."
    status, me = call("getMe", {})
    print("getMe       -> HTTP %d %s" % (status, json.dumps(me)))
    status, said = notify(line)
    print("sendMessage -> HTTP %d %s" % (status, json.dumps(said)))
    status, bad = call("sendMessage", {"chat_id": CHAT})
    print("no text     -> HTTP %d %s" % (status, json.dumps(bad)))

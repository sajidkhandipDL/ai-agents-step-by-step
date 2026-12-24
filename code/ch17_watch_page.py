# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Tell me when something on a public page moves (Section 17.10).

    py -X utf8 ch17_watch_page.py            # look, compare, report
    py -X utf8 ch17_watch_page.py --forget   # start again from empty

This is the honest version of the price watcher everybody asks for.
It reads one public endpoint, pulls out one number, compares it with
the number it saw last time, and says something only when the move is
bigger than a figure you chose in advance.

Three rules it keeps, all of them Chapter 12's:

- A gate. The host has to be in ALLOWED or nothing is fetched, so a
  bug or a redirect cannot send this at some other site.
- Read-only. One GET, no form, no sign-in, nothing posted.
- A User-Agent that says what this is, with no address in it.

And one rule of its own: a watcher that reports every run is not a
watcher, it is a newsletter nobody reads. THRESHOLD is what makes it
worth waking up for.
"""
import argparse
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "outputs", "ch17", "state", "page.json")
URL = "https://cbu.uz/en/arkhiv-kursov-valyut/json/USD/"
ALLOWED = ("cbu.uz",)
AGENT = ("AI-Agents-Book-Chapter17/1.0 (educational example; "
         "read-only; one request a run)")
THRESHOLD = 10.0  # so'm to the dollar


def gate(url):
    host = urllib.parse.urlparse(url).hostname or ""
    if host not in ALLOWED:
        raise SystemExit("refusing %s: host not in the allowed list"
                         % host)
    return url


def look(url=URL, timeout=30):
    request = urllib.request.Request(gate(url),
                                     headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        body = json.load(answer)
        status = answer.status
    row = body[0]
    return {"rate": float(row["Rate"]), "date": row["Date"],
            "diff": float(row["Diff"]), "currency": row["Ccy"],
            "http": status,
            "read_at": datetime.now(timezone.utc).isoformat(
                timespec="seconds")}


def remembered():
    if not os.path.exists(STATE):
        return None
    with open(STATE, encoding="utf-8") as f:
        return json.load(f)


def remember(seen):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(seen, f, indent=1)


def compare(before, now, threshold=THRESHOLD):
    if before is None:
        return ("first look", "nothing to compare with yet: %s %.2f "
                "on %s" % (now["currency"], now["rate"], now["date"]))
    moved = now["rate"] - before["rate"]
    line = ("%s went from %.2f on %s to %.2f on %s, a move of %+.2f"
            % (now["currency"], before["rate"], before["date"],
               now["rate"], now["date"], moved))
    if abs(moved) < threshold:
        return ("quiet", line + ", under the %.2f that is worth a "
                "message" % threshold)
    return ("moved", line)


def main(forget=False):
    if forget and os.path.exists(STATE):
        os.remove(STATE)
    before = remembered()
    now = look()
    verdict, line = compare(before, now)
    # The baseline moves only when something was worth saying. The
    # first version of this saved every run, so a rate drifting by
    # nine so'm a day against a threshold of ten was compared with
    # yesterday every morning and never reported at all. A watcher
    # that forgets where it started cannot see a slow move.
    if verdict != "quiet":
        remember(now)
    print("%s: %s" % (verdict, line))
    return verdict, line


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--forget", action="store_true")
    main(ap.parse_args().forget)

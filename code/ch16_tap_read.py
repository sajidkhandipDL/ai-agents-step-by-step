# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Read a tap log and print what crossed the pipe, in order.

  py -X utf8 ch16_tap_read.py outputs/ch16/tap_x.jsonl

One row per line of traffic: the second it happened, which way it went,
the method or the kind of reply, the JSON-RPC id, and the byte count.
Then three totals, and the size of the message that carries the tool
descriptions, which is the one that lands in the model's prompt.
"""
import json
import sys

ARROWS = {"host->server": "-->", "server->host": "<--", "tap": "   "}


def label(record):
    """What to call this line: its method, or the kind of reply."""
    if "method" in record:
        return record["method"]
    if record.get("kind") == "result":
        return "result"
    if record.get("kind") == "error":
        return "error"
    if record["dir"] == "tap":
        return "tap note"
    return "?"


def main(path):
    records = [json.loads(line) for line in open(path, encoding="utf-8")]
    print(f"{'#':>3} {'at':>8}  dir {'what':<28} {'id':>4} {'bytes':>7}")
    for number, record in enumerate(records, 1):
        if record["dir"] == "tap":
            note = record.get("message") or record.get("text")
            print(f"{number:>3} {record['at']:>8.3f}  --- {note}")
            continue
        print(f"{number:>3} {record['at']:>8.3f}  "
              f"{ARROWS[record['dir']]} {label(record):<28} "
              f"{str(record.get('id', '')):>4} {record['bytes']:>7}")
    traffic = [r for r in records if r["dir"] != "tap"]
    out = sum(r["bytes"] for r in traffic if r["dir"] == "host->server")
    back = sum(r["bytes"] for r in traffic if r["dir"] == "server->host")
    print(f"\nlines: {len(traffic)}   host to server: {out} bytes   "
          f"server to host: {back} bytes")
    for listing in traffic:
        if listing.get("kind") != "result":
            continue
        tools = listing["message"].get("result", {}).get("tools")
        if not isinstance(tools, list) or not tools:
            continue
        descriptions = sum(len(t.get("description", "")) for t in tools)
        print(f"tools/list reply: {listing['bytes']} bytes, "
              f"{len(tools)} tools, "
              f"{descriptions} characters of description")
    calls = [r for r in traffic if r.get("method") == "tools/call"]
    if calls:
        print(f"first tools/call at {calls[0]['at']:.3f} s, "
              f"after {traffic.index(calls[0])} earlier lines")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: ch16_tap_read.py <tap log>")
    main(sys.argv[1])

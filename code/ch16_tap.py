# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Sit between a host and an MCP server, and write down every line.

Chapter 9 read the messages between a client this book wrote and a
server this book wrote. A connector is neither: the host is goose or
n8n or Claude, and the server came from somebody else. This file is a
tap on the pipe between them, so the traffic can be read without
changing either side.

It is itself a command, so it goes wherever the server's command goes:

  py -X utf8 ch16_tap.py --log outputs/ch16/tap_x.jsonl -- <command...>

Everything after `--` is the real server. The tap starts it, passes
every byte through in both directions, and appends one JSON object per
line to the log: the time, the direction, the byte count, and the line
itself. Standard output carries only what the server said, because
anything else would break the protocol (Chapter 9, Section 9.3).

The log is opened with 'x', so a second run with the same name stops
rather than overwriting the evidence of the first.
"""
import argparse
import json
import subprocess
import sys
import threading
import time

START = time.time()


def write_record(log, lock, direction, raw, at):
    """One line of the log: what crossed, which way, and when."""
    record = {
        "at": round(at - START, 4),
        "dir": direction,
        "bytes": len(raw),
    }
    try:
        message = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        record["parsed"] = False
        record["text"] = raw.decode("utf-8", "replace").rstrip("\r\n")
    else:
        record["parsed"] = True
        for field in ("id", "method"):
            if isinstance(message, dict) and field in message:
                record[field] = message[field]
        if isinstance(message, dict):
            for field in ("result", "error", "params"):
                if field in message:
                    record["kind"] = field
                    break
        record["message"] = message
    with lock:
        log.write(json.dumps(record) + "\n")
        log.flush()


def pump(src, dst, log, lock, direction):
    """Copy one direction line by line, logging each line."""
    for raw in iter(src.readline, b""):
        at = time.time()
        if dst is not None:
            dst.write(raw)
            dst.flush()
        write_record(log, lock, direction, raw, at)
    if dst is not None:
        try:
            dst.close()
        except OSError:
            pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        raise SystemExit("usage: ch16_tap.py --log FILE -- <server command>")

    # The log is opened before the server is started, so a name that is
    # already taken stops the run instead of leaving a server behind it.
    with open(args.log, "x", encoding="utf-8") as log:
        server = subprocess.Popen(command, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=None)
        lock = threading.Lock()
        write_record(log, lock, "tap", json.dumps(
            {"server_command": command}).encode("utf-8"), time.time())
        threads = [
            threading.Thread(target=pump, args=(
                sys.stdin.buffer, server.stdin, log, lock, "host->server")),
            threading.Thread(target=pump, args=(
                server.stdout, sys.stdout.buffer, log, lock,
                "server->host")),
        ]
        for thread in threads:
            thread.daemon = True
            thread.start()
        code = server.wait()
        for thread in threads:
            thread.join(timeout=2)
        write_record(log, lock, "tap", json.dumps(
            {"server_exit": code}).encode("utf-8"), time.time())
    return code


if __name__ == "__main__":
    sys.exit(main())

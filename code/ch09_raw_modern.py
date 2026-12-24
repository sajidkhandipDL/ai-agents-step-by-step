# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same server, spoken to in the 2026-07-28 revision of MCP.

There is no initialize handshake: every request carries the protocol
version (and who is asking) in its own _meta field, so the server can
answer each request on its own.
"""
import json
import subprocess
import sys

VERSION = "2026-07-28"
META = {"io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientInfo": {"name": "by-hand",
                                               "version": "0.1"},
        "io.modelcontextprotocol/clientCapabilities": {}}

server = subprocess.Popen([sys.executable, "ch09_server.py"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8")


def ask(id_, method, params=None, width=300):
    message = {"jsonrpc": "2.0", "id": id_, "method": method,
               "params": dict(params or {}, _meta=META)}
    print("SENT    ", json.dumps(message)[:width])
    server.stdin.write(json.dumps(message) + "\n")
    server.stdin.flush()
    line = server.stdout.readline()
    print("RECEIVED", line[:width].rstrip() + (" ..." if len(line) > width else ""))
    return json.loads(line)


ask(1, "server/discover")
ask(2, "tools/call", {"name": "calculate",
                      "arguments": {"expression": "2 ** 10"}})
server.stdin.close()
server.wait()

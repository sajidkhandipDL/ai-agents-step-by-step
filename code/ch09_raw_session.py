# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Talk to the MCP server by hand: plain JSON lines over stdin and stdout.

No MCP library on this side. Each message is one line of JSON-RPC 2.0;
every request carries an id, and the reply carries the same id back.
"""
import json
import subprocess
import sys

server = subprocess.Popen([sys.executable, "ch09_server.py"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8")


def send(message):
    line = json.dumps(message)
    print("SENT    ", line)
    server.stdin.write(line + "\n")
    server.stdin.flush()


def receive(width=300):
    line = server.stdout.readline()
    print("RECEIVED", line[:width].rstrip() + (" ..." if len(line) > width else ""))
    return json.loads(line)


send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
      "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                 "clientInfo": {"name": "by-hand", "version": "0.1"}}})
receive()
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
tools = receive(width=160)["result"]["tools"]
print("TOOLS:   ", [t["name"] for t in tools])
send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
      "params": {"name": "calculate",
                 "arguments": {"expression": "1302 * 0.10 + 151 * 0.50"}}})
receive()
server.stdin.close()
server.wait()

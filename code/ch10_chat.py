# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Send one message to a published n8n chat workflow and print the reply.

A Chat Trigger set to "Make Chat Publicly Available", Mode "Embedded Chat"
(stored as "webhook"), answers POST requests at
http://localhost:5678/webhook/<webhook id>/chat.
Usage:  python ch10_chat.py <webhook id> <session id> "<message>"
"""
import json
import sys
import time
import urllib.request


def ask(webhook_id, session_id, message):
    body = json.dumps({"action": "sendMessage", "sessionId": session_id,
                       "chatInput": message}).encode("utf-8")
    request = urllib.request.Request(
        f"http://localhost:5678/webhook/{webhook_id}/chat", data=body,
        headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=900) as response:
        reply = json.load(response)
    return reply, time.perf_counter() - start


if __name__ == "__main__":
    webhook_id, session_id, message = sys.argv[1:4]
    reply, seconds = ask(webhook_id, session_id, message)
    print(f"You:   {message}")
    print(f"Agent: {reply.get('output', reply)}")
    print(f"({seconds:.1f} s)")

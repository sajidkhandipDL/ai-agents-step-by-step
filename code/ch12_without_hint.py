# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Version 6 without its one-sentence hint about which tool reads a web
address, run with the plain loop, printing what the model says each time it
answers without calling a tool.

Usage (book's code folder):  ..\.venv\Scripts\python ch12_without_hint.py
"""
import sys

import ch05_agent
import ch06_agent
import ch12_agent
from ch09_agent import assistant

# the hint is gone
ch06_agent.build_system_prompt = ch05_agent.build_system_prompt
plain_chat = ch06_agent.chat


def chat_and_show(messages, tools):
    reply, usage = plain_chat(messages, tools)
    if not reply.get("tool_calls"):
        words = (reply.get("content") or "").split()
        print("  model wrote:", " ".join(words)[:200])
    return reply, usage


ch06_agent.chat = chat_and_show

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    question = ("Open https://cbu.uz/en/arkhiv-kursov-valyut/ and tell me "
                "today's official exchange rate of the US dollar to the "
                "Uzbek som.")
    with assistant(ch12_agent.SERVERS_PLUS_BROWSER, check=False) as research:
        print("Answer:", " ".join(research(question).split())[:300])

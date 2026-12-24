# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 2, step 7: the loop refuses to accept an answer until every
required tool has been called, and its push-back names the missing one."""
import json
from datetime import date

import ch06_agent
from ch03_client import chat
from ch05_agent import build_system_prompt
from ch09_agent import SERVERS, assistant

URL = "http://127.0.0.1:8000/mcp"
QUESTION = ("What is the capital of Uzbekistan, and how is its Uzbek name "
            "written in the 2026 Uzbek Latin alphabet?")


def research_requiring(question, required, max_steps=8):
    system = build_system_prompt(date.today()).replace(
        "with the wikipedia_search tool", "with your tools")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": question}]
    called = set()
    for step in range(1, max_steps + 1):
        reply, _ = chat(messages, ch06_agent.TOOLS)
        messages.append(reply)
        if not reply.get("tool_calls"):
            missing = [t for t in required if t not in called]
            if not missing:
                return reply["content"]
            print(f"step {step}: answered without calling {missing[0]}; "
                  "sent back")
            messages.append({"role": "user", "content":
                             f"You have not called {missing[0]} yet. Call "
                             f"it, then answer."})
            continue
        for call in reply["tool_calls"]:
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            result = ch06_agent.run_tool(name, args)
            print(f"step {step}: {name}({json.dumps(args, ensure_ascii=False)})"
                  f" -> {result[:90]!r}")
            messages.append({"role": "tool", "tool_name": name,
                             "content": result})
            called.add(name)
    return f"Stopped after {max_steps} steps without an answer."


if __name__ == "__main__":
    with assistant(dict(SERVERS, alphabet=URL), check=False):
        answer = research_requiring(
            QUESTION, ["search_passages", "to_new_alphabet"])
        print("Answer:", answer)

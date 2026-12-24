# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Research assistant, first try: a model, one tool, and a loop.

Chapter 3 shows why this version fails.
"""
import json

from ch03_client import chat
from ch03_tools import RUN, TOOLS

SYSTEM = ("You are a research assistant. Look facts up with the "
          "wikipedia_search tool instead of answering from memory. Answer "
          "in one or two sentences and name the article you used.")
MAX_STEPS = 5                       # stopping rule: never loop forever


def research(question):
    # The conversation so far is the agent's memory.
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": question}]
    for step in range(1, MAX_STEPS + 1):
        reply, usage = chat(messages, TOOLS)                 # THINK
        messages.append(reply)
        print(f"step {step}: read {usage['prompt_tokens']} tokens, "
              f"wrote {usage['output_tokens']}, {usage['seconds']:.1f} s")
        if not reply.get("tool_calls"):      # no tool wanted: finished
            return reply["content"]
        for call in reply["tool_calls"]:                     # ACT
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            print("  tool call:", json.dumps(call["function"]))
            result = RUN[name](**args)
            print("  tool result:", result[:150].replace("\n", " "), "...")
            messages.append({"role": "tool", "tool_name": name,
                             "content": result})             # SENSE
    return f"Stopped after {MAX_STEPS} steps without an answer."


if __name__ == "__main__":
    question = "Who won the 2026 FIFA World Cup?"
    print("Question:", question)
    print("Answer:", research(question))

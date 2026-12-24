# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Research assistant, version 2: three tools, and tool errors go back to
the model as text instead of stopping the program.
"""
import json
from datetime import date

from ch03_client import chat
from ch05_agent import build_system_prompt
from ch06_tools import RUN, TOOLS

MAX_STEPS = 6
PUSH_BACK = ("You have not used a tool yet. "
             "Call one of your tools first, then answer.")


def run_tool(name, args):
    """Run one tool call; any problem comes back as text for the model."""
    if name not in RUN:
        return f"Error: there is no tool called {name}."
    try:
        return RUN[name](**args)
    except TypeError as error:            # wrong or missing arguments
        return f"Error: bad arguments for {name}: {error}"
    except OSError as error:              # network down, site unreachable
        return f"Error: {name} could not reach its service: {error}"


def research(question, today=None):
    system = build_system_prompt(today or date.today()).replace(
        "with the wikipedia_search tool", "with your tools")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": question}]
    used_tool = False
    for step in range(1, MAX_STEPS + 1):
        reply, usage = chat(messages, TOOLS)                 # THINK
        messages.append(reply)
        print(f"step {step}: read {usage['prompt_tokens']} tokens, "
              f"wrote {usage['output_tokens']}, {usage['seconds']:.1f} s")
        if not reply.get("tool_calls"):
            if used_tool:                                    # CHECK
                return reply["content"]
            print("  check: answered without a tool, so the answer "
                  "is sent back")
            messages.append({"role": "user", "content": PUSH_BACK})
            continue
        for call in reply["tool_calls"]:                     # ACT
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            print("  tool call:",
                  json.dumps({"name": name, "arguments": args}))
            result = run_tool(name, args)
            print("  tool result:", result[:150].replace("\n", " "), "...")
            messages.append({"role": "tool", "tool_name": name,
                             "content": result})             # SENSE
            used_tool = True
    return f"Stopped after {MAX_STEPS} steps without an answer."


if __name__ == "__main__":
    question = ("Find two recent arXiv papers on language model agents in "
                "agent-based simulation. Give their titles, authors, and "
                "dates.")
    print("Question:", question)
    print("Answer:", research(question))

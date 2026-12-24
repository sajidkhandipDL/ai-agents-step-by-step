# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""One model, one question, version 2's loop, everything written down.

The loop below is `ch06_agent.py`'s `research()` line for line, with four
changes and no others:

1. the model, the wire and the server are arguments, through
   `ch15_client.chat`;
2. every step is recorded in a dictionary as well as printed, including
   whether the step produced a usable tool call;
3. the reply's text is kept, so a wrong answer can be read later;
4. the date in the system prompt is fixed at November 17, 2026
   instead of being read from the clock, so a reader's run makes the
   same prompt as the runs in this chapter rather than a longer or
   shorter one.

Run one arm:

    py -X utf8 ch15_bench.py --model qwen3:4b-instruct --question firstgoal

It writes `outputs/ch15/bench_<question>_<model>_<tag>.json` and refuses to
overwrite an existing file, because a saved run is evidence.
"""
import argparse
import json
import os
import re
import sys
import time
import types
import urllib.request
from datetime import date

from ch05_agent import build_system_prompt
from ch06_tools import RUN, TOOLS
from ch15_client import chat, to_wire

MAX_STEPS = 6
TODAY = date(2026, 11, 17)
OUT = os.path.join("outputs", "ch15")
PUSH_BACK = ("You have not used a tool yet. "
             "Call one of your tools first, then answer.")
# The questions of Chapters 13 and 14, unchanged, so the numbers line up.
QUESTIONS = {
    "qualify": ("When did Uzbekistan first qualify for a FIFA World Cup, "
                "and who were its group opponents?"),
    "firstgoal": ("Who scored Uzbekistan's first goal at a FIFA World "
                  "Cup?"),
    "twopart": ("Who won the 2026 FIFA World Cup, and who scored "
                "Uzbekistan's first goal in that tournament?"),
    "arxiv": ("Find two recent arXiv papers on language model agents in "
              "agent-based simulation. Give their titles, authors, and "
              "dates."),
    "arithmetic": "What is 30000 * 0.0002057 * 11838.92?",
}
# A tool call has to carry one named argument, and this is which one.
REQUIRED = {"wikipedia_search": ["query"], "arxiv_search": ["query"],
            "calculate": ["expression"]}
TYPES = {"query": str, "expression": str}
# Two tool sets, the same work behind both. "easy" is Chapter 6's three
# descriptions, one string argument each. "hard" is ch15_hard_tools.py,
# the same three asking three or four required arguments each.
EASY = types.SimpleNamespace(RUN=RUN, TOOLS=TOOLS, REQUIRED=REQUIRED,
                             TYPES=TYPES)


def pick_tools(which):
    if which == "easy":
        return EASY
    import ch15_hard_tools
    return ch15_hard_tools
# Text that looks like a tool call but arrived as prose, not in the
# tool_calls field. Three shapes, from three model families. The
# names are the easy schema's; a hard-schema run naming
# search_articles, search_papers or compute in prose is caught by
# the first two shapes and not by the third.
LOOKS_LIKE = re.compile(r"<tool_call>|\"function\"\s*:|\"name\"\s*:\s*\""
                        r"(wikipedia_search|arxiv_search|calculate)\"")


def judge_call(call, tools):
    """Is this one tool call usable? Every test is reported, not summed.

    A call counts as usable when four things hold: the tool exists, the
    arguments arrived as an object, every required argument is present,
    and each one is of the type the schema asked for. The four are
    recorded separately, because which of them failed is the finding.
    An empty string counts as missing; a number sent as "3" does not
    count as an integer, since that is the schema being ignored.
    """
    function = call.get("function") or {}
    name = function.get("name")
    args = function.get("arguments")
    wanted = tools.REQUIRED.get(name, [])
    verdict = {"name": name, "known_tool": name in tools.RUN,
               "arguments_is_object": isinstance(args, dict),
               "required_arguments": wanted, "missing": [],
               "wrong_type": [], "arguments": args}
    if isinstance(args, dict):
        for argument in wanted:
            if argument not in args or args[argument] == "":
                verdict["missing"].append(argument)
                continue
            kind = tools.TYPES.get(argument, str)
            value = args[argument]
            ok = (isinstance(value, bool) if kind is bool
                  else isinstance(value, int) and not isinstance(value, bool)
                  if kind is int
                  else isinstance(value, str) and value.strip() != "")
            if not ok:
                verdict["wrong_type"].append(argument)
    verdict["usable"] = bool(verdict["known_tool"]
                             and verdict["arguments_is_object"]
                             and not verdict["missing"]
                             and not verdict["wrong_type"])
    return verdict


def run_tool(name, args, tools):
    """Chapter 6's rule: any problem comes back as text for the model."""
    if name not in tools.RUN:
        return f"Error: there is no tool called {name}."
    if not isinstance(args, dict):
        return f"Error: bad arguments for {name}: {args!r}"
    try:
        return tools.RUN[name](**args)
    except TypeError as error:
        return f"Error: bad arguments for {name}: {error}"
    except OSError as error:
        return f"Error: {name} could not reach its service: {error}"


def loaded(port=11434):
    """What the server holds right now: Ollama's own /api/ps."""
    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{port}/api/ps", timeout=20) as response:
            models = json.load(response).get("models", [])
    except OSError as error:
        return {"error": str(error)}
    return [{"name": m.get("name"), "size": m.get("size"),
             "size_vram": m.get("size_vram"),
             "context": (m.get("context_length")
                         or (m.get("details") or {}).get("context_length"))}
            for m in models]


def unload(model, port=11434):
    """Drop the model, so the next arm starts cold. keep_alive 0."""
    body = json.dumps({"model": model, "keep_alive": 0}).encode()
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/generate", data=body,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120):
            pass
    except OSError as error:
        print("unload failed:", error)
    time.sleep(2)


def research(question, model, wire="ollama", port=11434, think=None,
             tools=EASY):
    """Version 2's loop, with the model, the server and the tool set as
    arguments."""
    system = build_system_prompt(TODAY).replace(
        "with the wikipedia_search tool", "with your tools")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": question}]
    used_tool = False
    steps = []
    answer = f"Stopped after {MAX_STEPS} steps without an answer."
    for step in range(1, MAX_STEPS + 1):
        reply, usage = chat(messages, tools.TOOLS, model=model,
                            wire=wire, port=port,
                            think=think)                  # THINK
        messages.append(to_wire(reply, wire))
        content = reply.get("content") or ""
        record = {"step": step, "usage": usage, "content": content,
                  "calls": [], "pushed_back": False,
                  "prose_looks_like_a_call": bool(LOOKS_LIKE.search(content))}
        print(f"step {step}: read {usage['prompt_tokens']} tokens, "
              f"wrote {usage['output_tokens']}, {usage['seconds']:.1f} s")
        if step == 1:
            record["loaded"] = loaded(port)
        if not reply.get("tool_calls"):
            if used_tool:                                       # CHECK
                answer = content
                steps.append(record)
                break
            print("  check: answered without a tool, so the answer "
                  "is sent back")
            record["pushed_back"] = True
            messages.append({"role": "user", "content": PUSH_BACK})
            steps.append(record)
            continue
        for call in reply["tool_calls"]:                         # ACT
            verdict = judge_call(call, tools)
            verdict["id"] = call.get("id")
            record["calls"].append(verdict)
            print("  tool call:", json.dumps(
                {"name": verdict["name"], "arguments": verdict["arguments"]},
                default=str)[:300])
            print("  usable:", verdict["usable"])
            result = run_tool(verdict["name"],
                              verdict["arguments"], tools)
            print("  tool result:", result[:150].replace("\n", " "), "...")
            # Ollama's own wire takes the tool's name here. The
            # OpenAI-compatible wire wants the call's id instead, and
            # answers HTTP 400 without it.
            if wire == "openai":
                messages.append({"role": "tool",
                                 "tool_call_id": verdict["id"],
                                 "content": result})            # SENSE
            else:
                messages.append({"role": "tool",
                                 "tool_name": verdict["name"],
                                 "content": result})            # SENSE
            used_tool = True
        steps.append(record)
    return answer, steps


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen3:4b-instruct")
    parser.add_argument("--question", default="firstgoal",
                        choices=sorted(QUESTIONS))
    parser.add_argument("--wire", default="ollama",
                        choices=["ollama", "openai"])
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--think", default="unset",
                        choices=["unset", "true", "false"])
    parser.add_argument("--tools", default="easy",
                        choices=["easy", "hard"],
                        help="easy: Chapter 6's three one-argument "
                             "descriptions; hard: ch15_hard_tools.py")
    parser.add_argument("--tag", default="r1",
                        help="goes in the file name; one per repeat")
    parser.add_argument("--cold", action="store_true",
                        help="unload the model before and after")
    args = parser.parse_args()
    think = {"unset": None, "true": True, "false": False}[args.think]
    slug = re.sub(r"[^a-z0-9]+", "_", args.model.lower()).strip("_")
    suffix = "" if args.tools == "easy" else "_hard"
    name = (f"bench_{args.question}_{slug}_{args.wire}{suffix}"
            f"_{args.tag}")
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".json")
    if os.path.exists(path):             # a saved run is evidence
        sys.exit(f"refusing to overwrite {path}")
    if args.cold and args.wire != "ollama":
        sys.exit("--cold unloads through Ollama's own API and "
                 "does nothing on another wire. Unload by hand "
                 "and leave the flag off, so the saved run does "
                 "not record a cold start nobody made.")
    if args.cold and args.wire == "ollama":
        unload(args.model, args.port)
    question = QUESTIONS[args.question]
    print(f"model: {args.model}  wire: {args.wire}  port: {args.port}  "
          f"think: {args.think}  tools: {args.tools}  "
          f"question: {args.question}")
    print("Question:", question)
    started = time.perf_counter()
    tools = pick_tools(args.tools)
    answer, steps = research(question, args.model, args.wire, args.port,
                             think, tools)
    wall = time.perf_counter() - started
    print("Answer:", answer)
    print(f"wall: {wall:.1f} s  steps: {len(steps)}")
    usable = sum(1 for s in steps for c in s["calls"] if c["usable"])
    attempted = sum(len(s["calls"]) for s in steps)
    print(f"tool calls: {attempted} attempted, {usable} usable; "
          f"push-backs: {sum(1 for s in steps if s['pushed_back'])}")
    with open(path, "x", encoding="utf-8") as handle:
        json.dump({"model": args.model, "wire": args.wire,
                   "port": args.port, "think": args.think,
                   "tools": args.tools,
                   "question_key": args.question, "question": question,
                   "cold": args.cold, "tag": args.tag,
                   "answer": answer, "wall_seconds": wall,
                   "steps": steps,
                   "tool_calls_attempted": attempted,
                   "tool_calls_usable": usable,
                   "after": loaded(args.port)}, handle, indent=1)
    print("wrote", path)
    if args.cold and args.wire == "ollama":
        unload(args.model, args.port)


if __name__ == "__main__":
    main()

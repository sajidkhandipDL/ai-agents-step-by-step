# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Start on the cheapest model and move up only when it fails.

Project 3. Section 15.4 measured a failure with a shape a program can
see: the 0.6B model's calls to the harder tool set arrive missing a
required argument, every time, and the run ends on the step budget
rather than on an answer. Neither of those needs a judge to spot, so a
router can try the cheap rung first and escalate on the evidence.

The ladder is given cheapest first. For each question the router runs
the rung, and moves to the next one when either test fails:

  * the rung produced no usable tool call at all, or
  * the loop ran out of steps without an answer.

It does NOT escalate on a wrong answer. Section 15.5's fabrications
("Lionel Messi", "Ruslan Zakariya") came with perfectly usable tool
calls, and nothing in this file can tell a true answer from a false one.
Chapter 8's check is where that belongs, and Step 6 of the project says
what happens when you put it in front of this.

    py -X utf8 ch15_router.py --question firstgoal --tools hard
    py -X utf8 ch15_router.py --question firstgoal --tools hard --always 2

The last form pins the ladder to one rung, so the router's cost can be
compared against always-cheap and always-expensive on the same question.
"""
import argparse
import json
import os
import sys
import time

from ch15_bench import MAX_STEPS, QUESTIONS, pick_tools, research, unload

OUT = os.path.join("outputs", "ch15")
# Cheapest first. Every one of these is Apache 2.0 (Section 15.10).
LADDER = ["qwen3:0.6b", "qwen3:1.7b", "qwen3:4b-instruct-2507-q4_K_M"]
THINK = {"qwen3:0.6b": "false", "qwen3:1.7b": "false"}


# The sentence ch15_bench leaves in place when a run never answers. It
# is built from the same constant the loop counts with, so the test
# below cannot drift if MAX_STEPS changes, and a model that happens to
# begin a reply "Stopped after" is not mistaken for a failed run.
NO_ANSWER = f"Stopped after {MAX_STEPS} steps without an answer."


def judge_run(steps, answer):
    """Did this rung do its job? Three tests, all mechanical."""
    usable = sum(1 for s in steps for c in s["calls"] if c["usable"])
    attempted = sum(len(s["calls"]) for s in steps)
    out_of_steps = answer == NO_ANSWER
    return {"usable_calls": usable, "attempted_calls": attempted,
            "no_usable_call": attempted > 0 and usable == 0,
            "never_called_a_tool": attempted == 0,
            "out_of_steps": out_of_steps,
            "escalate": (attempted == 0 or usable == 0 or out_of_steps)}


def totals(steps):
    return (sum(s["usage"]["prompt_tokens"] for s in steps),
            sum(s["usage"]["output_tokens"] for s in steps),
            sum(s["usage"]["seconds"] for s in steps))


def route(question, ladder, tools):
    """Walk up the ladder, stopping at the first rung that works."""
    tried = []
    for model in ladder:
        unload(model)
        think = {"false": False, "true": True}.get(THINK.get(model))
        started = time.perf_counter()
        answer, steps = research(question, model, think=think, tools=tools)
        wall = time.perf_counter() - started
        prompt, written, model_seconds = totals(steps)
        verdict = judge_run(steps, answer)
        tried.append({"model": model, "answer": answer,
                      "prompt_tokens": prompt, "output_tokens": written,
                      "model_seconds": round(model_seconds, 1),
                      "wall_seconds": round(wall, 1),
                      "steps": len(steps), **verdict})
        print(f"  {model}: {len(steps)} steps, "
              f"{verdict['usable_calls']}/{verdict['attempted_calls']} "
              f"usable, {prompt} prompt tokens, {wall:.1f} s -> "
              + ("escalate" if verdict["escalate"] else "keep"))
        unload(model)
        if not verdict["escalate"]:
            return tried, model, answer
    return tried, None, tried[-1]["answer"] if tried else ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--question", default="firstgoal",
                        choices=sorted(QUESTIONS))
    parser.add_argument("--tools", default="hard",
                        choices=["easy", "hard"])
    parser.add_argument("--always", type=int, default=0,
                        choices=[0, 1, 2, 3],
                        help="1, 2 or 3: pin the ladder to that rung")
    parser.add_argument("--tag", default="r1")
    args = parser.parse_args()
    ladder = LADDER if not args.always else [LADDER[args.always - 1]]
    tools = pick_tools(args.tools)
    os.makedirs(OUT, exist_ok=True)
    arm = f"always{args.always}" if args.always else "router"
    path = os.path.join(OUT,
                        f"router_{args.question}_{args.tools}_{arm}"
                        f"_{args.tag}.json")
    if os.path.exists(path):
        sys.exit(f"refusing to overwrite {path}")
    print(f"question: {args.question}  tools: {args.tools}  "
          f"ladder: {', '.join(ladder)}")
    started = time.perf_counter()
    tried, chosen, answer = route(QUESTIONS[args.question], ladder, tools)
    wall = time.perf_counter() - started
    prompt = sum(t["prompt_tokens"] for t in tried)
    print(f"answered by: {chosen or 'nobody'}")
    print(f"rungs run: {len(tried)}  prompt tokens in total: {prompt}  "
          f"wall: {wall:.1f} s")
    print("answer:", " ".join(answer.split())[:300])
    with open(path, "x", encoding="utf-8") as handle:
        json.dump({"question": args.question, "tools": args.tools,
                   "ladder": ladder, "arm": arm, "tag": args.tag,
                   "answered_by": chosen, "answer": answer,
                   "rungs_run": len(tried),
                   "prompt_tokens_total": prompt,
                   "wall_seconds": round(wall, 1), "tried": tried},
                  handle, indent=1)
    print("wrote", path)


if __name__ == "__main__":
    main()

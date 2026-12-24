# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The router of Project 3 with Chapter 8's check as one more test.

Step 6. A rung's answer is kept only if at least one of its sentences is
supported by what that rung's own tools returned. Two functions change,
and both are replaced from here, so ch15_bench.py and ch15_router.py
stay as they are.

    ..\\.venv\\Scripts\\python.exe -X utf8 ch15_router_checked.py
        --question firstgoal --tools easy --tag mine3
"""
import ch15_bench
import ch15_router
from ch08_check import check

results = []                         # what this rung's tools returned
plain_run_tool = ch15_bench.run_tool
plain_judge_run = ch15_router.judge_run


def keep_result(name, args, tools):
    result = plain_run_tool(name, args, tools)
    results.append(result)
    return result


def judge_run(steps, answer):
    """The three mechanical tests first, then the check."""
    verdict = plain_judge_run(steps, answer)
    if not verdict["escalate"]:
        good, bad = check(answer, "\n".join(results))
        print(f"  check: {len(good)} supported, {len(bad)} not")
        verdict["supported"] = len(good)
        verdict["escalate"] = not good
    results.clear()                  # the next rung starts empty
    return verdict


ch15_bench.run_tool = keep_result
ch15_router.judge_run = judge_run

if __name__ == "__main__":
    ch15_router.main()

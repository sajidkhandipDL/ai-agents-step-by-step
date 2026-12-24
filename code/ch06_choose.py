# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Which tool does the model reach for? Six questions, four tool lists.

One model call per question; only the model's first tool call is recorded.
The tool lists differ in what the model is told: full descriptions; blank
tool descriptions; blank tool descriptions and neutral names (tool_a, b, c);
and nothing at all: neutral names, no descriptions anywhere, and the one
argument renamed "input".
"""
import copy
from datetime import date

from ch03_client import chat
from ch05_agent import build_system_prompt
from ch06_tools import TOOLS

QUESTIONS = [                         # (question, the tool that fits)
    ("Who won the 2026 FIFA World Cup?", "wikipedia_search"),
    ("Find recent research papers on language model agents for traffic "
     "simulation.", "arxiv_search"),
    ("What is 0.9 to the power of 20?", "calculate"),
    ("When was the robot Shakey developed?", "wikipedia_search"),
    ("Find papers by Gerald Tesauro on temporal difference learning.",
     "arxiv_search"),
    ("How much is 11838.92 times 6.171?", "calculate"),
]
NEUTRAL = {"wikipedia_search": "tool_a", "arxiv_search": "tool_b",
           "calculate": "tool_c"}


def tool_list(variant):
    tools = copy.deepcopy(TOOLS)
    for tool in tools:
        function = tool["function"]
        if variant != "full descriptions":
            function["description"] = ""
        if variant in ("neutral names", "nothing to go on"):
            function["name"] = NEUTRAL[function["name"]]
        if variant == "nothing to go on":
            function["parameters"] = {
                "type": "object", "required": ["input"],
                "properties": {"input": {"type": "string"}}}
    return tools


system = build_system_prompt(date.today()).replace(
    "Look facts up with the wikipedia_search tool",
    "Look facts up with your tools")
for variant in ("full descriptions", "blank descriptions", "neutral names",
                "nothing to go on"):
    tools = tool_list(variant)
    fits = 0
    print(f"== {variant}")
    for question, expected in QUESTIONS:
        reply, _ = chat([{"role": "system", "content": system},
                         {"role": "user", "content": question}], tools)
        calls = [c["function"]["name"] for c in reply.get("tool_calls", [])]
        wanted = (expected if variant.endswith("descriptions")
                  else NEUTRAL[expected])
        first = calls[0] if calls else "(no tool)"
        fits += first == wanted
        extra = f" + {len(calls) - 1} more" if len(calls) > 1 else ""
        mark = "" if first == wanted else f"   (fits: {wanted})"
        print(f"   {question[:44]:46} {first}{extra}{mark}")
    print(f"   right tool first: {fits} of {len(QUESTIONS)}")

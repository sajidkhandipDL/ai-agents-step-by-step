# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Chapter 6's loop, rebuilt with Agno, where the loop disappears.

The tools, the system prompt, the model settings and the question are
Chapter 6's again. Agno takes plain Python functions as tools and reads
each one's name, arguments and docstring to describe it to the model,
so there is no TOOLS list to write by hand. There is also no loop to
write: Agent.run() calls the model, runs any tool it asks for, and
calls the model again, until the model answers.

Agno's Agent takes 110 keyword arguments. Six are used here:
  model            Ollama, with Chapter 3's options
  tools            the three wrapper functions below
  system_message   Chapter 6's build_system_prompt(today)
  tool_call_limit  Chapter 6's MAX_STEPS
  telemetry        off; it defaults to True and reports to
                   os-api.agno.com on a background thread
  markdown         off, so the answer is printed as it was written

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_agno_agent.py
"""
import json
import sys
import time
from datetime import date

from agno.agent import Agent
from agno.models.ollama import Ollama

import ch06_tools
from ch03_client import MODEL
from ch05_agent import build_system_prompt

HOST = "http://localhost:11434"
MAX_STEPS = 6


def wikipedia_search(query: str) -> str:
    """Search English Wikipedia and return the top 3 matching articles
    with a short extract of each. Use it for facts about people,
    places, events, and dates.

    Args:
        query: What to search for
    """
    return ch06_tools.wikipedia_search(query)


def arxiv_search(query: str) -> str:
    """Search arXiv for research papers and return the top 3, with
    title, authors, date, link, and the start of the summary. Use it
    when the question asks for papers or research.

    Args:
        query: Words to search paper titles and summaries for
    """
    return ch06_tools.arxiv_search(query)


def calculate(expression: str) -> str:
    """Work out an arithmetic expression exactly, for example
    '1302 * 0.10 + 151 * 0.50'. Use ** for powers. Use it for any
    calculation instead of doing it in your head.

    Args:
        expression: The arithmetic expression
    """
    return ch06_tools.calculate(expression)


def build(today=None):
    """The whole agent: no loop, no tool descriptions, no check."""
    return Agent(
        model=Ollama(id=MODEL, host=HOST, options={
            "temperature": 0, "seed": 42, "num_ctx": 4096}),
        tools=[wikipedia_search, arxiv_search, calculate],
        system_message=build_system_prompt(today or date.today()).replace(
            "with the wikipedia_search tool", "with your tools"),
        tool_call_limit=MAX_STEPS,
        telemetry=False,
        markdown=False)


def research(question, today=None):
    """Run the agent, then print the same per-step line as Chapter 6."""
    result = build(today).run(question)
    step = 0
    for message in result.messages or []:
        if message.role != "assistant":
            continue
        step += 1
        metrics = message.metrics
        print(f"step {step}: read {metrics.input_tokens} tokens, "
              f"wrote {metrics.output_tokens}, {metrics.duration:.1f} s")
        for call in message.tool_calls or []:
            print("  tool call:", json.dumps(
                {"name": call["function"]["name"],
                 "arguments": call["function"]["arguments"]}))
    for message in result.messages or []:
        if message.role == "tool":
            print("  tool result:",
                  str(message.content)[:150].replace("\n", " "), "...")
    return result.content


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    start = time.perf_counter()
    question = ("Find two recent arXiv papers on language model agents in "
                "agent-based simulation. Give their titles, authors, and "
                "dates.")
    print("Question:", question)
    print("Answer:", research(question))
    print(f"Total time: {time.perf_counter() - start:.1f} s")

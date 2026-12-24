# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 2's answer: a fourth tool, and what it costs.

The tool is offline on purpose, so the measurement is about the tool
description and not about the network. The agent is Section 13.5's,
with one more function in its tools list, and it runs through
ch13_wire.py's proxy so the request it sends can be read back and
compared with the three-tool one already saved.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_p2_fourth_tool.py
"""
import json
import sys
from datetime import date
from pathlib import Path

from agno.agent import Agent
from agno.models.ollama import Ollama

import ch13_agno_agent
import ch13_wire
from ch03_client import MODEL
from ch05_agent import build_system_prompt

TODAY = date(2026, 11, 13)
QUESTION = ("How many words are in this sentence: the quick brown fox "
            "jumps over the lazy dog?")


def word_count(text: str) -> str:
    """Count the words in a piece of text.

    Args:
        text: The text to count the words of
    """
    return str(len(text.split()))


def build():
    """Section 13.5's agent, with one more tool in the list."""
    return Agent(
        model=Ollama(id=MODEL, host=ch13_agno_agent.HOST, options={
            "temperature": 0, "seed": 42, "num_ctx": 4096}),
        tools=[ch13_agno_agent.wikipedia_search,
               ch13_agno_agent.arxiv_search,
               ch13_agno_agent.calculate, word_count],
        system_message=build_system_prompt(TODAY).replace(
            "with the wikipedia_search tool", "with your tools"),
        tool_call_limit=6, telemetry=False, markdown=False)


def schema_chars(path):
    body = json.loads(Path(path).read_bytes())
    return len(json.dumps(body.get("tools") or [])), len(body["tools"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    Path(ch13_wire.WIRE).mkdir(parents=True, exist_ok=True)
    ch13_wire.start_proxy()
    ch13_agno_agent.HOST = f"http://127.0.0.1:{ch13_wire.PROXY_PORT}"
    print("Question:", QUESTION)
    bodies = ch13_wire.through_proxy("p2", lambda: print(
        "Answer:", build().run(QUESTION).content))
    folder = Path(ch13_wire.WIRE)
    four, n4 = schema_chars(folder / "p2_01_api_chat.json")
    three, n3 = schema_chars(folder / "agno_01_api_chat.json")
    print(f"\n{'tools':<8}{'count':>7}{'schema chars':>14}")
    print(f"{'before':<8}{n3:>7}{three:>14}")
    print(f"{'after':<8}{n4:>7}{four:>14}")
    print(f"{'added':<8}{n4 - n3:>7}{four - three:>14}"
          f"   ({(four - three) / three:.0%} more)")
    print(f"\nRequests the proxy saw: {len(bodies)}")

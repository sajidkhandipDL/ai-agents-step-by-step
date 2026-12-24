# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Agno with the book's own MCP server, the one from Chapter 9.

Version 5 of the research assistant stopped writing tool descriptions
by hand and took them from MCP servers instead (ch09_agent.py). This
is that same move inside a framework: Agno starts ch09_server.py over
stdio, asks it for its tools, and hands them to the model.

MCPTools ships with Agno, but it builds its connections with fastmcp,
which is Step 4 of Appendix A.9. That install leaves the mcp 2.3.0 the
book has used since Chapter 9 in place. LangGraph cannot do this here:
langchain-mcp-adapters 0.3.2 requires mcp<2.0.0, and under mcp 1.30.0
ch09_server.py will not import (Section 13.5).

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_agno_mcp.py
"""
import asyncio
import json
import sys
import time
from datetime import date

from agno.agent import Agent
from agno.models.ollama import Ollama
from agno.tools.mcp import MCPTools
from mcp.client.stdio import StdioServerParameters

from ch03_client import MODEL
from ch05_agent import build_system_prompt

HOST = "http://localhost:11434"
MAX_STEPS = 6
SERVER = StdioServerParameters(command=sys.executable,
                               args=["ch09_server.py"])


async def research(question, today=None):
    """Start the server, hand its tools to the model, ask the question."""
    async with MCPTools(server_params=SERVER, transport="stdio") as tools:
        print("Tools from MCP:", sorted(tools.functions))
        agent = Agent(
            model=Ollama(id=MODEL, host=HOST, options={
                "temperature": 0, "seed": 42, "num_ctx": 4096}),
            tools=[tools],
            system_message=build_system_prompt(
                today or date.today()).replace(
                "with the wikipedia_search tool", "with your tools"),
            tool_call_limit=MAX_STEPS, telemetry=False, markdown=False)
        result = await agent.arun(question)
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
    return result.content


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    start = time.perf_counter()
    questions = [
        "Who scored Uzbekistan's first goal at a FIFA World Cup?",
        "What is 30000 * 0.0002057 * 11838.92?",
    ]
    for question in questions:
        print("\nQuestion:", question)
        print("Answer:", asyncio.run(research(question, date(2026, 11, 13))))
    print(f"\nTotal time: {time.perf_counter() - start:.1f} s")

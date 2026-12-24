# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Chapter 6's loop, rebuilt as a LangGraph graph.

The tools, the system prompt, the model settings and the question are
Chapter 6's, imported from the book's own files, so the only thing that
changes is the loop itself. ch06_agent.py writes the loop as a for
statement; here it is nodes and edges, part for part:

  Chapter 6's line                     This file
  reply, usage = chat(messages, TOOLS) the "model" node
  if not reply.get("tool_calls")       tools_condition
  RUN[name](**args)                    ToolNode
  the for statement                    the edge from "tools" back
  MAX_STEPS = 6                        recursion_limit, at twice it

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_langgraph_agent.py
"""
import json
import sys
import time
from datetime import date

from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

import ch06_tools
from ch03_client import MODEL
from ch05_agent import build_system_prompt

HOST = "http://localhost:11434"
MAX_STEPS = 6                        # Chapter 6's stopping rule


@tool(parse_docstring=True)
def wikipedia_search(query: str) -> str:
    """Search English Wikipedia and return the top 3 matching articles
    with a short extract of each. Use it for facts about people,
    places, events, and dates.

    Args:
        query: What to search for
    """
    return ch06_tools.wikipedia_search(query)


@tool(parse_docstring=True)
def arxiv_search(query: str) -> str:
    """Search arXiv for research papers and return the top 3, with
    title, authors, date, link, and the start of the summary. Use it
    when the question asks for papers or research.

    Args:
        query: Words to search paper titles and summaries for
    """
    return ch06_tools.arxiv_search(query)


@tool(parse_docstring=True)
def calculate(expression: str) -> str:
    """Work out an arithmetic expression exactly, for example
    '1302 * 0.10 + 151 * 0.50'. Use ** for powers. Use it for any
    calculation instead of doing it in your head.

    Args:
        expression: The arithmetic expression
    """
    return ch06_tools.calculate(expression)


TOOLS = [wikipedia_search, arxiv_search, calculate]


def build(today=None):
    """The graph: model, tools, and the edge that closes the loop."""
    model = ChatOllama(model=MODEL, base_url=HOST, temperature=0,
                       seed=42, num_ctx=4096).bind_tools(TOOLS)
    system = build_system_prompt(today or date.today()).replace(
        "with the wikipedia_search tool", "with your tools")

    def call_model(state):                                   # THINK
        return {"messages": [model.invoke(
            [{"role": "system", "content": system}] + state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("model", call_model)
    graph.add_node("tools", ToolNode(TOOLS))                 # ACT, SENSE
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", tools_condition,    # CHECK
                                {"tools": "tools", END: END})
    graph.add_edge("tools", "model")                         # the loop
    return graph.compile()


def research(question, today=None):
    """Run the graph, printing the same per-step line as Chapter 6."""
    agent = build(today)
    step, answer = 0, None
    for update in agent.stream(
            {"messages": [{"role": "user", "content": question}]},
            {"recursion_limit": MAX_STEPS * 2},
            stream_mode="updates"):
        for node, state in update.items():
            message = state["messages"][-1]
            if node == "model":
                step += 1
                usage = message.usage_metadata or {}
                seconds = (message.response_metadata or {}).get(
                    "total_duration", 0) / 1e9
                print(f"step {step}: read {usage.get('input_tokens', 0)} "
                      f"tokens, wrote {usage.get('output_tokens', 0)}, "
                      f"{seconds:.1f} s")
                for call in message.tool_calls:
                    print("  tool call:", json.dumps(
                        {"name": call["name"], "arguments": call["args"]}))
                answer = message.content
            else:
                print("  tool result:",
                      message.content[:150].replace("\n", " "), "...")
    return answer


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    start = time.perf_counter()
    question = ("Find two recent arXiv papers on language model agents in "
                "agent-based simulation. Give their titles, authors, and "
                "dates.")
    print("Question:", question)
    print("Answer:", research(question))
    print(f"Total time: {time.perf_counter() - start:.1f} s")

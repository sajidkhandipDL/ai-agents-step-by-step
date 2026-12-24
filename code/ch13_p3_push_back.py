# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 3's answer: Chapter 6's push-back rule inside a LangGraph graph.

Section 13.7 showed that neither framework refuses an answer that
arrives before any tool has run. This puts that refusal back. Three
things change from ch13_langgraph_agent.py:

1. The state gains a field, used_tool, so the graph can remember.
2. The tools node sets it, by wrapping ToolNode rather than replacing
   it.
3. tools_condition gives way to choose(), which routes to the tools,
   to the end, or to a new push_back node that adds Chapter 6's
   sentence and sends the conversation back to the model.

An edge only chooses the next node; it cannot change the state. That
is why the push-back message is added by a node of its own.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_p3_push_back.py
"""
import sys
import time
from datetime import date

from langchain_ollama import ChatOllama
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

import ch06_agent
from ch03_client import MODEL
from ch05_agent import build_system_prompt
from ch13_langgraph_agent import HOST, MAX_STEPS, TOOLS


class State(MessagesState):
    used_tool: bool


def build(today=None):
    model = ChatOllama(model=MODEL, base_url=HOST, temperature=0,
                       seed=42, num_ctx=4096).bind_tools(TOOLS)
    system = build_system_prompt(today or date.today()).replace(
        "with the wikipedia_search tool", "with your tools")
    tools_node = ToolNode(TOOLS)

    def call_model(state):
        return {"messages": [model.invoke(
            [{"role": "system", "content": system}] + state["messages"])]}

    def run_tools(state):
        done = tools_node.invoke(state)
        done["used_tool"] = True              # the one line step 3 adds
        return done

    def push_back(state):
        return {"messages": [{"role": "user",
                              "content": ch06_agent.PUSH_BACK}]}

    def choose(state):
        """Chapter 6's check, as a choice of node."""
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return END if state.get("used_tool") else "push_back"

    graph = StateGraph(State)
    graph.add_node("model", call_model)
    graph.add_node("tools", run_tools)
    graph.add_node("push_back", push_back)
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", choose,
                                ["tools", "push_back", END])
    graph.add_edge("tools", "model")
    graph.add_edge("push_back", "model")
    return graph.compile()


def research(question, today=None):
    agent = build(today)
    step, answer, pushed = 0, None, 0
    for update in agent.stream(
            {"messages": [{"role": "user", "content": question}],
             "used_tool": False},
            {"recursion_limit": MAX_STEPS * 2}, stream_mode="updates"):
        for node, state in update.items():
            message = state["messages"][-1]
            if node == "model":
                step += 1
                usage = getattr(message, "usage_metadata", None) or {}
                print(f"step {step}: read {usage.get('input_tokens', 0)} "
                      f"tokens, wrote {usage.get('output_tokens', 0)}")
                answer = message.content
            elif node == "push_back":
                pushed += 1
                print("  push-back: no tool used yet, asking again")
            else:
                print("  tool result:",
                      str(message.content)[:90].replace("\n", " "), "...")
    print(f"({step} model calls, {pushed} push-backs)")
    return answer


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for question in ["Who won the 2026 FIFA World Cup?",
                     "What is 30000 * 0.0002057 * 11838.92?"]:
        print(f"\n=== {question} ===")
        start = time.perf_counter()
        try:
            print("Answer:", research(question, date(2026, 11, 13)))
        except Exception as error:
            print(f"Stopped: {type(error).__name__}: "
                  f"{str(error)[:120]}")
        print(f"({time.perf_counter() - start:.1f} s)")

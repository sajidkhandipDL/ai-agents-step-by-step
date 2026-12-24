# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The n8n research agent's test questions, after raising the MCP Client
Tool's timeout from 60,000 to 300,000 ms, each followed by n8n's own record of the
run (tools called, time per node). Questions are sent over HTTP to the
published chat workflows; see ch10_chat.py and ch10_runs.py."""
import contextlib
import io

from ch10_chat import ask
from ch10_runs import runs

TESTS = [  # (workflow name, webhook id, session id, question)
    ("Ch10 Research agent over MCP", "ch10-research-agent-over-mcp", "r-12",
     "Search for who won the 2026 FIFA World Cup."),
    ("Ch10 Research agent over MCP", "ch10-research-agent-over-mcp", "r-12",
     "Which team did they beat in the final?"),
    ("Ch10 Research agent over MCP", "ch10-research-agent-over-mcp", "r-13",
     "Who scored Uzbekistan's first goal at a FIFA World Cup?"),
    ("Ch10 Research agent over MCP", "ch10-research-agent-over-mcp", "r-14",
     "Search for who scored Uzbekistan's first goal at a FIFA World Cup."),
]
# The first batch (outputs/ch10_agent_tests_run_60s_timeout.txt) also asked
# "Ch10 Agent with tools" to work out 30000 * 0.0002057 * 11838.92.

for workflow, webhook, session, question in TESTS:
    reply, seconds = ask(webhook, session, question)
    print(f"== {workflow}, session {session}")
    print(f"You:   {question}")
    print(f"Agent: {reply.get('output', reply)}")
    print(f"({seconds:.1f} s over HTTP)")
    runs(workflow, 1)
    print()

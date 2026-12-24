# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Version 3 never searched for "Who won the 2026 FIFA World Cup?". Its
push-back, changed in Chapter 6, asks for "one of your tools" instead of
naming the search tool. Five runs with each wording.
"""
import contextlib
import io

import ch06_agent
import ch07_agent

QUESTION = "Who won the 2026 FIFA World Cup?"
PUSH_BACKS = {
    "general (Chapter 6)": ch06_agent.PUSH_BACK,
    "names the tool": ("You have not searched yet. Call search_passages "
                       "first, then answer."),
}
replies = []                           # first reply of each run


def first_reply_recorded(chat):
    def wrapper(messages, tools=None):
        reply, usage = chat(messages, tools)
        if len(messages) == 2:         # system + question: the first step
            replies.append(reply.get("content", ""))
        return reply, usage
    return wrapper


ch06_agent.chat = first_reply_recorded(ch06_agent.chat)
for label, push_back in PUSH_BACKS.items():
    ch06_agent.PUSH_BACK = push_back
    spain = searched = 0
    for _ in range(5):
        with contextlib.redirect_stdout(io.StringIO()):
            answer = ch07_agent.research(QUESTION)
        spain += "Spain" in answer
        searched += not answer.startswith("Stopped after")
    print(f"{label}: searched in {searched} of 5, named Spain in {spain}")
print("First reply, every run:", replies[0][:110])

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Research assistant, version 4: answer, check, and plan only if needed.

1. Answer: version 3 answers the question; every tool result is recorded.
2. Check: each sentence is checked against the recorded tool results
   (ch08_check.py). A sentence that fails gets one repair: it is rewritten
   from its evidence sentences, and the rewrite must pass the same check.
3. Plan, only if something failed: the model lists the facts still
   missing as short questions, version 3 researches each, the model writes
   a new draft, and step 2 runs again on it.
The final answer keeps only sentences that passed, and says what was
removed. Every model call starts with today's date (see ch08_check.py).
A first design that planned every question first is in ch08_plan_first.py.
"""
import contextlib
import io

import ch06_agent
import ch07_agent                     # version 3's tools, in ch06_agent
from ch03_client import chat
from ch08_check import Sources, chat_json, sentences, supported, today_line

PLAN_SCHEMA = {"type": "object", "required": ["steps"],
               "properties": {"steps": {"type": "array", "maxItems": 3,
                                        "items": {"type": "string"}}}}
PLANNER = (today_line() + "An answer to the question failed a fact check. "
           "List the facts still missing as short search questions, at "
           "most three. Each must make sense on its own.")
DRAFTER = (today_line() + "Answer the question in two or three sentences, "
           "using only the findings given. Don't add anything they don't "
           "say.")
REPAIRER = (today_line() + "Rewrite the claim so that it says only what the "
            "source sentences say. If they don't contain the information, "
            "reply with exactly: NOT FOUND")
PUSH_BACK = ("You have not searched yet. Call search_passages first, "
             "then answer.")
sources = []                          # every tool result in this run


def recorded(function):
    def wrapper(**args):
        result = function(**args)
        sources.append(result)
        return result
    return wrapper


ch06_agent.RUN = {name: recorded(f) for name, f in ch06_agent.RUN.items()}


def ask(system, user):
    reply, _ = chat([{"role": "system", "content": system},
                     {"role": "user", "content": user}])
    return reply["content"].strip()


def quiet(question):
    """Version 3's answer, without its printout, with a push-back that
    names the search tool: the general one from Chapter 6 never got a
    search for "Who won the 2026 FIFA World Cup?" (ch08_push_back.py)."""
    saved, ch06_agent.PUSH_BACK = ch06_agent.PUSH_BACK, PUSH_BACK
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return ch07_agent.research(question)
    finally:
        ch06_agent.PUSH_BACK = saved


def check_and_repair(draft):
    """Return (kept sentences, removed sentences)."""
    store = Sources("\n\n".join(sources))
    kept, removed = [], []
    for claim in sentences(draft):
        evidence = store.evidence(claim)
        if supported(claim, evidence):
            kept.append(claim)
            continue
        fixed = ask(REPAIRER, f"Source sentences: {evidence}\n\n"
                              f"Claim: {claim}")
        print(f"  failed: {claim}\n  repair: {fixed}")
        if fixed != "NOT FOUND" and supported(fixed, store.evidence(fixed)):
            kept.append(fixed)
        else:
            removed.append(claim)
    return kept, removed


def research(question):
    sources.clear()
    draft = quiet(question)                                       # 1
    print("Draft:", draft)
    kept, removed = check_and_repair(draft)                       # 2
    if removed:                                                   # 3
        steps = chat_json(PLANNER, f"Question: {question}\nFailed: "
                          + " / ".join(removed), PLAN_SCHEMA)["steps"]
        print("Plan:", " | ".join(steps))
        findings = kept + [f"{s} {quiet(s)}" for s in steps]
        draft = ask(DRAFTER, f"Question: {question}\n\nFindings:\n"
                    + "\n".join(findings))
        print("New draft:", draft)
        kept, removed = check_and_repair(draft)
    answer = " ".join(kept) or "The sources found don't support an answer."
    if removed:
        answer += ("\nRemoved, not supported by the sources: "
                   + " / ".join(removed))
    return answer


if __name__ == "__main__":
    question = ("When did Uzbekistan first qualify for a FIFA World Cup, "
                "and who were its group opponents?")
    print("Question:", question)
    print("Answer:", research(question))

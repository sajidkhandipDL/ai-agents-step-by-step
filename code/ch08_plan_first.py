# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""First design of version 4, kept for Chapter 8: plan every question first.

1. Plan: the model splits the question into the facts to look up.
2. Research: version 3 answers each step; every tool result is recorded.
3. Draft: the model writes an answer from the step answers.
4. Check: each sentence of the draft is checked against the recorded tool
   results (ch08_check.py).
5. Repair: a sentence that fails is rewritten from its evidence sentences,
   and the rewrite must pass the same check. The final answer keeps only
   sentences that passed, and says what was removed.
Every model call here starts with today's date (see ch08_check.py).
"""
import contextlib
import io

import ch06_agent
import ch07_agent                     # version 3's tools, in ch06_agent
from ch03_client import chat
from ch08_check import Sources, chat_json, sentences, supported, today_line

PLAN_SCHEMA = {"type": "object", "required": ["steps"],
               "properties": {"steps": {"type": "array", "maxItems": 4,
                                        "items": {"type": "string"}}}}
PLANNER = (today_line() + "Split the question into the separate facts "
           "that must be looked up, each written as a short question. Use "
           "one step if the question asks one thing, and never more than "
           "four.")
DRAFTER = (today_line() + "Answer the question in two or three sentences, "
           "using only the findings given. Don't add anything they don't "
           "say.")
REPAIRER = (today_line() + "Rewrite the claim so that it says only what the "
            "source sentences say. If they don't contain the information, "
            "reply with exactly: NOT FOUND")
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


def research(question):
    sources.clear()
    steps = chat_json(PLANNER, question, PLAN_SCHEMA)["steps"]   # 1
    print("Plan:", " | ".join(steps))
    findings = []
    for step in steps:                                            # 2
        with contextlib.redirect_stdout(io.StringIO()):
            findings.append(f"{step} {ch07_agent.research(step)}")
    draft = ask(DRAFTER, f"Question: {question}\n\nFindings:\n"   # 3
                + "\n".join(findings))
    print("Draft:", draft)
    store = Sources("\n\n".join(sources))
    kept, removed = [], []
    for claim in sentences(draft):                                # 4
        evidence = store.evidence(claim)
        if supported(claim, evidence):
            kept.append(claim)
            continue
        fixed = ask(REPAIRER, f"Source sentences: {evidence}\n\n"  # 5
                              f"Claim: {claim}")
        print(f"  failed: {claim}\n  repair: {fixed}")
        if fixed != "NOT FOUND" and supported(fixed, store.evidence(fixed)):
            kept.append(fixed)
        else:
            removed.append(claim)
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

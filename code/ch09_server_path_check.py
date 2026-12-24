# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Repeat the A2A server's call path (version 4's research() in a worker
thread) with version 3's printout left on, then show the check's evidence
for each sentence of the draft."""
import contextlib

import anyio

import ch06_agent
import ch07_agent
import ch08_agent
from ch08_check import Sources, sentences, supported
from ch09_agent import assistant

QUESTION = "Who scored Uzbekistan's first goal at a FIFA World Cup?"


def loud(question):
    """ch08_agent.quiet() without hiding the printout."""
    saved, ch06_agent.PUSH_BACK = ch06_agent.PUSH_BACK, ch08_agent.PUSH_BACK
    try:
        return ch07_agent.research(question)
    finally:
        ch06_agent.PUSH_BACK = saved


if __name__ == "__main__":
    ch08_agent.quiet = loud
    with assistant() as research:
        answer = anyio.run(anyio.to_thread.run_sync, research, QUESTION)
        print("\nFinal answer:", answer)
        store = Sources("\n\n".join(ch08_agent.sources))
        for claim in sentences(answer.split("\nRemoved")[0]):
            evidence = store.evidence(claim)
            print(f"\nClaim: {claim}\nEvidence: {evidence}\n"
                  f"Verdict: {supported(claim, evidence)}")

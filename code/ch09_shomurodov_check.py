# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Version 5 answered "Eldor Shomurodov scored Uzbekistan's first goal" over
A2A, and version 4's check passed it. This repeats the run with the loop's
printout on, then shows the evidence the check used for each sentence."""
import ch06_agent
import ch08_agent
from ch08_check import Sources, sentences, supported
from ch09_agent import assistant

QUESTION = "Who scored Uzbekistan's first goal at a FIFA World Cup?"

with assistant():
    ch08_agent.sources.clear()
    ch06_agent.PUSH_BACK = ch08_agent.PUSH_BACK
    answer = ch06_agent.research(QUESTION)
    print("\nAnswer:", answer)
    store = Sources("\n\n".join(ch08_agent.sources))
    for claim in sentences(answer):
        evidence = store.evidence(claim)
        print(f"\nClaim: {claim}\nEvidence: {evidence}\n"
              f"Verdict: {supported(claim, evidence)}")
    print("\nSource sentences naming Shomurodov:")
    for s in store.pool:
        if "Shomurodov" in s:
            print("  -", s[:300])

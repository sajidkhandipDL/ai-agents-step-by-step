# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Version 4's check on the false A2A answer, against the passages the
search "Uzbekistan first goal FIFA World Cup" returns."""
from ch07_tools import search_passages
from ch08_check import Sources, sentences, supported

ANSWER = ("Eldor Shomurodov scored Uzbekistan's first goal at a FIFA World "
          "Cup in the first half of their match against DR Congo during the "
          "2026 FIFA World Cup. This goal marked Uzbekistan's first-ever goal "
          "at a World Cup finals.")
store = Sources(search_passages("Uzbekistan first goal FIFA World Cup"))
for claim in sentences(ANSWER):
    evidence = store.evidence(claim)
    print(f"Claim: {claim}\nEvidence: {evidence}\n"
          f"Verdict: {supported(claim, evidence)}\n")

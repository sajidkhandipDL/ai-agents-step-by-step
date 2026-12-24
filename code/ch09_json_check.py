# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Why version 4's check removed a right sentence about Tashkent's time:
what evidence it found in the time server's JSON, and its verdict."""
from ch08_check import Sources, supported

RESULT = """{
  "timezone": "Asia/Tashkent",
  "datetime": "2026-10-26T20:13:06+05:00",
  "day_of_week": "Monday",
  "is_dst": false
}"""
CLAIM = "It is currently 8:13 PM on a Monday in Tashkent."

store = Sources(RESULT)
print("Source sentences the check made:", store.pool)
evidence = store.evidence(CLAIM)
print("Evidence:", evidence)
print("Verdict:", supported(CLAIM, evidence))

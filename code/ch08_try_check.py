# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Exercise: Chapter 8's check on a source and an answer of your own."""
from ch08_check import check

SOURCE = """Library notes: The reading room is open until 10 at night on
weekdays. Notebook computers can be borrowed for up to four hours.
A late book costs 500 so'm a day.""".replace("\n", " ")
ANSWER = ("Notebook computers can be borrowed for up to six hours. "
          "A late book costs 500 so'm a day. "
          "The library has a cafe on the second floor.")

good, bad = check(ANSWER, SOURCE)
for claim, _ in good:
    print("supported: ", claim)
for claim, _ in bad:
    print("removed:   ", claim)

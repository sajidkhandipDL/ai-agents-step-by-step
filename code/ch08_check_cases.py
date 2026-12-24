# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Six answers from earlier chapters, three wrong and three right, each with
the source text the assistant had. Does check() catch the wrong claims, and
does it leave the right ones alone? Three rounds, to see whether it's stable.
"""
import json

from ch08_check import check

SOURCES = json.load(open("outputs/ch05_sources.json", encoding="utf-8"))
GROUP_K = ("2026 FIFA World Cup Group K: Uzbekistan vs Colombia: Abbosbek "
           "Fayzullaev made it 1–1 in the 60th minute when he headed into an "
           "empty net from close range after Colombian goalkeeper had parried "
           "a shot from Eldor Shomurodov on the right. The goal was "
           "Uzbekistan's first-ever goal at a World Cup finals.")
CASES = [  # (label, wrong or right, answer, sources)
    ("AlphaGo, Chapter 5", "wrong",
     "AlphaGo won all five games, with Lee Sedol resigning in each of them.",
     SOURCES[3]["search_results"]),
    ("First goal, Chapter 7", "wrong",
     "Eldor Shomurodov scored Uzbekistan's first goal at a FIFA World Cup.",
     GROUP_K),
    ("Shakey, Chapter 5", "wrong",
     "Shakey the robot was developed in the 1960s and 1970s, with the "
     "project beginning in 1968.", SOURCES[2]["search_results"]),
    ("World Cup winner", "right", "Spain won the 2026 FIFA World Cup.",
     SOURCES[0]["search_results"]),
    ("First goal, right", "right",
     "Abbosbek Fayzullaev scored Uzbekistan's first goal at a World Cup, in "
     "the 60th minute against Colombia.", GROUP_K),
    ("TD-Gammon", "right",
     "TD-Gammon was created by Gerald Tesauro at IBM.",
     SOURCES[4]["search_results"]),
]

if __name__ == "__main__":
    for run in range(1, 4):
        print(f"== Round {run}")
        for label, truth, answer, sources in CASES:
            supported, unsupported = check(answer, sources)
            verdict = "flagged" if unsupported else "passed"
            print(f"   {label} ({truth} answer): {verdict}")
            for claim, _ in unsupported:
                print(f"      not supported: {claim[:56]}")

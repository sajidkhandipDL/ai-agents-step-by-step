# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Re-score the saved answers from ch08_compare.py.

ch08_compare.py counted "Mexico" as a false group opponent, but the right
answers to "Who won the 2026 FIFA World Cup?" name Mexico as a host country,
so all five were marked false. Here Mexico is dropped from the list, and the
wrong scorer Chapter 7 already met, Eldor Shomurodov, is added to it.
"""
import json

from ch08_compare import FALSE, QUESTIONS, kept_part

CORRECTED = [f for f in FALSE if f != "Mexico"] + ["Shomurodov scored"]
NEEDED = dict(QUESTIONS)

record = json.load(open("outputs/ch08_compare_answers.json", encoding="utf-8"))
for entry in record:
    kept = [kept_part(a) for a in entry["answers"]]
    right = sum(all(w in k for w in NEEDED[entry["question"]]) for k in kept)
    false = sum(any(f in k for f in CORRECTED) for k in kept)
    nothing = sum(k.startswith(("Stopped after", "The sources found"))
                  for k in kept)
    print(f"{entry['version']}: {entry['question'][:44]:46} right {right}, "
          f"false {false}, no answer {nothing}")

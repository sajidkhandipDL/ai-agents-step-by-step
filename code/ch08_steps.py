# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same questions twice: answer at once, or write the steps first."""
import re

from ch03_client import chat

QUESTIONS = [
    ("A train leaves at 14:50 and arrives at 17:15. It stands still for 20 "
     "minutes on the way. For how many minutes is it moving?", 125),
    ("A shop sells pens in packs of 12. A teacher needs 5 pens for each of "
     "31 students. How many packs must the teacher buy?", 13),
    ("Malika reads 18 pages a day. Her book has 250 pages and she has read "
     "for 9 days. How many pages are left?", 88),
    ("A phone costs 2,400,000 so'm. The price falls by 15% and then rises "
     "by 10%. What is the price now, in so'm?", 2244000),
]
STYLES = {
    "at once": "Reply with the final number only.",
    "steps first": "Work through the problem step by step. Then write the "
                   "final number alone on the last line.",
}

for style, instruction in STYLES.items():
    right = 0
    for question, correct in QUESTIONS:
        reply, usage = chat([{"role": "system", "content": instruction},
                             {"role": "user", "content": question}])
        numbers = re.findall(r"\d[\d,]*", reply["content"])
        last = int(numbers[-1].replace(",", "")) if numbers else None
        right += last == correct
        print(f"{style:12} {last!s:>9}  correct {correct:>9}  "
              f"{usage['output_tokens']} tokens written")
        if style == "steps first" and correct == 125:
            example = reply["content"]
    print(f"{style}: {right} of {len(QUESTIONS)} right\n")
print("The first question, steps first:\n" + example)

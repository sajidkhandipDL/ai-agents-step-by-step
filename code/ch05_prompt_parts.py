# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Which part of the fixed system prompt made the research assistant right?

Runs the Chapter 3 agent (loop and check unchanged) five times with each of
four system prompts: the original, the original plus today's date, the
original plus a rule to trust search results, and the original plus both.
"""
import contextlib
import io
import json

import ch03_agent

QUESTION = "Who won the 2026 FIFA World Cup?"
RUNS = 5
ORIGINAL = ch03_agent.SYSTEM
DATE = "Today's date is October 25, 2026."
TRUST = ("The wikipedia_search results are newer than your memory: "
         "when they disagree, trust the search results.")
PROMPTS = {
    "A. original": ORIGINAL,
    "B. + date": ORIGINAL + " " + DATE,
    "C. + trust rule": ORIGINAL + " " + TRUST,
    "D. + date and trust rule": ORIGINAL + " " + DATE + " " + TRUST,
}
# Phrases that mean the model still thinks the final is in the future.
STILL_FUTURE = ["not yet", "has not taken place", "hasn't", "yet to",
                "will take place", "is scheduled"]


def is_right(answer):
    text = answer.lower()
    return "spain" in text and not any(p in text for p in STILL_FUTURE)


if __name__ == "__main__":
    answers = {}
    for name, system in PROMPTS.items():
        ch03_agent.SYSTEM = system
        right = 0
        answers[name] = []
        for run in range(RUNS):
            with contextlib.redirect_stdout(io.StringIO()):
                answer = ch03_agent.research(QUESTION)
            answers[name].append(answer)
            right += is_right(answer)
        words = len(system.split())
        print(f"{name:26} {words:3} words  {right} of {RUNS} right")

    with open("outputs/ch05_prompt_parts_answers.json", "w",
              encoding="utf-8") as f:
        json.dump(answers, f, indent=1, ensure_ascii=False)

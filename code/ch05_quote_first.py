# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Version 1 plus one more instruction: quote the evidence before answering.

Same question and scoring as ch05_uzbekistan.py, five runs.
"""
import json
from datetime import date

import ch03_agent
import ch05_agent
from ch05_uzbekistan import score

QUOTE_FIRST = ("Before you answer, copy the sentences from the search results "
               "that answer each part of the question. Then answer using only "
               "those sentences.")


def quote_first(question):
    ch03_agent.SYSTEM = (ch05_agent.build_system_prompt(date.today())
                         + " " + QUOTE_FIRST)
    return ch03_agent.research(question)


if __name__ == "__main__":
    answers = score("version 1 + quote first", quote_first)
    with open("outputs/ch05_quote_first_answers.json", "w",
              encoding="utf-8") as f:
        json.dump(answers, f, indent=1, ensure_ascii=False)

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Version 3 against version 4, five runs each, on four questions.

Each answer is scored twice: does what it keeps state something false, and
does it give the right answer? (Version 4's list of removed sentences is
not counted.) Every answer is saved for reading in full.
"""
import contextlib
import io
import json

import ch07_agent
import ch08_agent

FALSE = ["2018", "2014", "Iran", "Iraq", "England", "Syria", "China",
         "Germany", "South Korea", "Mexico", "Japan", "Australia", "India",
         "Qatar", "did not qualify", "did not participate",
         "did not take part", "has not qualified"]
QUESTIONS = [  # (question, words a right answer must contain)
    ("Who won the 2026 FIFA World Cup?", ["Spain"]),
    ("Who scored Uzbekistan's first goal at a FIFA World Cup?",
     ["Fayzullaev"]),
    ("Which teams were in Uzbekistan's group at the 2026 FIFA World Cup "
     "finals?", ["Portugal", "Congo", "Colombia"]),
    ("When did Uzbekistan first qualify for a FIFA World Cup, and who "
     "were its group opponents?", ["2025", "Portugal", "Congo", "Colombia"]),
]


def kept_part(answer):
    """The answer without version 4's list of removed sentences."""
    return answer.split("\nRemoved, not supported")[0]


if __name__ == "__main__":
    record = []
    for question, needed in QUESTIONS:
        print(question)
        for version, research in (("version 3", ch07_agent.research),
                                  ("version 4", ch08_agent.research)):
            answers = []
            for _ in range(5):
                with contextlib.redirect_stdout(io.StringIO()):
                    answers.append(research(question))
            kept = [kept_part(a) for a in answers]
            false = sum(any(f in k for f in FALSE) for k in kept)
            right = sum(all(w in k for w in needed) for k in kept)
            print(f"   {version}: right {right} of 5, "
                  f"states something false {false} of 5", flush=True)
            record.append({"version": version, "question": question,
                           "answers": answers})
            with open("outputs/ch08_compare_answers.json", "w",
                      encoding="utf-8") as f:     # saved after every batch
                json.dump(record, f, indent=1, ensure_ascii=False)

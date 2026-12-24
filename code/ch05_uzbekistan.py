# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Chapter 3's Uzbekistan question: five runs on version 0, five on version 1.

Right means: places Uzbekistan's first qualification in 2025 or 2026, doesn't
claim 2018, and doesn't say it never qualified. A first version of this check
looked only at the years, and passed four answers that began "Uzbekistan did
not qualify for the FIFA World Cup." The group opponents are scored apart.
"""
import contextlib
import io
import json

import ch03_agent
import ch05_agent

QUESTION = ("When did Uzbekistan first qualify for a FIFA World Cup, "
            "and who were its group opponents?")
V0_SYSTEM = ch03_agent.SYSTEM
OPPONENTS = ["Portugal", "Colombia", "Congo"]
NEVER = ["did not qualify", "has not qualified", "never qualified",
         "no record"]


def year_right(answer):
    return (("2026" in answer or "2025" in answer) and "2018" not in answer
            and not any(n in answer.lower() for n in NEVER))


def opponents_right(answer):
    return all(team in answer for team in OPPONENTS)


def score(label, ask):
    """Ask five times; print and return the answers."""
    answers = []
    for _ in range(5):
        with contextlib.redirect_stdout(io.StringIO()):
            answers.append(ask(QUESTION))
    years = sum(year_right(a) for a in answers)
    teams = sum(opponents_right(a) for a in answers)
    print(f"{label}: first World Cup right in {years} of 5, "
          f"all three group opponents in {teams} of 5", flush=True)
    return answers


def version_0(question):
    ch03_agent.SYSTEM = V0_SYSTEM
    return ch03_agent.research(question)


if __name__ == "__main__":
    answers = {"version 0": score("version 0", version_0),
               "version 1": score("version 1", ch05_agent.research)}
    with open("outputs/ch05_uzbekistan_answers.json", "w",
              encoding="utf-8") as f:
        json.dump(answers, f, indent=1, ensure_ascii=False)

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Version 7 with the plan referee in front of the researchers.

Project 3, Step 7. The referee reads the plan before any researcher
starts, so a plan that has lost the question costs one model call and
not a whole run.

    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_team_checked.py
    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_team_checked.py --old-plan

--old-plan hands the referee the plan of November 16, without a model.
"""
import sys

import ch14_agent
from ch14_referee import RECORDED, report, review

plain_plan = ch14_agent.plan


def checked_plan(question):
    """Plan as before, then stop the run if the question word is gone."""
    questions = plain_plan(question)
    found = review(question, questions)
    print(report(found))
    if found["stop"]:
        sys.exit("\nStopped before any researcher started.")
    return questions


ch14_agent.plan = checked_plan

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    question, old_plan = RECORDED[0]
    if "--old-plan" in sys.argv:
        plain_plan = lambda question: old_plan      # what the run had
    print("Answer:", ch14_agent.team(question))

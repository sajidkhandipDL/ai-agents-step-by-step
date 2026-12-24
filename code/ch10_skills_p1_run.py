# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 1: give the agent the glossary skill next to the spelling
skill, ask three questions with the skill's first description and then
with the one now in its file, and check the four-line layout."""
import pathlib

from ch10_skills_agent import ALPHABET, LIBRARY, connected, find_skills, run

P1 = pathlib.Path(__file__).parent / "ch10_skills_p1" / "skills"
FIRST = ("Write one entry for the reader's glossary of agent terms. Use it "
         "when someone asks to add a term to a glossary, or asks for a "
         "glossary entry or a short glossary definition.")
QUESTIONS = ["Add 'context window' to my glossary.",
             "I need a glossary entry for 'tool call'.",
             "What does 'context window' mean?"]       # needs no skill
LABELS = ["Term:", "Meaning:", "Example:", "Not to be confused with:"]


def four_lines(answer):
    """True when the answer is the skill's four labeled lines, in order,
    and the meaning has at most 25 words."""
    lines = [line.strip() for line in answer.strip().splitlines()
             if line.strip()]
    if len(lines) != 4:
        return False
    for line, label in zip(lines, LABELS):
        if not line.lstrip("1234. *").startswith(label):
            return False
    return len(lines[1].split()) - 1 <= 25


second = find_skills(LIBRARY, P1)
first = dict(second)
first["glossary-entry"] = (FIRST, second["glossary-entry"][1])
with connected(ALPHABET) as (tools, run_tool):
    for label, skills in [("first", first), ("second", second)]:
        print(f"\n=== The {label} description:",
              skills["glossary-entry"][0])
        for question in QUESTIONS:
            print(f"\nQuestion: {question}")
            answer, trace = run(question, skills, tools, run_tool)
            print("Loaded:", trace["skills"] or "-")
            print("Answer:\n" + answer)
            print("Four-line layout:", four_lines(answer))

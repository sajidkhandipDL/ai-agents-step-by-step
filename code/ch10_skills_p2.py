# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Project 2: level 3. A skill keeps detail in its own files, and the
model reads one with read_skill_file, which never leaves the skill's
folder. From code: ..\.venv\Scripts\python ch10_skills_p2.py guard|ask"""
import pathlib
import sys

from ch10_skills_agent import ALPHABET, connected, find_skills, run

P2 = pathlib.Path(__file__).parent / "ch10_skills_p2" / "skills"
FIRST = ("Facts about the Latin alphabet in Uzbekistan's law of October 21, "
         "2026 - which letters change, how many letters it has, and which "
         "marks stay. Load it for any question about the new Uzbek alphabet "
         "itself, before you answer.")
MAX_CHARS = 20_000                 # a file bigger than this is refused
READ_FILE = {"type": "function", "function": {
    "name": "read_skill_file",
    "description": "Read one file that a loaded skill tells you to read.",
    "parameters": {"type": "object", "required": ["skill", "path"],
                   "properties": {
                       "skill": {"type": "string"},
                       "path": {"type": "string",
                                "description": "e.g. references/x.md"}}}}}


def read_skill_file(skills, skill, path):
    """Level 3: one file inside a skill's folder, or an error."""
    if skill not in skills:
        return f"Error: there is no skill called {skill}."
    home = skills[skill][1].parent.resolve()
    target = (home / path).resolve()
    if not target.is_relative_to(home):
        return f"Error: {path} is outside the {skill} skill's folder."
    if not target.is_file():
        return f"Error: the {skill} skill has no file {path}."
    text = target.read_text(encoding="utf-8")
    if len(text) > MAX_CHARS:
        return f"Error: {path} has {len(text)} characters; the limit is " \
               f"{MAX_CHARS}."
    return text


def guard(skills):
    """Five requests a model could make, and what each one gets."""
    for path in ["references/letters.md", "references/../SKILL.md",
                 "../../../ch10_skills_agent.py", "C:/Windows/win.ini",
                 "references/missing.md"]:
        answer = read_skill_file(skills, "uzbek-alphabet-2026", path)
        print(f"{path}\n  -> {answer.splitlines()[0]}")


def ask(second):
    """Three questions, first with the skill's first description, then
    with the one now in its file. Two need the file; one needs the tool."""
    first = dict(second)
    first["uzbek-alphabet-2026"] = (FIRST,
                                    second["uzbek-alphabet-2026"][1])
    questions = ["How many letters will the new Uzbek alphabet have, and "
                 "what happens to Ng?",
                 "Does the apostrophe stay in Uzbekistan's new alphabet?",
                 "Spell Chirchiq the new way."]
    with connected(ALPHABET) as (tools, run_tool):
        def run_tool_or_file(name, args):
            if name == "read_skill_file":
                return read_skill_file(skills, args.get("skill", ""),
                                       args.get("path", ""))
            return run_tool(name, args)
        for label, skills in [("first", first), ("second", second)]:
            print(f"\n=== The {label} description:",
                  skills["uzbek-alphabet-2026"][0])
            for question in questions:
                print(f"\nQuestion: {question}")
                answer, trace = run(question, skills, tools + [READ_FILE],
                                    run_tool_or_file)
                print("Loaded:", trace["skills"] or "-",
                      "| tools:", trace["tools"] or "-")
                print("Answer:\n" + answer)


if __name__ == "__main__":
    {"guard": guard, "ask": ask}[sys.argv[1]](find_skills(P2))

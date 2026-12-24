# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 1 and 2's "If it goes wrong" rows, run for real: a SKILL.md saved
with a byte-order mark, a description with ': ' in it, two slips in the
frontmatter, the checker given the wrong folder, and a path the model might
write without its folder. Writes test skills to a temporary folder and
removes them afterwards."""
import pathlib
import shutil
import subprocess
import sys
import tempfile

from ch10_skills_agent import find_skills, read_skill
from ch10_skills_p1_check import problems
from ch10_skills_p2 import P2, read_skill_file

GOOD = "---\nname: demo\ndescription: A demo skill.\n---\n\nBody.\n"
CASES = {
    "saved with a byte-order mark": "\ufeff" + GOOD,
    "a colon and a space in the description":
        GOOD.replace("A demo skill.", "A demo skill: it writes entries."),
}
SLIPS = {
    "no space after name:": GOOD.replace("name: ", "name:"),
    "no space after the colons": GOOD.replace(": ", ":"),
    "no closing ---": GOOD.replace("skill.\n---", "skill."),
}
folder = pathlib.Path(tempfile.mkdtemp())
try:
    for label, text in CASES.items():
        path = folder / "demo" / "SKILL.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"SKILL.md {label}:")
        try:
            read_skill(path)
            print("  read without error")
        except Exception as error:
            first = str(error).replace(str(folder), "<temp>").splitlines()[0]
            print(f"  {type(error).__name__}: {first}")
    for label, text in SLIPS.items():
        path.write_text(text, encoding="utf-8")
        print(f"The checker, SKILL.md with {label}:")
        try:
            print("  " + "; ".join(problems(path)))
        except Exception as error:
            print(f"  {type(error).__name__}: {str(error).splitlines()[0]}")
finally:
    shutil.rmtree(folder)

HERE = pathlib.Path(__file__).parent
wrong = "ch10_skills_p1/skills/glossary-entry"
print(f"python ch10_skills_p1_check.py {wrong}")
run = subprocess.run([sys.executable, "ch10_skills_p1_check.py", wrong],
                     cwd=HERE, capture_output=True, text=True)
print(f"  {(run.stdout + run.stderr).strip()} (exit {run.returncode})")

print("read_skill_file with 'letters.md' instead of 'references/letters.md':")
print("  " + read_skill_file(find_skills(P2), "uzbek-alphabet-2026",
                             "letters.md"))

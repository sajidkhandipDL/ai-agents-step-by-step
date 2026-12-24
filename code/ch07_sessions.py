# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Four separate runs of ch07_memory.py, one after another, sharing nothing
but notes/notes.json. The notes file is emptied first. With --auto-recall,
each run gets the notes from the loop instead of through the recall tool.
"""
import subprocess
import sys

from ch07_memory import NOTES

QUESTIONS = [
    "Who scored Uzbekistan's first goal at a FIFA World Cup?",
    "Which Uzbek player has scored at a World Cup, and against which team?",
    "When did Uzbekistan first qualify for a FIFA World Cup, and who were "
    "its group opponents?",
    "Had Uzbekistan played at a World Cup before 2026?",
]

FLAGS = ["--auto-recall"] if "--auto-recall" in sys.argv else []
if NOTES.exists():
    NOTES.unlink()
for number, question in enumerate(QUESTIONS, 1):
    run = subprocess.run([sys.executable, "-X", "utf8", "ch07_memory.py",
                          *FLAGS, question], capture_output=True, text=True,
                         encoding="utf-8")
    print(f"===== Run {number} (a new program)")
    print(run.stdout.strip(), flush=True)

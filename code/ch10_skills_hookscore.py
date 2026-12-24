# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Section 10.7: score the two hooks the model wrote in batch run B Y4 with
the skill's own script, hookscore.py, which the loop could not run."""
import json
import pathlib
import re
import subprocess
import sys

SCRIPT = pathlib.Path.home() / ".claude/skills/yt-script/hookscore.py"
rows = json.load(open("outputs/ch10_skills/batch.json", encoding="utf-8"))
answer = next(r["answer"] for r in rows if r["arm"] == "B" and r["id"] == "Y4")
hooks = re.findall(r'^\d\. \*"(.+?)"\*', answer, re.M)
claimed = re.findall(r"\*\*Score: ([\d.]+/10)\*\*", answer)
for hook, score in zip(hooks, claimed):
    print(f"The model's answer gave this hook {score}:")
    done = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT),
                           "--hook", hook],
                          capture_output=True, text=True, encoding="utf-8")
    print(done.stdout.rstrip(), "\n")

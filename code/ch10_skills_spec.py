# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Checks skills against the Agent Skills format with skills-ref 0.1.1.
From code: ..\.venv\Scripts\python ch10_skills_spec.py NAME (names: main below)

skills-ref installs a program called agentskills.exe. Smart App Control
blocks that program on this PC, so every check after the first one runs
the same code as a module: python -m skills_ref.cli."""
import pathlib
import subprocess
import sys

CODE = pathlib.Path(__file__).resolve().parent
LAUNCHER = CODE.parent / ".venv" / "Scripts" / "agentskills.exe"
OURS = "ch10_skills_library/skills/uzbek-2026-spelling"
INSTALLED = pathlib.Path.home() / ".claude" / "skills"
CATALOG = pathlib.Path.home() / "ch10s" / "anthropics-skills" / "skills"


def show(args, shown):
    """Print the command as you would type it, then what it printed."""
    print(f"PS> {shown}")
    try:
        done = subprocess.run(args, cwd=CODE, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")
    except OSError as error:                # the launcher can be blocked
        print(f"Windows refused to start it: {error}\n")
        return
    print((done.stdout + done.stderr).rstrip())
    print(f"(exit {done.returncode})\n")


def check(*words):
    """Run one skills-ref command through Python."""
    show([sys.executable, "-X", "utf8", "-m", "skills_ref.cli", *words],
         "python -m skills_ref.cli " + " ".join(words))


if __name__ == "__main__":
    scenario = sys.argv[1]
    if scenario == "launcher":
        show([str(LAUNCHER), "validate", OURS], f"agentskills validate {OURS}")
    elif scenario == "library":
        for command in ("validate", "read-properties", "to-prompt"):
            check(command, OURS)
    elif scenario == "broken":
        for folder in sorted((CODE / "ch10_skills_broken/skills").iterdir()):
            check("validate", f"ch10_skills_broken/skills/{folder.name}")
    elif scenario == "p1":
        check("validate", "ch10_skills_p1/skills/glossary-entry")
    elif scenario == "projects":
        for folder in ("ch10_skills_p2/skills",
                       "ch10_skills_p3/uzbek-alphabet/skills"):
            for path in sorted((CODE / folder).iterdir()):
                check("validate", f"{folder}/{path.name}")
    elif scenario == "installed":
        for folder in sorted(INSTALLED.iterdir()):
            check("validate", str(folder))
    elif scenario == "catalog":
        for folder in sorted(CATALOG.iterdir()):
            check("validate", str(folder))

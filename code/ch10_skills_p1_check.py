# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Project 1: check each FOLDER's <name>/SKILL.md against the Agent
Skills rules before an agent sees them. From the code folder:
..\.venv\Scripts\python ch10_skills_p1_check.py FOLDER..."""
import pathlib
import re
import sys

from ch10_skills_agent import read_skill

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")     # no capitals, no "--"
FIELDS = {"name", "description", "license", "compatibility", "metadata",
          "allowed-tools"}


def problems(path):
    """Every rule one SKILL.md breaks, as a list of short messages."""
    try:
        meta, body = read_skill(path)
    except ValueError as error:                   # no frontmatter
        return [str(error)]
    found = []
    name = str(meta.get("name") or "")           # blank reads as None
    text = str(meta.get("description") or "").strip()
    if not NAME.fullmatch(name) or len(name) > 64:
        found.append(f"name {name!r}: 1-64 lowercase letters, digits, "
                     "single hyphens")
    if name != path.parent.name:
        found.append(f"name {name!r} differs from its folder "
                     f"{path.parent.name!r}")
    if not 1 <= len(text) <= 1024:
        found.append(f"description has {len(text)} characters (1-1024)")
    for field in sorted(set(meta) - FIELDS):
        found.append(f"unknown field {field!r}")
    if len(body.splitlines()) >= 500:
        found.append("body is 500 lines or more; move detail to files")
    return found


if __name__ == "__main__":
    bad = 0
    for folder in sys.argv[1:]:
        paths = sorted(pathlib.Path(folder).glob("*/SKILL.md"))
        if not paths:
            sys.exit(f"{folder}: no <name>/SKILL.md inside it")
        for path in paths:
            found = problems(path)
            bad += bool(found)
            print(f"{path.parent.name}: {'; '.join(found) or 'ok'}")
    sys.exit(1 if bad else 0)

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Installs plugins at local scope, the run Section 10.8 prints.
From code: ..\.venv\Scripts\python ch10_skills_cli_local.py

Runs in a fresh empty folder, with the same separate settings folder as
ch10_skills_cli.py, so this PC's own Claude Code settings are never
touched. Nothing here signs in, starts a session, or calls a model."""
import subprocess

from ch10_skills_cli import CLAUDE, ENV, WORK

FOLDER = WORK / "project-local"          # an empty folder nobody shares
YT = "youtube-agent@youtube-agent-skill"
OFFICIAL = "commit-commands@claude-plugins-official"

COMMANDS = [
    "plugin marketplace add Jakeschincariol/youtube-agent-skill",
    f"plugin install {YT} --scope local",
    "files", "type .claude/settings.local.json", "plugin list",
    f"plugin uninstall {YT} --scope local",
    "type .claude/settings.local.json",
    "plugin marketplace remove youtube-agent-skill",
    "plugin marketplace add anthropics/claude-plugins-official",
    f"plugin install {OFFICIAL} --scope local",
    "type .claude/settings.local.json", f"plugin details {OFFICIAL}",
    f"plugin uninstall {OFFICIAL} --scope local",
    "type .claude/settings.local.json",
    "plugin marketplace remove claude-plugins-official",
    "files",
]


def show(command):
    """Print one command as you would type it, then what it printed."""
    if command == "files":
        print("PS> Get-ChildItem -Recurse -File -Name")
        names = sorted(str(p.relative_to(FOLDER))
                       for p in FOLDER.rglob("*") if p.is_file())
        print("\n".join(names) if names else "(no files)")
        print()
        return
    if command.startswith("type "):
        print(f"PS> Get-Content {command[5:]}")
        target = FOLDER / command[5:]
        print(target.read_text(encoding="utf-8").rstrip() if target.exists()
              else f"(no file {command[5:]})")
        print()
        return
    print(f"PS> claude {command}")
    done = subprocess.run([str(CLAUDE)] + command.split(), cwd=FOLDER,
                          env=ENV, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300)
    print((done.stdout + done.stderr).rstrip())
    print(f"(exit {done.returncode})\n")


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=False)     # must start empty
    for command in COMMANDS:
        show(command)

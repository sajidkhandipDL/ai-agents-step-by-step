# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Runs the chapter's Claude Code commands and saves what each one printed.
From code: ..\.venv\Scripts\python ch10_skills_cli.py NAME (names: SCENARIOS)

Every command runs with CLAUDE_CONFIG_DIR pointing at a separate settings
folder, so this PC's own Claude Code settings are never touched; on your
own PC, leave that variable out. Nothing here signs in or calls a model."""
import os
import pathlib
import subprocess
import sys

CLAUDE = pathlib.Path.home() / ".local" / "bin" / "claude.exe"
WORK = pathlib.Path.home() / "ch10s"                # one folder to remove
PROJECT = WORK / "project"
CODE = pathlib.Path(__file__).resolve().parent
PY = str(CODE.parent / ".venv" / "Scripts" / "python.exe").replace("\\", "/")
SERVER = str(CODE / "ch09_p1_alphabet_server.py").replace("\\", "/")
ENV = dict(os.environ, CLAUDE_CONFIG_DIR=str(WORK / "cc-config"),
           DISABLE_AUTOUPDATER="1")
VENV = CODE.parent / ".venv"                 # what Activate.ps1 would set
ACTIVE = dict(ENV, VIRTUAL_ENV=str(VENV),
              PATH=str(VENV / "Scripts") + os.pathsep + ENV["PATH"])
P3 = str(CODE / "ch10_skills_p3").replace("\\", "/")
PLUGIN = "uzbek-alphabet@book-skills"

SCENARIOS = {
    "connector": [
        f"mcp add --transport stdio alphabet -- {PY} {SERVER}",
        "mcp list", "mcp get alphabet",
        f"mcp add --scope project --transport stdio alphabet-team -- "
        f"{PY} {SERVER}",
        "type .mcp.json", "mcp list",
        "mcp remove alphabet -s local", "mcp remove alphabet-team -s project",
        "mcp list"],
    "plugin": [
        "plugin marketplace add Jakeschincariol/youtube-agent-skill",
        "plugin marketplace list",
        "plugin install youtube-agent@youtube-agent-skill --scope project",
        "type .claude/settings.json", "plugin list",
        "plugin details youtube-agent@youtube-agent-skill",
        "plugin uninstall youtube-agent@youtube-agent-skill --scope project",
        "plugin marketplace remove youtube-agent-skill"],
    "catalog": [
        "plugin marketplace add anthropics/skills",
        "plugin install document-skills@anthropic-agent-skills -s project",
        "plugin install example-skills@anthropic-agent-skills -s project",
        "plugin details document-skills@anthropic-agent-skills",
        "plugin details example-skills@anthropic-agent-skills",
        "plugin uninstall document-skills@anthropic-agent-skills -s project",
        "plugin uninstall example-skills@anthropic-agent-skills -s project",
        "plugin marketplace remove anthropic-agent-skills"],
    "validate": ["plugin validate ch10_skills_library"],
    "broken": ["plugin validate ch10_skills_broken"],
    "p1": ["plugin validate ch10_skills_p1"],
    "p3": [f"plugin validate {P3}/uzbek-alphabet",
           f"plugin validate {P3}/uzbek-alphabet --profile directory",
           f"plugin marketplace add {P3}", "plugin marketplace list",
           f"plugin install {PLUGIN} --scope project",
           f"plugin details {PLUGIN}", "mcp list",
           f"plugin uninstall {PLUGIN} --scope project",
           "plugin marketplace remove book-skills"],
}
WHERE = {"validate": CODE, "broken": CODE, "p1": CODE}   # others: PROJECT


def show(command, folder=PROJECT, env=ENV):
    """Print one command as you would type it, then what it printed."""
    print(f"PS> claude {command}" if not command.startswith("type ")
          else f"PS> Get-Content {command[5:]}")
    if command.startswith("type "):
        print((PROJECT / command[5:]).read_text(encoding="utf-8").rstrip())
        return
    done = subprocess.run([str(CLAUDE)] + command.split(), cwd=folder,
                          env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300)
    print((done.stdout + done.stderr).rstrip())
    print(f"(exit {done.returncode})\n")


if __name__ == "__main__":
    PROJECT.mkdir(parents=True, exist_ok=True)
    for command in SCENARIOS[sys.argv[1]]:
        show(command, WHERE.get(sys.argv[1], PROJECT),
             ACTIVE if sys.argv[1] == "p3" else ENV)

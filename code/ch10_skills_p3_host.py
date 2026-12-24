# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Project 3: the book's agent loads the plugin folder Claude Code installed:
its manifest, its skills, and the servers in its .mcp.json. From code:
..\.venv\Scripts\python ch10_skills_p3_host.py [PLUGIN_FOLDER]"""
import json
import pathlib
import shutil
import sys

from mcp.client.stdio import StdioServerParameters

from ch10_skills_agent import connected, find_skills, run
from ch10_skills_p2 import READ_FILE, read_skill_file

PLUGIN = pathlib.Path(__file__).parent / "ch10_skills_p3" / "uzbek-alphabet"
QUESTION = ("Does the apostrophe stay in Uzbekistan's new alphabet, and how "
            "is Shahrisabz spelled in it?")


def load_plugin(folder):
    """(name, skills, servers) from a plugin folder."""
    folder = pathlib.Path(folder).resolve()
    manifest = folder / ".claude-plugin" / "plugin.json"
    name = folder.name                       # the manifest is optional
    if manifest.exists():
        name = json.loads(manifest.read_text(encoding="utf-8"))["name"]
    skills = find_skills(folder / "skills")
    servers = {}
    config = folder / ".mcp.json"
    if config.exists():
        root = str(folder).replace("\\", "/")
        entries = json.loads(config.read_text(encoding="utf-8"))
        for label, entry in entries["mcpServers"].items():
            command = shutil.which(entry["command"])   # looked up on PATH
            if command is None:
                raise FileNotFoundError(f"{label}: no program called "
                                        f"{entry['command']} on PATH")
            args = [arg.replace("${CLAUDE_PLUGIN_ROOT}", root)
                    for arg in entry.get("args", [])]
            servers[f"{name}:{label}"] = StdioServerParameters(
                command=command, args=args)
    return name, skills, servers


if __name__ == "__main__":
    name, skills, servers = load_plugin(sys.argv[1] if len(sys.argv) > 1
                                        else PLUGIN)
    print("Plugin:", name)
    print("Skills:", ", ".join(skills))
    for label, params in servers.items():
        print(f"Server {label}: {params.command} {' '.join(params.args)}")
    with connected(servers) as (tools, run_tool):
        def run_tool_or_file(tool, args):
            if tool == "read_skill_file":
                return read_skill_file(skills, args.get("skill", ""),
                                       args.get("path", ""))
            return run_tool(tool, args)
        print(f"\nQuestion: {QUESTION}")
        answer, trace = run(QUESTION, skills, tools + [READ_FILE],
                            run_tool_or_file)
    print("Loaded:", trace["skills"] or "-", "| tools:",
          trace["tools"] or "-")
    print("Answer:\n" + answer)

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Version 5 with skills. The model sees each skill's name and description
in its instructions, and reads a skill's full text with the load_skill tool
only when a request needs it. Tools still come from MCP servers, as in
version 5. The loop is Chapter 6's without the push-back, because a
question may need no tool and no skill at all."""
import contextlib
import json
import pathlib
import sys
from datetime import date

import yaml
from mcp.client.stdio import StdioServerParameters

from ch03_client import chat
from ch09_agent import connect                 # version 5's MCP client

HERE = pathlib.Path(__file__).parent
LIBRARY = HERE / "ch10_skills_library" / "skills"   # the book's skills
INSTALLED = pathlib.Path.home() / ".claude" / "skills"   # Section 10.5
ALPHABET = {"alphabet": StdioServerParameters(
    command=sys.executable, args=[str(HERE / "ch09_p1_alphabet_server.py")])}
MAX_STEPS = 6
SYSTEM = ("You are a helpful assistant. Use a tool when it can do the job "
          "better than you can. Today's date is {today}.")
LOAD_FIRST = ("Before you answer or call another tool, check this list; if "
              "a skill matches the request, load it first.")
LOAD_SKILL = {"type": "function", "function": {
    "name": "load_skill",
    "description": "Read the full instructions of one skill, by its name.",
    "parameters": {"type": "object", "required": ["name"],
                   "properties": {"name": {"type": "string"}}}}}


def read_skill(path):
    """A SKILL.md file as (its frontmatter as a dict, its body)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if lines[0] != "---":
        raise ValueError(f"{path}: no frontmatter on line 1")
    end = lines.index("---", 1)                    # the closing ---
    meta = yaml.safe_load("\n".join(lines[1:end]))
    return meta, "\n".join(lines[end + 1:]).strip()


def find_skills(*folders):
    """Every <folder>/<name>/SKILL.md, as name -> (description, path)."""
    skills = {}
    for folder in folders:
        for path in sorted(pathlib.Path(folder).glob("*/SKILL.md")):
            meta, _ = read_skill(path)
            text = " ".join(str(meta["description"]).split())
            skills[meta["name"]] = (text, path)
    return skills


def skill_list(skills, load_first=False):
    """Level 1: one line per skill, added to the system prompt."""
    lines = ["You can load these skills with the load_skill tool. Load "
             "one only when the request matches its description."]
    if load_first:
        lines.append(LOAD_FIRST)
    lines += [f"- {name}: {text}" for name, (text, _) in skills.items()]
    return "\n".join(lines)


def load_skill(skills, name):
    """Level 2: the body of one SKILL.md, or an error the model can read."""
    if name not in skills:
        return f"Error: there is no skill called {name}."
    return read_skill(skills[name][1])[1]


def run(question, skills, tools, run_tool, today=None, load_first=False):
    """One question through the loop; returns (answer, trace)."""
    day = today or date.today()
    system = SYSTEM.format(today=f"{day:%B} {day.day}, {day.year}")
    if skills:
        system += "\n\n" + skill_list(skills, load_first)
        tools = tools + [LOAD_SKILL]
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": question}]
    trace = {"skills": [], "tools": [], "prompt_tokens": []}
    for step in range(1, MAX_STEPS + 1):
        reply, usage = chat(messages, tools)                 # THINK
        messages.append(reply)
        trace["prompt_tokens"].append(usage["prompt_tokens"])
        print(f"step {step}: read {usage['prompt_tokens']} tokens, "
              f"wrote {usage['output_tokens']}, {usage['seconds']:.1f} s")
        if not reply.get("tool_calls"):
            return reply["content"], trace
        for call in reply["tool_calls"]:                     # ACT
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            print("  call:", json.dumps({"name": name, "arguments": args}))
            if name == "load_skill":
                result = load_skill(skills, args.get("name", ""))
                trace["skills"].append(args.get("name", ""))
            else:
                result = run_tool(name, args)
                trace["tools"].append(name)
            print("  result:", result[:70].replace("\n", " "), "...")
            messages.append({"role": "tool", "tool_name": name,
                             "content": result})             # SENSE
    return f"Stopped after {MAX_STEPS} steps without an answer.", trace


@contextlib.contextmanager
def connected(servers):
    """Version 5's connect(): (tools for Ollama, run_tool) while open."""
    with contextlib.ExitStack() as stack:
        tools, run = connect(servers, stack)

        def run_tool(name, args):
            if name not in run:
                return f"Error: there is no tool called {name}."
            return run[name](**args)
        yield tools, run_tool


if __name__ == "__main__":
    question = ("How will Toshkent and Chirchiq be spelled from 2027?")
    skills = find_skills(LIBRARY, INSTALLED)
    print(f"Skills found: {len(skills)}")
    with connected(ALPHABET) as (tools, run_tool):
        answer, trace = run(question, skills, tools, run_tool)
    print("Question:", question)
    print("Answer:", answer)

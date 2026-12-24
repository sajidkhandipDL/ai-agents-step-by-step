# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""How much code is there, counted one way, stated plainly.

"Lines of code" means nothing until someone says what counts. This
script counts two things for every file: the lines in it, and the
lines left after blank lines, comment lines and docstrings are taken
out. The second number is the one the chapter quotes, because a file's
comments are written for the reader of a book, not for Python.

Nothing is counted twice: a file that another file imports is listed
once, in the group it belongs to.

Needs no model and no network, from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_lines.py
"""
import ast
import sys
from pathlib import Path

HERE = Path(__file__).parent
GROUPS = [
    ("The hand-built agent, Chapters 3 to 12", [
        "ch03_client.py", "ch03_tools.py", "ch03_agent.py",
        "ch05_agent.py", "ch06_tools.py", "ch06_agent.py",
        "ch07_tools.py", "ch07_agent.py", "ch07_embeddings.py",
        "ch08_check.py",
        "ch08_agent.py", "ch09_agent.py", "ch12_agent.py"]),
    ("Its two MCP servers", [
        "ch09_server.py", "ch12_browser_server.py"]),
    ("The same agent, as a LangGraph graph", [
        "ch13_langgraph_agent.py"]),
    ("The same agent, with Agno", [
        "ch13_agno_agent.py"]),
    ("Version 6, packaged as a program", [
        "ch13_assistant.py", "ch13_assistant_tests.py"]),
]


def count(path):
    """Lines in the file, and lines that are not blank, comment or
    docstring."""
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    skip = set()
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.Module, ast.ClassDef,
                                 ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = node.body
        if (body and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)):
            first = body[0]
            skip.update(range(first.lineno, (first.end_lineno or
                                             first.lineno) + 1))
    code = sum(1 for number, line in enumerate(lines, 1)
               if number not in skip and line.strip()
               and not line.strip().startswith("#"))
    return len(lines), code


def part(path, names):
    """The code lines of just these top-level pieces of a file.

    Counted by the same rule as count(): blank lines, comment lines
    and docstrings all left out, so the two numbers can be added."""
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    total = 0
    for node in ast.parse(source).body:
        name = getattr(node, "name", None)
        if name is None and isinstance(node, ast.Assign):
            target = node.targets[0]
            name = getattr(target, "id", None)
        if name not in names:
            continue
        skip = set()
        body = getattr(node, "body", None)
        if (body and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)):
            first = body[0]
            skip = set(range(first.lineno,
                             (first.end_lineno or first.lineno) + 1))
        total += sum(1 for number, line
                     in enumerate(lines[node.lineno - 1:node.end_lineno],
                                  node.lineno)
                     if number not in skip and line.strip()
                     and not line.strip().startswith("#"))
    return total


def like_for_like():
    """The comparison of Section 13.6, counted the same way on both
    sides: the loop, plus whatever tells the model about the tools.

    ch06_agent.py is the loop alone; the hand-written descriptions sit
    in ch06_tools.py, in describe(), TOOLS and RUN. The two framework
    files carry their own wrappers inside them, so leaving the
    descriptions out counts one side's and not the other's."""
    described = part(HERE / "ch06_tools.py", {"describe", "TOOLS", "RUN"})
    loop = count(HERE / "ch06_agent.py")[1]
    return [("hand loop, the loop alone", loop),
            ("hand loop, with its tool descriptions", loop + described),
            ("LangGraph, wrappers included",
             count(HERE / "ch13_langgraph_agent.py")[1]),
            ("Agno, wrappers included",
             count(HERE / "ch13_agno_agent.py")[1])]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{'file':<28} {'lines':>6} {'code':>6}")
    totals = []
    for title, names in GROUPS:
        print(f"\n{title}")
        whole, bare = 0, 0
        for name in names:
            lines, code = count(HERE / name)
            print(f"  {name:<26} {lines:>6} {code:>6}")
            whole, bare = whole + lines, bare + code
        print(f"  {'':<26} {'-' * 6} {'-' * 6}")
        print(f"  {'total':<26} {whole:>6} {bare:>6}")
        totals.append((title, whole, bare))
    print(f"\n\n{'group':<42} {'lines':>6} {'code':>6}")
    for title, whole, bare in totals:
        print(f"{title:<42} {whole:>6} {bare:>6}")
    print()
    print()
    print("Section 13.6, counted the same way on both sides")
    for title, code in like_for_like():
        print(f"  {title:<40} {code:>4} code lines")

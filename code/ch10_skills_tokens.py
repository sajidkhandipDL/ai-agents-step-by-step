# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Section 10.4: what each skill costs qwen3:4b-instruct, in its own tokens.
Ollama's raw mode counts a text exactly ("a b" is 2 tokens), so each piece
is sent alone and counted: the line the skill list shows, and the body."""
import json
import urllib.request

from ch10_skills_agent import INSTALLED, LIBRARY, find_skills, read_skill


def tokens(text):
    body = {"model": "qwen3:4b-instruct", "prompt": text, "raw": True,
            "stream": False, "options": {"num_predict": 1, "num_ctx": 4096}}
    request = urllib.request.Request(
        "http://localhost:11434/api/generate", headers={
            "Content-Type": "application/json"},
        data=json.dumps(body).encode("utf-8"))
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)["prompt_eval_count"]


skills = find_skills(LIBRARY, INSTALLED)
print(f"{'skill':<22}{'list line':>10}{'body':>7}")
total_line = total_body = 0
for name, (text, path) in skills.items():
    line, body = tokens(f"- {name}: {text}"), tokens(read_skill(path)[1])
    total_line, total_body = total_line + line, total_body + body
    print(f"{name:<22}{line:>10}{body:>7}")
print(f"{'all ' + str(len(skills)):<22}{total_line:>10}{total_body:>7}")
print(f"Window: 4096. Bodies alone use {total_body / 4096:.0%} of it.")

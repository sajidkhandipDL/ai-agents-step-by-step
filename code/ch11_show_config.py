# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Print an agent's settings file as one line per setting, with any setting whose
name looks like a secret hidden. Values are not checked, so read the output
before you share it.

Usage (PowerShell):  python ch11_show_config.py $env:USERPROFILE\.openclaw\openclaw.json
                     python ch11_show_config.py $env:APPDATA\Block\goose\config\config.yaml
"""
import json
import re
import sys

SECRET = re.compile(r"(token|secret|password|key|authorization)$", re.IGNORECASE)  # not "maxTokens"


def load(path):
    text = open(path, encoding="utf-8-sig").read()   # "-sig" also reads a file saved with a BOM
    if path.endswith((".yaml", ".yml")):
        import yaml                      # PyYAML: pip install pyyaml
        return yaml.safe_load(text)
    return json.loads(text)


def show(value, path=""):
    if isinstance(value, dict):
        for key, inner in value.items():
            name = f"{path}.{key}" if path else str(key)
            if SECRET.search(str(key)):
                print(f"{name} = <hidden>")
            else:
                show(inner, name)
    elif isinstance(value, list):
        for i, inner in enumerate(value):
            show(inner, f"{path}[{i}]")
    else:
        print(f"{path} = {json.dumps(value, ensure_ascii=False)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    show(load(sys.argv[1]))

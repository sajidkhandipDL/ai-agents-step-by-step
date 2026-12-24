# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Print the date and text of every note in a notes file (no vectors)."""
import json
import sys

for path in sys.argv[1:]:
    print(f"== {path}")
    for number, note in enumerate(json.load(open(path, encoding="utf-8")), 1):
        print(f"{number}. ({note['date']}) {note['text'][:150]}")

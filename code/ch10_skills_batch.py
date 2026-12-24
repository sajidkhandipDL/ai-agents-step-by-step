# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Section 10.7's batch: eleven questions, four ways.
A: the alphabet tool only, no skills (the spelling questions only).
B: twelve skills plus the tool, with the spelling skill's first
description. C: B, plus one sentence: load first. D: B, with the
description now in the skill's file."""
import json
import re

from ch10_skills_agent import (ALPHABET, INSTALLED, LIBRARY, connected,
                               find_skills, run)

QUESTIONS = [  # (id, question, the skill that fits, or None)
    ("U1", "How will Toshkent and Chirchiq be spelled from 2027?",
     "uzbek-2026-spelling"),
    ("U2", "Write Shahrisabz and G'ijduvon with Uzbekistan's new letters.",
     "uzbek-2026-spelling"),
    ("U3", "What will O'zbekiston look like on road signs after April "
     "2027?", "uzbek-2026-spelling"),
    ("U4", "Spell Qashqadaryo and Chimboy the new way.",
     "uzbek-2026-spelling"),
    ("Y1", "Suggest three titles for my video about the Tashkent metro, "
     "with the words for its thumbnail.", "yt-package"),
    ("Y2", "I need chapter timestamps for my 12-minute video about "
     "Samarkand. What do you need from me?", "yt-chapters"),
    ("Y3", "Plan my YouTube uploads for next week. I have six free hours.",
     "yt-plan"),
    ("Y4", "Write the opening lines of a video about the Registan in "
     "Samarkand.", "yt-script"),
    ("N1", "What is 17 percent of 2,450?", None),
    ("N2", "Who wrote Alice's Adventures in Wonderland?", None),
    ("N3", "What is the capital of Uzbekistan?", None),
]
NEW_OLD = re.compile(r"\w*[ÖöĞğŞşÇç]"
                     r"\w* \(\w+'?\w*\)")         # e.g. Toşkent (Toshkent)
CLOSING = "Spelling: the alphabet law"
FIRST = ("Write Uzbek words, names and places in the Latin alphabet that "
         "Uzbekistan's law of October 21, 2026 brings into force on April "
         "22, 2027. Use it when someone asks how an Uzbek word is spelled "
         "now, from 2027, or with the new letters.")


def follows_format(answer):
    """The skill's two checkable rules: new (old), and the closing line."""
    return bool(NEW_OLD.search(answer)) and CLOSING in answer


latest = find_skills(LIBRARY, INSTALLED)
first = dict(latest)
first["uzbek-2026-spelling"] = (FIRST, latest["uzbek-2026-spelling"][1])
ARMS = {"A": {}, "B": first, "C": first, "D": latest}
results = []
with connected(ALPHABET) as (tools, run_tool):
    for arm, skills in ARMS.items():
        for qid, question, fits in QUESTIONS:
            if arm == "A" and fits != "uzbek-2026-spelling":
                continue
            print(f"\n== {arm} {qid}: {question}")
            answer, trace = run(question, skills, tools, run_tool,
                                load_first=(arm == "C"))
            row = {"arm": arm, "id": qid, "fits": fits,
                   "loaded": trace["skills"], "tools": trace["tools"],
                   "max_prompt_tokens": max(trace["prompt_tokens"]),
                   "format": follows_format(answer), "answer": answer}
            results.append(row)
            print("loaded:", row["loaded"], "tools:", row["tools"],
                  "format:", row["format"])
            print("answer:", answer[:300].replace("\n", " "))

with open("outputs/ch10_skills/batch.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
print("\n== Summary")
for r in results:
    right = (r["loaded"][:1] == [r["fits"]]) if r["fits"] else not r["loaded"]
    print(f'{r["arm"]} {r["id"]}: loaded {r["loaded"] or "-"}; '
          f'tools {r["tools"] or "-"}; right choice {right}; '
          f'format {r["format"]}; peak prompt {r["max_prompt_tokens"]}')

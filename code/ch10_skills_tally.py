# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Section 10.7: the batch's runs as one table. A spelling answer counts as
right only if every word the law changes appears in its new spelling,
taken from the alphabet server's own convert(); no model is called here."""
import json

from ch09_p1_alphabet_server import convert

WORDS = {"U1": ["Toshkent", "Chirchiq"], "U2": ["Shahrisabz", "G'ijduvon"],
         "U3": ["O'zbekiston"], "U4": ["Qashqadaryo", "Chimboy"]}

rows = json.load(open("outputs/ch10_skills/batch.json", encoding="utf-8"))
print("arm id  skills loaded        tools  spelled  format  peak tokens")
for r in rows:
    spelled = "-"
    if r["id"] in WORDS:
        new = [convert(w) for w in WORDS[r["id"]]]
        hits = sum(w in r["answer"] for w in new)
        spelled = f"{hits}/{len(new)}"
    loaded = ",".join(s.replace("uzbek-2026-spelling", "uzbek")
                      for s in r["loaded"]) or "-"
    if len(loaded) > 19:
        loaded = f"{len(r['loaded'])} skills"
    done = "" if not r["answer"].startswith("Stopped") else " (no answer)"
    print(f"{r['arm']:<3} {r['id']:<3} {loaded:<20} {len(r['tools']):>5}  "
          f"{spelled:>7}  {str(r['format']):<6}  "
          f"{r['max_prompt_tokens']:>5}{done}")

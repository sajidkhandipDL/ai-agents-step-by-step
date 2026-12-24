# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Score both prompts over the same twelve messages (Section 17.4).

Run:  py -X utf8 ch17_label_batch.py closed
      py -X utf8 ch17_label_batch.py free
      py -X utf8 ch17_label_batch.py free_named

One arm per run, named in the output file, which is opened with 'x' so
a second run cannot overwrite the first one's evidence.
"""
import json
import os
import sys
import time

import ch17_decide
from ch17_inbox_fixture import MESSAGES

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "outputs", "ch17")
PROMPTS = {"closed": ch17_decide.CLOSED, "free": ch17_decide.FREE,
           "free_named": ch17_decide.NAMED}


def main(arm):
    prompt = PROMPTS[arm]
    rows, right, parsed = [], 0, 0
    started = time.time()
    for number, (wanted, sender, subject, body) in enumerate(MESSAGES, 1):
        said, usage = ch17_decide.label(subject, sender, body, prompt)
        got = ch17_decide.to_label(said)
        if got is not None:
            parsed += 1
        if got == wanted:
            right += 1
        rows.append({"n": number, "from": sender, "subject": subject,
                     "wanted": wanted, "label": got,
                     "words": len(said.split()), "said": said,
                     "server_seconds": round(usage["seconds"], 3),
                     "wall_seconds": usage["wall_seconds"],
                     "prompt_tokens": usage["prompt_tokens"],
                     "output_tokens": usage["output_tokens"]})
        print("%2d  want %-10s got %-10s %3d words  server %5.2f s  "
              "wall %5.2f s  %s"
              % (number, wanted, got, len(said.split()),
                 usage["seconds"], usage["wall_seconds"], subject[:30]))
    total = round(time.time() - started, 2)
    summary = {"arm": arm, "messages": len(MESSAGES), "right": right,
               "parsed": parsed, "total_seconds": total,
               "mean_wall_seconds": round(
                   sum(r["wall_seconds"] for r in rows) / len(rows), 3),
               "mean_server_seconds": round(
                   sum(r["server_seconds"] for r in rows) / len(rows), 3),
               "output_tokens": sum(r["output_tokens"] for r in rows),
               "model": "qwen3:4b-instruct", "rows": rows}
    print("\n%s: %d of %d labels right, %d of %d replies had a label, "
          "%.2f s total" % (arm, right, len(MESSAGES), parsed,
                            len(MESSAGES), total))
    path = os.path.join(OUT, "labels_%s.json" % arm)
    with open(path, "x", encoding="utf-8") as f:
        json.dump(summary, f, indent=1, ensure_ascii=True)
    print("saved %s" % os.path.basename(path))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "closed")

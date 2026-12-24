# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 2, Step 6: the blackboard wired to the real researchers.

Steps 1 to 5 build the board and test it with no model at all. This
file is the same board with version 7's three researchers behind it,
so the parts that were argued about in a unit test have to hold up
against answers nobody wrote in advance.

Three sources are registered before anything is written, because a
source that is added after the entry it cares about never wakes:

  referee    priority 3, wakes on finding. It lowers a finding that
             does not contain one word of the question it was given,
             which is the cheapest version of Project 3's check
  writer     priority 1, wakes on finding. It looks at the board
             rather than at a turn counter: woken three times, it
             waits twice and drafts once
  check      priority 2, wakes on draft. Chapter 8's check over the
             evidence of every researcher pooled, as in version 7

The question is Section 14.7's: one agent answers it right, and the
team as a pipeline failed it 15 times in 16. Whether a board does
better is not something this file assumes.

Start Ollama and the three researchers first (ch14_team_run.py starts
them, or run ch14_researcher.py 9997 researcher-1 and so on), then:

    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_blackboard_demo.py
"""
import asyncio
import re
import sys

import ch08_agent
import ch14_agent
import ch14_score
from ch14_blackboard import Blackboard

QUESTION = "Who scored Uzbekistan's first goal at a FIFA World Cup?"
NAMES = ["researcher-1", "researcher-2", "researcher-3"]
# A finding the referee has lowered is still on the board and can be
# read; it is below the line the writer draws, which is the point of
# keeping a confidence rather than deleting the entry.
BELIEVED = 0.30
WITH_EVIDENCE, WITHOUT = 0.50, 0.20
COMMON = {"a", "an", "and", "at", "did", "do", "for", "from", "has",
          "in", "is", "its", "of", "on", "the", "to", "was", "were",
          "what", "which", "who", "whom", "whose", "when", "where"}


def content(text):
    """The words of a question that say what it is about."""
    words = re.findall(r"[a-z0-9]+", text.lower().replace("'s", ""))
    return {w for w in words if w not in COMMON and len(w) > 2}


def referee(board, entry):
    """Lower a finding that does not answer the question it was given.

    The question an entry came from is read back out of `because`,
    not out of a variable in this file, so the rule works on any
    finding whose provenance the board holds.
    """
    asked = [e for e in board.entries if e["id"] in entry["because"]]
    wanted = set().union(*(content(e["text"]) for e in asked)) \
        if asked else set()
    if not entry["text"].strip():
        board.revise(entry["id"], 0.10, "referee")
        print(f"  referee: finding #{entry['id']} is empty")
    elif wanted and not wanted & content(entry["text"]):
        board.revise(entry["id"], 0.10, "referee")
        print(f"  referee: finding #{entry['id']} shares no word with "
              f"its question {sorted(wanted)}")
    else:
        print(f"  referee: finding #{entry['id']} stands")


def writer(board, entry, expected):
    """Draft once every researcher has reported, and not before."""
    findings = board.at("finding")
    if board.at("draft"):
        print("  writer: a draft is already on the board")
        return
    if len(findings) < expected:
        print(f"  writer: {len(findings)} of {expected} findings, "
              f"waiting")
        return
    believed = [e for e in findings if e["confidence"] >= BELIEVED]
    print(f"  writer: {len(believed)} of {len(findings)} findings are "
          f"above {BELIEVED:.2f}")
    if not believed:
        print("  writer: nothing to draft from")
        return
    pairs = []
    for found in believed:
        asked = [e for e in board.entries if e["id"] in found["because"]]
        pairs.append((asked[0]["text"] if asked else QUESTION,
                      found["text"]))
    draft = ch14_agent.write(QUESTION, pairs)
    board.write("draft", draft, "writer", 0.50,
                because=[e["id"] for e in believed])
    print("  writer:", draft.replace("\n", " ")[:200])


def check(board, entry):
    """Chapter 8's check, over every researcher's evidence pooled."""
    ch08_agent.sources[:] = [e["text"] for e in board.at("evidence")]
    kept, removed = ch08_agent.check_and_repair(entry["text"])
    answer = " ".join(kept) or ("The sources found don't support an "
                                "answer.")
    if removed:
        answer += ("\nRemoved, not supported by the sources: "
                   + " / ".join(removed))
    board.write("answer", answer, "check", 0.90 if kept else 0.10,
                because=[entry["id"]])
    print(f"  check: kept {len(kept)}, removed {len(removed)}")


def main(question=QUESTION):
    board = Blackboard()
    questions = ch14_agent.plan(question)
    print("Plan:")
    for one in questions:
        print("  -", one)
    board.add_source("referee", ["finding"], 3, referee)
    board.add_source("writer", ["finding"], 1,
                     lambda b, e: writer(b, e, len(questions)))
    board.add_source("check", ["draft"], 2, check)
    results = asyncio.run(ch14_agent.gather(questions))
    steps = 0
    for (asked, url, found), name in zip(results, NAMES):
        answer = found.get("answer", "")
        evidence = found.get("evidence", "")
        print(f"\n{name} ({url}): {len(answer)} characters of answer, "
              f"{len(evidence)} of evidence")
        question_entry = board.write("question", asked, "planner", 1.0)
        finding = board.write(
            "finding", answer, name,
            WITH_EVIDENCE if evidence.strip() else WITHOUT,
            because=[question_entry["id"]])
        if evidence.strip():
            board.write("evidence", evidence, name, 1.0,
                        because=[finding["id"]])
        # The board is run after each researcher reports rather than
        # once at the end, so the writer really is woken three times
        # and has to decide from the board whether it is its turn.
        steps += board.run()
    best = board.best("answer")
    answer = best["text"] if best else ("The board produced no "
                                        "answer.")
    print(f"\nThe board stopped after {steps} steps.")
    print("\nBoard log:")
    for line in board.log:
        print("  ", line)
    print("\nAnswer:", answer)
    if question == QUESTION:
        card = ch14_score.score("firstgoal", answer)
        print(f"\nScored against the key: "
              f"{len(card['facts_found'])} of {card['facts_wanted']} "
              f"facts, right: {card['right']}, contradictions: "
              f"{card['contradictions'] or 'none'}, no answer: "
              f"{card['no_answer']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asked = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(asked[0] if asked else QUESTION)

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Long-term memory for the research assistant: notes that outlive a run.

Every answer is saved to notes.json with its question, the date, and its
vector. A later run can look the notes up by meaning in two ways: the model
may call the recall tool, or (with --auto-recall) the loop looks them up
before the model's first step and puts them under the question.
Run:  python ch07_memory.py [--auto-recall] "your question"
"""
import json
import sys
from datetime import date
from pathlib import Path

import ch06_agent
import ch07_agent                     # puts version 3's tools in ch06_agent
from ch06_tools import describe
from ch07_embeddings import cosine, embed, embed_query

NOTES = Path(__file__).parent / "notes" / "notes.json"


def load_notes():
    return json.loads(NOTES.read_text(encoding="utf-8")) if NOTES.exists() \
        else []


def remember(question, answer):
    """Save one question and answer as a note, with its vector."""
    text = f"Q: {question} A: {answer}"
    notes = load_notes()
    notes.append({"date": date.today().isoformat(), "text": text,
                  "vector": embed([text])[0]})
    NOTES.parent.mkdir(exist_ok=True)
    NOTES.write_text(json.dumps(notes), encoding="utf-8")


def recall(query):
    """The three saved notes nearest the query in meaning."""
    notes = load_notes()
    if not notes:
        return "No notes saved yet."
    q = embed_query(query)
    best = sorted(notes, key=lambda n: cosine(q, n["vector"]),
                  reverse=True)[:3]
    return "\n".join(f"(saved {n['date']}) {n['text']}" for n in best)


RECALL = describe(
    "recall",
    "Look up notes saved from earlier research sessions: past questions "
    "and the answers given then. Check them before searching again.",
    "query", "What to look for in the notes")


ch06_agent.TOOLS = ch06_agent.TOOLS + [RECALL]
ch06_agent.RUN = dict(ch06_agent.RUN, recall=recall)


def research_with_memory(question, auto_recall=False):
    asked = question
    if auto_recall:
        asked = (f"{question}\n\nNotes from earlier sessions:\n"
                 f"{recall(question)}")
    answer = ch07_agent.research(asked)
    if not answer.startswith("Stopped after"):
        remember(question, answer)
    return answer


if __name__ == "__main__":
    auto = "--auto-recall" in sys.argv
    question = sys.argv[-1]
    print("Question:", question)
    print("Answer:", research_with_memory(question, auto_recall=auto))
    print(f"Notes saved so far: {len(load_notes())}")

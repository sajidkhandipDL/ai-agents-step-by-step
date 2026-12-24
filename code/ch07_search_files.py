# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project: search your own text files by meaning.

    py -X utf8 ch07_search_files.py my_texts "your question"
    py -X utf8 ch07_search_files.py my_texts "your question" --answer
"""
import sys
from pathlib import Path

from ch03_client import chat
from ch07_embeddings import cosine, embed, embed_query


def paragraphs(folder):
    """(file name, paragraph) for every .txt file; a blank line splits."""
    found = []
    for path in sorted(Path(folder).glob("*.txt")):
        text = path.read_text(encoding="utf-8-sig")
        found += [(path.name, " ".join(p.split()))
                  for p in text.split("\n\n") if p.strip()]
    return found


def search(folder, question, top=3):
    """The paragraphs nearest the question in meaning, best first."""
    pieces = paragraphs(folder)
    if not pieces:
        sys.exit(f"No .txt files with text in {folder}")
    vectors = embed([text for _, text in pieces])
    q = embed_query(question)
    scored = [(cosine(q, v), name, text)
              for v, (name, text) in zip(vectors, pieces)]
    return sorted(scored, reverse=True)[:top]


def answer(question, best):
    """Ask the model, with the paragraphs found as its only source."""
    source = "\n".join(f"{name}: {text}" for _, name, text in best)
    reply, _ = chat([
        {"role": "system", "content":
         "Answer the question from the notes you are given, in one "
         "sentence, and name the file. If the notes don't say, answer "
         "\"The notes don't say.\""},
        {"role": "user", "content": f"{question}\n\nNotes:\n{source}"}])
    return reply["content"]


if __name__ == "__main__":
    folder, question = sys.argv[1], sys.argv[2]
    best = search(folder, question)
    for score, name, text in best:
        print(f"{score:.3f}  {name}: {text[:70]}")
    if "--answer" in sys.argv:
        print("Answer:", answer(question, best))

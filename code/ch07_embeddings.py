# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Turn text into vectors with a local embedding model, and compare them.

qwen3-embedding:0.6b (Apache 2.0, 639 MB) turns any text into a list of
1,024 numbers. Texts with similar meaning get similar lists.
"""
import json
import math
import urllib.request

EMBED_URL = "http://localhost:11434/api/embed"
EMBED_MODEL = "qwen3-embedding:0.6b"
# The model card asks for a one-sentence task description before a query
# (not before the passages being searched).
TASK = "Given a question, retrieve passages that answer it"


def embed(texts):
    """One vector per text."""
    body = {"model": EMBED_MODEL, "input": texts}
    request = urllib.request.Request(
        EMBED_URL, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)["embeddings"]


def embed_query(question):
    return embed([f"Instruct: {TASK}\nQuery:{question}"])[0]


def cosine(a, b):
    """1.0 means pointing the same way; near 0, unrelated."""
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) *
                  math.sqrt(sum(y * y for y in b)))

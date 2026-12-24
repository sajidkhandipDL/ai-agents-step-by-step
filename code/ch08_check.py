# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Check an answer against its sources, claim by claim.

1. Code splits the answer into sentences; each sentence is one claim.
   (Asking the model to list the claims made it invent new ones.)
2. For each claim, code finds the three source sentences nearest in meaning
   (Chapter 7's embeddings), so nothing depends on the model copying text.
   Every source sentence carries its article's title, as in Chapter 7.
3. The model answers one narrow question per claim: do these sentences say
   the claim is true? Its instructions include today's date, as in
   Chapter 5; without it, the judge rejected "Spain won the 2026 FIFA World
   Cup" because it believed the tournament hadn't happened.
"""
import json
import re
import urllib.request
from datetime import date

from ch07_embeddings import cosine, embed

MODEL = "qwen3:4b-instruct"
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 200}
VERDICT_SCHEMA = {"type": "object", "required": ["supported"],
                  "properties": {"supported": {"type": "boolean"}}}


def today_line():
    d = date.today()
    return f"Today's date is {d:%B} {d.day}, {d.year}. "


JUDGE = (today_line() + "Do the source sentences state that the claim is "
         "true? Answer false if they contradict the claim, or if they "
         "don't mention it.")


def chat_json(system, user, schema):
    """One model call whose reply must match the JSON schema."""
    body = {"model": MODEL, "stream": False, "options": OPTIONS,
            "format": schema,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}]}
    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.loads(json.load(response)["message"]["content"])


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if len(s) > 15]


def titled_sentences(text):
    """Source sentences, each with its paragraph's "Title: " in front."""
    out = []
    for paragraph in text.split("\n"):
        match = re.match(r"([^:]{3,80}): ", paragraph)
        title = match.group(1) if match else ""
        for s in sentences(paragraph[match.end():] if match else paragraph):
            out.append(f"{title}: {s}" if title else s)
    return out


class Sources:
    """Source sentences and their vectors, embedded once."""

    def __init__(self, text):
        self.pool = titled_sentences(text)
        self.vectors = embed(self.pool)

    def evidence(self, claim):
        """The three source sentences nearest the claim in meaning."""
        c = embed([claim])[0]
        nearest = sorted(zip(self.pool, self.vectors),
                         key=lambda pv: cosine(c, pv[1]), reverse=True)
        return " ".join(s for s, _ in nearest[:3])


def supported(claim, evidence):
    verdict = chat_json(JUDGE, f"Source sentences: {evidence}\n\n"
                               f"Claim: {claim}", VERDICT_SCHEMA)
    return verdict["supported"]


def check(answer, sources):
    """Return (supported, unsupported): lists of (claim, evidence)."""
    store = Sources(sources)
    good, bad = [], []
    for claim in sentences(answer):
        evidence = store.evidence(claim)
        (good if supported(claim, evidence) else bad).append(
            (claim, evidence))
    return good, bad

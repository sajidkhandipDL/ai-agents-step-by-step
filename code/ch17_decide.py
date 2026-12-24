# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The agent's decision, in the form an automation can act on.

An automation cannot act on a paragraph. It needs one of a small number
of words, so that an `if` can be written against it and a wrong answer
is a wrong label rather than a surprise. Two prompts are in here: the
one this chapter uses, which offers four labels and nothing else, and
the one a reader writes first, which asks the model what it thinks.
Section 17.4 runs both over the same twelve messages.
"""
import re
import sys
import time

sys.path.insert(0, __file__.rsplit("ch17_decide.py", 1)[0])
import ch03_client  # noqa: E402  (the book's model client, Chapter 3)

# Chapter 3's client asks `http://localhost:11434`. On this machine
# that name resolves to ::1 first, Ollama listens only on 127.0.0.1,
# and the refused IPv6 attempt takes 2.03 seconds before Python falls
# back - measured in `ch17_localhost_cost.py`, which is 65 times the
# model's own work on these prompts. Chapter 3's file is printed in
# Chapter 3 and is not edited; the address is changed here instead.
ch03_client.OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

LABELS = ("render", "question", "newsletter", "other")

CLOSED = """You sort a video studio's mail into four trays.

Reply with exactly one word, and nothing else. The word must be one of:
render, question, newsletter, other.

render: the sender wants a video made, edited or re-rendered.
question: the sender asks something that a person must answer.
newsletter: a mailing list, an announcement, or marketing.
other: anything else, including invoices and receipts.

Subject: %s
From: %s

%s"""

FREE = """You sort a video studio's mail. What kind of message is this,
and what should be done about it?

Subject: %s
From: %s

%s"""

# The third prompt exists because the second one loses, and a losing
# side gets audited before it is published. FREE never names the four
# trays, so its failures could be ignorance rather than form. This one
# gives it exactly what CLOSED knows and asks for prose anyway, which
# separates "did not know the labels" from "cannot be acted on".
NAMED = """You sort a video studio's mail into four trays: render,
question, newsletter, other.

render: the sender wants a video made, edited or re-rendered.
question: the sender asks something that a person must answer.
newsletter: a mailing list, an announcement, or marketing.
other: anything else, including invoices and receipts.

Which tray does this message belong in, and why?

Subject: %s
From: %s

%s"""


def shorten(text, limit=700):
    """Mail carries signatures and quoted replies; the first lines
    decide, and a shorter prompt is a faster run."""
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def label(message_subject, message_from, message_text, prompt=CLOSED):
    """One model call, one label, and what it cost by both clocks."""
    filled = prompt % (message_subject, message_from,
                       shorten(message_text))
    t0 = time.perf_counter()
    reply, usage = ch03_client.chat([{"role": "user", "content": filled}])
    usage["wall_seconds"] = round(time.perf_counter() - t0, 3)
    said = (reply.get("content") or "").strip()
    return said, usage


# The first draft prompt, kept because of what it did. It forbids
# three things by name, and `qwen3:4b-instruct` complied by writing
# the names into the reply: "The video will be sent back when done -
# no date, no time, no price." The guard below then rejected all three
# drafts of the 09:41 run for containing the word `price`, so what
# went out was the fallback template. The guard was right and the
# reason was wrong, which no count of rejections would have shown.
DRAFT_FIRST = """Write the body of a short reply to this message.

Rules, and they are the whole job:
- Two sentences, at most 40 words.
- Say the pictures and captions have been queued for rendering, and
  that the video will be sent back when it is done.
- Promise no date, no time and no price.
- No greeting line and no signature: the program adds those.

Subject: %s
From: %s

%s"""

# The same job, said in the positive. Nothing it must not mention is
# mentioned, so there is nothing for the model to repeat back. The
# first version of this one still ended "no greeting, no signature, no
# dates, no figures", which is the same shape as the prompt it
# replaced; a check of the printed prompts is what noticed.
DRAFT = """Write the body of a short reply to this message.

Write exactly two sentences, 40 words at most, and stop. The first
sentence says the pictures and captions are queued for rendering. The
second says the video will come back to this address once it is done.
The program adds the greeting and the signature around what you write.

Subject: %s
From: %s

%s"""

FORBIDDEN = ("tomorrow", "today", "tonight", "monday", "tuesday",
             "wednesday", "thursday", "friday", "saturday", "sunday",
             "hour", "minute", "price", "cost", "$", "free of charge")


def first_sentences(text, keep=2):
    """Keep the first two sentences, whatever else arrived.

    The prompt asks for two sentences and the program takes two. Asked
    in the positive, `qwen3:4b-instruct` wrote the two sentences and
    then added "Hello, Lola! Best regards, Team Clip.", which the
    word list did not catch and never would have: a greeting is not a
    forbidden word, it is an extra sentence. A rule about the shape of
    the answer is kept by the program; a rule about its contents is
    the one thing a prompt can be asked for.
    """
    done, taken = [], 0
    for piece in re.split(r"(?<=[.!?])\s+", text):
        if not piece:
            continue
        done.append(piece)
        taken += 1
        if taken == keep:
            break
    return " ".join(done)


def draft_reply(message_subject, message_from, message_text,
                prompt=DRAFT):
    """One model call for the middle of a reply, then the checks.

    The model writes the sentences; the program decides whether they
    are allowed to leave. A draft that promises a day or a price is
    rejected and the template stands in, because an automation that
    answers mail unattended can commit its owner to things.
    """
    filled = prompt % (message_subject, message_from,
                       shorten(message_text))
    t0 = time.perf_counter()
    reply, usage = ch03_client.chat([{"role": "user", "content": filled}])
    usage["wall_seconds"] = round(time.perf_counter() - t0, 3)
    said = first_sentences(" ".join((reply.get("content") or "").split()))
    problems = [w for w in FORBIDDEN if w in said.lower()]
    if len(said.split()) > 45:
        problems.append("longer than 45 words")
    if not said:
        problems.append("empty")
    if any(ord(c) > 126 for c in said):
        # The 09:41 run's drafts all carried an em dash, which the
        # model chose and nobody asked for. A message whose characters
        # the sender has not decided is a message that renders
        # differently in somebody else's mail program.
        problems.append("not plain ASCII")
    return said, problems, usage


def to_label(said):
    """The first label named anywhere in a reply, or None.

    The closed prompt answers with the word alone, so this is one
    lookup. The free prompt answers with a paragraph, and this is the
    kindest possible reading of it: a label counts if the reply names
    it at all, in any sentence, in any case.
    """
    low = said.lower()
    hits = [(low.find(name), name) for name in LABELS if name in low]
    if not hits:
        return None
    return sorted(hits)[0][1]

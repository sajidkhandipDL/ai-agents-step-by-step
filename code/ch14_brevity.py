# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The two length instructions, turned into a dial.

Section 14.5 measured where a team's material goes and found that only
8 percent of the evidence the researchers read reaches the writer's
draft. The obvious reading is that passing work between agents throws
it away. The audit said otherwise: nothing in the path is capped, the
largest prompt in those runs was 1,086 tokens of 4,096, and two of the
three narrowings are sentences this book asked for.

  the researcher   Chapter 3's system prompt, inherited by every
                   researcher, ends "Answer in one or two sentences and
                   name the article you used."
  the writer       version 7's WRITER asks for "two or three sentences".

So the funnel may be measuring the instructions rather than the
architecture, and that is a question with an answer. This file swaps
each length clause for a longer one, one at a time, so the four arms of
Section 14.5 can be run with the same code, the same tools, the same
model and the same questions:

  as shipped      both clauses as the book prints them
  long findings   the researchers may write at length
  long draft      the writer may write at length
  both long       neither one is held short

Nothing here changes any printed listing from Chapters 3 to 13. With
neither environment variable set, every prompt is byte for byte what it
was, which is what keeps the measurements already taken comparable.

The swap refuses rather than warns when the text it expects is not
there. A patch that quietly finds nothing to replace would run the
whole batch, print numbers identical to the shipped arm, and look like
the finding "length does not matter". Section 14.6's sweep printed that
shape of mistake twice before it was caught, so the rule here is the
one that caught it: the number has to move when the input moves.
"""
import os

import ch05_agent

SHORT_FINDING = "Answer in one or two sentences"
LONG_FINDING = "Answer in as much detail as your sources support"
SHORT_DRAFT = "Answer the question in two or three sentences, "
LONG_DRAFT = ("Answer the question in as much detail as the findings "
              "support, ")


def long_findings():
    """True if this process was asked for long researcher answers."""
    return bool(os.environ.get("CH14_LONG_FINDINGS"))


def long_draft():
    """True if this process was asked for a long draft."""
    return bool(os.environ.get("CH14_LONG_DRAFT"))


def apply_findings():
    """Lengthen the researcher's own length clause, or leave it alone.

    build_system_prompt() reads ch05_agent.V0_SYSTEM when it is called,
    so replacing that one string is enough for every later step of the
    loop, and ch03_agent.py, ch05_agent.py and ch06_agent.py are
    untouched on disk.
    """
    if not long_findings():
        return False
    if SHORT_FINDING not in ch05_agent.V0_SYSTEM:
        raise SystemExit(
            "CH14_LONG_FINDINGS is set but the sentence it replaces, "
            f"{SHORT_FINDING!r}, is not in the system prompt. Refusing "
            "to run: the arm would be identical to the shipped one and "
            "would read as a measurement.")
    ch05_agent.V0_SYSTEM = ch05_agent.V0_SYSTEM.replace(
        SHORT_FINDING, LONG_FINDING)
    return True


def draft_clause():
    """The writer's length clause for this process."""
    return LONG_DRAFT if long_draft() else SHORT_DRAFT


def arm():
    """Which of the four arms this process is running."""
    return {(False, False): "as shipped",
            (True, False): "long findings",
            (False, True): "long draft",
            (True, True): "both long"}[(long_findings(), long_draft())]


if __name__ == "__main__":
    # The guard that matters: with nothing set, the prompts are the
    # strings the book prints. Run this whenever either file changes.
    assert not long_findings() and not long_draft(), \
        "run the self-check with neither variable set"
    assert draft_clause() == SHORT_DRAFT
    assert apply_findings() is False
    assert ch05_agent.V0_SYSTEM.endswith(
        "Answer in one or two sentences and name the article you used.")
    assert arm() == "as shipped"
    os.environ["CH14_LONG_FINDINGS"] = "1"
    assert apply_findings() is True
    assert LONG_FINDING in ch05_agent.V0_SYSTEM
    assert SHORT_FINDING not in ch05_agent.V0_SYSTEM
    try:
        apply_findings()
    except SystemExit as refused:
        print("A second patch refuses, as it should:\n ", refused)
    else:                                     # pragma: no cover
        raise AssertionError("the second patch should have refused")
    print("Prompts, as this file leaves them:")
    print(" researcher:", ch05_agent.V0_SYSTEM)
    os.environ["CH14_LONG_DRAFT"] = "1"
    print(" writer:    ", draft_clause().strip())
    print(" arm:       ", arm())

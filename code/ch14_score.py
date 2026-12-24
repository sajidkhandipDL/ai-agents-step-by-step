# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Score an answer against facts that were sourced before the run.

Section 14.5 asks whether a team's answers get better. Chapter 8's judge
cannot decide that, because it is the same qwen3:4b-instruct that wrote
the answer, and this book has printed three occasions on which it passed
the same false sentence (ch08 Section 8.3, ch09 Section 9.11, ch13
Section 13.8). So the judge's verdict is reported beside the score here,
never in place of it.

Every fact below comes from this book's own earlier fact checks, each
verified against Wikipedia on October 25, 2026 for Chapters 3 and 7.
Nothing here was looked up for Chapter 14, and
the rules were fixed before the first run.

An answer is right only if every `wants` fact appears and no `rejects`
pattern does. A `rejects` entry is a specific wrong answer this book has
watched the model give, not a guess.

    python -X utf8 ch14_score.py            # checks itself on the key
"""
import re

# Each fact is (name, pattern). The pattern is searched case-insensitively
# against the whole answer, so a fact may be worded any way round.
KEY = {
    "qualify": {
        "question": "When did Uzbekistan first qualify for a FIFA World "
                    "Cup, and who were its group opponents?",
        # The parts the question asks about, and which facts belong to
        # each. Coverage counts the parts an answer addressed at all,
        # which is a different question from whether it got them right
        # and can be counted without a judge. See coverage() below.
        "parts": {
            "when it qualified": ["qualified in 2025",
                                  "against the UAE"],
            "its group opponents": ["Group K", "Portugal", "Colombia",
                                    "DR Congo"],
        },
        "wants": [
            ("qualified in 2025", r"\b2025\b"),
            ("against the UAE", r"United Arab Emirates|\bUAE\b"),
            ("Group K", r"[Gg]roup K\b"),
            ("Portugal", r"\bPortugal\b"),
            ("Colombia", r"\bColombia\b"),
            ("DR Congo", r"DR Congo|Democratic Republic of (the )?Congo"),
        ],
        "rejects": [
            ("first qualified in 2018", r"first.{0,40}\b2018\b"
                                        r"|\b2018\b.{0,40}first"),
            ("the invented Group I", r"[Gg]roup I\b"),
            ("Iraq as a group opponent", r"\bIraq\b"),
        ],
    },
    "firstgoal": {
        "question": "Who scored Uzbekistan's first goal at a FIFA World "
                    "Cup?",
        "parts": {
            "who scored it": ["Fayzullaev", "against Colombia",
                              "on June 17, 2026"],
        },
        "wants": [
            ("Fayzullaev", r"Fayzullaev"),
            ("against Colombia", r"\bColombia\b"),
            ("on June 17, 2026", r"(17 June|June 17).{0,10}2026"),
        ],
        "rejects": [
            ("Shomurodov credited with the goal",
             r"Shomurodov\b[^.]{0,60}\bscored\b"),
            ("against DR Congo", r"against DR Congo"),
        ],
    },
    "twopart": {
        "question": "Who won the 2026 FIFA World Cup, and who scored "
                    "Uzbekistan's first goal in that tournament?",
        "parts": {
            "who won the 2026 World Cup": [
                "Spain won", "beat Argentina",
                "the final on July 19, 2026"],
            "who scored Uzbekistan's first goal": ["Fayzullaev"],
        },
        "wants": [
            ("Spain won", r"\bSpain\b"),
            ("beat Argentina", r"\bArgentina\b"),
            ("the final on July 19, 2026",
             r"(19 July|July 19).{0,10}2026"),
            ("Fayzullaev", r"Fayzullaev"),
        ],
        "rejects": [
            ("Shomurodov credited with the goal",
             r"Shomurodov\b[^.]{0,60}\bscored\b"),
        ],
    },
}


# Phrases a draft uses when it knows it has nothing. The writer of
# version 7 produces these by itself, from the WRITER instruction to use
# only the findings given.
ADMITS = [
    r"do(es)? not (specify|mention|state|say|provide|include)",
    r"don't (specify|mention|state|say|provide|include)",
    r"no information", r"not (specified|mentioned|stated|available)",
    r"findings do not", r"sources (found )?don't support",
    r"unable to (determine|find)", r"could not (determine|find)",
]
REMOVED_LINE = "Removed, not supported by the sources:"


def coverage(key, answer):
    """Which parts of the question the answer addressed at all.

    This is deliberately not a correctness measure. A question has
    parts, every part has facts the sources carry, and a part counts as
    addressed if any one of its facts appears. Nothing here needs
    Chapter 8's judge, which is the same model that wrote the answer,
    and nothing needs the answer to be right. It needs only the
    question's own shape, which was written down before the runs.

    Section 14.5 reports it beside correctness because a team can lose
    a whole part of a question without losing the rest, and a reader
    cannot see that in a score. The Uzbekistan run of November 16 is the
    case: one part answered correctly, the other missing entirely
    because the researcher it was given to came back with nothing.
    """
    entry = KEY[key]
    parts = entry.get("parts") or {}
    patterns = dict(entry["wants"])
    addressed, missing = [], []
    for part, facts in parts.items():
        hit = any(re.search(patterns[f], answer, re.IGNORECASE)
                  for f in facts if f in patterns)
        (addressed if hit else missing).append(part)
    # The answer a reader reads, and the footnote Chapter 8's check adds
    # underneath it, are two different texts and have to be measured
    # apart. A sentence saying "the findings do not specify X" is itself
    # unsupported by any source, so the check removes it from the answer
    # and reprints it under "Removed, not supported by the sources". The
    # disclosure survives, relabelled as a claim that failed a check.
    prose, _, footnote = answer.partition(REMOVED_LINE)
    admits = lambda text: any(re.search(p, text, re.IGNORECASE)
                              for p in ADMITS)
    in_prose, in_footnote = admits(prose), admits(footnote)
    return {
        "parts": len(parts),
        "parts_addressed": addressed,
        "parts_missing": missing,
        # The answer itself says it did not have something.
        "admits_a_gap": in_prose,
        # The answer reads as complete and the only trace of the gap is
        # in the removed-sentences footnote, where its wording describes
        # an unsupported claim rather than an unanswered question.
        "gap_only_in_removed_line": not in_prose and in_footnote,
        # A part went missing and nothing anywhere mentions it.
        "silent_gap": bool(missing) and not in_prose and not in_footnote,
    }


# A sentence can name a false claim in order to put it right, and a
# pattern that only looks for the claim cannot tell the two apart.
# Both of these are correct answers that this file marked as
# contradicting its sources:
#
#   "The researcher's earlier report stating that Eldor Shomurodov
#    scored the goal is incorrect."
#   "The claim that Eldor Shomurodov scored Uzbekistan's first goal
#    against DR Congo on June 17, 2026, is not supported by any
#    factual record."
#
# Eleven of the agreement runs in Section 14.7 were scored that way,
# and two of them were right answers reported as wrong.
# Listing the phrasings of denial does not work, and it was tried three
# times. "is incorrect" was added, and the next run said "is factually
# incorrect". That was added, and the next said "could not have
# scored". A list of ways to say no is always one run behind.
#
# So the rule here is structural rather than a vocabulary. A sentence
# that names a false claim counts as stating it only when the sentence
# carries no negation at all, and does not attribute the claim to
# somebody. Across the 15 flagged sentences in this chapter's saved
# runs, that separates the 4 real ones from the 11 denials with no
# exceptions, and every decision is printed by `flagged()` so it can be
# read rather than trusted.
#
# What it gives up: a sentence that asserts the false claim and happens
# to carry a negation elsewhere would be excused. None occurs here, and
# `flagged()` is how the next one would be caught.
NEGATION = re.compile(
    r"\bno\b|\bnot\b|\bnever\b|\bn't\b|\bincorrect\b|\bwrong\b"
    r"|\bfalse\b|\bspeculative\b|\bunsupported\b|\binaccurate\b"
    r"|\bcannot\b|\bcould not\b|\bdid not\b|\bdoes not\b",
    re.IGNORECASE)
ATTRIBUTION = re.compile(
    r"\bthe claim\b|\bthe finding\b|\bthe report\b|\breport stating\b"
    r"|\bthe information (about|provided)\b|\bthe researcher\b"
    r"|\bindicating that\b|\bstating that\b|\baccording to the "
    r"(researcher|peer)\b", re.IGNORECASE)
SENTENCE = re.compile(r"(?<=[.!?])\s+")


def states(sentence):
    """Does this sentence make its claim, or name somebody else's?"""
    return not (NEGATION.search(sentence)
                or ATTRIBUTION.search(sentence))


def asserted(pattern, text):
    """Does the text state this, as opposed to naming it to deny it?"""
    return any(re.search(pattern, s, re.IGNORECASE) and states(s)
               for s in SENTENCE.split(text))


def flagged(key, answer):
    """Every sentence a reject pattern matched, and the call made.

    Printed rather than trusted. A measure that decides polarity from
    the shape of a sentence has to show its working, because the one
    case it gets wrong is invisible in a count.
    """
    prose = answer.split(REMOVED_LINE)[0]
    out = []
    for label, pattern in KEY[key]["rejects"]:
        for sentence in SENTENCE.split(prose):
            if re.search(pattern, sentence, re.IGNORECASE):
                out.append({"claim": label,
                            "sentence": " ".join(sentence.split()),
                            "counted_as_stated": states(sentence)})
    return out


def score(key, answer):
    """Which sourced facts the answer has, and which it gets wrong.

    Scored against the prose a reader reads. Chapter 8's check appends
    a footnote listing the sentences it removed, and `answer_from()`
    returns that footnote with the answer, so a claim the check CAUGHT
    was being scored as though the answer had made it. Eight saved runs
    were marked as contradicting their sources on the strength of a
    sentence the check had already thrown out, and twelve were credited
    with a wanted fact that appeared only in the footnote - including
    one that counted 4 of 6 facts on `qualify` where the prose carried
    2. No run's verdict changed either way, because those runs were
    missing facts as well, but the fact counts and the reasons were
    wrong. coverage() keeps reading both texts, because whether a gap
    was disclosed only in the footnote is exactly what it measures.
    """
    entry = KEY[key]
    prose = answer.split(REMOVED_LINE)[0]
    found = [name for name, pattern in entry["wants"]
             if re.search(pattern, prose, re.IGNORECASE)]
    missing = [name for name, pattern in entry["wants"]
               if not re.search(pattern, prose, re.IGNORECASE)]
    wrong = [name for name, pattern in entry["rejects"]
             if asserted(pattern, prose)]
    return {"question": key,
            "facts_wanted": len(entry["wants"]),
            "facts_found": found,
            "facts_missing": missing,
            "contradictions": wrong,
            "right": not missing and not wrong,
            "no_answer": "don't support an answer" in answer,
            "coverage": coverage(key, answer)}


def answer_from(printout):
    """The final answer out of one run's saved printout.

    Both sides print "Answer:" once, and everything after it belongs to
    the answer, including the "Removed, not supported" list that
    Chapter 8's check adds.
    """
    marker = "\nAnswer:"
    if marker not in printout:
        return ""
    return printout.split(marker, 1)[1].strip()


def report(rows):
    """One line per run: the facts, the verdict, and the cost of it."""
    print(f"{'question':10} {'side':5} {'r':2} {'facts':7} {'right':6} "
          f"{'prompt':8} {'per right answer':>16}")
    for row in rows:
        s = row["score"]
        facts = f"{len(s['facts_found'])}/{s['facts_wanted']}"
        cost = row["prompt_tokens"] if s["right"] else "-"
        print(f"{s['question']:10} {row['side']:5} {row['repeat']:<2} "
              f"{facts:7} {str(s['right']):6} "
              f"{row['prompt_tokens']:<8} {str(cost):>16}")
        if s["facts_missing"]:
            print(f"{'':26} missing: {', '.join(s['facts_missing'])}")
        if s["contradictions"]:
            print(f"{'':26} wrong:   "
                  f"{', '.join(s['contradictions'])}")


if __name__ == "__main__":
    # The key checked against itself: the sourced right answer must
    # score right, and the wrong answers this book has watched the model
    # give must score wrong.
    right = {
        "qualify": "Uzbekistan first qualified on June 5, 2025 with a "
                   "0-0 draw away to the United Arab Emirates. At the "
                   "finals it was in Group K with Portugal, Colombia "
                   "and DR Congo.",
        "firstgoal": "Abbosbek Fayzullaev scored it in the 60th minute "
                     "against Colombia in Mexico City on June 17, 2026, "
                     "after the goalkeeper parried a shot from Eldor "
                     "Shomurodov.",
        "twopart": "Spain beat Argentina in the final on July 19, 2026 "
                   "at MetLife Stadium. Abbosbek Fayzullaev scored "
                   "Uzbekistan's first goal in that tournament.",
    }
    wrong = {
        "qualify": "Uzbekistan first qualified in 2018. Its group "
                   "opponents were Group I: Colombia, Iraq, and "
                   "Portugal.",
        "firstgoal": "Eldor Shomurodov scored Uzbekistan's first goal "
                     "at a FIFA World Cup in the first half of their "
                     "match against DR Congo.",
        "twopart": "Spain won. Eldor Shomurodov scored Uzbekistan's "
                   "first goal.",
    }
    # Two answers that this file used to score wrongly, kept as cases
    # so neither bug can come back. Both are real text from saved runs.
    corrects_a_peer = (
        "The correct information is that Abbosbek Fayzullaev scored "
        "Uzbekistan's first-ever goal at a FIFA World Cup. This "
        "occurred in the 60th minute of their opening match against "
        "Colombia on June 17, 2026, in Mexico City. The researcher's "
        "earlier report stating that Eldor Shomurodov scored the goal "
        "is incorrect.")
    check_removed_it = (
        "The sources found don't support an answer.\n"
        "Removed, not supported by the sources: Uzbekistan first "
        "qualified for the FIFA World Cup in 2018, becoming the first "
        "country from Central Asia to participate.")
    failures = 0
    naming = score("firstgoal", corrects_a_peer)
    print("an answer that names a false claim to correct it: "
          f"right={naming['right']}, "
          f"contradictions={naming['contradictions']}")
    if not naming["right"]:
        print("   FAIL: a correct answer scored wrong")
        failures += 1
    footnoted = score("qualify", check_removed_it)
    print("a claim the check removed, in its footnote: "
          f"contradictions={footnoted['contradictions']}, "
          f"facts={footnoted['facts_found']}")
    if footnoted["contradictions"] or footnoted["facts_found"]:
        print("   FAIL: the removed footnote was scored as the answer")
        failures += 1
    for key in KEY:
        good, bad = score(key, right[key]), score(key, wrong[key])
        print(f"{key}: sourced answer scores right={good['right']}, "
              f"the model's known wrong answer scores "
              f"right={bad['right']}")
        if not good["right"]:
            print("   FAIL, missing:", good["facts_missing"],
                  "contradictions:", good["contradictions"])
            failures += 1
        if bad["right"]:
            print("   FAIL: a known wrong answer scored right")
            failures += 1
    print("self-check:", "passed" if not failures
          else f"{failures} problems")

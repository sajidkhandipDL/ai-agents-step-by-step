# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Does the plan still ask what the reader asked?

Section 14.7 opens on six runs of one question in which the planner
replaced "Who scored Uzbekistan's first goal at a FIFA World Cup?" with
"When did Uzbekistan first participate in a FIFA World Cup?". Every
stage after that worked correctly on the substituted question. The
researcher answered it and sent back 1,803 characters of evidence, the
writer reported truthfully that the findings did not name a scorer, and
Chapter 8's check removed both sentences as unsupported. The team then
declined, six times out of six, on a question the single agent answered
correctly six times out of six.

Nothing downstream can see that. Every agent reports success, the
output reads as finished, and no log line says the task changed. So the
check has to happen before any researcher starts, and it is small:
compare the plan's questions against the reader's question.

Two rules, and no model call:

  the question word   "who" asks for a person and "when" asks for a
                      date, so losing the question word changes what an
                      answer must contain
  the content words   a plan that drops "scored" and "goal" cannot
                      return a scorer, whatever it finds

Both are shallow. A planner could keep every word and still ask
something useless, and this file would pass it. What it catches is the
one failure this chapter measured, and it catches it in the stage where
a fix is still cheap. Section 14.7 says what it is scoped to: one
model, one planner prompt, six runs of one question.

    ..\\.venv\\Scripts\\python.exe -X utf8 ch14_referee.py
"""
import re
import sys

# Words that carry no subject matter. Kept short on purpose: a long
# list starts dropping words the question needs.
COMMON = {
    "a", "an", "and", "any", "are", "as", "at", "be", "been", "by",
    "did", "do", "does", "for", "from", "had", "has", "have", "in",
    "is", "it", "its", "of", "on", "or", "that", "the", "their",
    "them", "there", "these", "this", "to", "was", "were", "what",
    "which", "with", "would",
}
# These are not stop words here. Each one says what shape of answer is
# being asked for, so a plan that swaps one for another has changed the
# question even if every other word survives.
ASKING = {"who", "when", "where", "why", "how", "whom", "whose"}


def words(text):
    """Lower-case words, with possessives folded onto the plain noun.

    The first version kept the apostrophe, so the question's
    "Uzbekistan's" and the plan's "Uzbekistan" counted as two
    different words, and the referee reported a word missing that was
    there. It pointed the right way on the question that really had
    drifted, for the wrong reason, which is agreement worth nothing.
    """
    found = re.findall(r"[a-z0-9']+", text.lower())
    return [w[:-2] if w.endswith("'s") else w.strip("'")
            for w in found]


def asking_words(text):
    return {w for w in words(text) if w in ASKING}


def content_words(text):
    return {w for w in words(text)
            if w not in COMMON and w not in ASKING and len(w) > 2}


def review(question, plan):
    """What the plan kept of the question, and what it dropped.

    `plan` is the list of sub-questions the planner produced. The union
    of them is what the team will actually go and find out, because
    each one goes to a researcher on its own and no researcher sees the
    original question.
    """
    joined = " ".join(plan)
    asked, planned = asking_words(question), asking_words(joined)
    wanted, kept = content_words(question), content_words(joined)
    lost_asking = sorted(asked - planned)
    lost_content = sorted(wanted - kept)
    return {
        "question": question,
        "plan": list(plan),
        "asking_lost": lost_asking,
        "content_lost": lost_content,
        "content_kept": len(wanted & kept),
        "content_wanted": len(wanted),
        # Two verdicts, and no threshold to argue about.
        #
        # A dropped question word stops the run. "Who" asks for a
        # person and "when" asks for a date, so an answer to one
        # cannot answer the other, and that is the failure Section
        # 14.7 measured.
        #
        # Dropped content words are a warning only, because a plan may
        # legitimately spell out what the question pointed at. On the
        # two-part question the planner replaced "that tournament"
        # with "the 2026 FIFA World Cup", which loses the word
        # "tournament" and loses nothing else - and the team never
        # declined on that question in six runs. The first version of
        # this file stopped that plan, which would have been a referee
        # blocking good work.
        "stop": bool(lost_asking),
        "warn": bool(lost_content) and not lost_asking,
    }


def report(found):
    """One block per plan, for a reader watching a run."""
    lines = ["Question: " + found["question"], "Plan:"]
    lines += ["  - " + q for q in found["plan"]]
    if found["stop"]:
        lines.append("  referee: STOP. The plan asks for a different "
                     "kind of answer.")
        lines.append("    question word dropped: "
                     + ", ".join(found["asking_lost"]))
        if found["content_lost"]:
            lines.append("    subject matter dropped with it: "
                         + ", ".join(found["content_lost"]))
    elif found["warn"]:
        lines.append("  referee: check this one. The question word "
                     "survives and these words do not: "
                     + ", ".join(found["content_lost"]))
        lines.append("    a plan may spell out what the question "
                     "pointed at, so work may start.")
    else:
        lines.append("  referee: the plan keeps the question word and "
                     "all " + str(found["content_wanted"])
                     + " content words. Work may start.")
    lines.append(f"    kept {found['content_kept']} of "
                 f"{found['content_wanted']} content words")
    return "\n".join(lines)


# The three plans below are not invented for the example. Each one is
# what ch14_agent.py's planner produced, read out of the saved
# printouts of November 16 in code/outputs/ch14/.
RECORDED = [
    # firstgoal, all six team runs, cold and warm: identical.
    ("Who scored Uzbekistan's first goal at a FIFA World Cup?",
     ["When did Uzbekistan first participate in a FIFA World Cup?"]),
    # twopart, all six: both halves survive, and the team never
    # declined on this question.
    ("Who won the 2026 FIFA World Cup, and who scored Uzbekistan's "
     "first goal in that tournament?",
     ["Who won the 2026 FIFA World Cup?",
      "Who scored Uzbekistan's first goal in the 2026 FIFA World Cup?"]),
    # qualify, the three cold runs.
    ("When did Uzbekistan first qualify for a FIFA World Cup, and who "
     "were its group opponents?",
     ["When did Uzbekistan first qualify for a FIFA World Cup?",
      "What was the group stage format for Uzbekistan's first World "
      "Cup qualification?",
      "Who were Uzbekistan's group opponents in their first FIFA World "
      "Cup tournament?"]),
]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for question, plan in RECORDED:
        print(report(review(question, plan)))
        print()

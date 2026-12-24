# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Trigger, agent, action, report, over a mailbox (Section 17.5).

    py -X utf8 ch17_inbox_agent.py            # decides and prepares
    py -X utf8 ch17_inbox_agent.py --approve  # also sends the replies

With no --approve nothing leaves: every reply is written into the run's
record as `prepared` and the mailbox is left alone. That is the same
switch the YouTube upload stops at in Section 17.8, and it is the first
thing to build, not the last.

Four guards stand between the model and the outbox. Each one is here
because an automation that answers mail can do damage no single run
would show:

1. An allowlist. A reply only goes to a domain this file names.
2. Answer once. A message-id that has been answered is never answered
   again, and the record is written before the reply is sent.
3. No machine-to-machine loops. Anything carrying `Auto-Submitted`,
   `List-Id` or `Precedence: bulk` is filed, never answered.
4. A cap. At most three replies a run, whatever the mailbox holds.
"""
import argparse
import json
import os

import ch17_decide
import ch17_mail
from ch17_runner import Busy, automation

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "outputs", "ch17", "state", "answered.json")
ALLOWED = ("club.test", "school.test", "fergana-news.test")
ANSWER = "render"
CAP = 3
TEMPLATE = ("Hello,\n\n%s\n\n-- \nStudio mailbox, answered by a program "
            "on %s.\nA person reads this mailbox every morning.\n")
FALLBACK = ("Your pictures and captions are queued for rendering. The "
            "video will come back to this address when it is done.")


def answered():
    if not os.path.exists(STATE):
        return {}
    with open(STATE, encoding="utf-8") as f:
        return json.load(f)


def remember(message_id, status, subject):
    """The automation's memory, written before the send and after it.

    `sending` goes in first. If the program dies between the write and
    the send, the next run sees `sending`, leaves the message alone,
    and a person can see which one to check. Writing only afterwards
    would answer that message again on every run until it succeeded.
    """
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    seen = answered()
    seen[message_id] = {"status": status, "subject": subject}
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(seen, f, indent=1)


def machine_mail(message):
    for header in ("Auto-Submitted", "List-Id", "List-Unsubscribe"):
        if message.get(header):
            return header
    if (message.get("Precedence") or "").lower() in ("bulk", "list",
                                                     "junk"):
        return "Precedence"
    return None


def sender_domain(message):
    address = (message.get("From") or "").strip()
    return address.rsplit("@", 1)[-1].strip(">").lower()


def main(approve, limit, settings):
    with automation("inbox", approve=approve) as run:
        with run.stage("read"):
            waiting = ch17_mail.unread(settings, limit=limit)
            run.event("read", messages=len(waiting))
        trays, replies, filed = {}, 0, []
        seen = answered()
        for uid, message in waiting:
            subject = message.get("Subject") or ""
            sender = (message.get("From") or "").strip()
            message_id = message.get("Message-Id")
            text = ch17_mail.body_text(message)
            with run.stage("decide"):
                said, usage = ch17_decide.label(subject, sender, text)
                tray = ch17_decide.to_label(said) or "other"
            trays[tray] = trays.get(tray, 0) + 1
            run.event("labelled", uid=uid, subject=subject[:60],
                      tray=tray, said=said[:40],
                      seconds=usage["wall_seconds"])
            reason = None
            if tray != ANSWER:
                reason = "tray %s is filed, not answered" % tray
            elif not message_id:
                # The answer-once record is keyed on Message-Id. The
                # first version fell back to the IMAP number, which
                # the server hands out per mailbox and may hand out
                # again, so a message with no id could be answered
                # twice or silence a different one. Nothing is sent
                # to a message this program cannot remember.
                reason = "no Message-Id to remember it by"
            elif machine_mail(message):
                reason = "machine mail: %s" % machine_mail(message)
            elif sender_domain(message) not in ALLOWED:
                reason = "domain %s not allowed" % sender_domain(message)
            elif message_id in seen:
                reason = "already %s" % seen[message_id]["status"]
            elif replies >= CAP:
                reason = "cap of %d replies reached" % CAP
            if reason:
                filed.append((uid, subject, tray, reason))
                run.event("filed", uid=uid, tray=tray, why=reason)
                continue
            with run.stage("draft"):
                body, problems, usage = ch17_decide.draft_reply(
                    subject, sender, text)
            if problems:
                run.event("draft_rejected", uid=uid, why=problems,
                          draft=body[:120])
                body = FALLBACK
            run.event("drafted", uid=uid, words=len(body.split()),
                      seconds=usage["wall_seconds"], rejected=problems)
            if approve:
                remember(message_id, "sending", subject)
            with run.stage("send"):
                run.act("reply to %s" % sender,
                        lambda s=sender, b=body, sub=subject,
                        mid=message_id: ch17_mail.send(
                            settings, s, "Re: " + sub,
                            TEMPLATE % (b, settings["address"]),
                            in_reply_to=mid),
                        to=sender, words=len(body.split()))
            if approve:
                remember(message_id, "sent", subject)
            replies += 1
        if approve and waiting:
            with run.stage("mark_read"):
                ch17_mail.mark_read(settings, [u for u, _ in waiting])
        # "replied" only when something really went out. The first
        # version printed the same word either way, so a prepare-only
        # run reported "replied 3" over a line saying it had sent
        # nothing, which is the kind of report a reader believes.
        did = "replied" if approve else "prepared"
        lines = ["read %d, %s %d, filed %d"
                 % (len(waiting), did, replies, len(filed)),
                 "trays " + ", ".join("%s %d" % kv
                                      for kv in sorted(trays.items()))]
        lines += ["  filed: %s (%s)" % (s[:40], why)
                  for _, s, _, why in filed]
        text = run.report(lines)
        print(text)
        return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--approve", action="store_true")
    ap.add_argument("--limit", type=int, default=20)
    args = ap.parse_args()
    try:
        main(args.approve, args.limit, ch17_mail.LOCAL)
    except Busy as clash:
        print("not starting: %s" % clash)
        raise SystemExit(75)

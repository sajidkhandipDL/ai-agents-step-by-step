# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Print what is in one of the local mailboxes.

    py -X utf8 ch17_show_mailbox.py agent
    py -X utf8 ch17_show_mailbox.py lola --full

Reading a mailbox from the command line is how you check an
automation did what its report says it did, and it is the one habit
that stops a report being believed on its own.
"""
import argparse
import email
import imaplib

import ch17_mail

HEADERS = ("From", "To", "Subject", "Date", "Message-Id",
           "In-Reply-To", "Auto-Submitted")


def show(login, full=False, settings=None):
    settings = settings or ch17_mail.LOCAL
    box = imaplib.IMAP4(settings["imap_host"], settings["imap_port"])
    try:
        box.login(login, ch17_mail.password(settings))
        box.select("INBOX")
        kind, data = box.search(None, "ALL")
        uids = data[0].split()
        print("%s@: %d message(s)" % (login, len(uids)))
        for uid in uids:
            kind, parts = box.fetch(uid, "(BODY.PEEK[])")
            note = email.message_from_bytes(parts[0][1])
            if not full:
                print("  %-3s %-26s %s"
                      % (uid.decode(), (note.get("From") or "")[:26],
                         (note.get("Subject") or "")[:44]))
                continue
            print("-" * 68)
            for name in HEADERS:
                if note.get(name):
                    print("%-16s %s" % (name + ":", note.get(name)))
            print("")
            print(ch17_mail.body_text(note).rstrip())
    finally:
        box.logout()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("login")
    ap.add_argument("--full", action="store_true")
    args = ap.parse_args()
    show(args.login, args.full)

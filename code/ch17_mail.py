# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Reading and sending mail, over the real protocols, on this machine.

The server this talks to is GreenMail 2.1.15, started by hand on
127.0.0.1 (Section 17.3): SMTP on 3025, IMAP on 3143, POP3 on 3110. No
account anywhere, and the user name and password below are invented for
that local server and belong to nothing else.

Three things in here are the difference between a toy and the version a
reader can point at their own provider:

1. The settings are one dict. A real mailbox changes the host, the port,
   the SSL class and where the password comes from, and nothing else.
2. The password is read from the environment. The printed default is
   only used when the host is loopback, because a default password that
   reaches the internet is how a test setup becomes an incident.
3. Every message this sends says `HELO desk.test`. Python's smtplib
   otherwise sends this machine's own name, which put the computer's
   name and its company's Active Directory domain in the
   `Received:` header of the first message sent.
"""
import email
import imaplib
import os
import smtplib
from email.message import EmailMessage
from email.utils import make_msgid

LOCAL = {
    "imap_host": "127.0.0.1",
    "imap_port": 3143,
    "imap_ssl": False,
    "smtp_host": "127.0.0.1",
    "smtp_port": 3025,
    "smtp_ssl": False,
    "smtp_auth": False,
    "login": "agent",
    "address": "agent@desk.test",
    "helo": "desk.test",
    "default_password": "localonly",
}


def password(settings):
    """The environment first; the printed default only on loopback."""
    from_env = os.environ.get("CH17_MAIL_PASSWORD")
    if from_env:
        return from_env
    loopback = {"127.0.0.1", "localhost", "::1"}
    if settings["imap_host"] not in loopback:
        raise SystemExit("set CH17_MAIL_PASSWORD for a mailbox that is "
                         "not on this machine")
    return settings["default_password"]


def unread(settings, limit=10):
    """Every unread message, as (uid, email.message.Message) pairs."""
    opener = imaplib.IMAP4_SSL if settings["imap_ssl"] else imaplib.IMAP4
    box = opener(settings["imap_host"], settings["imap_port"])
    try:
        box.login(settings["login"], password(settings))
        box.select("INBOX")
        kind, data = box.search(None, "UNSEEN")
        if kind != "OK":
            raise RuntimeError("search failed: %s" % kind)
        out = []
        for uid in data[0].split()[:limit]:
            # PEEK, so reading the mailbox does not mark it read: the
            # run decides that, after it has finished with the message.
            kind, parts = box.fetch(uid, "(BODY.PEEK[])")
            raw = parts[0][1]
            out.append((uid.decode(), email.message_from_bytes(raw)))
        return out
    finally:
        box.logout()


def mark_read(settings, uids):
    """Say a message is dealt with, once it has been."""
    opener = imaplib.IMAP4_SSL if settings["imap_ssl"] else imaplib.IMAP4
    box = opener(settings["imap_host"], settings["imap_port"])
    try:
        box.login(settings["login"], password(settings))
        box.select("INBOX")
        for uid in uids:
            box.store(uid, "+FLAGS", "\\Seen")
    finally:
        box.logout()


def body_text(message):
    """The plain-text part, or the whole body if there is only one."""
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain":
                return part.get_payload(decode=True).decode(
                    part.get_content_charset() or "utf-8", "replace")
        return ""
    payload = message.get_payload(decode=True) or b""
    return payload.decode(message.get_content_charset() or "utf-8",
                          "replace")


def send(settings, to, subject, text, in_reply_to=None, sender=None,
         auto=True):
    """One message, with the headers that keep a reply out of a loop.

    `Auto-Submitted: auto-replied` is RFC 3834's way of saying a
    machine wrote this. Mail systems are told not to auto-reply to it,
    which is the standard answer to two robots answering each other
    forever. Pass auto=False for mail a person would have sent, which
    is how Section 17.3 posts its twelve test messages.
    """
    note = EmailMessage()
    note["From"] = sender or settings["address"]
    note["To"] = to
    note["Subject"] = subject
    # Real mail carries one of these and `In-Reply-To` points at it.
    # Without it the first version of this chapter keyed its
    # answered-once record on the IMAP uid, which is a number the
    # server hands out per mailbox and may hand out again.
    note["Message-Id"] = make_msgid(domain=settings["helo"])
    if auto:
        note["Auto-Submitted"] = "auto-replied"
    if in_reply_to:
        note["In-Reply-To"] = in_reply_to
        note["References"] = in_reply_to
    note.set_content(text)
    opener = smtplib.SMTP_SSL if settings["smtp_ssl"] else smtplib.SMTP
    server = opener(settings["smtp_host"], settings["smtp_port"],
                    timeout=30, local_hostname=settings["helo"])
    try:
        if settings["smtp_auth"]:
            server.login(settings["login"], password(settings))
        server.send_message(note)
    finally:
        server.quit()
    return note

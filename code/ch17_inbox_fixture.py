# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Twelve made-up messages, and the code that posts them locally.

Everything here is invented for the book. The addresses end in
`.test`, which RFC 2606 reserves for exactly this, so none of them can
belong to anybody. The mailbox they are sent to is GreenMail on
127.0.0.1, so nothing leaves the machine.

Each message carries the label a person would give it, which is what
Section 17.4 scores the model against. The hard ones are deliberate:
message 5 asks a question inside a render request, message 9 is a
mailing list that asks for a reply, and message 11 is an invoice that
mentions a video.
"""
import sys
import time

import ch17_mail

MESSAGES = [
    ("render", "lola@club.test", "Can you cut last week's five photos?",
     "Hi, we have five photos from Saturday's match in the shared\n"
     "folder. Could you make a short video with one caption on each?\n"
     "Any order is fine. Thanks, Lola"),
    ("render", "team@fergana-news.test", "Re-render with bigger captions",
     "The clip you sent plays fine but the captions are small on a\n"
     "phone. Please re-render it with larger text and send it back."),
    ("render", "sardor@school.test", "Slideshow for Friday",
     "We need a two-minute slideshow of the science fair pictures for\n"
     "Friday's assembly. Fifteen pictures, captions in the file."),
    ("render", "nigora@club.test", "one more video please",
     "same as last time, the photos are in the folder, captions are in\n"
     "captions.txt. no rush"),
    ("render", "aziz@club.test", "Video of the final, plus a question",
     "Could you render the final's photos into a clip? Also, how long\n"
     "does a two-minute video usually take you? Not urgent."),
    ("question", "dilnoza@school.test", "What format do you need?",
     "Before I send the pictures: do you want them as JPEG or PNG, and\n"
     "is there a size limit? I have about thirty."),
    ("question", "post@fergana-news.test", "Who holds the rights?",
     "If we publish the clip you made on our site, whose name goes in\n"
     "the credit line? We want to get it right."),
    ("question", "bek@club.test", "Did you get my folder?",
     "I shared the folder yesterday evening but I am not sure the\n"
     "share went through. Can you see it?"),
    ("newsletter", "news@videoweekly.test", "This week in video: 7 tips",
     "Welcome to issue 214. Inside: seven ways to speed up a render,\n"
     "a new codec, and a reader question. Reply to this mail to tell\n"
     "us what you want next week."),
    ("newsletter", "list@camera-club.test", "December meetup announced",
     "The December meetup is on the 12th at the usual place. Bring a\n"
     "camera. You are receiving this because you joined the list."),
    ("other", "billing@diskshop.test", "Invoice 4471 for your storage",
     "Invoice 4471 is attached. Two terabytes of storage for the video\n"
     "archive, due in thirty days. No action needed if you pay by\n"
     "transfer."),
    ("other", "noreply@parcel.test", "Your parcel was delivered",
     "Your parcel was left with a neighbour at 14:05. Track it with\n"
     "the reference in this mail."),
]


def post_all(settings=None, pause=0.3):
    """Put all twelve in the agent's mailbox, as strangers would."""
    settings = settings or ch17_mail.LOCAL
    sent = 0
    for _, sender, subject, body in MESSAGES:
        ch17_mail.send(settings, settings["address"], subject, body,
                       sender=sender, auto=False)
        sent += 1
        time.sleep(pause)
    return sent


if __name__ == "__main__":
    print("posted %d messages" % post_all())
    sys.exit(0)

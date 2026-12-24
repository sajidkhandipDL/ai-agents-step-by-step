# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Mailbox to video to a prepared upload, and a report by mail.

    py -X utf8 ch17_pipeline.py <folder> [--approve]

The whole chapter in one run, and the one Section 17.6 schedules for
an hour when nobody is at the keyboard:

    trigger  a clock, or a folder that changed
    agent    reads the mailbox, labels what is waiting, picks the
             oldest render request and writes the captions into
             sentences it can put in a report
    action   renders the video with ffmpeg, then builds the YouTube
             upload request and stops at the token
    report   mails the owner what happened, including what it did
             not do and why

Nothing irreversible happens without --approve: no mail is sent, no
mailbox flag is changed. The render happens either way, because a
render writes one file in a folder of its own and can be done again.
"""
import argparse
import json
import os

import ch17_decide
import ch17_mail
import ch17_render
import ch17_upload_request
from ch17_runner import Busy, automation

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs", "ch17")
OWNER = "reader@desk.test"


def oldest_render_request(run, settings, limit=20):
    """The first message the model puts in the render tray."""
    waiting = ch17_mail.unread(settings, limit=limit)
    run.event("read", messages=len(waiting))
    for uid, message in waiting:
        subject = message.get("Subject") or ""
        sender = (message.get("From") or "").strip()
        text = ch17_mail.body_text(message)
        said, usage = ch17_decide.label(subject, sender, text)
        tray = ch17_decide.to_label(said) or "other"
        run.event("labelled", uid=uid, tray=tray,
                  subject=subject[:60], seconds=usage["wall_seconds"])
        if tray == "render":
            return {"uid": uid, "subject": subject, "from": sender,
                    "text": text,
                    "message_id": message.get("Message-Id") or ""}
    return None


def main(folder, approve, settings):
    with automation("pipeline", approve=approve) as run:
        with run.stage("read_mail"):
            job = oldest_render_request(run, settings)
        if job is None:
            text = run.report(["no render request waiting"])
            print(text)
            return text
        with run.stage("render"):
            video = os.path.join(folder, "pipeline.mp4")
            if os.path.exists(video):
                os.remove(video)
            facts = ch17_render.render(folder, video, seconds=2,
                                       log=run.event)
        with run.stage("prepare_upload"):
            title = "Studio render: %s" % job["subject"][:60]
            prepared = ch17_upload_request.request_for(
                video, title,
                "Rendered from %d pictures and a caption file on this "
                "machine." % facts["pictures"],
                ["slideshow", "automation"])
            # the run id is in the name, so two runs cannot collide and
            # neither has to be guarded by an exists check: 'x' is the
            # guard, and a guard that skips silently is not one
            where = os.path.join(OUT, "pipeline_upload_request_%s.json"
                                 % run.id)
            with open(where, "x", encoding="ascii") as f:
                json.dump(prepared, f, indent=1)
            run.event("upload_prepared", bytes=prepared["file_bytes"],
                      url=prepared["url"], sent=False)
        lines = [
            "A render request from %s came in: %s"
            % (job["from"], job["subject"]),
            "",
            "Rendered %d pictures into %s: %.1f seconds, %d frames, "
            "%s, %d bytes." % (facts["pictures"],
                               os.path.basename(video),
                               facts["duration"], facts["frames"],
                               facts["size"], facts["bytes"]),
            "ffmpeg took %.2f s over %d segments and %.2f s to join "
            "them." % (sum(facts["segment_seconds"]),
                       facts["pictures"], facts["join_seconds"]),
            "",
            "The upload request is built and NOT sent. It is a POST "
            "to",
            "  " + prepared["url"],
            "with %d bytes of video behind it, and it is missing one "
            "line:" % prepared["file_bytes"],
            "  Authorization: Bearer <token>",
            "Supplying that line means signing in, so it is yours to "
            "do. The whole request is saved as "
            "%s." % os.path.basename(where),
        ]
        with run.stage("report"):
            run.act("mail the report to %s" % OWNER,
                    lambda: ch17_mail.send(
                        settings, OWNER,
                        "Overnight run: 1 video ready, 1 upload "
                        "waiting for you", "\n".join(lines)),
                    to=OWNER, lines=len(lines))
            # Last, and only when the report really went: a request
            # marked read before the report is a request nobody hears
            # about again. The first version of this file marked
            # nothing at all, so it picked the same request every
            # run, which a scheduler turns into a video an hour.
            run.act("mark %s read" % job["uid"],
                    lambda: ch17_mail.mark_read(settings, [job["uid"]]),
                    uid=job["uid"])
        text = run.report(lines)
        print(text)
        run.write_once(os.path.join(OUT, "pipeline_report_%s.txt"
                                    % run.id), text)
        return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--approve", action="store_true")
    args = ap.parse_args()
    try:
        main(args.folder, args.approve, ch17_mail.LOCAL)
    except Busy as clash:
        print("not starting: %s" % clash)
        raise SystemExit(75)

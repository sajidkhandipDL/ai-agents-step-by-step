# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The YouTube upload, built in full and handed to a person.

    py -X utf8 ch17_upload_request.py <video.mp4> <title>

This builds the real request that starts a resumable upload to the
YouTube Data API v3 and prints every byte of it except one line. It
does not send it, and there is no code path in this file that could:
the standing rule for this book is that no session signs in or enters
a token, and the design that rule forces is the one Chapter 1's
autonomy ladder argues for anyway. The agent gets the irreversible
step ready; a person looks at it and runs it.

Everything here comes from Google's own pages, read on November 20,
2026, and Section 17.8 gives the dates:

- the endpoint, the two X-Upload headers and the 308 Resume
  Incomplete status, from the resumable upload guide
- the parts, the body fields and the three privacy values, from the
  videos.insert reference and the video resource
- the quota: a call costs 1 unit from a bucket of 100 uploads a day,
  which replaced the 1,600-unit figure every older tutorial prints
"""
import argparse
import json
import os
import sys

ENDPOINT = ("https://www.googleapis.com/upload/youtube/v3/videos"
            "?uploadType=resumable&part=snippet,status")
SCOPE = "https://www.googleapis.com/auth/youtube.upload"
PRIVACY = ("private", "public", "unlisted")


def body(title, description, tags, category="22", privacy="private"):
    if privacy not in PRIVACY:
        raise SystemExit("privacyStatus must be one of %s"
                         % ", ".join(PRIVACY))
    return {"snippet": {"title": title, "description": description,
                        "tags": tags, "categoryId": category},
            "status": {"privacyStatus": privacy,
                       "selfDeclaredMadeForKids": False}}


def request_for(path, title, description, tags, privacy="private"):
    size = os.path.getsize(path)
    payload = json.dumps(body(title, description, tags,
                              privacy=privacy), indent=1)
    headers = {
        "Authorization": "Bearer <A TOKEN FOR %s GOES HERE>" % SCOPE,
        "Content-Type": "application/json; charset=UTF-8",
        "Content-Length": str(len(payload.encode("utf-8"))),
        "X-Upload-Content-Length": str(size),
        "X-Upload-Content-Type": "video/mp4"}
    return {"method": "POST", "url": ENDPOINT, "headers": headers,
            "body": payload, "file": os.path.abspath(path),
            "file_bytes": size}


def as_text(prepared):
    lines = ["%s %s" % (prepared["method"], prepared["url"])]
    for name, value in prepared["headers"].items():
        lines.append("%s: %s" % (name, value))
    lines.append("")
    lines.append(prepared["body"])
    return "\n".join(lines)


def next_steps(prepared):
    """What happens after the request this file stops at."""
    return [
        "1. The reply is 200 with a Location: header. That URL is the "
        "upload session, and it is the only thing the next step needs.",
        "2. PUT the %d bytes of %s to that URL, with Content-Length "
        "set to the same number and Content-Type video/mp4."
        % (prepared["file_bytes"], os.path.basename(prepared["file"])),
        "3. A 200 or 201 carries the video resource. A 308 Resume "
        "Incomplete means carry on: ask with Content-Range "
        "bytes */%d to find out how far it got."
        % prepared["file_bytes"],
        "4. One upload costs 1 unit of a 100-a-day bucket, so this "
        "automation can run a hundred times before midnight Pacific.",
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("title")
    ap.add_argument("--description", default="Made by a program that "
                    "reads a folder of pictures and a caption file.")
    ap.add_argument("--tags", default="slideshow,automation")
    ap.add_argument("--privacy", default="private")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    prepared = request_for(args.video, args.title, args.description,
                           args.tags.split(","), args.privacy)
    text = as_text(prepared)
    print(text)
    print("")
    for line in next_steps(prepared):
        print(line)
    print("")
    print("NOT SENT. One line is missing and this program cannot "
          "supply it:")
    print("  Authorization: Bearer <token>")
    print("A token for %s is got by signing in, which is a person's "
          "job." % SCOPE)
    if args.out:
        with open(args.out, "x", encoding="ascii") as f:
            json.dump(prepared, f, indent=1)
        print("written to %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

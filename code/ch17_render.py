# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Pictures and captions in, one video out, checked afterwards.

    py -X utf8 ch17_render.py <folder> <out.mp4> [--seconds 2]
                              [--fontsize 48]

The folder holds `slide-001.png`, `slide-002.png` and so on, and a
`captions.txt` with one line per picture. Each picture becomes a
segment of its own with its caption burned in, and the segments are
joined with the concat demuxer.

Four things in here are the difference between a command that works
and one an unattended run can trust, and every one of them was
measured on ffmpeg 9.0.2 on November 20, 2026:

1. `-y`, and `stdin` closed. Without `-y`, ffmpeg meets an existing
   output and asks whether to overwrite. An automation has no console
   to answer from, so with a console attached it waits for ever and
   with `stdin=DEVNULL` it prints `File ... already exists. Exiting.`
   and returns 0, having written nothing. Both endings are worse than
   an error, and the second one looks like success.
2. The artifact is checked with ffprobe afterwards, not the exit code.
3. The font is checked before ffmpeg starts. A font path drawtext
   cannot read sends this build to fontconfig, which has no config
   file on Windows and takes the process down with 0xC0000005.
4. `-fps_mode vfr`, not `-vsync vfr`. The option was removed in
   ffmpeg 9, and FFmpeg's own slideshow wiki page still prints it.
"""
import argparse
import json
import os
import subprocess
import time

FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"
FONT = r"C:\Windows\Fonts\arialbd.ttf"


def drawtext_font(path=FONT):
    """The one spelling of a Windows font path that drawtext reads.

    Forward slashes, the whole value in single quotes, and the drive
    colon escaped once, because the filtergraph parser eats a level of
    escaping before the filter's own parser sees it.
    """
    if not os.path.isfile(path):
        raise SystemExit("no font at %s" % path)
    return "'%s'" % path.replace("\\", "/").replace(":", r"\:")


def captions(folder):
    path = os.path.join(folder, "captions.txt")
    with open(path, encoding="utf-8-sig") as f:
        return [line.strip() for line in f if line.strip()]


def pictures(folder):
    return sorted(f for f in os.listdir(folder)
                  if f.startswith("slide-") and f.endswith(".png"))


def escape_text(line):
    """drawtext's own escaping: a colon and a quote end the value."""
    return (line.replace("\\", r"\\").replace(":", r"\:")
            .replace("'", r"\'").replace("%", r"\%"))


def segment(folder, picture, caption, seconds, fontsize, where):
    """One still, one caption, one short mp4."""
    text = ("drawtext=text='%s':fontfile=%s:fontsize=%d:fontcolor=white"
            ":box=1:boxcolor=black@0.55:boxborderw=18:x=(w-text_w)/2"
            ":y=h-text_h-70" % (escape_text(caption), drawtext_font(),
                                fontsize))
    command = [FFMPEG, "-y", "-loop", "1", "-t", str(seconds),
               "-i", os.path.join(folder, picture),
               "-vf", text + ",scale=trunc(iw/2)*2:trunc(ih/2)*2",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
               "-crf", "22", "-preset", "veryfast", where]
    done = subprocess.run(command, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL)
    return command, done


def join(folder, parts, out):
    """The concat demuxer over video files, each its own length.

    The widely copied rule that the last entry must be listed twice
    belongs to the other form of this file, where stills are given
    `duration` directives and each duration says where the next entry
    starts, leaving the final still unbounded. These entries are mp4
    segments that carry their own length, so repeating the last one
    simply plays it twice: the first run here came out 12.0 seconds
    for five two-second pictures, saved in
    `outputs/ch17/history/render_last_part_twice.txt`.
    """
    list_path = os.path.join(folder, "join.txt")
    with open(list_path, "w", encoding="ascii") as f:
        for part in parts:
            f.write("file '%s'\n" % os.path.basename(part))
    command = [FFMPEG, "-y", "-f", "concat", "-safe", "1",
               "-i", list_path, "-fps_mode", "vfr", "-c", "copy",
               "-movflags", "+faststart", out]
    done = subprocess.run(command, capture_output=True, text=True,
                          cwd=folder, stdin=subprocess.DEVNULL)
    return command, done


def probe(path):
    """What is actually in the file, from ffprobe rather than hope."""
    if not os.path.exists(path):
        return {"error": "no file at %s" % path}
    command = [FFPROBE, "-v", "error", "-show_entries",
               "format=duration,size:stream=width,height,nb_frames,"
               "codec_name,pix_fmt", "-of", "json", path]
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode != 0:
        return {"error": done.stderr.strip()[:200]}
    return json.loads(done.stdout)


def render(folder, out, seconds=2, fontsize=48, log=None):
    lines = captions(folder)
    stills = pictures(folder)
    if len(lines) != len(stills):
        raise SystemExit("%d pictures and %d captions"
                         % (len(stills), len(lines)))
    parts, timings = [], []
    for number, (picture, caption) in enumerate(zip(stills, lines), 1):
        where = os.path.join(folder, "part-%03d.mp4" % number)
        t0 = time.time()
        command, done = segment(folder, picture, caption, seconds,
                                fontsize, where)
        took = round(time.time() - t0, 2)
        if done.returncode != 0 or not os.path.exists(where):
            raise SystemExit("segment %d failed: %s"
                             % (number, done.stderr[-400:]))
        parts.append(where)
        timings.append(took)
        if log:
            log("segment", picture=picture, seconds=took,
                bytes=os.path.getsize(where))
    t0 = time.time()
    command, done = join(folder, parts, out)
    joined = round(time.time() - t0, 2)
    facts = probe(out)
    if "error" in facts:
        raise SystemExit("join wrote nothing usable: %s (ffmpeg said "
                         "%s, exit %d)" % (facts["error"],
                                           done.stderr[-300:],
                                           done.returncode))
    stream = facts["streams"][0]
    report = {"pictures": len(stills), "seconds_each": seconds,
              "fontsize": fontsize,
              "segment_seconds": timings,
              "join_seconds": joined,
              "duration": float(facts["format"]["duration"]),
              "bytes": int(facts["format"]["size"]),
              "frames": int(stream.get("nb_frames", 0)),
              "size": "%dx%d" % (stream["width"], stream["height"]),
              "codec": stream["codec_name"],
              "pix_fmt": stream["pix_fmt"],
              "join_command": " ".join(command)}
    if log:
        log("rendered", **{k: v for k, v in report.items()
                           if k != "join_command"})
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=2)
    ap.add_argument("--fontsize", type=int, default=48)
    args = ap.parse_args()
    outcome = render(args.folder, args.out, args.seconds, args.fontsize)
    for key in sorted(outcome):
        print("%-16s %s" % (key, outcome[key]))

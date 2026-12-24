# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Audio in, text out, a decision, and a report - all on this PC.

    py -X utf8 ch17_transcribe.py <folder>

The same four parts as every other automation in this chapter, with a
folder of audio as the trigger instead of a mailbox. Nothing here
needs an account or a network: ffmpeg 9.0.2 is built with
`--enable-whisper`, so the transcription is a filter in the same
program that renders the video, and the model it loads is one file on
disk.

The audio in `code/outputs/ch17/` was spoken by Windows' own
`System.Speech.Synthesis.SpeechSynthesizer` from a sentence written
here, which is what makes this measurable: the words that went in are
known, so the words that come out can be counted against them. A
transcript with nothing to compare it with is not a measurement.
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import time

import ch17_decide

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.expanduser(r"~\ch17\whisper\ggml-tiny.en.bin")


def transcribe(wav, model=MODEL, out_srt=None):
    """ffmpeg's whisper filter, writing subtitles beside the audio."""
    if not os.path.isfile(model):
        raise SystemExit("no whisper model at %s" % model)
    folder = os.path.dirname(os.path.abspath(wav))
    srt = out_srt or os.path.splitext(os.path.basename(wav))[0] + ".srt"
    chain = ("whisper=model=%s:language=en:format=srt:destination=%s"
             ":queue=3" % (os.path.basename(model), srt))
    t0 = time.time()
    done = subprocess.run(
        ["ffmpeg", "-hide_banner", "-y", "-i", os.path.basename(wav),
         "-af", chain, "-f", "null", "-"],
        capture_output=True, text=True, cwd=folder)
    seconds = round(time.time() - t0, 2)
    path = os.path.join(folder, srt)
    if not os.path.exists(path):
        raise SystemExit("no transcript written: %s"
                         % done.stderr[-400:])
    with open(path, encoding="utf-8") as f:
        return f.read(), seconds, path


def seconds_of_audio(wav):
    """How long the recording is, from ffprobe.

    Needed because a claim that a transcript ran faster than real time
    means nothing unless the saved run records
    how long the audio was. A ratio needs both of its numbers.
    """
    done = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", wav],
        capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try:
        return round(float(done.stdout.strip()), 2)
    except ValueError:
        return None


def words(srt):
    """Just the spoken words, with the timings and numbering gone."""
    lines = [l.strip() for l in srt.splitlines()]
    spoken = [l for l in lines
              if l and not l.isdigit() and "-->" not in l]
    return " ".join(spoken)


def compare(said, wanted):
    """How close the transcript is to the sentence that was spoken."""
    clean = lambda t: re.findall(r"[a-z0-9]+", t.lower())
    a, b = clean(wanted), clean(said)
    same = sum(block.size for block
               in difflib.SequenceMatcher(None, a, b).get_matching_blocks())
    return {"spoken_words": len(a), "heard_words": len(b),
            "matched": same, "wrong": len(a) - same}


def main(folder):
    rows = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".wav"):
            continue
        wav = os.path.join(folder, name)
        srt, seconds, path = transcribe(wav)
        text = words(srt)
        audio = seconds_of_audio(wav)
        truth_path = os.path.splitext(wav)[0] + ".txt"
        print("%s  %.2f s of audio, transcribed in %.2f s"
              % (name, audio or 0.0, seconds))
        print("  heard: %s" % text)
        if os.path.exists(truth_path):
            with open(truth_path, encoding="ascii") as f:
                wanted = f.read().strip()
            score = compare(text, wanted)
            print("  spoken: %s" % wanted)
            print("  %d of %d words matched, %d wrong"
                  % (score["matched"], score["spoken_words"],
                     score["wrong"]))
        said, usage = ch17_decide.label(name, "a recording", text)
        tray = ch17_decide.to_label(said) or "none"
        print("  tray: %s (%.2f s)" % (tray, usage["wall_seconds"]))
        row = {"file": name, "audio_seconds": audio,
               "transcribe_seconds": seconds,
               "faster_than_real_time": round(audio / seconds, 2)
               if audio and seconds else None,
               "heard": text, "tray": tray,
               "label_seconds": usage["wall_seconds"]}
        if os.path.exists(truth_path):
            row["spoken"] = wanted
            row.update(score)
        rows.append(row)
    where = os.path.join(HERE, "outputs", "ch17", "transcribe.json")
    if not os.path.exists(where):
        with open(where, "x", encoding="ascii") as f:
            json.dump(rows, f, indent=1)
        print("saved %s" % os.path.basename(where))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    main(ap.parse_args().folder)

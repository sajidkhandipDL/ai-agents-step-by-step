# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Register, inspect and remove a Windows scheduled task.

    py -X utf8 ch17_schedule.py add 03:10
    py -X utf8 ch17_schedule.py status
    py -X utf8 ch17_schedule.py remove

`schtasks.exe` is a program every Windows has, it needs no
administrator rights for a task that runs as you, and it asks for no
password. What you give up by giving it no password is written into
the task and is the whole honest limit of this section: the task is
registered `Interactive only`, so it runs when you are logged on,
and it does not run after you sign out or before you sign in. A
locked screen was not tested.

Two things this file converts, because the raw values mislead:

- `LastTaskResult` comes back as a decimal number. 267011 is 0x41303,
  which means the task has never run; 267009 is 0x41301, running now;
  0 means the program it started returned 0.
- `/SD` takes the date in this machine's own short-date order. On an
  en-GB Windows that is 25/11/2026, not 11/25/2026.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent      # wherever you unpacked it

# Two jobs, because the two projects schedule different things.
# Project 2 schedules a render, which needs no mailbox and no model;
# Project 3 schedules the whole pipeline.
JOBS = {
    "pipeline": ("Ch17 Overnight Render",
                 '"%s"' % (HERE / "ch17_run_pipeline.cmd")),
    "render": ("Ch17 Nightly Slideshow",
               '"%s"' % (HERE / "ch17_run_render.cmd")),
}
NAME, COMMAND = JOBS["pipeline"]
RESULTS = {0: "the program returned 0",
           1: "the program returned 1",
           267009: "0x41301, running now",
           267011: "0x41303, has never run",
           267014: "0x41306, the task was ended",
           2147942401: "0x80070001, incorrect function",
           2147750687: "0x8004131F, an instance is already running"}


def run(args):
    done = subprocess.run(args, capture_output=True, text=True)
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def add(at):
    code, said = run(["schtasks", "/Create", "/TN", NAME, "/TR",
                      COMMAND, "/SC", "ONCE", "/ST", at, "/F"])
    print(said.strip())
    return code


def daily(at):
    code, said = run(["schtasks", "/Create", "/TN", NAME, "/TR",
                      COMMAND, "/SC", "DAILY", "/ST", at, "/F"])
    print(said.strip())
    return code


def status():
    code, said = run(["schtasks", "/Query", "/TN", NAME, "/V", "/FO",
                      "LIST"])
    wanted = ("Status", "Last Run Time", "Last Result", "Next Run "
              "Time", "Logon Mode", "Run As User", "Task To Run",
              "Schedule Type", "Start Time")
    for line in said.splitlines():
        if any(line.startswith(w) for w in wanted):
            print(line.rstrip())
            if line.startswith("Last Result"):
                number = int(re.sub(r"[^0-9-]", "", line.split(":")[1]))
                print("%-37s %s" % ("  which means:",
                                    RESULTS.get(number, "look it up")))
    return code


def remove():
    code, said = run(["schtasks", "/Delete", "/TN", NAME, "/F"])
    print(said.strip())
    return code


if __name__ == "__main__":
    words = sys.argv[1:]
    for key in list(JOBS):
        if ("--" + key) in words:
            NAME, COMMAND = JOBS[key]
            words.remove("--" + key)
    what = words[0] if words else "status"
    if what == "add":
        sys.exit(add(words[1]))
    if what == "daily":
        sys.exit(daily(words[1]))
    if what == "remove":
        sys.exit(remove())
    sys.exit(status())

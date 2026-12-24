# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The three ways to ask unittest for this chapter's tests.

Section 13.9 says that `python -m unittest discover` finds nothing in the
`code` folder, because discovery looks for files matching `test*.py` and
this chapter's file is called `ch13_assistant_tests.py`. That is a claim
about three commands, so all three are run here and their output kept
together, each under its own header.

Nothing here needs the model or the network: the tests replace the model
with a stub.

Runs from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_discover.py
"""
import subprocess
import sys

COMMANDS = [
    ["-m", "unittest", "discover"],
    ["-m", "unittest", "ch13_assistant_tests"],
    ["-m", "unittest", "discover", "-p", "ch13_*tests.py"],
]


def shown(args):
    """The command as a reader would type it."""
    out = []
    for a in args:
        out.append(f'"{a}"' if "*" in a else a)
    return "python " + " ".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for number, args in enumerate(COMMANDS, 1):
        print(f"== {number}. {shown(args)} ==")
        done = subprocess.run([sys.executable, "-X", "utf8"] + args,
                              capture_output=True, text=True)
        print((done.stdout + done.stderr).strip())
        if number < len(COMMANDS):
            print()

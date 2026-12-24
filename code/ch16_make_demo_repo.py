# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Build the two throwaway repositories Section 16.11 reads.

The section needs a repository with a few commits in it, and a second
one the server was never pointed at. Typing four commits by hand into
a book is a page of listing nobody wants to read, so it lives here
instead and the section prints one command.

Nothing global changes: the author name and address are set on each
commit through the environment, not through `git config --global`, and
both repositories go inside one folder you can delete in one line.

    py -X utf8 ch16_make_demo_repo.py C:\Users\<name>\ch16b

Afterwards, `git log -3 --numstat` in `demo-repo` prints 14 lines added
and 2 removed in `report.py`, 6 added in `units.py`, and 1 and 1 in
`README.md`, which is the answer Section 16.11's question has before
any model is asked. The commit hashes will be yours, not the book's,
because a commit's hash covers the time it was made.
"""
import argparse
import os
import subprocess
import sys

ENV = {
    "GIT_AUTHOR_NAME": "Book Demo",
    "GIT_AUTHOR_EMAIL": "demo@example.invalid",
    "GIT_COMMITTER_NAME": "Book Demo",
    "GIT_COMMITTER_EMAIL": "demo@example.invalid",
}

README_ONE = """# Weekly report

A small script that reads a CSV of readings and prints one line a day.
"""

README_TWO = """# Weekly report

A small script that reads a CSV of readings and prints one line for each day.
"""

REPORT_ONE = '''import csv


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    for row in read_rows("readings.csv"):
        print(row["day"], row["value"])


main()
'''

UNITS = '''def to_fahrenheit(celsius):
    return celsius * 9 / 5 + 32


def label(celsius):
    return "%d C (%d F)" % (celsius, to_fahrenheit(celsius))
'''

REPORT_TWO = '''import csv

import units

HEADER = "Day    Reading"


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def warmest(rows):
    return max(rows, key=lambda row: int(row["value"]))


def main():
    rows = read_rows("readings.csv")
    print(HEADER)
    for row in rows:
        print("%-6s %s" % (row["day"], units.label(int(row["value"]))))
    top = warmest(rows)
    print("Warmest day:", top["day"], units.label(int(top["value"])))


main()
'''

READINGS = "day,value\nMon,18\nTue,21\nWed,19\n"

COMMITS = [
    ({"README.md": README_ONE, "report.py": REPORT_ONE,
      "readings.csv": READINGS},
     "First version: read the CSV and print each day"),
    ({"units.py": UNITS},
     "Add units.py, which turns Celsius into Fahrenheit"),
    ({"report.py": REPORT_TWO},
     "Print a header, use units.label, and name the warmest day"),
    ({"README.md": README_TWO},
     "Fix the wording in README.md"),
]


def git(repo, *args):
    env = dict(os.environ)
    env.update(ENV)
    done = subprocess.run(("git",) + args, cwd=repo, env=env,
                          capture_output=True, text=True)
    if done.returncode:
        raise SystemExit("git %s failed: %s" % (args[0], done.stderr.strip()))
    return done.stdout


def write(repo, name, text):
    with open(os.path.join(repo, name), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write(text)


def build(root):
    demo = os.path.join(root, "demo-repo")
    other = os.path.join(root, "other-repo")
    for path in (demo, other):
        if os.path.exists(path):
            raise SystemExit("%s already exists; delete it first" % path)
        os.makedirs(path)
    git(demo, "init", "-q", "-b", "main")
    for files, message in COMMITS:
        for name, text in files.items():
            write(demo, name, text)
        git(demo, "add", "-A")
        git(demo, "commit", "-q", "-m", message)
    git(other, "init", "-q", "-b", "main")
    write(other, "private.txt",
          "notes in a repository nobody pointed the server at\n")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m",
        "A commit in a repository the server was not pointed at")
    print(git(demo, "log", "--oneline").rstrip())
    print()
    print(git(demo, "log", "-3", "--numstat",
              "--format=commit %h  %s").rstrip())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    options = parser.parse_args()
    build(os.path.abspath(options.root))
    return 0


if __name__ == "__main__":
    sys.exit(main())

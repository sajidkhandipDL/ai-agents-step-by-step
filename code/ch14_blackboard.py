# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""A blackboard for version 7's team, with the three parts that earn
the word.

Section 14.2 takes the term from the Hearsay-II paper, where knowledge
sources "communicate through a global database called the blackboard"
(Erman, Hayes-Roth, Lesser and Reddy, ACM Computing Surveys 12(2), June
1980, p. 218). Replacing version 7's message passing with a shared
Python dictionary is a real gain and a smaller one. It is shared
storage with a fixed turn order, and three things from p. 222 of that
same paper are missing from it:

  a scheduler    a separate component "calculates a priority for each
                 action and executes, at each time, the waiting action
                 with the highest priority" - actions, not sources,
                 since one source can have several pending
  triggers       each source declares which changes should wake it
  confidence     every entry sits at a named level carrying a
                 confidence another program can revise

This file adds all three. Nothing here calls a model, so the rule can
be tested on its own; ch14_blackboard_demo.py wires it to version 7's
researchers.

    ..\\.venv\\Scripts\\python.exe -X utf8 -m unittest
        ch14_blackboard_test
"""
import itertools


class Blackboard:
    """Entries at named levels, and the actions they wake.

    An entry is a fact somebody wrote down, with who wrote it, how
    sure they were, and which entries it came from. A knowledge source
    is a function plus the levels that wake it. Nothing calls anything
    directly, which is the indirection Corkill names: sources "are
    anonymous in that they do not interact directly with one another or
    know what other specific KSs are present in the system", so a
    fourth researcher is added without touching the other three.
    """

    def __init__(self):
        self.entries = []
        self.sources = []
        self.pending = []
        self.log = []
        self._ids = itertools.count(1)

    def write(self, level, text, author, confidence, because=()):
        """Put one entry on the board and wake whatever it triggers."""
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence runs from 0.0 to 1.0, "
                             f"not {confidence}")
        entry = {"id": next(self._ids), "level": level, "text": text,
                 "author": author, "confidence": confidence,
                 "because": tuple(because), "revised": False}
        self.entries.append(entry)
        self.log.append(f"write {level}: {author} at {confidence:.2f}")
        for source in self.sources:
            if level in source["wakes"]:
                self.pending.append({"source": source, "entry": entry})
        return entry

    def revise(self, entry_id, confidence, author):
        """Change what somebody else wrote down, and say who did it.

        A confidence another program cannot touch is a number, not a
        confidence. Revising marks the entry so a reader of the board
        can see it was argued about.
        """
        for entry in self.entries:
            if entry["id"] == entry_id:
                was = entry["confidence"]
                entry["confidence"] = confidence
                entry["revised"] = True
                self.log.append(
                    f"revise {entry['level']}#{entry_id}: {was:.2f} -> "
                    f"{confidence:.2f} by {author}")
                return entry
        raise KeyError(f"no entry {entry_id}")

    def at(self, level):
        return [e for e in self.entries if e["level"] == level]

    def best(self, level):
        """The entry at this level the board currently believes most."""
        here = self.at(level)
        return max(here, key=lambda e: e["confidence"]) if here else None

    def add_source(self, name, wakes, priority, run):
        """One knowledge source: what wakes it, and how urgent it is."""
        source = {"name": name, "wakes": set(wakes),
                  "priority": priority, "run": run}
        self.sources.append(source)
        return source

    def step(self):
        """Run the highest-priority waiting action, and only that one.

        This is the part that makes the board an architecture rather
        than a store. The next thing to run is chosen from what is on
        the board, not from the script's turn order, so a researcher
        that writes a surprising entry can pull a checker forward
        ahead of the other researchers.
        """
        if not self.pending:
            return None
        # Highest priority first; ties go to whatever waited longest,
        # so the order is deterministic and a test can rely on it.
        choice = max(self.pending,
                     key=lambda a: (a["source"]["priority"],
                                    -a["entry"]["id"]))
        self.pending.remove(choice)
        self.log.append(f"run {choice['source']['name']} on "
                        f"{choice['entry']['level']}"
                        f"#{choice['entry']['id']}")
        choice["source"]["run"](self, choice["entry"])
        return choice

    def run(self, limit=25):
        """Steps until nothing is waiting, or the budget runs out.

        The budget is not decoration. A source that writes to a level
        that wakes it will queue work forever, and Section 14.7's
        second failure is a member spending its whole budget rather
        than finishing, so the board counts too.
        """
        done = 0
        while self.pending and done < limit:
            self.step()
            done += 1
        if self.pending:
            self.log.append(f"stopped at the budget of {limit} steps, "
                            f"{len(self.pending)} action(s) waiting")
        return done

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The pattern every automation in Chapter 17 is built from.

Trigger, agent, action, report. This file is the part that is the same in
all of them: it names the run, writes the record as the work happens,
refuses to run twice at once, and prepares anything irreversible instead
of doing it unless it was told otherwise.

Five rules are in here rather than in prose, because each one cost
another chapter of this book something:

1. The record is appended as the work happens, one JSON line per event.
   A record written at the end does not exist when the run is killed.
2. An output file is opened with 'x', so a second run cannot quietly
   overwrite the evidence of the first.
3. One run at a time. A scheduler that fires every five minutes will
   start a sixth run while five are still going if nothing stops it.
4. Anything that leaves the machine is prepared, printed, and done only
   when the caller passed approve=True.
5. The report is written in a finally block, so a run that crashes still
   leaves a report saying it crashed.
"""
import json
import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "outputs", "ch17", "runs")


class Busy(Exception):
    """Another run of this automation is still going."""


class Run:
    def __init__(self, name, approve=False, runs_dir=RUNS):
        self.name = name
        self.approve = approve
        self.started = time.time()
        self.id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        os.makedirs(runs_dir, exist_ok=True)
        self.log_path = os.path.join(runs_dir, f"{name}_{self.id}.jsonl")
        self.lock_path = os.path.join(runs_dir, f"{name}.lock")
        self.stages = {}
        self.prepared = []
        self._take_lock()
        self.event("start", pid=os.getpid(), approve=approve)

    def _take_lock(self):
        try:
            fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            with open(self.lock_path) as f:
                raise Busy(f"{self.name} is held by {f.read().strip()}")
        with os.fdopen(fd, "w") as f:
            f.write(f"pid={os.getpid()} run={self.id}\n")

    def event(self, kind, **fields):
        """One line, appended and flushed before the next thing happens."""
        line = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "run": self.id, "kind": kind}
        line.update(fields)
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=True) + "\n")
            f.flush()
        return line

    @contextmanager
    def stage(self, name):
        """Time one stage, and add it to that stage's total.

        A stage that runs once a message runs many times a run, so the
        total is a sum and the report says how many. The first version
        of this stored the last figure under the stage's name, and its
        report said `decide: 0.03 s` for twelve decisions.
        """
        t0 = time.time()
        self.event("stage_start", stage=name)
        try:
            yield
        finally:
            seconds = time.time() - t0
            was, count = self.stages.get(name, (0.0, 0))
            self.stages[name] = (round(was + seconds, 2), count + 1)
            self.event("stage_end", stage=name,
                       seconds=round(seconds, 2))

    def act(self, what, do, **detail):
        """Do something irreversible, or prepare it and stop."""
        if not self.approve:
            self.prepared.append(what)
            self.event("prepared", action=what, **detail)
            return None
        self.event("acting", action=what, **detail)
        result = do()
        self.event("acted", action=what, result=str(result)[:200])
        return result

    def write_once(self, path, text):
        """Evidence is never overwritten: 'x' fails if the file is there."""
        with open(path, "x", encoding="utf-8") as f:
            f.write(text)
        self.event("wrote", path=os.path.basename(path), bytes=len(text))

    def report(self, lines):
        total = round(time.time() - self.started, 2)
        out = [f"{self.name} run {self.id}", f"total {total} s"]
        out += [f"  {k}: {s} s in {n} call(s)"
                for k, (s, n) in self.stages.items()]
        out += list(lines)
        if self.prepared:
            out.append("prepared, not done: " + "; ".join(self.prepared))
        text = "\n".join(out)
        self.event("report", total_seconds=total, prepared=len(self.prepared))
        return text

    def close(self, status="ok", detail=""):
        self.event("end", status=status, detail=detail[:300])
        if os.path.exists(self.lock_path):
            os.remove(self.lock_path)


@contextmanager
def automation(name, approve=False):
    """Everything above, and the lock is released whatever happens.

    Writing this with `except Exception` and no finally is the obvious
    way, and it has a cost: Ctrl+C raises
    KeyboardInterrupt, which is not an Exception, so `close()` never
    ran, the lock file survived the run that made it, and every later
    run refused to start. A lock that outlives a crash is worse than
    the overlap it prevents, because it stops everything silently and
    the fix is a file nobody remembers.
    """
    run = Run(name, approve=approve)
    status, detail = "ok", ""
    try:
        yield run
    except BaseException as problem:
        status = "failed"
        detail = f"{type(problem).__name__}: {problem}"
        raise
    finally:
        run.close(status=status, detail=detail)

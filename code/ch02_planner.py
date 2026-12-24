# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
from collections import deque

# The world is a set of facts that are true right now.
start = {"robot in hall", "box in lab"}          # note: the lab door is closed
goal = {"box in hall"}

# Each action: (name, facts it needs, facts it adds, facts it removes)
actions = [
    ("open the lab door",
     {"robot in hall"},
     {"lab door open"},
     set()),
    ("walk into the lab",
     {"robot in hall", "lab door open"},
     {"robot in lab"},
     {"robot in hall"}),
    ("walk into the hall",
     {"robot in lab", "lab door open"},
     {"robot in hall"},
     {"robot in lab"}),
    ("push the box to the hall",
     {"robot in lab", "box in lab", "lab door open"},
     {"robot in hall", "box in hall"},
     {"robot in lab", "box in lab"}),
]


def plan(start, goal):
    """Breadth-first search for the shortest list of actions that makes the goal true."""
    frontier = deque([(frozenset(start), [])])
    seen = {frozenset(start)}
    looked_at = 0
    while frontier:
        state, steps = frontier.popleft()
        looked_at += 1
        if goal <= state:                       # every goal fact is true
            return steps, looked_at
        for name, needs, adds, removes in actions:
            if needs <= state:                  # the action is possible here
                nxt = frozenset((state - removes) | adds)
                if nxt not in seen:
                    seen.add(nxt)
                    frontier.append((nxt, steps + [name]))
    return None, looked_at                      # no sequence of actions works


steps, looked_at = plan(start, goal)
print(f"States of the world examined: {looked_at}")
if steps is None:
    print("No plan reaches the goal.")
else:
    for i, step in enumerate(steps, 1):
        print(f"{i}. {step}")

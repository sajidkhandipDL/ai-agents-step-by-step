# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Tests for the blackboard. No model, no network, no Ollama.

The three features that separate a blackboard from a shared dictionary
are the three things worth testing, so there is a class for each.

    ..\\.venv\\Scripts\\python.exe -X utf8 -m unittest
        ch14_blackboard_test -v
"""
import unittest

from ch14_blackboard import Blackboard


class TheChooser(unittest.TestCase):
    """The next action comes from the board, not from a turn order."""

    def test_the_highest_priority_action_runs_first(self):
        board = Blackboard()
        order = []
        board.add_source("writer", ["finding"], priority=1,
                         run=lambda b, e: order.append("writer"))
        board.add_source("referee", ["finding"], priority=9,
                         run=lambda b, e: order.append("referee"))
        board.write("finding", "Fayzullaev scored it", "researcher-1",
                    0.8)
        board.run()
        self.assertEqual(order, ["referee", "writer"])

    def test_a_later_entry_can_pull_a_source_forward(self):
        """A surprising entry jumps the queue, which is the point."""
        board = Blackboard()
        order = []
        board.add_source("slow", ["finding"], priority=1,
                         run=lambda b, e: order.append(
                             f"slow:{e['id']}"))
        board.add_source("urgent", ["doubt"], priority=9,
                         run=lambda b, e: order.append("urgent"))
        board.write("finding", "first finding", "researcher-1", 0.7)
        board.write("finding", "second finding", "researcher-2", 0.7)
        board.write("doubt", "those two disagree", "referee", 0.9)
        board.run()
        self.assertEqual(order[0], "urgent")

    def test_nothing_waiting_is_not_an_error(self):
        board = Blackboard()
        self.assertIsNone(board.step())
        self.assertEqual(board.run(), 0)


class Triggers(unittest.TestCase):
    """Each source declares which levels wake it."""

    def test_a_source_sleeps_through_a_level_it_did_not_ask_for(self):
        board = Blackboard()
        woken = []
        board.add_source("checker", ["draft"], priority=5,
                         run=lambda b, e: woken.append(e["level"]))
        board.write("finding", "not a draft", "researcher-1", 0.5)
        board.run()
        self.assertEqual(woken, [])

    def test_adding_a_fourth_researcher_touches_no_other_source(self):
        """The indirection: sources never name each other."""
        board = Blackboard()
        seen = []
        for name in ("researcher-1", "researcher-2", "researcher-3"):
            board.add_source(name, ["question"], priority=5,
                             run=lambda b, e, n=name: seen.append(n))
        board.add_source("researcher-4", ["question"], priority=5,
                         run=lambda b, e: seen.append("researcher-4"))
        board.write("question", "who scored?", "planner", 1.0)
        board.run()
        self.assertEqual(len(seen), 4)


class Confidence(unittest.TestCase):
    """Every entry carries one, and another program can revise it."""

    def test_best_returns_what_the_board_believes_most(self):
        board = Blackboard()
        board.write("finding", "Shomurodov scored it", "researcher-1",
                    0.4)
        board.write("finding", "Fayzullaev scored it", "researcher-2",
                    0.9)
        self.assertIn("Fayzullaev", board.best("finding")["text"])

    def test_revising_one_of_two_agreeing_entries_changes_nothing(self):
        """Section 14.7's failure, reproduced in twenty lines.

        One researcher found the right answer and two reported the same
        wrong premise, and version 7's writer took the majority. This
        test was first written expecting one revision to fix it. It
        does not: the second copy of the wrong finding is still there
        at 0.8, so the board still believes it, and the test failed on
        `2 != 3`.

        That is the lesson for anyone building this. A confidence does
        not protect you from agreement on its own, because two members
        repeating each other look exactly like two members confirming
        each other. The referee has to revise every copy, or the
        chooser has to stop counting them separately.
        """
        board = Blackboard()
        first = board.write("finding", "Uzbekistan never played",
                            "researcher-1", 0.8)
        second = board.write("finding", "Uzbekistan never played",
                             "researcher-2", 0.8)
        right = board.write("finding", "Fayzullaev scored it",
                            "researcher-3", 0.6)
        self.assertEqual(board.best("finding")["id"], first["id"])
        board.revise(first["id"], 0.1, "referee")
        still_wrong = board.best("finding")
        self.assertEqual(still_wrong["id"], second["id"])
        self.assertEqual(still_wrong["author"], "researcher-2")
        board.revise(second["id"], 0.1, "referee")
        self.assertEqual(board.best("finding")["id"], right["id"])
        self.assertTrue(board.entries[0]["revised"])
        self.assertIn("revise finding#1: 0.80 -> 0.10 by referee",
                      board.log)

    def test_a_confidence_outside_zero_to_one_is_refused(self):
        board = Blackboard()
        with self.assertRaises(ValueError):
            board.write("finding", "certain", "researcher-1", 1.4)

    def test_an_entry_can_name_what_it_came_from(self):
        board = Blackboard()
        first = board.write("evidence", "a Wikipedia paragraph",
                            "researcher-1", 0.9)
        second = board.write("finding", "Fayzullaev scored it",
                             "researcher-1", 0.8,
                             because=[first["id"]])
        self.assertEqual(second["because"], (first["id"],))


class TheBudget(unittest.TestCase):

    def test_a_source_that_feeds_itself_stops_at_the_budget(self):
        board = Blackboard()
        board.add_source("loop", ["finding"], priority=5,
                         run=lambda b, e: b.write(
                             "finding", "again", "loop", 0.5))
        board.write("finding", "first", "researcher-1", 0.5)
        self.assertEqual(board.run(limit=10), 10)
        self.assertTrue(any("stopped at the budget" in line
                            for line in board.log))


if __name__ == "__main__":
    unittest.main(verbosity=2)

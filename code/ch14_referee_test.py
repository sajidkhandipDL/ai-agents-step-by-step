# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Tests for the plan referee. No model, no network, no Ollama.

Every case is either a plan version 7 really produced, read out of a
saved printout in outputs/ch14/, or a plan written to pin down one
behaviour. Chapter 13's Section 13.9 makes the same argument: a test
that calls the model tests the model, and the thing worth testing here
is the rule.

    ..\\.venv\\Scripts\\python.exe -X utf8 -m unittest ch14_referee_test
"""
import unittest

import ch14_referee as referee


class RecordedPlans(unittest.TestCase):
    """The three plans the runs of November 16 and 17 produced."""

    def test_the_plan_that_lost_the_question_is_stopped(self):
        question, plan = referee.RECORDED[0]
        found = referee.review(question, plan)
        self.assertTrue(found["stop"])
        self.assertIn("who", found["asking_lost"])
        self.assertIn("scored", found["content_lost"])
        self.assertIn("goal", found["content_lost"])

    def test_a_spelled_out_reference_warns_but_does_not_stop(self):
        """The two-part plan replaced "that tournament" with the name.

        It loses the word "tournament" and nothing else, and the team
        never declined on that question in six runs. A referee that
        stopped this plan would be blocking work that went on to
        produce two of the four key facts.
        """
        question, plan = referee.RECORDED[1]
        found = referee.review(question, plan)
        self.assertFalse(found["stop"])
        self.assertTrue(found["warn"])
        self.assertEqual(found["content_lost"], ["tournament"])

    def test_a_plan_that_keeps_everything_passes(self):
        question, plan = referee.RECORDED[2]
        found = referee.review(question, plan)
        self.assertFalse(found["stop"])
        self.assertFalse(found["warn"])
        self.assertEqual(found["content_kept"], found["content_wanted"])


class TheRule(unittest.TestCase):
    """What the two tests above rest on, one behaviour at a time."""

    def test_a_possessive_matches_the_plain_noun(self):
        """"Uzbekistan's" in the question, "Uzbekistan" in the plan.

        Without this the referee reports a word missing that is there,
        and its first version did exactly that.
        """
        found = referee.review("Who scored Uzbekistan's first goal?",
                               ["Who scored the first goal for "
                                "Uzbekistan?"])
        self.assertNotIn("uzbekistan", found["content_lost"])

    def test_swapping_the_question_word_is_enough_on_its_own(self):
        """Every content word kept, "who" turned into "when"."""
        found = referee.review("Who scored the first goal?",
                               ["When was the first goal scored?"])
        self.assertEqual(found["content_lost"], [])
        self.assertTrue(found["stop"])

    def test_the_plan_is_read_as_a_whole(self):
        """No researcher sees the original question, so the union of
        the sub-questions is what the team will go and find out."""
        found = referee.review("Who won, and who scored?",
                               ["Who won?", "Who scored?"])
        self.assertFalse(found["stop"])
        self.assertFalse(found["warn"])

    def test_an_empty_plan_loses_everything(self):
        found = referee.review("Who scored the first goal?", [])
        self.assertTrue(found["stop"])

    def test_the_question_passes_itself(self):
        """A planner that hands the question straight through has not
        changed it, which is the fall-back ch14_agent.py uses when the
        planner's JSON cannot be read."""
        question = "Who scored Uzbekistan's first goal at a FIFA " \
                   "World Cup?"
        found = referee.review(question, [question])
        self.assertFalse(found["stop"])
        self.assertFalse(found["warn"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

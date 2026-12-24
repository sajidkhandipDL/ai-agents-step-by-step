# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Tests for the packaged assistant, none of which call the model.

Chapter 10's tests (ch10_agent_tests.py) put real questions to a real
agent over HTTP and read n8n's record of the run. They are useful and
slow, and they need the model, the network and n8n running. These are
the other kind: they replace the model with a function that returns a
fixed reply, so the loop, the stopping rule and the settings can be
tested in under a second with nothing running at all.

Run them from this folder with:
    python -m unittest ch13_assistant_tests -v

`python -m unittest discover` finds nothing here, because discovery
looks for files named test*.py and this one is not. Name the module, as
above, or give discovery the pattern: -p "ch13_*tests.py".
"""
import contextlib
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import ch06_agent
import ch13_assistant

TODAY = date(2026, 11, 13)


def replies(*messages):
    """A stand-in for the model: hand back these replies, in order."""
    waiting = list(messages)

    def chat(conversation, tools=None):
        reply = waiting.pop(0)
        usage = {"prompt_tokens": 100, "output_tokens": 10, "seconds": 0.1}
        return reply, usage

    return chat


def tool_call(name, **arguments):
    return {"role": "assistant", "content": "",
            "tool_calls": [{"function": {"name": name,
                                         "arguments": arguments}}]}


def plain(text):
    return {"role": "assistant", "content": text}


class TestTheLoop(unittest.TestCase):
    """Chapter 6's loop, with a fake model and a fake tool."""

    def setUp(self):
        self.calls = []
        self.patches = [
            mock.patch.object(ch06_agent, "RUN", {
                "calculate": lambda expression: self.calls.append(
                    expression) or "42"}),
            mock.patch.object(ch06_agent, "TOOLS", []),
        ]
        for patch in self.patches:
            patch.start()
            self.addCleanup(patch.stop)
        # the loop prints a line per step; the tests do not need it
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def test_answer_after_a_tool_is_accepted(self):
        with mock.patch.object(ch06_agent, "chat", replies(
                tool_call("calculate", expression="6*7"),
                plain("The answer is 42."))):
            answer = ch06_agent.research("What is 6*7?", TODAY)
        self.assertEqual(answer, "The answer is 42.")
        self.assertEqual(self.calls, ["6*7"])

    def test_an_answer_with_no_tool_is_sent_back(self):
        """Chapter 6's PUSH_BACK rule, without the model."""
        with mock.patch.object(ch06_agent, "chat", replies(
                plain("It is 42, I just know."),
                tool_call("calculate", expression="6*7"),
                plain("The answer is 42."))):
            answer = ch06_agent.research("What is 6*7?", TODAY)
        self.assertEqual(answer, "The answer is 42.")
        self.assertEqual(self.calls, ["6*7"])

    def test_it_gives_up_after_max_steps(self):
        never = [plain("No tool, sorry.")] * ch06_agent.MAX_STEPS
        with mock.patch.object(ch06_agent, "chat", replies(*never)):
            answer = ch06_agent.research("What is 6*7?", TODAY)
        self.assertIn(f"Stopped after {ch06_agent.MAX_STEPS} steps", answer)

    def test_an_unknown_tool_comes_back_as_text(self):
        self.assertEqual(ch06_agent.run_tool("no_such_tool", {}),
                         "Error: there is no tool called no_such_tool.")


class TestSettings(unittest.TestCase):
    """Built-in default, then the config file, then the command line."""

    def write(self, text):
        folder = Path(tempfile.mkdtemp())
        path = folder / "settings.toml"
        path.write_text(text, encoding="utf-8")
        return path

    def settle(self, text, *argv):
        """argparse wants the program's own options before the
        subcommand, so --num-ctx goes ahead of "config", never after."""
        path = self.write(text)
        return ch13_assistant.settle(
            ["--config", str(path), *argv, "config"])

    def test_a_missing_file_leaves_the_defaults(self):
        _, settings, source = ch13_assistant.settle(
            ["--config", "no_such_file.toml", "config"])
        self.assertEqual(settings["num_ctx"], 4096)
        self.assertEqual(source["num_ctx"], "built-in default")

    def test_each_source_wins_in_turn(self):
        cases = [
            ("nothing set", "", (), 4096, "built-in default"),
            ("the file", "num_ctx = 2048", (), 2048, None),
            ("the command line beats the file", "num_ctx = 2048",
             ("--num-ctx", "8192"), 8192, "command line"),
        ]
        for name, text, argv, expected, where in cases:
            with self.subTest(name):
                _, settings, source = self.settle(text, *argv)
                self.assertEqual(settings["num_ctx"], expected)
                if where:
                    self.assertEqual(source["num_ctx"], where)

    def test_an_unknown_setting_stops_the_program(self):
        with self.assertRaises(SystemExit) as stopped:
            self.settle("colour = 'blue'")
        self.assertIn("unknown setting", str(stopped.exception))

    def test_a_bare_command_is_refused(self):
        with self.assertRaises(SystemExit):
            ch13_assistant.build_parser().parse_args([])

    def test_ask_needs_a_question(self):
        with self.assertRaises(SystemExit):
            ch13_assistant.build_parser().parse_args(["ask"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

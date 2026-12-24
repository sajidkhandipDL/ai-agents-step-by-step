# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 2, step 9: step 7's loop again, on a name the tool description
doesn't mention."""
from ch09_agent import SERVERS, assistant
from ch09_p2_required import URL, research_requiring

QUESTION = ("Which city gives its name to the Fergana Valley, and how is the "
            "city's Uzbek name written in the 2026 Uzbek Latin alphabet?")

with assistant(dict(SERVERS, alphabet=URL), check=False):
    print("Answer:", research_requiring(
        QUESTION, ["search_passages", "to_new_alphabet"]))

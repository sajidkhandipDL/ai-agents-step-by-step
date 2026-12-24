# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The two-server question again, with the loop's printout left on, to see
which tools the model called and what they returned."""
import ch06_agent
from ch09_agent import assistant
from ch09_two_servers import SERVERS_PLUS_TIME

question = ("What time is it in Tashkent right now, and what time is it in "
            "New York at that moment?")
with assistant(SERVERS_PLUS_TIME):
    ch06_agent.PUSH_BACK = ("You have not used a tool yet. Call one of "
                            "your tools first, then answer.")
    print("Answer:", ch06_agent.research(question))

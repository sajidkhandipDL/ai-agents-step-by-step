# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Research assistant, version 3: version 2 with retrieval in place of the
plain Wikipedia search. The loop, check, and error handling are version 2's.
"""
import ch06_agent
from ch06_tools import RUN, TOOLS
from ch07_tools import SEARCH_PASSAGES, search_passages

ch06_agent.TOOLS = [SEARCH_PASSAGES] + [
    t for t in TOOLS if t["function"]["name"] != "wikipedia_search"]
ch06_agent.RUN = dict(RUN, search_passages=search_passages)
research = ch06_agent.research

if __name__ == "__main__":
    question = ("When did Uzbekistan first qualify for a FIFA World Cup, "
                "and who were its group opponents?")
    print("Question:", question)
    print("Answer:", research(question))

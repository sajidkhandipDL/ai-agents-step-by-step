# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""First attempt at catching the copying slip: the calculator repeats the
expression it received in front of the result.
"""
import ch03_agent
from ch06_arithmetic import ANSWER_ONLY
from ch06_tools import RUN, TOOLS, calculate


def calculate_and_echo(expression):
    return f"{expression} = {calculate(expression)}"


ch03_agent.SYSTEM = "Use the calculate tool. " + ANSWER_ONLY
ch03_agent.TOOLS = [t for t in TOOLS if t["function"]["name"] == "calculate"]
ch03_agent.RUN = dict(RUN, calculate=calculate_and_echo)
print("Answer:", ch03_agent.research("What is 1302 * 0.10 + 151 * 0.50?"))

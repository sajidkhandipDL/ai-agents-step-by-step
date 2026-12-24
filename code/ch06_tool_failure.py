# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What does version 2 do when a tool fails? The arXiv address is replaced
with one that doesn't exist (.invalid is a name reserved for this), so every
paper search fails, and run_tool() hands the error to the model as text.
"""
import ch06_agent
import ch06_tools

ch06_tools.ARXIV = "https://export.arxiv.invalid/api/query"
question = ("Find two recent arXiv papers on language model agents in "
            "agent-based simulation. Give their titles, authors, and dates.")
print("Question:", question)
print("Answer:", ch06_agent.research(question))

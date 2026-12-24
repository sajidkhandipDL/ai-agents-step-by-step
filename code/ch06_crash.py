# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same tool failure inside Chapter 3's loop, which has no error
handling: the exception stops the whole program.
"""
import ch03_agent
import ch06_tools

ch06_tools.ARXIV = "https://export.arxiv.invalid/api/query"
ch03_agent.TOOLS = ch06_tools.TOOLS
ch03_agent.RUN = ch06_tools.RUN
ch03_agent.SYSTEM = "You are a research assistant. Use your tools."
ch03_agent.research("Find two recent arXiv papers on language model agents "
                    "in agent-based simulation.")

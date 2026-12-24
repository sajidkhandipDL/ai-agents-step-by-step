# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 3, step 5: version 5 of the research assistant (Chapter 9) with
n8n as one of its MCP servers."""
import ch06_agent
from ch09_agent import SERVERS, assistant

N8N = "http://localhost:5678/mcp/tashkent-weather-2"
QUESTION = "What is the weather in Tashkent right now?"

with assistant(dict(SERVERS, weather=N8N), check=False) as research:
    print("Tools from MCP:", [t["function"]["name"] for t in ch06_agent.TOOLS])
    print("Question:", QUESTION)
    print("Answer:", research(QUESTION))

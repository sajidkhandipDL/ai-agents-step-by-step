# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Chapter 9's research-tools server, served over Streamable HTTP so that n8n
can reach it. n8n's MCP Client Tool connects to a URL; it can't start a
stdio program the way version 5 does.

Run from the code folder:  ..\.venv\Scripts\python ch10_research_http.py
It serves MCP at http://127.0.0.1:8001/mcp
"""
from ch09_server import server

if __name__ == "__main__":
    server.run("streamable-http", port=8001)

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Count qwen3:4b-instruct tokens in what ch12_mcp_look.py saved: Playwright
MCP's tool descriptions and its snapshot of the Tashkent article.

Usage (book's code folder):  ..\.venv\Scripts\python ch12_count_mcp.py
"""
import pathlib
import sys

from ch12_tokens import count_tokens

VIEWS = pathlib.Path("outputs/ch12/views")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for name in ("mcp_tools.json", "mcp_snapshot.txt"):
        text = (VIEWS / name).read_text(encoding="utf-8")
        tokens = count_tokens(text)
        print(f"{name:17} {len(text):>9,} characters {tokens:>9,} tokens")

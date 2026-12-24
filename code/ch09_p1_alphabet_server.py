# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 1: an MCP server with one tool that rewrites Uzbek text from the
1995 Latin alphabet in the Latin alphabet signed into law on October 21,
2026 (Oʻ to Ö, Gʻ to Ğ, Sh to Ş, Ch to Ç)."""
import re

from mcp.server import MCPServer

server = MCPServer("uzbek-alphabet")

# The 1995 letters oʻ and gʻ use the turned comma ʻ (U+02BB), but people
# also type ‘ (U+2018), ' (U+0027) or ` (U+0060). The tutuq belgisi
# ʼ (U+02BC) is a separate sign and is left alone.
MARKS = "ʻ‘'`"
CHANGES = [("O", "Ö"), ("o", "ö"), ("G", "Ğ"), ("g", "ğ")]


def convert(text):
    for old, new in CHANGES:
        text = re.sub(f"{old}[{MARKS}]", new, text)
    for old, new in [("SH", "Ş"), ("Sh", "Ş"), ("sh", "ş"),
                     ("CH", "Ç"), ("Ch", "Ç"), ("ch", "ç")]:
        text = text.replace(old, new)
    return text


@server.tool()
def to_new_alphabet(text: str) -> str:
    """Rewrite Uzbek text from the 1995 Latin alphabet in the Latin
    alphabet signed into law on October 21, 2026: Oʻ becomes Ö, Gʻ becomes
    Ğ, Sh becomes Ş, and Ch becomes Ç. Use it whenever Uzbek words must be
    written in the new alphabet."""
    return convert(text)


if __name__ == "__main__":
    server.run()

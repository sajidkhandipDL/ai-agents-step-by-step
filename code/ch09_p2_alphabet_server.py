# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 2: Project 1's server with all three server features (a tool, a
resource, and a prompt), served over Streamable HTTP so that several
programs can use one running copy."""
from mcp.server import MCPServer
from ch09_p1_alphabet_server import convert

server = MCPServer("uzbek-alphabet")

CHANGES_TABLE = """1995 alphabet -> 2026 alphabet
Oʻ oʻ -> Ö ö
Gʻ gʻ -> Ğ ğ
Sh sh -> Ş ş
Ch ch -> Ç ç
Signed into law on October 21, 2026: 28 letters and one apostrophe,
replacing 26 letters and the three letter combinations Sh, Ch, and Ng."""


@server.tool()
def to_new_alphabet(text: str) -> str:
    """Rewrite Uzbek text from the 1995 Latin alphabet in the Latin
    alphabet signed into law on October 21, 2026: Oʻ becomes Ö, Gʻ becomes
    Ğ, Sh becomes Ş, and Ch becomes Ç. Use it whenever Uzbek words must be
    written in the new alphabet. Pass the Uzbek spelling, such as
    'Toshkent', never an English one such as 'Tashkent'."""
    return convert(text)


@server.resource("alphabet://changes", mime_type="text/plain")
def changes() -> str:
    """The four letters that change in the 2026 Uzbek Latin alphabet."""
    return CHANGES_TABLE


@server.prompt()
def rewrite_for_2026(text: str) -> str:
    """Ask for a text to be rewritten in the 2026 Uzbek Latin alphabet."""
    return (f"Rewrite this Uzbek text in the 2026 Latin alphabet. Call the "
            f"to_new_alphabet tool; don't convert it yourself.\n\n{text}")


if __name__ == "__main__":
    server.run("streamable-http", port=8000)   # http://127.0.0.1:8000/mcp

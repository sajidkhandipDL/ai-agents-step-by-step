# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""A small browser for the research assistant, as an MCP server.

Four tools drive Microsoft Edge through Playwright, headless and with a fresh
temporary profile: open a page, read more of it, find words on it, and follow
one of its links. Every reply is a short view of the page, so that it fits
qwen3:4b-instruct's 4,096-token window. Pages on sites outside ALLOWED_SITES
are refused here, in code, whatever the model asks for.
"""
import re
import sys
from typing import Annotated
from urllib.parse import urlparse

from playwright.async_api import async_playwright
from pydantic import Field

from mcp.server import MCPServer

ALLOWED_SITES = ("en.wikipedia.org", "cbu.uz", "127.0.0.1")
# Say what this is instead of posing as a person's browser. Wikimedia's policy
# asks scripts for a descriptive User-Agent with contact details: add yours.
USER_AGENT = ("AIAgentsStepByStep-example-bot/1.0 (book example; low volume) "
              "playwright-python/1.64.1")
CHUNK = 2000                   # characters of page text in one reply, at most
LINKS = 10                     # links listed in one reply

# JavaScript, run in the page before reading it: each table row becomes one
# line; when a row has as many cells as the first row, each cell is labeled
# with its column's heading, "Exchange rate: 11861.96". Links inside a table
# are lost here: each row keeps only its text.
TABLES_AS_LINES = r"""area => area.querySelectorAll('table').forEach(table => {
    const text = cell => cell.innerText.replace(/\s+/g, ' ').trim();
    const rows = [...table.rows];
    const head = rows.length > 1 ? [...rows[0].cells].map(text) : [];
    rows.forEach((row, i) => {
        const cells = [...row.cells].map(text);
        const labeled = i > 0 && cells.length === head.length;
        const line = cells
            .map((c, k) => labeled && c && head[k] ? head[k] + ': ' + c : c)
            .filter(Boolean).join(labeled ? '; ' : ' | ');
        const only = document.createElement('td');
        only.textContent = line;
        row.replaceChildren(only);
    });
})"""

server = MCPServer("browser")
state = {"page": None, "text": "", "links": []}


# --any-site is only for the prompt-injection test in Section 12.7
ANY_SITE = "--any-site" in sys.argv


def allowed(url):
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or "\\" in url:
        return False         # not file://; Edge reads a backslash as /
    host = parts.hostname or ""
    return ANY_SITE or any(host == site or host.endswith("." + site)
                           for site in ALLOWED_SITES)


async def browser_page():
    """Start Edge on the first call; later calls reuse the same tab."""
    if state["page"] is None:
        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(channel="msedge",
                                                   headless=True)
        # a new context is a fresh, empty profile
        context = await browser.new_context(user_agent=USER_AGENT)
        state["page"] = await context.new_page()
    return state["page"]


async def load(url):
    if not allowed(url):
        return ("Error: this browser only opens pages on "
                + ", ".join(ALLOWED_SITES) + ".")
    page = await browser_page()
    state["text"], state["links"] = "", []        # forget the last page
    try:
        await page.goto(url, timeout=45000)
    except Exception:                  # too slow, or the site didn't answer
        await page.goto("about:blank")
        raise                          # the error goes back to the model
    if not allowed(page.url):          # a redirect left the allowed sites
        await page.goto("about:blank")
        return ("Error: that page redirected to a site this browser "
                "may not open.")
    # the page's <main> element if it has one, otherwise the whole body
    main = page.locator("main")
    area = main.first if await main.count() else page.locator("body")
    await area.evaluate(TABLES_AS_LINES)
    text = await area.inner_text()
    # runs of spaces and tabs become one space, and blank lines go
    text = re.sub(r"[ \t]+", " ", text)
    state["text"] = re.sub(r" ?\n\s*", "\n", text).strip()
    links, seen = [], set()
    for label, href in await area.locator("a[href]").evaluate_all(
            "links => links.map(a => [a.innerText.trim(), a.href])"):
        if len(label) > 1 and href.startswith("http") and href not in seen:
            seen.add(href)                 # skip one-letter buttons and repeats
            links.append((" ".join(label.split()), href))
    state["links"] = links
    return await view(0)


async def view(start):
    page, text = state["page"], state["text"]
    piece = text[start:start + CHUNK]
    if start + CHUNK < len(text) and "\n" in piece[CHUNK // 2:]:
        piece = piece[:piece.rfind("\n")]   # end at a line break
    links = state["links"][:LINKS]
    listed = "\n".join(f"[{n}] {label[:60]}"
                       for n, (label, _) in enumerate(links, 1))
    end = start + len(piece)
    return (f"Title: {await page.title()}\nURL: {page.url}\n"
            f"Text, characters {start:,} to {end:,} of {len(text):,}:\n"
            f"{piece}\n"
            f"Links, the first {len(links)} of {len(state['links'])}:\n"
            f"{listed}")


@server.tool(description=(
    "Open a web page in the browser and show its title, the start of its "
    "text, and its first links. Only some sites are allowed."))
async def open_page(url: Annotated[str, Field(description=(
        "The full address, starting with https://"))]) -> str:
    return await load(url)


@server.tool(description=(
    "Show more of the open page's text, starting at a character position "
    "given in an earlier reply."))
async def read_more(start: Annotated[int, Field(description=(
        "The character position to start from"))]) -> str:
    if state["page"] is None:
        return "Error: no page is open. Use open_page first."
    return await view(max(0, start))


@server.tool(description=(
    "Find a word or phrase on the open page. Shows up to 3 places where it "
    "appears, each with its character position, and the links whose text "
    "contains it, with their numbers."))
async def find_text(text: Annotated[str, Field(description=(
        "The word or phrase to look for"))]) -> str:
    if state["page"] is None:
        return "Error: no page is open. Use open_page first."
    page_text, wanted = state["text"], text.lower()
    places, at = [], page_text.lower().find(wanted)
    while at >= 0 and len(places) < 3:
        snippet = page_text[max(0, at - 150):at + 250].replace("\n", " ")
        places.append(f"At character {at:,}: ...{snippet}...")
        at = page_text.lower().find(wanted, at + len(wanted))
    links = [f"[{n}] {label[:60]}"
             for n, (label, _) in enumerate(state["links"], 1)
             if wanted in label.lower()][:5]
    return ("\n".join(places) or f"'{text}' is not in the page's text.") + (
        "\nLinks:\n" + "\n".join(links) if links else "")


@server.tool(description=(
    "Follow one of the open page's links by its number, as shown by "
    "open_page or find_text."))
async def follow_link(number: Annotated[int, Field(description=(
        "The link's number"))]) -> str:
    if not 1 <= number <= len(state["links"]):
        return f"Error: there is no link {number} on this page."
    return await load(state["links"][number - 1][1])


if __name__ == "__main__":
    server.run()                       # stdio, like Chapter 9's server

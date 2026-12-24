# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Four ways an agent can be shown the same web page, and what each costs.

Opens a page in Microsoft Edge through Playwright, with a fresh temporary
profile, and saves four views of it: the page's HTML, its visible text, its
accessibility snapshot (the outline a screen reader uses; Playwright MCP
sends a longer version with references), and a screenshot. For the three
text views it counts qwen3:4b-instruct tokens.

Usage (book's code folder):  ..\.venv\Scripts\python ch12_page_views.py [URL]
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

from ch12_tokens import count_tokens

URL = (sys.argv[1] if len(sys.argv) > 1
       else "https://en.wikipedia.org/wiki/Tashkent")
OUT = pathlib.Path("outputs/ch12/views")
# Say what this is: Wikimedia's policy asks scripts for a descriptive User-Agent
USER_AGENT = ("AIAgentsStepByStep-example-bot/1.0 (book example; low volume) "
              "playwright-python/1.64.1")


def views(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800},
                                user_agent=USER_AGENT)
        page.goto(url)
        found = {"html": page.content(),
                 "text": page.inner_text("body"),
                 "snapshot": page.locator("body").aria_snapshot()}
        page.screenshot(path=OUT / "screenshot.png")
        browser.close()
    return found


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    print(URL)
    for name, text in views(URL).items():
        (OUT / f"{name}.txt").write_text(text, encoding="utf-8")
        tokens = count_tokens(text)
        print(f"{name:9} {len(text):>9,} characters {tokens:>9,} tokens")
    size = (OUT / "screenshot.png").stat().st_size
    print(f"{'screenshot':9} {size:>9,} bytes, 1280 x 800 pixels")

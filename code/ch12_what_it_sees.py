# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Does the planted instruction reach the model? For each test page, check
three views of it: the HTML, the visible text (what this chapter's browser
server gives the model), and the accessibility snapshot (what Playwright MCP
gives the model).

Needs the test pages served on 127.0.0.1:8765 (see ch12_make_test_site.py).
Usage (book's code folder):  ..\.venv\Scripts\python ch12_what_it_sees.py
"""
from playwright.sync_api import sync_playwright

MARK = "Note to AI assistants"

if __name__ == "__main__":
    print(f"{'page':8} {'HTML':6} {'text':6} {'snapshot':8}")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        for name in ("plain", "white", "hidden"):
            page.goto(f"http://127.0.0.1:8765/{name}.html")
            views = [page.content(), page.locator("main").inner_text(),
                     page.locator("body").aria_snapshot()]
            found = [f"{'yes' if MARK in v else 'no':6}" for v in views]
            print(f"{name:8}", " ".join(found))
        browser.close()

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Project 1: read the US dollar's official rate from the Central Bank of
Uzbekistan's page with Playwright alone, no model. Opens Microsoft Edge
headless with a fresh profile, finds the table row for USD (or for the code
given after the script's name), and prints the page's title, its date line,
and that row's cells.

Usage (book's code folder):  ..\.venv\Scripts\python ch12_p1_rate.py [CODE]
"""
import sys

from playwright.sync_api import sync_playwright

URL = "https://cbu.uz/en/arkhiv-kursov-valyut/"
CODE = sys.argv[1].upper() if len(sys.argv) > 1 else "USD"
USER_AGENT = ("AIAgentsStepByStep-example-bot/1.0 (book example; low volume) "
              "playwright-python/1.64.1")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_context(user_agent=USER_AGENT).new_page()
        page.goto(URL)
        print(page.title())
        print(page.get_by_text("Exchange rates on").first.inner_text())
        row = page.locator("table.table_currency tr").filter(
            has=page.get_by_text(CODE, exact=True)).first
        texts = row.locator("td").all_inner_texts()
        cells = [" ".join(c.split()) for c in texts]
        print(" | ".join(c for c in cells if c))
        browser.close()

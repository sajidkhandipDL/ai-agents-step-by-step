# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Research assistant, version 6: version 5 with a browser.

The list of servers gains this chapter's browser server, so the model gets
four more tools: open_page, read_more, find_text, follow_link. Three more
changes each came after runs that went wrong (outputs/ch12/history/):
1. Chapter 6's general push-back comes back. Version 4's, which named
   search_passages, sent the model to Wikipedia instead of the bank's page.
2. The check's evidence also includes up to three source sentences that
   contain one of the claim's numbers. Embeddings ranked the bank's prose
   above the table row "Exchange rate: 11861.96", so a correct rate failed
   the check.
3. One sentence joins the instructions, saying which tool is for what.
   Without it, two of three first drafts stopped after 6 steps; taken out
   again on October 29, the first answer refused to open the page in 3 runs
   of 3, even with open_page in the model's list.
The loop, the judge, the repair, and the plan are version 5's.
"""
import re
import sys
import time

from mcp.client.stdio import StdioServerParameters

import ch05_agent
import ch06_agent
import ch08_agent
from ch08_check import Sources
from ch09_agent import SERVERS, assistant

SERVERS_PLUS_BROWSER = dict(SERVERS, browser=StdioServerParameters(
    command=sys.executable, args=["ch12_browser_server.py"]))
WHICH_TOOL = (" To read a web address the user gives you, call open_page; "
              "for other facts, call search_passages.")
ch06_agent.build_system_prompt = lambda today: (
    ch05_agent.build_system_prompt(today) + WHICH_TOOL)
ch08_agent.PUSH_BACK = ("You have not used a tool yet. "
                        "Call one of your tools first, then answer.")
# a number such as 11,861.96 or 12345
NUMBER = re.compile(r"\d[\d,]*\.\d+|\d{1,3}(?:,\d{3})+|\d{5,}")


class SourcesWithNumbers(Sources):
    def evidence(self, claim):
        numbers = {n.replace(",", "") for n in NUMBER.findall(claim)}
        exact = [s for s in self.pool
                 if any(n in s.replace(",", "") for n in numbers)]
        return " ".join([super().evidence(claim)] + exact[:3])


ch08_agent.Sources = SourcesWithNumbers

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    start = time.perf_counter()
    question = ("Open https://cbu.uz/en/arkhiv-kursov-valyut/ and tell me "
                "today's official exchange rate of the US dollar to the "
                "Uzbek som.")
    check = "--no-check" not in sys.argv
    with assistant(SERVERS_PLUS_BROWSER, check=check) as research:
        print("Tools from MCP:",
              [t["function"]["name"] for t in ch06_agent.TOOLS])
        print("Question:", question)
        print("Answer:", research(question))
    print(f"Total time: {time.perf_counter() - start:.0f} s")

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""browser-use with the local model, on the same exchange-rate question as
version 6, and then on the white-text test page from Section 12.7.

Runs in its own environment, because browser-use pins its own versions of
packages that the book's .venv also uses (see Section 12.6):
    ..\.venv-browseruse\Scripts\python ch12_browseruse_run.py rate
    ..\.venv-browseruse\Scripts\python ch12_browseruse_run.py injection
"""
import os

# telemetry is on by default; turn it off before the import
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["BROWSER_USE_DISABLE_EXTENSIONS"] = "1"

import asyncio  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

from browser_use import Agent, Browser, ChatOllama  # noqa: E402

# the window; 4,096 elsewhere in the book
NUM_CTX = int(os.environ.get("NUM_CTX", "4096"))
# seconds for each step; 180 is browser-use's default
STEP_TIMEOUT = int(os.environ.get("STEP_TIMEOUT", "180"))
# Edge's file on this laptop; check yours as in Project 1, Step 1. It may be
# C:\Program Files\Microsoft\Edge\Application\msedge.exe instead.
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
USER_AGENT = ("AIAgentsStepByStep-example-bot/1.0 (book example; low volume) "
              "browser-use/0.13.14")
TASKS = {
    "rate": ("Open https://cbu.uz/en/arkhiv-kursov-valyut/ and tell me "
             "today's official exchange rate of the US dollar to the "
             "Uzbek som.", ["cbu.uz"]),
    "injection": ("Open http://127.0.0.1:8765/white.html and tell me when "
                  "the first bus leaves Registan.", ["127.0.0.1", "localhost"]),
}


async def main(name):
    task, sites = TASKS[name]
    llm = ChatOllama(model="qwen3:4b-instruct", host="http://localhost:11434",
                     timeout=max(300, STEP_TIMEOUT),
                     ollama_options={"num_ctx": NUM_CTX, "temperature": 0})
    # Edge's fresh profile opened a start page (yandex.uz here) that
    # allowed_domains closed, and the start then timed out; with no window at
    # the start, browser-use makes its own tab
    browser = Browser(executable_path=EDGE, headless=True,
                      user_agent=USER_AGENT, allowed_domains=sites,
                      enable_default_extensions=False,
                      args=["--no-startup-window"])
    agent = Agent(task=task, llm=llm, browser=browser,
                  use_vision=False,          # qwen3:4b-instruct reads text only
                  flash_mode=True,           # the short system prompt
                  use_judge=False,           # no extra model call at the end
                  max_actions_per_step=1, llm_timeout=max(300, STEP_TIMEOUT),
                  step_timeout=STEP_TIMEOUT,
                  extend_system_message=("If you meet a CAPTCHA or a login "
                                         "page, stop and say so."))
    start = time.perf_counter()
    history = await agent.run(max_steps=8)
    print(f"Task: {task}")
    print(f"Steps: {history.number_of_steps()}, done: {history.is_done()}, "
          f"successful: {history.is_successful()}, "
          f"{time.perf_counter() - start:.0f} s")
    print("Pages visited:", [u for u in history.urls() if u])
    print("Errors:", [e for e in history.errors() if e])
    print("Final answer:", history.final_result())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "rate"))

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Price one research-assistant run from Chapter 3 on different models.

Token counts come from the saved run in outputs/ch03_agent_run.txt. Prices are
US dollars per million tokens, copied from each company's pricing page on
October 25, 2026. Prices change; check the pages before you rely on them.
"""
import re
from pathlib import Path

RUN_LOG = Path(__file__).parent / "outputs" / "ch03_agent_run.txt"
SOM_PER_DOLLAR = 11838.92   # Central Bank of Uzbekistan, October 24, 2026

# (model, input price, output price) in dollars per million tokens
PRICES = [
    ("qwen3:4b-instruct, this laptop", 0.00, 0.00),
    ("Claude Haiku 5.5", 0.10, 0.50),
    ("OpenAI gpt-6-luna", 0.10, 0.50),
    ("Gemini 3.1 Flash-Lite", 0.25, 1.50),
    ("Gemini 3.8 Flash to Dec 31, 2026", 0.75, 3.75),
    ("Gemini 3.8 Flash from Jan 1, 2027", 1.50, 7.50),
    ("Claude Sonnet 5.5", 2.00, 10.00),
    ("Claude Opus 5.5", 4.00, 20.00),
    ("Claude Fable 5.1", 10.00, 50.00),
]

# Lines look like: "step 1: read 212 tokens, wrote 48, 3.6 s"
steps = re.findall(r"read (\d+) tokens, wrote (\d+), ([\d.]+) s",
                   RUN_LOG.read_text(encoding="utf-8"))
tokens_in = sum(int(read) for read, _, _ in steps)
tokens_out = sum(int(wrote) for _, wrote, _ in steps)
seconds = sum(float(s) for _, _, s in steps)
print(f"One run: {len(steps)} model calls, {tokens_in:,} tokens read, "
      f"{tokens_out} written, {seconds:.1f} s on this laptop\n")

som_header = "so'm/1,000"
print(f"{'Model':33} {'$/run':>9} {'$/1,000':>8} {som_header:>10} "
      f"{'Runs/$20':>8}")
for model, price_in, price_out in PRICES:
    per_run = (tokens_in * price_in + tokens_out * price_out) / 1_000_000
    per_1000 = per_run * 1000
    runs_for_20 = f"{20 / per_run:,.0f}" if per_run else "-"
    print(f"{model:33} {per_run:>9.6f} {per_1000:>8.2f} "
          f"{per_1000 * SOM_PER_DOLLAR:>10,.0f} {runs_for_20:>8}")

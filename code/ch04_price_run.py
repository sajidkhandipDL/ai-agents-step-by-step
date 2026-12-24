# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project: price one saved run of the research assistant.

    py -X utf8 ch04_price_run.py my_run.txt 0.10 0.50

The two numbers are the model's prices for reading and for writing, in
US dollars per million tokens, from the company's own pricing page.
"""
import re
import sys
from pathlib import Path


def read_log(path):
    """PowerShell's > saves UTF-16 on some PCs and UTF-8 on others."""
    raw = Path(path).read_bytes()
    return raw.decode("utf-16" if raw[:2] == b"\xff\xfe" else "utf-8-sig")


log, price_in, price_out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
steps = re.findall(r"read (\d+) tokens, wrote (\d+)", read_log(log))
if not steps:
    sys.exit(f"No lines like 'read 212 tokens, wrote 48' in {log}")
tokens_in = sum(int(read) for read, _ in steps)
tokens_out = sum(int(wrote) for _, wrote in steps)
cost_in = tokens_in * price_in / 1_000_000
cost_out = tokens_out * price_out / 1_000_000
print(f"Model calls:     {len(steps)}")
print(f"Tokens read:     {tokens_in:,}  cost ${cost_in:.6f}")
print(f"Tokens written:  {tokens_out:,}  cost ${cost_out:.6f}")
print(f"One run:         ${cost_in + cost_out:.6f}")
print(f"1,000 runs:      ${(cost_in + cost_out) * 1000:.2f}")

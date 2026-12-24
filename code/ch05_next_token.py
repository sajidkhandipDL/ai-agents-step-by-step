# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The model's five most likely first tokens for the naming prompt.

Asks Ollama for log probabilities ("logprobs") and turns them into percentages.
At temperature 0 the model always takes the top one.
"""
import json
import math
import urllib.request

from ch05_temperature import MODEL, PROMPT

body = {"model": MODEL, "stream": False,
        "logprobs": True, "top_logprobs": 5,
        "options": {"temperature": 0, "seed": 42, "num_predict": 1},
        "messages": [{"role": "user", "content": PROMPT}]}
request = urllib.request.Request(
    "http://localhost:11434/api/chat",
    data=json.dumps(body).encode("utf-8"),
    headers={"Content-Type": "application/json"})
with urllib.request.urlopen(request, timeout=600) as response:
    first = json.load(response)["logprobs"][0]

print("Prompt:", PROMPT)
print("Most likely first tokens:")
for candidate in first["top_logprobs"]:
    share = math.exp(candidate["logprob"]) * 100
    print(f"  {candidate['token']!r:12} {share:5.1f}%")

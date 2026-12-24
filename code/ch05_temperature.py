# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Same prompt, five times, at two settings: temperature 0 with a fixed seed,
and the model's own defaults (temperature 0.7, no seed set).
"""
import json
import urllib.request

MODEL = "qwen3:4b-instruct"
PROMPT = ("Suggest one name for a research assistant program. "
          "Reply with the name only.")


def ask(options):
    body = {"model": MODEL, "stream": False,
            "messages": [{"role": "user", "content": PROMPT}]}
    if options:
        body["options"] = options
    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)["message"]["content"].strip()


if __name__ == "__main__":
    for label, options in (("temperature 0, seed 42", {"temperature": 0,
                                                        "seed": 42}),
                           ("model defaults", None)):
        names = [ask(options) for _ in range(5)]
        print(f"{label}: {len(set(names))} different")
        for name in names:
            print("   ", name)

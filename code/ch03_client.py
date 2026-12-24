# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Talks to the language model.

To use a different model, change this file; the agent code stays the same.
"""
import json
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:4b-instruct"


def chat(messages, tools=None):
    """Send the conversation so far; get back the model's reply and usage."""
    body = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 4096},
    }
    if tools:
        body["tools"] = tools
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        data = json.load(response)
    usage = {
        "prompt_tokens": data.get("prompt_eval_count", 0),
        "output_tokens": data.get("eval_count", 0),
        "seconds": data.get("total_duration", 0) / 1e9,
    }
    return data["message"], usage

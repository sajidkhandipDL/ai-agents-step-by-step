# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Show that a list of chat messages is turned into one plain string.

Sends the same system prompt and question twice: once as a message list to
/api/chat, once as a hand-written string to /api/generate with "raw" set,
which skips Ollama's own formatting. Same tokens in means same answer out.
"""
import json
import urllib.request

MODEL = "qwen3:4b-instruct"
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096}
SYSTEM = "You are a research assistant. Answer in one sentence."
QUESTION = "Who won the 2026 FIFA World Cup?"


def post(path, body):
    request = urllib.request.Request(
        "http://localhost:11434" + path,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


as_messages = post("/api/chat", {
    "model": MODEL, "stream": False, "options": OPTIONS,
    "messages": [{"role": "system", "content": SYSTEM},
                 {"role": "user", "content": QUESTION}]})

# The same conversation, written out the way the model's template does it.
as_text = ("<|im_start|>system\n" + SYSTEM + "<|im_end|>\n"
           "<|im_start|>user\n" + QUESTION + "<|im_end|>\n"
           "<|im_start|>assistant\n")
as_string = post("/api/generate", {
    "model": MODEL, "stream": False, "options": OPTIONS,
    "raw": True, "prompt": as_text})

print("The string the model reads:")
print(as_text)
print("As messages:  read", as_messages["prompt_eval_count"], "tokens")
print("  answer:", as_messages["message"]["content"])
print("As a string:  read", as_string["prompt_eval_count"], "tokens")
print("  answer:", as_string["response"])

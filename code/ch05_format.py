# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Ask for the answer as JSON: once by asking in the prompt, once with a schema.

Uses five questions whose Wikipedia search results were saved beforehand
(outputs/ch05_sources.json), so every run reads exactly the same text.
For each reply the program checks four things: Is it valid JSON? Does it
have the three keys? Is the quote really in the search results, word for
word? Is the answer right?
"""
import json
import urllib.request

MODEL = "qwen3:4b-instruct"
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096}
SYSTEM = ("You are a research assistant. Answer the question using only the "
          "search results you are given. Reply with JSON only, with three "
          "keys: \"answer\" (one sentence), \"article\" (the title of the "
          "article you used), and \"quote\" (the sentence from the search "
          "results that supports your answer, copied word for word). If the "
          "search results don't contain the answer, set \"answer\" to "
          "\"not in the search results\" and \"quote\" to \"\".")
SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"},
                   "article": {"type": "string"},
                   "quote": {"type": "string"}},
    "required": ["answer", "article", "quote"],
}
# What a right answer must contain, question by question.
EXPECTED = ["Spain", "2025", "not in the search results", "4", "Tesauro"]


def ask(question, results, schema=None):
    body = {"model": MODEL, "stream": False, "options": OPTIONS,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": question +
                 "\n\nSearch results:\n" + results}]}
    if schema:
        body["format"] = schema     # Ollama only lets it write valid JSON
    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)["message"]["content"]


def check(reply, results, expected):
    """Return (valid JSON, has keys, quote found, answer right)."""
    try:
        data = json.loads(reply)
    except json.JSONDecodeError:
        return False, False, False, False
    keys = (isinstance(data, dict)
            and {"answer", "article", "quote"} <= set(data))
    if not keys:
        return True, False, False, False
    flat = " ".join(results.split())
    quote = " ".join(str(data["quote"]).split())
    quote_ok = quote in flat if quote else \
        data["answer"] == "not in the search results"
    return True, True, quote_ok, expected.lower() in data["answer"].lower()


sources = json.load(open("outputs/ch05_sources.json", encoding="utf-8"))
replies = {}
for method, schema in (("prompt only", None), ("prompt + schema", SCHEMA)):
    print(f"== {method}")
    replies[method] = []
    for item, expected in zip(sources, EXPECTED):
        reply = ask(item["question"], item["search_results"], schema)
        replies[method].append(reply)
        marks = ["yes" if ok else "NO" for ok in
                 check(reply, item["search_results"], expected)]
        print(f"{item['question'][:40]:42} JSON {marks[0]:3} keys {marks[1]:3}"
              f" quote {marks[2]:3} right {marks[3]}")

with open("outputs/ch05_format_replies.json", "w", encoding="utf-8") as f:
    json.dump(replies, f, indent=1, ensure_ascii=False)

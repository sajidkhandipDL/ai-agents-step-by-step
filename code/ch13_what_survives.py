# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What survives each wire into Ollama: /api/chat against /v1.

Since Chapter 3 the book has sent {"temperature": 0, "seed": 42,
"num_ctx": 4096} to /api/chat. This script asks each path for a context
of 8,192 tokens instead, then reads back the context the server really
loaded, from /api/ps. The model is unloaded before every attempt, so
each number is that path's own doing.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_what_survives.py
"""
import json
import time
import urllib.request

HOST = "http://localhost:11434"
MODEL = "qwen3:4b-instruct"
ASK = 8192                      # the context each path will ask for
QUESTION = "Reply with the single word: ready."


def post(path, body):
    """POST json to Ollama and return the reply as a dictionary."""
    request = urllib.request.Request(
        HOST + path, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


def unload():
    """Drop the model from memory, so the next call loads it fresh."""
    post("/api/generate", {"model": MODEL, "keep_alive": 0})
    for _ in range(40):
        if not loaded():
            return
        time.sleep(0.25)
    raise RuntimeError("the model would not unload")


def loaded():
    """What /api/ps says is in memory right now."""
    with urllib.request.urlopen(HOST + "/api/ps", timeout=30) as reply:
        return json.load(reply).get("models", [])


def context_now():
    """The context length of the loaded model, or None if none is."""
    models = loaded()
    return models[0].get("context_length") if models else None


def book_client():
    """Chapter 3's own call: native /api/chat, options object."""
    post("/api/chat", {
        "model": MODEL, "stream": False,
        "messages": [{"role": "user", "content": QUESTION}],
        "options": {"temperature": 0, "seed": 42, "num_ctx": ASK}})


def langgraph_client():
    """LangGraph's model object, from langchain-ollama."""
    from langchain_ollama import ChatOllama
    ChatOllama(model=MODEL, temperature=0, seed=42,
               num_ctx=ASK).invoke(QUESTION)


def agno_client():
    """Agno's model object, options passed straight through.

    Agno's response() takes its own Message objects, not dictionaries:
    a plain dict raises AttributeError: 'dict' object has no attribute
    'log'.
    """
    from agno.models.message import Message
    from agno.models.ollama import Ollama
    Ollama(id=MODEL, host=HOST, options={
        "temperature": 0, "seed": 42, "num_ctx": ASK}).response(
        messages=[Message(role="user", content=QUESTION)])


def openai_client():
    """The OpenAI-compatible path, with the options in extra_body."""
    from openai import OpenAI
    OpenAI(base_url=HOST + "/v1", api_key="not-needed").chat.completions \
        .create(model=MODEL, temperature=0, seed=42,
                messages=[{"role": "user", "content": QUESTION}],
                extra_body={"options": {"num_ctx": ASK}})


PATHS = [("Chapter 3's own client", "/api/chat", book_client),
         ("LangGraph (langchain-ollama)", "/api/chat", langgraph_client),
         ("Agno", "/api/chat", agno_client),
         ("OpenAI-compatible client", "/v1", openai_client)]

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Asking every path for num_ctx {ASK}, model {MODEL}\n")
    print(f"{'Client':<30} {'Wire':<12} {'Loaded':>8}  Kept?")
    for name, wire, call in PATHS:
        unload()
        call()
        got = context_now()
        kept = "yes" if got == ASK else "no"
        print(f"{name:<30} {wire:<12} {str(got):>8}  {kept}")
    unload()
    print("\nModel unloaded again.")

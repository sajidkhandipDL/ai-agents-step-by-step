# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Count how many tokens a text is for qwen3:4b-instruct, using Ollama itself.

Ollama has no "count tokens" call, but every reply says how many prompt tokens
it read (prompt_eval_count). Sending the text raw, in pieces that fit the
4,096-token window, and adding up those counts gives the size of the whole.
"""
import httpx

OLLAMA = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen3:4b-instruct"
PIECE = 6000              # characters a request; under 4,096 tokens in English


def pieces(text, size=PIECE):
    """Cut text into pieces of at most size characters, at line breaks
    when possible."""
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):                      # not the last piece
            cut = text.rfind("\n", start, end)   # its last line break
            if cut > start:
                end = cut + 1                    # keep the break in this piece
        yield text[start:end]
        start = end


def count_tokens(text):
    total = 0
    with httpx.Client(timeout=120) as http:
        for piece in pieces(text):
            request = {"model": MODEL, "prompt": piece, "raw": True,
                       "stream": False,
                       "options": {"num_predict": 1, "num_ctx": 4096}}
            reply = http.post(OLLAMA, json=request).json()
            if "prompt_eval_count" not in reply:   # seen once here; ask again
                reply = http.post(OLLAMA, json=request).json()
            total += reply["prompt_eval_count"]
    return total


if __name__ == "__main__":
    print(count_tokens("Tashkent is the capital of Uzbekistan."))

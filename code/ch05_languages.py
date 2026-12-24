# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same question in four languages: how many tokens, and what comes back.

One call each, no tools, temperature 0. An empty message first measures the
markers the template wraps around every message, so they can be subtracted.
num_predict caps each answer at 400 tokens: without it, one answer ran for
over five minutes and 4,000 tokens before it was stopped by hand.
"""
import json
import urllib.request

MODEL = "qwen3:4b-instruct"
QUESTIONS = {
    "English": "Who won the 2026 FIFA World Cup?",
    "Uzbek (Latin)": "2026-yilgi FIFA Jahon chempionatida kim g'olib bo'ldi?",
    "Uzbek (Cyrillic)": "2026-йилги ФИФА Жаҳон чемпионатида ким ғолиб бўлди?",
    "Russian": "Кто выиграл чемпионат мира ФИФА 2026 года?",
}


def ask(question):
    body = {"model": MODEL, "stream": False,
            "options": {"temperature": 0, "seed": 42, "num_ctx": 4096,
                        "num_predict": 400},
            "messages": [{"role": "user", "content": question}]}
    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        data = json.load(response)
    return (data["prompt_eval_count"], data["eval_count"],
            data["done_reason"], data["message"]["content"])


overhead, _, _, _ = ask("")         # an empty message: the markers alone
print(f"Markers around every message: {overhead} tokens\n")
answers = {}
for language, question in QUESTIONS.items():
    read, wrote, reason, answer = ask(question)
    answers[language] = answer
    print(f"{language:17} {len(question):2} characters = "
          f"{read - overhead:2} tokens; answer {wrote:3} tokens ({reason})",
          flush=True)
    print("   ", answer.replace("\n", " ")[:72], flush=True)

with open("outputs/ch05_languages_answers.json", "w", encoding="utf-8") as f:
    json.dump(answers, f, indent=1, ensure_ascii=False)

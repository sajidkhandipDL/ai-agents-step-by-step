# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""One question, five passages: which passage does the vector math rank first?

The question is asked in English and in Uzbek; the passages stay in English.
The passages are sentences from Wikipedia saved in outputs/ch05_sources.json,
ranked twice: as bare sentences, and with their article's title in front.
"""
from ch07_embeddings import cosine, embed, embed_query

PASSAGES = [
    "On 5 June 2025, they qualified for the finals for the first time after "
    "an 0–0 away draw with the United Arab Emirates.",
    "The group consisted of Portugal, DR Congo, Uzbekistan, and Colombia.",
    "Bhutan, South Sudan, Gibraltar and Kosovo made their FIFA World Cup "
    "qualification debuts.",
    "AlphaGo won all but the fourth game; all games were won by resignation.",
    "Shakey the Robot was the first general-purpose mobile robot able to "
    "reason about its own actions.",
]
TITLES = ["Uzbekistan at the FIFA World Cup", "2026 FIFA World Cup Group K",
          "2018 FIFA World Cup qualification", "AlphaGo versus Lee Sedol",
          "Shakey the robot"]
QUESTIONS = {
    "English": "When did Uzbekistan first qualify for a FIFA World Cup?",
    "Uzbek": "O'zbekiston FIFA jahon chempionatiga birinchi marta qachon "
             "yo'llanma oldi?",
}

first = embed(PASSAGES[:1])[0]
print(f"Passage 1 became {len(first)} numbers, starting "
      f"{', '.join(f'{x:.3f}' for x in first[:5])}")
titled = [f"{t}: {p}" for t, p in zip(TITLES, PASSAGES)]
for label, texts in (("bare sentences", PASSAGES),
                     ("title in front", titled)):
    vectors = embed(texts)
    for language, question in QUESTIONS.items():
        q = embed_query(question)
        ranked = sorted(((cosine(q, v), p)
                         for v, p in zip(vectors, PASSAGES)), reverse=True)
        print(f"\n{label}, {language} question:")
        for score, passage in ranked:
            print(f"   {score:.3f}  {passage[:60]}")

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""search_passages() step by step, with counts and timings, for one query."""
import time

import ch07_tools
from ch07_embeddings import cosine, embed, embed_query

QUERY = "Uzbekistan World Cup first goal"

start = time.time()
hits = ch07_tools.fetch({"action": "query", "list": "search",
                         "srsearch": QUERY, "srlimit": ch07_tools.ARTICLES,
                         "format": "json"})["query"]["search"]
titles = [h["title"] for h in hits]
print(f"1. Search: {len(titles)} articles, {time.time() - start:.1f} s")
for title in titles:
    print("     ", title)

start = time.time()
chunks = [p for t in titles for p in ch07_tools.paragraphs(t)]
print(f"2. Read in full and split: {len(chunks)} paragraphs of 80+ "
      f"characters, {time.time() - start:.1f} s")

start = time.time()
vectors = []
for i in range(0, len(chunks), 32):
    vectors += embed(chunks[i:i + 32])
print(f"3. Embed: {len(vectors)} vectors of {len(vectors[0])} numbers, "
      f"{time.time() - start:.1f} s")

start = time.time()
q = embed_query(QUERY)
scored = sorted(zip((cosine(q, v) for v in vectors), chunks), reverse=True)
print(f"4. Rank by cosine similarity: {time.time() - start:.1f} s")
print(f"5. Hand the top {ch07_tools.PASSAGES} to the model:")
for score, chunk in scored[:ch07_tools.PASSAGES]:
    print(f"   {score:.3f}  {chunk[:66]}")

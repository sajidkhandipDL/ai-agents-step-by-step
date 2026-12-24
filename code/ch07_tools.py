# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Retrieval for the research assistant: search Wikipedia, read the whole
articles, and return only the paragraphs closest to the query.

Wikimedia asks programs to send requests one at a time and to identify
themselves (add your own contact details to HEADERS in ch03_tools.py).
A busy server answers 429, "Too Many Requests"; then this code waits.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from ch03_tools import API, HEADERS
from ch06_tools import describe
from ch07_embeddings import cosine, embed, embed_query

ARTICLES = 10       # how many search results to read in full
PASSAGES = 4        # how many paragraphs to hand back to the model
_articles = {}      # title -> paragraphs, so no article is fetched twice
_vectors = {}       # paragraph -> vector, so nothing is embedded twice


def fetch(params, tries=4):
    """One Wikipedia API request; on 429, wait 10, 20, then 40 s and retry."""
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == tries - 1:
                raise
            time.sleep(10 * 2 ** attempt)


def paragraphs(title):
    """The article's paragraphs, each with the title in front of it."""
    if title not in _articles:
        pages = fetch({"action": "query", "prop": "extracts",
                       "explaintext": 1, "titles": title,
                       "format": "json"})["query"]["pages"]
        text = next(iter(pages.values())).get("extract", "")
        _articles[title] = [f"{title}: {p}" for p in text.split("\n")
                            if len(p) >= 80]
    return _articles[title]


def search_passages(query):
    """The PASSAGES paragraphs, from the top ARTICLES results, nearest query."""
    found = fetch({"action": "query", "list": "search", "srsearch": query,
                   "srlimit": ARTICLES, "format": "json"})
    hits = found.get("query", {}).get("search", [])   # errors carry no hits
    chunks = [p for hit in hits for p in paragraphs(hit["title"])]
    if not chunks:
        return "No Wikipedia articles found."
    new = [c for c in chunks if c not in _vectors]
    for start in range(0, len(new), 32):          # embed in batches of 32
        batch = new[start:start + 32]
        _vectors.update(zip(batch, embed(batch)))
    q = embed_query(query)
    ranked = sorted(chunks, key=lambda c: cosine(q, _vectors[c]),
                    reverse=True)
    return "\n\n".join(ranked[:PASSAGES])


SEARCH_PASSAGES = describe(
    "search_passages",
    "Search English Wikipedia, read the top 10 articles in full, and return "
    "the 4 paragraphs that best match the query, each starting with its "
    "article's title. Use it for facts about people, places, events, and "
    "dates.",
    "query", "A few keywords, such as 'Uzbekistan World Cup group'; "
             "Wikipedia's search matches words, not whole questions")

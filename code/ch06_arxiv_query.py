# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same words sent to arXiv two ways: as one loose query, and with
every word required (AND). Prints the top three titles for each.
"""
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from ch06_tools import ARXIV, ATOM, HEADERS

WORDS = "language model agents agent-based simulation"


def top_titles(search_query):
    url = ARXIV + "?" + urllib.parse.urlencode({
        "search_query": search_query, "max_results": 3,
        "sortBy": "relevance"})
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        feed = ET.fromstring(response.read())
    return [(" ".join(e.find(ATOM + "title").text.split()),
             e.find(ATOM + "published").text[:10])
            for e in feed.findall(ATOM + "entry")]


for label, query in (("loose", "all:" + WORDS),
                     ("every word", " AND ".join(
                         "all:" + w for w in WORDS.split()))):
    print(f"{label}: {query}")
    for title, published in top_titles(query):
        print(f"   {published}  {title[:62]}")
    time.sleep(3)                       # arXiv: one request per 3 seconds

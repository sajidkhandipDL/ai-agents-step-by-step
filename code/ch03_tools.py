# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The research assistant's first tool: a free Wikipedia search, no key."""
import json
import urllib.parse
import urllib.request

API = "https://en.wikipedia.org/w/api.php"
# Wikipedia asks every program that uses its API to name itself.
HEADERS = {"User-Agent": "AIAgentsStepByStep/0.1 (book example code)"}


def _get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def wikipedia_search(query):
    """Return the top 3 article titles, each with the start of its intro."""
    hits = _get({"action": "query", "list": "search", "srsearch": query,
                 "srlimit": 3, "format": "json"})
    titles = [h["title"] for h in hits["query"]["search"]]
    if not titles:
        return "No Wikipedia articles found."
    pages = _get({"action": "query", "prop": "extracts", "exintro": 1,
                  "explaintext": 1, "titles": "|".join(titles),
                  "format": "json"})["query"]["pages"].values()
    intro = {p["title"]: p.get("extract", "") for p in pages}
    return "\n\n".join(f"{t}: {intro.get(t, '')[:700]}" for t in titles)


# What the model is told about the tool: its name, what it does,
# and the arguments it takes, written as JSON Schema.
TOOLS = [{
    "type": "function",
    "function": {
        "name": "wikipedia_search",
        "description": ("Search English Wikipedia and return the top 3 "
                        "matching articles with a short extract of each."),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string",
                          "description": "What to search for"},
            },
            "required": ["query"],
        },
    },
}]

# Tool name -> the Python function that does the work.
RUN = {"wikipedia_search": wikipedia_search}

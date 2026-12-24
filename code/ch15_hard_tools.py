# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The same three tools, described in a way that asks the model for more.

Chapter 6's tool descriptions ask for one string each: a query, or an
expression. That is the easiest schema a model can be given, and Section
15.4 found every rung of the ladder down to 0.6B filling it in correctly.
So the question of whether a smaller model can drive tools cannot be
answered with those three descriptions; it can only be answered by asking
for more.

These three do the same work and ask for three required arguments each,
four for `search_articles`, with the shapes that a real tool schema uses
and Chapter 6's does not: an integer, a value from a fixed list, and a
boolean. Every argument is required, and every one of them changes what
comes back - a description that promises the model an argument and then
ignores it is a bug, not a harder schema. Nothing else changes: same
sources underneath, same network, same model settings, so the difference
a run shows is the difference the schema made.

    py -X utf8 ch15_hard_tools.py            # checks the three by hand
"""
import json
import urllib.parse
import urllib.request

from ch03_tools import HEADERS
from ch06_tools import arxiv_search as _arxiv
from ch06_tools import calculate as _calculate

LANGUAGES = ["en", "simple"]
SORTS = ["relevance", "lastUpdatedDate"]


def _wiki(host, params):
    """One call to a Wikipedia API, with Chapter 3's User-Agent."""
    url = f"https://{host}/w/api.php?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def search_articles(query, results, language, extracts):
    """Wikipedia, with all three extra arguments actually honoured.

    `language` picks the site, `results` the number of articles, and
    `extracts` whether each article comes back with the start of its
    intro or as a title on its own. Chapter 3's `wikipedia_search` does
    none of the three: it is English, three articles, always with
    extracts. Honouring them means calling the API here rather than
    reusing that function, because an argument a tool advertises and
    then discards would make this schema dishonest, not harder.
    """
    if language not in LANGUAGES:
        return (f"Error: language must be one of {LANGUAGES}, "
                f"not {language!r}.")
    try:
        count = max(1, min(int(results), 5))
    except (TypeError, ValueError):
        return f"Error: results must be a whole number, not {results!r}."
    host = ("en.wikipedia.org" if language == "en"
            else "simple.wikipedia.org")
    found = _wiki(host, {"action": "query", "list": "search",
                         "srsearch": query, "srlimit": count,
                         "format": "json"})
    titles = [hit["title"] for hit in found["query"]["search"]]
    if not titles:
        return f"No articles found on {host} for {query!r}."
    if not extracts:                       # titles only, as asked
        return "\n".join(titles)
    pages = _wiki(host, {"action": "query", "prop": "extracts",
                         "exintro": 1, "explaintext": 1,
                         "titles": "|".join(titles),
                         "format": "json"})["query"]["pages"]
    intro = {p["title"]: p.get("extract", "") for p in pages.values()}
    return "\n\n".join(f"{t}: {intro.get(t, '')[:700]}" for t in titles)


def search_papers(query, max_results, sort_by):
    """arXiv, with the sort order and the count as real arguments."""
    if sort_by not in SORTS:
        return f"Error: sort_by must be one of {SORTS}, not {sort_by!r}."
    try:
        count = int(max_results)
    except (TypeError, ValueError):
        return (f"Error: max_results must be a whole number, "
                f"not {max_results!r}.")
    return _arxiv(query, max_results=max(1, min(count, 5)))


def compute(expression, round_to, show_steps):
    """Arithmetic, with a rounding place and a flag for the working."""
    try:
        places = int(round_to)
    except (TypeError, ValueError):
        return f"Error: round_to must be a whole number, not {round_to!r}."
    exact = _calculate(expression)
    if exact.startswith("Error"):
        return exact
    try:
        rounded = f"{round(float(exact), places):,}"
    except ValueError:
        return exact
    if show_steps:
        return f"{expression} = {exact}, rounded to {places} places: {rounded}"
    return rounded


def describe_hard(name, description, arguments):
    """One tool description with several required arguments.

    `describe` in ch06_tools.py takes exactly one argument, because that
    is all Chapter 6 needed. This takes a list of
    (name, JSON Schema fragment, description) and marks them all
    required, which is what makes this schema the harder one.
    """
    properties = {}
    for argument, schema, text in arguments:
        properties[argument] = dict(schema, description=text)
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties,
                       "required": [a for a, _, _ in arguments]}}}


TOOLS = [
    describe_hard(
        "search_articles",
        "Search Wikipedia and return matching articles. Use it for "
        "facts about people, places, events, and dates.",
        [("query", {"type": "string"}, "What to search for"),
         ("results", {"type": "integer", "minimum": 1, "maximum": 5},
          "How many articles to return, 1 to 5"),
         ("language", {"type": "string", "enum": LANGUAGES},
          'Which Wikipedia: "en" for English, "simple" for Simple '
          "English"),
         ("extracts", {"type": "boolean"},
          "True to include an extract of each article, false for titles "
          "only")]),
    describe_hard(
        "search_papers",
        "Search arXiv for research papers. Use it when the question asks "
        "for papers or research.",
        [("query", {"type": "string"},
          "Words to search paper titles and summaries for"),
         ("max_results", {"type": "integer", "minimum": 1, "maximum": 5},
          "How many papers to return, 1 to 5"),
         ("sort_by", {"type": "string", "enum": SORTS},
          'How to sort: "relevance" or "lastUpdatedDate"')]),
    describe_hard(
        "compute",
        "Work out an arithmetic expression exactly, for example "
        "(2+3)*4.",
        [("expression", {"type": "string"},
          "The arithmetic to work out"),
         ("round_to", {"type": "integer", "minimum": 0, "maximum": 10},
          "How many decimal places to round the answer to"),
         ("show_steps", {"type": "boolean"},
          "True to show the exact value as well as the rounded one")]),
]

RUN = {"search_articles": search_articles, "search_papers": search_papers,
       "compute": compute}
# What a call must carry to count as usable, for ch15_bench.py.
REQUIRED = {"search_articles": ["query", "results", "language", "extracts"],
            "search_papers": ["query", "max_results", "sort_by"],
            "compute": ["expression", "round_to", "show_steps"]}
TYPES = {"query": str, "results": int, "language": str, "extracts": bool,
         "max_results": int, "sort_by": str, "expression": str,
         "round_to": int, "show_steps": bool}


if __name__ == "__main__":
    print(compute("30000 * 0.0002057 * 11838.92", 2, True))
    print(compute("2+2", "nonsense", False))
    print(search_articles("Tashkent", 2, "en", False))
    print(search_articles("Tashkent", 1, "simple", True)[:200])
    print(search_articles("Tashkent", 1, "klingon", True)[:200])
    print(search_papers("agent based simulation", 1, "newest")[:120])
    print(len(TOOLS), "tools,",
          sum(len(v) for v in REQUIRED.values()), "required arguments")

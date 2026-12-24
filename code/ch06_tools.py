# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Two more tools for the research assistant: a paper search and a calculator.

arxiv_search uses arXiv's free API (no key). arXiv asks programs to make no
more than one request every three seconds, so the function waits if needed.
calculate works out arithmetic without running arbitrary Python.
"""
import ast
import operator
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from ch03_tools import HEADERS, wikipedia_search

ARXIV = "https://export.arxiv.org/api/query"
ATOM = "{http://www.w3.org/2005/Atom}"
_last_arxiv_call = 0.0


def arxiv_search(query, max_results=3):
    """Return title, authors, date, link, and summary start for each paper."""
    global _last_arxiv_call
    wait = 3 - (time.time() - _last_arxiv_call)
    if wait > 0:
        time.sleep(wait)                  # arXiv's rule: 1 request per 3 s
    _last_arxiv_call = time.time()
    # Every word must appear: "all:language AND all:model AND ..."
    search = " AND ".join("all:" + word for word in query.split())
    url = ARXIV + "?" + urllib.parse.urlencode({
        "search_query": search, "start": 0,
        "max_results": max_results, "sortBy": "relevance"})
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        feed = ET.fromstring(response.read())
    papers = []
    for entry in feed.findall(ATOM + "entry"):
        title = " ".join(entry.find(ATOM + "title").text.split())
        names = [a.find(ATOM + "name").text
                 for a in entry.findall(ATOM + "author")]
        authors = ", ".join(names[:3]) + (" et al." if len(names) > 3 else "")
        date = entry.find(ATOM + "published").text[:10]
        link = entry.find(ATOM + "id").text
        summary = " ".join(entry.find(ATOM + "summary").text.split())
        papers.append(f"{title} ({authors}, {date}) {link}\n{summary[:300]}")
    return "\n\n".join(papers) or "No arXiv papers found."


OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub,
             ast.Mult: operator.mul, ast.Div: operator.truediv,
             ast.Pow: operator.pow, ast.USub: operator.neg}


def _evaluate(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](_evaluate(node.left),
                                        _evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ValueError("only numbers and + - * / ** ( ) are allowed")


def calculate(expression):
    """Work out an arithmetic expression; report errors as text."""
    try:
        return str(_evaluate(ast.parse(expression, mode="eval").body))
    except (SyntaxError, ValueError, ZeroDivisionError) as error:
        return f"Error: {error}. Expression received: {expression}"


def describe(name, description, argument, argument_description):
    """One tool description in the format Ollama expects."""
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object",
                       "properties": {argument: {
                           "type": "string",
                           "description": argument_description}},
                       "required": [argument]}}}


TOOLS = [
    describe("wikipedia_search",
             "Search English Wikipedia and return the top 3 matching "
             "articles with a short extract of each. Use it for facts "
             "about people, places, events, and dates.",
             "query", "What to search for"),
    describe("arxiv_search",
             "Search arXiv for research papers and return the top 3, with "
             "title, authors, date, link, and the start of the summary. "
             "Use it when the question asks for papers or research.",
             "query", "Words to search paper titles and summaries for"),
    describe("calculate",
             "Work out an arithmetic expression exactly, for example "
             "'1302 * 0.10 + 151 * 0.50'. Use ** for powers. Use it "
             "for any calculation instead of doing it in your head.",
             "expression", "The arithmetic expression"),
]
RUN = {"wikipedia_search": wikipedia_search, "arxiv_search": arxiv_search,
       "calculate": calculate}

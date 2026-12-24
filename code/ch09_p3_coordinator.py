# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Project 3: a coordinator that finds the right agent by its Agent Card,
gives it real Uzbek text, and checks what comes back."""
import asyncio
import json
import logging
import re
import urllib.parse
import urllib.request

import httpx

from a2a.client import ClientConfig, create_client
from a2a.helpers import get_stream_response_text, new_text_message
from a2a.types import Role, SendMessageRequest
from ch03_tools import HEADERS
from ch09_p1_alphabet_server import convert

AGENTS = ["http://127.0.0.1:9999", "http://127.0.0.1:9998"]
PATTERN = "[OoGg][ʻ‘'`]|[Ss][Hh]|[Cc][Hh]"   # what convert() rewrites


def uzbek_wikipedia_intro(title):
    """The first paragraph of an article on Uzbek Wikipedia (1995 alphabet)."""
    query = urllib.parse.urlencode({
        "action": "query", "prop": "extracts", "exintro": 1,
        "explaintext": 1, "titles": title, "format": "json"})
    request = urllib.request.Request(
        "https://uz.wikipedia.org/w/api.php?" + query, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        page = next(iter(json.load(response)["query"]["pages"].values()))
    return page["extract"].split("\n")[0]


async def find_agent(http, tag):
    """The first agent whose Agent Card lists a skill with this tag."""
    for url in AGENTS:
        card = (await http.get(f"{url}/.well-known/agent-card.json")).json()
        print(f"{url}: {card['name']}, skill tags "
              f"{[t for s in card['skills'] for t in s['tags']]}")
        if any(tag in skill["tags"] for skill in card["skills"]):
            return url, card["name"]
    raise LookupError(f"no agent offers a skill tagged {tag!r}")


async def ask(http, url, text):
    """Send one A2A message; return the text of the finished task."""
    client = await create_client(url, ClientConfig(streaming=False,
                                                   httpx_client=http))
    request = SendMessageRequest(message=new_text_message(text,
                                                          role=Role.ROLE_USER))
    answer = ""
    async for event in client.send_message(request):
        answer = get_stream_response_text(event) or answer
    await client.close()
    return answer


async def main():
    logging.disable(logging.INFO)          # hide the libraries' request logs
    text = uzbek_wikipedia_intro("Toshkent")
    print("Uzbek Wikipedia, 'Toshkent':", text[:300], "\n")
    async with httpx.AsyncClient(timeout=900) as http:
        url, name = await find_agent(http, "uzbek")
        print(f"\nChosen: {name} at {url}\n")
        edited = await ask(http, url, text)
    print("Agent's result:", edited[:300], "\n")
    expected = convert(text)
    print("Same as the tool's own output:", edited.strip() == expected.strip())
    print("Letters rewritten:", len(re.findall(PATTERN, text)))


if __name__ == "__main__":
    asyncio.run(main())

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Searches the official MCP registry and prints what each search returns.

The registry at registry.modelcontextprotocol.io is a list of servers
people have published, not a list of servers anyone has checked. This
script asks it five questions and prints the answers, so a reader can
see the difference for themselves. It needs no account and no key.

Run from this folder:

  ..\\.venv\\Scripts\\python -X utf8 appendix_b_registry.py
"""
import json
import urllib.parse
import urllib.request

API = "https://registry.modelcontextprotocol.io/v0/servers"
# A descriptive User-Agent, as this book's browser rules require, with
# no address and nothing about the person running it.
AGENT = "ai-agents-book-appendix-b (educational book research)"
SEARCHES = ["io.github.modelcontextprotocol", "mcp-server-fetch",
            "server-filesystem", "filesystem", "memory"]


def search(term):
    url = f"{API}?search={urllib.parse.quote(term)}&limit=5"
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


for term in SEARCHES:
    found = search(term)
    names = []
    for entry in found["servers"]:
        server = entry["server"]
        packages = server.get("packages") or []
        where = ", ".join(p.get("registryType", "?") for p in packages)
        remote = ", ".join(r.get("type", "?")
                           for r in (server.get("remotes") or []))
        names.append(f"    {server['name']} {server.get('version', '')}"
                     f" [{where or remote or 'no package listed'}]")
    print(f"search={term!r} returned {found['metadata'].get('count')}")
    print("\n".join(names) if names else "    nothing")

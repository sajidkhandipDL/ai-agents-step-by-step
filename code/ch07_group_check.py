# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Did the paragraphs returned for the two group-opponent searches name the
teams of Group K? Reruns the exact queries the model sent in Section 7.6.
"""
from ch07_tools import search_passages

for query in ["Uzbekistan FIFA World Cup qualification group opponents",
              "Uzbekistan FIFA World Cup qualification history group "
              "opponents"]:
    result = search_passages(query)
    print(f"Query: {query}")
    for paragraph in result.split("\n\n"):
        print("   -", paragraph[:70])
    print("   Mentions Group K's teams (Portugal, DR Congo, Colombia):",
          all(team in result for team in ("Portugal", "Congo", "Colombia")))

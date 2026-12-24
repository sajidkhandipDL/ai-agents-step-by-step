# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The runs behind the "Try these changes" answers of Chapters 3 and 5."""
import json
import sys

import ch03_agent
import ch03_tools


def chapter_3():
    question = "Who won the 2026 FIFA World Cup?"
    print("== 1. A question of your own")
    print("Answer:", ch03_agent.research("Who wrote the novel Dune, and in "
                                         "which year was it published?"))
    print("\n== 2. MAX_STEPS = 2")
    ch03_agent.MAX_STEPS = 2
    print("Answer:", ch03_agent.research(question))
    ch03_agent.MAX_STEPS = 5
    print("\n== 3. Five articles instead of three")
    plain = ch03_tools._get
    ch03_tools._get = lambda params: plain(
        dict(params, srlimit=5) if "srlimit" in params else params)
    print("Answer:", ch03_agent.research(question))


def chapter_5():
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        import ch05_format as f     # runs its own test once on import
    import ch05_temperature as t
    print("== 2. Temperature 1.5")
    for _ in range(5):
        print("   ", t.ask({"temperature": 1.5}))
    print("\n== 3. A fourth key that allows two words")
    schema = json.loads(json.dumps(f.SCHEMA))
    schema["properties"]["confidence"] = {"type": "string",
                                          "enum": ["high", "low"]}
    schema["required"].append("confidence")
    for item, expected in zip(f.sources, f.EXPECTED):
        reply = f.ask(item["question"], item["search_results"], schema)
        data = json.loads(reply)
        right = f.check(reply, item["search_results"], expected)[3]
        print(f"{item['question'][:44]:46} {data['confidence']:5} "
              f"{'right' if right else 'WRONG'}")


{"3": chapter_3, "5": chapter_5}[sys.argv[1]]()

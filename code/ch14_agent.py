# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Research assistant, version 7: the same work, done by a team.

Version 6 is one program that searches, drafts, checks and repairs.
Version 7 splits the searching across researchers that run in processes of
their own and talk over A2A, the protocol of Chapter 9, and keeps the
drafting and the checking in one place:

  plan       one model call splits the question into at most three
             questions, each one a search somebody could carry out alone
  research   each question goes to a researcher over A2A
             (ch14_researcher.py), which answers it and sends back the
             sources it read
  write      one model call writes the answer from the findings
  check      Chapter 8's check, over every researcher's sources pooled

Every role is the same model, qwen3:4b-instruct at num_ctx 4096,
temperature 0, seed 42. So the team is not more brains than version 6. It
is the same brain, given smaller contexts and separate turns, and
Sections 14.4 to 14.6 measure what that is worth.

The same file runs one agent instead, with --solo, so that the comparison
is the same code, the same tools and the same check on both sides:

  ..\\.venv\\Scripts\\python.exe -X utf8 ch14_agent.py --solo

The team needs its researchers started first, each in its own window, and
ch14_team_run.py does that for you. Install steps for the environment are
in **Appendix C**.
"""
import asyncio
import sys
import time

import httpx

from a2a.client import ClientConfig, create_client
from a2a.helpers import get_artifact_text, new_text_message
from a2a.types import Role, SendMessageRequest

import ch05_agent
import ch06_agent
import ch08_agent
import ch08_check
import ch12_agent                     # version 6's two fixes, below
from ch03_client import chat
from ch08_check import today_line
import ch14_brevity
import ch14_server
from ch09_agent import assistant

# Version 6 made three changes to version 5 (see ch12_agent.py). Two of
# them belong to any version and are kept: the general push-back, and an
# evidence rule that also keeps source sentences carrying the claim's own
# numbers. The third is a sentence naming open_page, and version 7 has no
# browser server, so the Chapter 5 prompt goes back as it was. A team of
# three browsers would measure Edge, not teams; Section 14.10 says what
# adding the browser server back costs, and it is one line.
ch06_agent.build_system_prompt = ch05_agent.build_system_prompt

AGENTS = ["http://127.0.0.1:9997", "http://127.0.0.1:9996",
          "http://127.0.0.1:9995"]
PLAN_SCHEMA = {"type": "object", "required": ["questions"],
               "properties": {"questions": {
                   "type": "array", "maxItems": 3,
                   "items": {"type": "string"}}}}
PLANNER = (today_line() + "Split the user's question into at most three "
           "short research questions. Each one must make sense on its "
           "own and be answerable by one search. Do not answer them.")
# The length clause comes from ch14_brevity.py so that Section 14.5 can
# run this writer short and long without a second copy of version 7.
# With CH14_LONG_DRAFT unset it is the sentence printed above: "Answer
# the question in two or three sentences".
WRITER = (today_line() + ch14_brevity.draft_clause()
          + "using only the findings given. Don't add anything they "
            "don't say.")
# Chapter 8's chat_json caps the reply at 200 tokens, in the OPTIONS dict
# of ch08_check.py. That cap was written for the judge, which answers one
# word, true or false. A planner writing three questions needs more room,
# and the first version of this file did not give it any: on the
# two-part Uzbekistan question the model's JSON was cut off in the middle
# of a string at exactly 200 tokens, and the run died with
# "json.decoder.JSONDecodeError: Unterminated string starting at: line 1
# column 18". The run before it, on a one-part question, had worked, so
# the bug waited for the question that needed the plan most. Section 14.3
# keeps this as the first failure of version 7, because reusing a setting
# chosen for another job is the commonest way a team breaks.
PLAN_PREDICT = 400


def plan(question):
    """At most three questions, each one a search on its own.

    If the model's reply is not usable JSON, the whole question goes to
    one researcher and the run says so. A silent fall-back would hide a
    planner failure inside what looks like a cheap run.
    """
    saved = ch08_check.OPTIONS.get("num_predict")
    ch08_check.OPTIONS["num_predict"] = PLAN_PREDICT
    try:
        reply = ch08_check.chat_json(PLANNER, f"Question: {question}",
                                     PLAN_SCHEMA)
    except (ValueError, KeyError) as error:
        print(f"Plan: the model's reply was not usable JSON within "
              f"{PLAN_PREDICT} tokens ({type(error).__name__}), so the "
              f"whole question goes to one researcher.")
        return [question]
    finally:
        ch08_check.OPTIONS["num_predict"] = saved
    return [q for q in reply["questions"] if q.strip()][:3] or [question]


async def ask(url, question):
    """One A2A task. Returns the researcher's two artifacts by name.

    Each researcher gets its own httpx client, and that is not tidiness.
    An A2A client is built over an httpx client you hand it, and closing
    the A2A client closes the one you handed it. The first version of
    this file opened one httpx client, shared it between all three
    researchers, and closed each A2A client when its task finished. So
    the researcher that answered first closed the connection pool the
    other two were still reading from, and they died with
    "A2AClientError: Network communication error:", the message after
    the colon empty, from a ReadError wrapping anyio's
    ClosedResourceError.

    Chapter 9's Project 3 coordinator shares one httpx client and never
    meets this, because it asks its agents one after another. The bug
    needs two things at once: a shared client and parallel tasks. It
    cost this chapter two measurement batches, and the clue was that
    whichever researcher finished first was the one that worked.
    """
    async with httpx.AsyncClient(timeout=1800) as http:
        client = await create_client(
            url, ClientConfig(streaming=False, httpx_client=http))
        request = SendMessageRequest(
            message=new_text_message(question, role=Role.ROLE_USER))
        found = {}
        try:
            async for event in client.send_message(request):
                if event.HasField("artifact_update"):
                    artifact = event.artifact_update.artifact
                    found[artifact.name] = get_artifact_text(artifact)
                elif event.HasField("task"):
                    for artifact in event.task.artifacts:
                        found[artifact.name] = get_artifact_text(
                            artifact)
        finally:
            await client.close()
    return found


async def gather(questions, agents=AGENTS):
    """Send one question to each researcher, all at the same time.

    One researcher failing does not end the run. Its finding comes back
    empty and the run prints what went wrong, because a team whose
    member fails should come back with less rather than with nothing,
    and because an exception here would look like a cheap run in the
    numbers. It is a report, not a cure: the printout names every
    failure, so a run that lost a researcher cannot be read as a run
    that was simply quick.
    """
    pairs = list(zip(questions, agents))
    results = await asyncio.gather(
        *(ask(url, q) for q, url in pairs), return_exceptions=True)
    out = []
    for (q, url), result in zip(pairs, results):
        if isinstance(result, BaseException):
            print(f"{url} failed: {type(result).__name__}: {result}")
            result = {}
        out.append((q, url, result))
    return out


def write(question, findings):
    """One model call, from the findings alone."""
    joined = "\n".join(f"- {q} {f}" for q, f in findings)
    reply, _ = chat([{"role": "system", "content": WRITER},
                     {"role": "user", "content":
                      f"Question: {question}\n\nFindings:\n{joined}"}])
    return reply["content"].strip()


def team(question, agents=AGENTS):
    """Version 7: plan, research in parallel, write, check."""
    start = time.perf_counter()
    questions = plan(question)
    print("Plan:")
    for q in questions:
        print("  -", q)
    results = asyncio.run(gather(questions, agents))
    findings, evidence = [], []
    for q, url, found in results:
        answer = found.get("answer", "")
        source = found.get("evidence", "")
        print(f"\n{url} answered {len(answer)} characters, "
              f"{len(source)} characters of evidence")
        print("  ", answer.replace("\n", " ")[:300])
        findings.append((q, answer))
        evidence.append(source)
    draft = write(question, findings)
    print("\nDraft:", draft)
    ch08_agent.sources[:] = evidence            # the pool the check uses
    kept, removed = ch08_agent.check_and_repair(draft)
    answer = " ".join(kept) or "The sources found don't support an answer."
    if removed:
        answer += ("\nRemoved, not supported by the sources: "
                   + " / ".join(removed))
    print(f"\nTeam time: {time.perf_counter() - start:.0f} s")
    return answer


def solo(question, servers=None):
    """One agent: version 6's loop and check, with the same three tools."""
    start = time.perf_counter()
    with assistant(servers or ch14_server.servers(),
                   check=True) as research:
        print("Tools from MCP:",
              [t["function"]["name"] for t in ch06_agent.TOOLS])
        answer = research(question)
    print(f"\nSolo time: {time.perf_counter() - start:.0f} s")
    return answer


QUESTION = ("When did Uzbekistan first qualify for a FIFA World Cup, "
            "and who were its group opponents?")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    question = QUESTION
    for arg in sys.argv[1:]:
        if not arg.startswith("--"):
            question = arg
    if "--meter" in sys.argv:
        from ch14_meter import through_meter
        role = "solo" if "--solo" in sys.argv else "coordinator"
        print("Model calls go through", through_meter(role))
    print("Question:", question)
    if "--solo" in sys.argv:
        print("Answer:", solo(question))
    else:
        print("Answer:", team(question))

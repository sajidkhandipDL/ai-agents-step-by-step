# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What the two wires will and will not accept, and why they differ.

Project 2. Chapter 13 found that Ollama's OpenAI-compatible `/v1`
endpoint silently drops the `options` object, so `num_ctx` cannot be set
over it. This asks the next question: once a model has made a tool call,
can you hand the result back the same way on both wires? It cannot, in
two separate ways, and this prints both with the servers' own words.

It also prints the reason the two programs do not behave alike on the
same bytes: Ollama's copy of a model is five layers, of which the GGUF
file is one. The others are a prompt template, a set of sampling
parameters, and the licence.

    py -X utf8 ch15_wire_probe.py                   # Ollama only
    py -X utf8 ch15_wire_probe.py --lmstudio ch15   # both

LM Studio must be serving on port 1234 with the model loaded under that
identifier. Nothing here needs more than one model in memory at a time.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date

from ch05_agent import build_system_prompt
from ch06_tools import TOOLS

OUT = os.path.join("outputs", "ch15")
MANIFEST = os.path.join(os.path.expanduser("~"), ".ollama", "models",
                        "manifests", "registry.ollama.ai", "library",
                        "qwen3", "4b-instruct")
QUESTION = "Who scored Uzbekistan's first goal at a FIFA World Cup?"
PUSH_BACK = ("You have not used a tool yet. "
             "Call one of your tools first, then answer.")


def post(url, body):
    """Returns the reply, or the server's own error text."""
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return json.load(response), None
    except urllib.error.HTTPError as error:
        return None, f"HTTP {error.code}: {error.read().decode()[:300]}"


def layers():
    """What Ollama's copy of the model is actually made of."""
    if not os.path.exists(MANIFEST):       # said plainly, not as a trace
        sys.exit(f"no manifest at {MANIFEST}. "
                 "This probe reads the book's own tag. Run: "
                 "ollama pull qwen3:4b-instruct")
    with open(MANIFEST, encoding="utf-8") as handle:
        return [(layer["mediaType"].split(".")[-1], layer["size"])
                for layer in json.load(handle)["layers"]]


def system_prompt():
    return build_system_prompt(date(2026, 11, 17)).replace(
        "with the wikipedia_search tool", "with your tools")


def tool_call_from(model, port):
    """Get one real tool call out of LM Studio to send back."""
    messages = [{"role": "system", "content": system_prompt()},
                {"role": "user", "content": QUESTION},
                {"role": "user", "content": PUSH_BACK}]
    data, error = post(f"http://127.0.0.1:{port}/v1/chat/completions",
                       {"model": model, "messages": messages,
                        "tools": TOOLS, "temperature": 0})
    if error:
        return messages, None, error
    reply = data["choices"][0]["message"]
    calls = reply.get("tool_calls")
    return messages, (reply, calls[0]) if calls else None, None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lmstudio", default=None,
                        help="the model identifier LM Studio loaded")
    parser.add_argument("--port", type=int, default=1234)
    parser.add_argument("--tag", default="r1")
    args = parser.parse_args()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"wire_probe_{args.tag}.json")
    if os.path.exists(path):
        sys.exit(f"refusing to overwrite {path}")
    record = {"layers": layers(), "attempts": []}
    print("What Ollama's qwen3:4b-instruct is made of:")
    for kind, size in record["layers"]:
        print(f"  {kind:10} {size:>12,} bytes")
    print("Only the first of those reaches LM Studio when you copy the "
          "GGUF file.\n")
    if not args.lmstudio:
        print("no --lmstudio given, so the three attempts are skipped")
    else:
        messages, got, error = tool_call_from(args.lmstudio, args.port)
        if error or not got:
            print("could not get a tool call out of LM Studio:",
                  error or "it answered without one; run it again")
        else:
            reply, call = got
            result = {"role": "tool", "tool_call_id": call["id"],
                      "content": "Group K: Portugal, DR Congo, "
                                 "Uzbekistan."}
            parsed = json.loads(call["function"]["arguments"])
            normalized = {
                "role": "assistant", "content": reply.get("content") or "",
                "tool_calls": [{"id": call["id"],
                                "function": {
                                    "name": call["function"]["name"],
                                    "arguments": parsed}}]}
            restrung = {
                "role": "assistant", "content": reply.get("content") or "",
                "tool_calls": [{"id": call["id"], "type": "function",
                                "function": {
                                    "name": call["function"]["name"],
                                    "arguments": json.dumps(parsed)}}]}
            attempts = [
                ("the server's own message, unchanged", reply),
                ("arguments as an object, the way Ollama sends them",
                 normalized),
                ("arguments as a JSON string, with type", restrung)]
            for label, assistant in attempts:
                body = {"model": args.lmstudio, "temperature": 0, "seed": 42,
                        "tools": TOOLS,
                        "messages": messages + [assistant, result]}
                data, failure = post(
                    f"http://127.0.0.1:{args.port}/v1/chat/completions",
                    body)
                verdict = failure or "accepted"
                record["attempts"].append({"what": label,
                                           "result": verdict})
                print(f"  {label}:\n    {verdict[:200]}")
    with open(path, "x", encoding="utf-8") as handle:
        json.dump(record, handle, indent=1)
    print("\nwrote", path)


if __name__ == "__main__":
    main()

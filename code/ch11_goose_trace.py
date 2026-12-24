# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Turn a goose session export into a short trace: what you typed, each tool the
model asked for, what came back, and the model's answer.

Export a session first:
  goose session list
  goose session export --session-id <id> --format json -o session.json
Usage:  python ch11_goose_trace.py session.json
"""
import json
import sys


def short(value, width=90):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " / ".join(line.strip() for line in text.strip().splitlines() if line.strip())
    return text if len(text) <= width else text[:width - 4] + " ..."


def trace(session):
    print(f"Session: {session['name']}  ({session['provider_name']}, mode {session['goose_mode']})")
    for message in session["conversation"]:
        if not message.get("metadata", {}).get("userVisible", True):
            continue                                  # hidden context goose adds each turn
        tokens = message.get("metadata", {}).get("usage", {}).get("inputTokens")
        for part in message["content"]:
            kind = part["type"]
            if kind == "text" and part["text"].strip():
                who = "You  " if message["role"] == "user" else "Model"
                print(f"{who} {short(part['text'])}")
            elif kind == "toolRequest":
                call = part["toolCall"].get("value")
                note = f"   [prompt: {tokens:,} tokens]" if tokens else ""
                if call is None:                          # goose could not read the model's call
                    print(f"Call  failed: {short(part['toolCall'].get('error', ''), 60)}{note}")
                    continue
                print(f"Call  {call['name']} {short(call['arguments'], 60)}{note}")
            elif kind == "actionRequired":
                print(f"Ask   approval for {part['data']['toolName']}")
            elif kind == "toolResponse":
                result = part["toolResult"].get("value", part["toolResult"].get("error", ""))
                if isinstance(result, dict):              # newer exports wrap the content
                    result = result.get("content", result)
                if isinstance(result, list):
                    result = " ".join(r.get("text", "") for r in result if isinstance(r, dict))
                print(f"Got   {short(result, 80)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with open(sys.argv[1], encoding="utf-8") as f:
        trace(json.load(f))

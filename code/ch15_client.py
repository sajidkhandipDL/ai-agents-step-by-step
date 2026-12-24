# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Talks to a language model on either of two local servers.

Chapter 3's `ch03_client.py` has the model and the address written into the
file. This one takes both as arguments, because Chapter 15 asks the same
question of several models on two different programs:

    chat(messages, TOOLS, model="qwen3:8b-q4_K_M")          # Ollama
    chat(messages, TOOLS, model="qwen/qwen3-4b-2507",
         wire="openai", port=1234)                          # LM Studio

Two differences from `ch03_client.py`, both measured rather than assumed:

* The address is `127.0.0.1`, not `localhost`. On this PC `localhost` cost
  about 2.05 s per request against 0.01 s for `127.0.0.1`, measured by
  Chapter 14's calibration over six calls each way.
* `usage` carries Ollama's own duration fields, so speed can be reported in
  tokens per second for the two halves of a call - reading the prompt and
  writing the reply - instead of one wall-clock number that also contains
  the network and the tool.

The OpenAI-compatible wire is here for Chapter 15's Project 2 and for
LM Studio. Chapter 13 measured what it loses: an `options` object sent to
Ollama's `/v1` is dropped in silence, so `num_ctx` cannot be set over it.
"""
import json
import urllib.request

TIMEOUT = 600
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096}


def chat(messages, tools=None, model="qwen3:4b-instruct", wire="ollama",
         host="127.0.0.1", port=11434, options=None, think=None):
    """Send the conversation; get back the reply and what it cost."""
    if wire == "ollama":
        url = f"http://{host}:{port}/api/chat"
        body = {"model": model, "messages": messages, "stream": False,
                "options": dict(options or OPTIONS)}
        if think is not None:        # only the thinking models accept it
            body["think"] = think
    elif wire == "openai":
        # This wire takes neither `options` nor `think`: the context
        # length is set when the model is loaded, by `lms load -c`, and
        # there is no thinking switch. Passing them is a mistake worth
        # catching rather than ignoring.
        if options or think is not None:
            raise ValueError("the openai wire takes no options and no "
                             "think; set the context length with "
                             "`lms load -c` instead")
        url = f"http://{host}:{port}/v1/chat/completions"
        body = {"model": model, "messages": messages, "stream": False,
                "temperature": 0, "seed": 42}
    else:
        raise ValueError(f"unknown wire: {wire}")
    if tools:
        body["tools"] = tools
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        data = json.load(response)
    if wire == "ollama":
        return data["message"], ollama_usage(data)
    return openai_message(data), openai_usage(data)


def ollama_usage(data):
    """Ollama reports five durations in nanoseconds; keep them all."""
    prompt = data.get("prompt_eval_count", 0)
    written = data.get("eval_count", 0)
    prompt_ns = data.get("prompt_eval_duration", 0)
    write_ns = data.get("eval_duration", 0)
    return {
        "prompt_tokens": prompt,
        "output_tokens": written,
        "seconds": data.get("total_duration", 0) / 1e9,
        "load_seconds": data.get("load_duration", 0) / 1e9,
        "prompt_seconds": prompt_ns / 1e9,
        "write_seconds": write_ns / 1e9,
        "prompt_per_second": prompt / (prompt_ns / 1e9) if prompt_ns else 0,
        "write_per_second": written / (write_ns / 1e9) if write_ns else 0,
    }


def openai_message(data):
    """Turn an OpenAI-shaped reply into the shape the book's loop reads."""
    choice = data["choices"][0]["message"]
    reply = {"role": "assistant", "content": choice.get("content") or ""}
    calls = []
    for call in choice.get("tool_calls") or []:
        arguments = call["function"].get("arguments")
        if isinstance(arguments, str):           # OpenAI sends a JSON string
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                arguments = {"__unparsed__": arguments}
        # The id has to come back with the tool's result, which is the
        # one thing this wire needs that Ollama's does not.
        calls.append({"id": call.get("id"),
                      "function": {"name": call["function"]["name"],
                                   "arguments": arguments}})
    if calls:
        reply["tool_calls"] = calls
    return reply


def to_wire(reply, wire):
    """Put an assistant reply back on the wire it came from.

    Both servers hand back a tool call; they do not take the same one
    back. Ollama's own wire carries `arguments` as an object. The
    OpenAI-compatible wire wants it as a JSON string and refuses an
    object with HTTP 400 and `Invalid 'messages' in payload. Please
    check the structure of your 'messages' and try again.` - measured
    against LM Studio 0.4.28 on November 17, 2026. It also wants each
    call to carry `type` and the `id` it issued.
    """
    if wire != "openai" or not reply.get("tool_calls"):
        return reply
    calls = []
    for call in reply["tool_calls"]:
        arguments = call["function"]["arguments"]
        if not isinstance(arguments, str):
            arguments = json.dumps(arguments)
        calls.append({"id": call.get("id"), "type": "function",
                      "function": {"name": call["function"]["name"],
                                   "arguments": arguments}})
    return {"role": "assistant", "content": reply.get("content") or "",
            "tool_calls": calls}


def openai_usage(data):
    """The OpenAI wire reports token counts and no durations."""
    usage = data.get("usage") or {}
    return {
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "output_tokens": usage.get("completion_tokens", 0),
        "seconds": 0.0, "load_seconds": 0.0, "prompt_seconds": 0.0,
        "write_seconds": 0.0, "prompt_per_second": 0.0,
        "write_per_second": 0.0,
    }

# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""The research assistant as a program you keep: version 6, packaged.

Nothing new is gained here. The agent is Chapter 12's version 6: the
loop of Chapter 6, the check and repair of Chapter 8, and the tools
taken from MCP servers as in Chapter 9. What changes is how it is
delivered. Instead of editing a Python file to ask a different
question, you run:

    python ch13_assistant.py ask "Who scored Uzbekistan's first goal?"
    python ch13_assistant.py config

Three places decide where a value comes from, in this order: the
built-in default, then ch13_assistant.toml, then the command line.
argparse does the last step for free, because a default set on the
parser beats a default set on an argument.

The command line, settings, log and tests use only the standard library:
argparse, tomllib (3.11 and later), logging, pathlib. ask also needs mcp.
"""
import argparse
import json
import logging
import sys
import tomllib
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
LOG = logging.getLogger("assistant")
DEFAULTS = {
    "model": "qwen3:4b-instruct",
    "host": "http://localhost:11434",
    "num_ctx": 4096,
    "temperature": 0,
    "seed": 42,
    "max_steps": 6,
    "check": True,
    "log": "outputs/ch13/assistant.log",
    "servers": ["ch09_server.py"],
}
CONFIG_FILE = "ch13_assistant.toml"


def read_config(path):
    """Read the config file, or return nothing if there isn't one.

    tomllib.load wants "a readable and binary file object", so the file
    is opened with "rb", not "r".
    """
    path = Path(path)
    if not path.is_absolute():
        path = HERE / path
    if not path.exists():
        return {}, None
    with open(path, "rb") as file:
        settings = tomllib.load(file)
    unknown = sorted(set(settings) - set(DEFAULTS))
    if unknown:
        raise SystemExit(f"{path}: unknown setting(s): {', '.join(unknown)}")
    return settings, path


def talk_to_model(settings):
    """Chapter 3's call, with this program's settings in the options."""
    url = settings["host"].rstrip("/") + "/api/chat"
    options = {"temperature": settings["temperature"],
               "seed": settings["seed"], "num_ctx": settings["num_ctx"]}

    def chat(messages, tools=None):
        body = {"model": settings["model"], "messages": messages,
                "stream": False, "options": options}
        if tools:
            body["tools"] = tools
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=600) as reply:
            answer = json.load(reply)
        LOG.info("model read %s tokens, wrote %s",
                 answer.get("prompt_eval_count"), answer.get("eval_count"))
        return answer["message"], {
            "prompt_tokens": answer.get("prompt_eval_count", 0),
            "output_tokens": answer.get("eval_count", 0),
            "seconds": answer.get("total_duration", 0) / 1e9}

    return chat


def ask(settings, question):
    """Run version 6 with the servers named in the settings."""
    from mcp.client.stdio import StdioServerParameters

    import ch06_agent
    import ch12_agent                   # version 6's three changes
    from ch09_agent import assistant

    ch06_agent.chat = talk_to_model(settings)
    ch06_agent.MAX_STEPS = settings["max_steps"]
    servers = {Path(name).stem: StdioServerParameters(
        command=sys.executable, args=[name]) for name in settings["servers"]}
    LOG.info("starting %d server(s): %s", len(servers),
             ", ".join(settings["servers"]))
    with assistant(servers, check=settings["check"]) as research:
        print("Tools:", [tool["function"]["name"]
                         for tool in ch06_agent.TOOLS])
        answer = research(question)
    LOG.info("answered in %d characters", len(answer or ""))
    return answer


def build_parser():
    """The command line: two subcommands, each with its own job."""
    parser = argparse.ArgumentParser(
        prog="ch13_assistant",
        description="The research assistant of Chapters 3 to 12, "
                    "as a program.")
    parser.add_argument("--config", default=CONFIG_FILE,
                        help=f"settings file (default: {CONFIG_FILE})")
    parser.add_argument("--log", help="where to write the run log")
    parser.add_argument("--model", help="the Ollama model to use")
    parser.add_argument("--num-ctx", type=int, dest="num_ctx",
                        help="context window in tokens")
    parser.add_argument("--max-steps", type=int, dest="max_steps",
                        help="give up after this many steps")
    parser.add_argument("--no-check", action="store_false", dest="check",
                        default=None, help="skip Chapter 8's check")
    # dest and required are both needed: without them a bare
    # "ch13_assistant" is accepted and does nothing.
    jobs = parser.add_subparsers(dest="command", required=True)
    asking = jobs.add_parser("ask", help="put one question to the agent")
    asking.add_argument("question")
    jobs.add_parser("config", help="show every setting and where it "
                                   "came from")
    return parser


def settle(argv=None):
    """Work out the settings, and say where each one came from.

    The config file has to be read before logging can be set up,
    because it is where the log's own path comes from. Nothing logs
    from here: until the settings are read no handler exists, and an
    INFO line with no handler anywhere is thrown away.
    """
    parser = build_parser()
    first = parser.parse_known_args(argv)[0]       # just to find --config
    from_file, path = read_config(first.config)
    parser.set_defaults(**{**DEFAULTS, **from_file})
    args = parser.parse_args(argv)
    settings = {name: getattr(args, name) for name in DEFAULTS}
    shown = path.name if path and path.parent == HERE else str(path)
    source = {}
    for name, value in settings.items():
        if value != from_file.get(name, DEFAULTS[name]):
            source[name] = "command line"
        elif name in from_file:
            source[name] = shown
        else:
            source[name] = "built-in default"
    return args, settings, source


def main(argv=None):
    args, settings, source = settle(argv)
    log_path = Path(settings["log"])
    if not log_path.is_absolute():
        log_path = HERE / log_path
    log_path.parent.mkdir(parents=True, exist_ok=True)
    # Anything logged at INFO before this line is thrown away; force=True
    # makes this call take effect even if a handler is already in place.
    logging.basicConfig(
        filename=log_path, level=logging.INFO, force=True,
        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    from_file = [name for name, where in source.items()
                 if where not in ("built-in default", "command line")]
    LOG.info("command %s; %d setting(s) from the config file, %d from "
             "the command line", args.command, len(from_file),
             sum(1 for w in source.values() if w == "command line"))
    if args.command == "config":
        width = max(len(name) for name in settings)
        print(f"{'setting':<{width}}  {'value':<28} where it came from")
        for name, value in settings.items():
            print(f"{name:<{width}}  {str(value):<28} {source[name]}")
        print(f"\nlog file: {log_path}")
        return 0
    print("Question:", args.question)
    print("Answer:", ask(settings, args.question))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

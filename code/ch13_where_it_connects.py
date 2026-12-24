# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Where does each agent connect, besides the model?

Section 13.6's table says what each of the three sends anywhere other
than Ollama. This measures it instead of trusting the documentation.
Every socket the process opens is recorded before it is connected, and
the question is the arithmetic one, whose tool runs locally, so any
address that is not the Ollama port is the agent's own doing.

Agno is run twice: as the chapter's own script writes it, with
telemetry=False, and then with telemetry left on, to show what the
default costs.

Needs the chapter's own environment (Appendix A.9), from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_where_it_connects.py
"""
import contextlib
import io
import os
import socket
import sys
from datetime import date

TODAY = date(2026, 11, 13)
QUESTION = "What is 30000 * 0.0002057 * 11838.92?"
OLLAMA = {"127.0.0.1:11434", "::1:11434", "localhost:11434"}
seen = []
_connect = socket.socket.connect
_lookup = socket.getaddrinfo


def watch_connect(self, address):
    try:
        seen.append(f"{address[0]}:{address[1]}")
    except (TypeError, IndexError):
        seen.append(str(address))
    return _connect(self, address)


def watch_lookup(host, port, *args, **kwargs):
    seen.append(f"{host}:{port}")
    return _lookup(host, port, *args, **kwargs)


socket.socket.connect = watch_connect
socket.getaddrinfo = watch_lookup


def hand_loop():
    import ch06_agent
    return ch06_agent.research(QUESTION, TODAY)


def langgraph():
    import ch13_langgraph_agent
    return ch13_langgraph_agent.research(QUESTION, TODAY)


def agno_quiet():
    import ch13_agno_agent
    return ch13_agno_agent.research(QUESTION, TODAY)


def agno_default():
    """The same agent with Agno's telemetry left at its default.

    Setting the attribute is not enough. Agno re-reads AGNO_TELEMETRY
    before every send, in agno/agent/_init.py, so a reader who followed
    Appendix A.9 and set it to false in the window would measure the
    row above twice. The variable is set for this row and put back."""
    import ch13_agno_agent
    before = os.environ.get("AGNO_TELEMETRY")
    os.environ["AGNO_TELEMETRY"] = "true"
    try:
        built = ch13_agno_agent.build(TODAY)
        built.telemetry = True
        return built.run(QUESTION).content
    finally:
        if before is None:
            os.environ.pop("AGNO_TELEMETRY", None)
        else:
            os.environ["AGNO_TELEMETRY"] = before


AGENTS = [("hand loop", hand_loop), ("LangGraph", langgraph),
          ("Agno, telemetry=False", agno_quiet),
          ("Agno, telemetry left on", agno_default)]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"One local question, every socket recorded. "
          f"Ollama is 127.0.0.1:11434 and localhost:11434.\n")
    print("What this can and cannot show: it records the sockets this")
    print("process opens while the run is going on. Agno sends its")
    print("telemetry with post_in_background, on a thread of its own, so")
    print("a send that starts after the run has finished is not caught")
    print("here. The destination is in agno/api/settings.py:")
    print("  api_url: str = \"https://os-api.agno.com\"")
    window = os.environ.get("AGNO_TELEMETRY") or "unset"
    print(f"AGNO_TELEMETRY in this window: {window}\n")
    for name, run in AGENTS:
        seen.clear()
        quiet = io.StringIO()
        try:
            with contextlib.redirect_stdout(quiet):
                run()
            note = ""
        except Exception as error:            # a failure is a result too
            note = f"  (raised {type(error).__name__})"
        addresses = sorted(set(seen))
        elsewhere = [a for a in addresses if a not in OLLAMA]
        print(f"{name}{note}")
        print(f"  addresses touched: {', '.join(addresses) or 'none'}")
        print(f"  anywhere but Ollama: "
              f"{', '.join(elsewhere) if elsewhere else 'nothing'}\n")

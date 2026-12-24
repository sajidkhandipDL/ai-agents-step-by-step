# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What actually turns CrewAI 1.15.41's telemetry off.

Three switches a reader will try, measured rather than assumed. None of
this runs a crew, so nothing is sent anywhere: `Telemetry().ready` is a
flag, and reading it uploads nothing.

Section 14.8 needs this because the obvious switch does not work. The
keyword that looks like an off switch is accepted and ignored, and the
environment variable that does work is read when CrewAI's telemetry
module is first imported, so setting it inside a script that has
already imported CrewAI is too late.

Run it from the chapter's own environment, `.venv-ch14`, in the
`code` folder:

    ..\\.venv-ch14\\Scripts\\python.exe -X utf8 ch14_crewai_telemetry.py
"""
import os
import subprocess
import sys
import warnings

warnings.filterwarnings("ignore")

PROBE = (
    "import os, warnings; warnings.filterwarnings('ignore');"
    "from crewai.telemetry import Telemetry;"
    "print('   Telemetry().ready =', Telemetry().ready)"
)


def in_a_fresh_process(label, variable):
    """Start Python again, so the variable is set before any import."""
    environment = dict(os.environ)
    environment.pop("CREWAI_DISABLE_TELEMETRY", None)
    if variable is not None:
        environment["CREWAI_DISABLE_TELEMETRY"] = variable
    print(label)
    done = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE],
                          capture_output=True, text=True,
                          encoding="utf-8", errors="replace",
                          env=environment)
    print((done.stdout or done.stderr).rstrip())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    import crewai
    print(f"crewai {crewai.__version__}, in {sys.prefix}")
    print()

    print("1. The keyword that looks like an off switch")
    from crewai import Agent, Crew, Task
    agent = Agent(role="reader", goal="read", backstory="b",
                  llm="ollama/qwen3:4b-instruct")
    task = Task(description="d", expected_output="e", agent=agent)
    crew = Crew(agents=[agent], tasks=[task], telemetry=False)
    print("   Crew(telemetry=False) raised nothing")
    print("   hasattr(crew, 'telemetry') =", hasattr(crew, "telemetry"))
    print("   so the keyword is accepted and dropped")
    print()

    print("2. The environment variable, set before the process starts")
    in_a_fresh_process("   CREWAI_DISABLE_TELEMETRY=true:", "true")
    in_a_fresh_process("   the variable unset:", None)
    print()

    print("3. The same variable, set after CrewAI is imported")
    import importlib

    import crewai.telemetry as telemetry
    os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
    importlib.reload(telemetry)
    print("   after setting it and reloading the module, ready =",
          telemetry.Telemetry().ready)
    print("   so the variable has to be set before the process starts")

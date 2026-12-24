# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Two packages that cannot both be right about `mcp`.

Section 13.5 says LangGraph cannot use this book's MCP server, because
langchain-mcp-adapters requires an older `mcp` than Chapter 9's server
is written against. This script shows it, in a throwaway environment
that is deleted afterwards, so nothing in .venv-ch13 is disturbed.

It needs no model, and runs from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_mcp_clash.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

IMPORT = "from mcp.server import MCPServer; print('MCPServer imported')"


def run(python, *args):
    """Run a command and return what it printed, errors included."""
    done = subprocess.run([str(python), *args], capture_output=True,
                          text=True)
    return (done.stdout + done.stderr).strip()


def version(python):
    return run(python, "-c", "import importlib.metadata as m;"
                             "print(m.version('mcp'))")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    scratch = Path(tempfile.mkdtemp(prefix="ch13_clash_"))
    try:
        folder = scratch / "env"
        subprocess.run([sys.executable, "-m", "venv", str(folder)],
                       check=True, capture_output=True)
        python = folder / "Scripts" / "python.exe"

        print("== 1. the version Chapter 9's server is written against ==")
        run(python, "-m", "pip", "install", "--no-input", "mcp==2.3.0")
        print("mcp", version(python))
        print(run(python, "-c", IMPORT))

        print("\n== 2. add the adapter LangGraph would need ==")
        said = run(python, "-m", "pip", "install", "--no-input",
                   "langchain-mcp-adapters")
        for line in said.splitlines():
            if "Successfully installed" in line or "Uninstalling" in line:
                print(line.strip()[:200])
        print("mcp", version(python))
        print(run(python, "-c", IMPORT))

        print("\n== 3. put 2.3.0 back, and read what pip says ==")
        said = run(python, "-m", "pip", "install", "--no-input",
                   "mcp==2.3.0")
        for line in said.splitlines():
            if "incompatible" in line or "Successfully installed" in line:
                print(line.strip())
        print("mcp", version(python))
        print(run(python, "-c", IMPORT))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        print(f"\nThrowaway environment removed: {not scratch.exists()}")

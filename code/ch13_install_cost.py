# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What each framework costs to install, measured in throwaway folders.

Section 13.6's table quotes packages, files and disk space for
LangGraph and for Agno, and Sections 13.4 and 13.5 quote the install
seconds. Chapter 13's own environment holds both at once, so it
cannot answer "what does this one cost on its own". This script builds
a virtual environment for each, pip-installs the pinned packages into
it, measures it, and deletes it again. Nothing is left behind.

It needs no model and no network beyond PyPI, from this folder:
  ..\\.venv-ch13\\Scripts\\python.exe -X utf8 ch13_install_cost.py
"""
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CASES = [
    ("LangGraph", ["langgraph==1.2.21", "langchain-ollama==1.1.0"]),
    ("Agno", ["agno[ollama,openai]==3.2.0"]),
]


def measure(folder):
    """Package count, file count and size of a virtual environment."""
    python = folder / "Scripts" / "python.exe"
    frozen = subprocess.run([str(python), "-m", "pip", "list",
                             "--format=freeze"], capture_output=True,
                            text=True, check=True).stdout.splitlines()
    files = [f for f in folder.rglob("*") if f.is_file()]
    return (len([line for line in frozen if line.strip()]) - 1,
            len(files), sum(f.stat().st_size for f in files))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Python {sys.version.split()[0]}, one throwaway environment "
          f"for each framework\n")
    print(f"{'what':<12} {'packages':>9} {'files':>8} {'MiB':>8} "
          f"{'install s':>10}")
    scratch = Path(tempfile.mkdtemp(prefix="ch13_cost_"))
    try:
        for name, pins in CASES:
            folder = scratch / name.lower()
            subprocess.run([sys.executable, "-m", "venv", str(folder)],
                           check=True, capture_output=True)
            python = folder / "Scripts" / "python.exe"
            empty = measure(folder)
            start = time.perf_counter()
            subprocess.run([str(python), "-m", "pip", "install",
                            "--no-input", *pins],
                           check=True, capture_output=True)
            seconds = time.perf_counter() - start
            packages, files, size = measure(folder)
            print(f"{name:<12} {packages - empty[0]:>9} "
                  f"{files - empty[1]:>8} "
                  f"{(size - empty[2]) / 1048576:>8.1f} {seconds:>10.1f}")
            print(f"{'':12} pinned: {' '.join(pins)}")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        print(f"\nThrowaway environments removed: "
              f"{not scratch.exists()}")
    here = Path(__file__).parent.parent / ".venv-ch13"
    packages, files, size = measure(here)
    print(f"\nThe chapter's own environment, {here.name}, which holds "
          f"both frameworks\nand the packages Section 13.5 needs for "
          f"MCP:")
    print(f"  {packages} packages, {files:,} files, "
          f"{size / 1048576:.1f} MiB")

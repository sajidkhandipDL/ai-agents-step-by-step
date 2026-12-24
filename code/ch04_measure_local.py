# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Measure what one local research-assistant run costs in time and power.

Samples the graphics card's power draw with nvidia-smi every 0.2 s (plus the
time each reading takes), first for 5 seconds at rest, then during one run of
the Chapter 3 agent.

Needs Ollama running with qwen3:4b-instruct. The power readings need an NVIDIA
card, because nvidia-smi is NVIDIA's own tool; without one the run still
happens and the time is still measured, and the script says so instead of
stopping. AMD and Intel ship their own tools, amd-smi and intel_gpu_top, which
report different fields.
"""
import contextlib
import io
import shutil
import subprocess
import threading
import time

import ch03_agent

QUESTION = "Who won the 2026 FIFA World Cup?"
samples = []          # (seconds since start, watts)
stop = threading.Event()


def card_name():
    """The NVIDIA card's name, or None if nvidia-smi cannot answer.

    Checked three ways, because each fails differently: the tool may not be
    installed at all (no NVIDIA driver), it may be installed and fail (no
    card, or a driver mismatch), or it may answer with nothing.
    """
    if shutil.which("nvidia-smi") is None:
        return None
    try:
        done = subprocess.run(["nvidia-smi", "--query-gpu=name",
                               "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() or None if done.returncode == 0 else None


def sample_power():
    """Read the card's power draw every 0.2 s until told to stop."""
    query = ["nvidia-smi", "--query-gpu=power.draw",
             "--format=csv,noheader,nounits"]
    start = time.time()
    while not stop.is_set():
        watts = float(subprocess.run(query, capture_output=True,
                                     text=True).stdout.strip())
        samples.append((time.time() - start, watts))
        time.sleep(0.2)


name = card_name()
if name:
    print("Card:", name)
else:
    print("Card: none found by nvidia-smi, so this run measures time only.")

sampler = None
if name:
    sampler = threading.Thread(target=sample_power)
    sampler.start()
    time.sleep(5)                              # the card at rest
rest = [w for _, w in samples]

run_start = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    answer = ch03_agent.research(QUESTION)
run_seconds = time.time() - run_start

if sampler:
    stop.set()
    sampler.join()

if rest:
    busy = [w for t, w in samples if t >= 5]
    rest_watts = sum(rest) / len(rest)
    busy_watts = sum(busy) / len(busy)
    extra_wh = (busy_watts - rest_watts) * run_seconds / 3600
    print(f"At rest:     {rest_watts:5.1f} W average ({len(rest)} readings)")
    print(f"During run:  {busy_watts:5.1f} W average ({len(busy)} readings), "
          f"peak {max(busy):.1f} W")
print(f"Run time:    {run_seconds:5.1f} s")
if rest:
    print(f"Extra energy for the run: {extra_wh:.3f} Wh")
else:
    print("Extra energy for the run: not measured, no NVIDIA card.")
print("Answer:", answer[:120])

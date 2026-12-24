# AGENTS.md: example code for "AI Agents, Step by Step"

## Setup
- Python 3.8+; Chapters 1 to 8 use only the standard library
- Ollama running locally; model: `ollama pull qwen3:4b-instruct`

## Running
- From this folder: `python -X utf8 ch05_agent.py`
- Model scripts need Ollama; `ch01_*` and `ch02_*` don't

## Rules for changes
- Line length: 80 characters at most (the files are printed in the book)
- Model calls: temperature 0, seed 42, unless the script is about them
- Printed runs: saved as `outputs/<script>_run.txt`, for example
  `outputs/ch05_agent_run.txt`; never edited by hand
- Scripts an earlier chapter prints: unchanged; new versions go in new files
  (`ch05_agent.py` builds on `ch03_agent.py`)

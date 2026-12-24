# uzbek-alphabet

A plugin from Chapter 10 of "AI Agents, Step by Step". It holds three parts
that work together:

- `servers/alphabet_server.py`, a local MCP server with one tool,
  `to_new_alphabet`, which rewrites Uzbek text from the 1995 Latin alphabet
  in the alphabet signed into law on October 21, 2026.
- `skills/uzbek-2026-spelling`, which says how to present the words the
  tool returns.
- `skills/uzbek-alphabet-2026`, which answers questions about the new
  alphabet from its own file, `references/letters.md`.

The server needs a Python that has the `mcp` package installed (version
2.3.0 in the book). Start Claude Code from a window where that Python is
the one called `python`. In PowerShell, put the book's virtual environment
first on the PATH for that window, from the book's folder:

    $env:PATH = "$PWD\.venv\Scripts;$env:PATH"

This changes nothing outside the window and needs no script to run.

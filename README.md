# AI Agents, Step by Step (Volume 1): the code

These are the programs from the book *AI Agents, Step by Step*, Volume 1, by
**Sajid Khan, Ahmed Aziz, and Hamidreza Namazi**.

## Get the files

1. Click the green **Code** button on this page, then **Download ZIP**.
2. In your Downloads folder, right-click the ZIP and choose **Extract All**.
3. Open the extracted folder. Inside it is another folder,
   `ai-agents-step-by-step-main`. Rename that inner folder to `ai-agents-book`
   and move it into your Documents folder, so that the programs are in
   `C:\Users\<name>\Documents\ai-agents-book\code`.

## Run the first program

You need Python 3.12. In PowerShell:

```powershell
cd $HOME\Documents\ai-agents-book\code
py -X utf8 ch01_thermostat.py
```

"Before You Start", at the front of the book, has the full setup.

## What is here

| Item | What it is |
|---|---|
| `code/chNN_*.py` | The programs. From Chapter 11 on, a file's number is one lower than its chapter's: Chapter 11's files start with `ch10_`. The exception is `ch10_skills_*`, which belongs to Chapter 10 |
| `code/requirements-venv.txt` | The exact package versions the book ran, for Chapters 9 and later |
| `code/requirements-ch13.txt`, `-ch14.txt` | The same for Chapters 14 and 15, which use environments of their own |
| `code/n8n/` | The n8n workflows of Chapter 11, ready to import |
| `code/outputs/` | Printouts saved from real runs, which the book prints and some programs read |

Windows account names and work folders in the printouts were replaced with
short names such as `<name>`.

Some saved printouts quote Wikipedia, whose text is available under the
[Creative Commons Attribution-ShareAlike 4.0 license](https://creativecommons.org/licenses/by-sa/4.0/).
Each quote carries its article's title. `playwright_mcp_help.txt` and
`mcp_tools.json` are text printed by Microsoft's Playwright MCP server, under the
Apache License 2.0.

## License

The programs are free to use, change, and share under the [MIT License](LICENSE).
Copyright (c) 2026 Sajid Khan, Ahmed Aziz, and Hamidreza Namazi. The text quoted from
other sources, listed above, keeps its own license, and the book itself isn't covered.

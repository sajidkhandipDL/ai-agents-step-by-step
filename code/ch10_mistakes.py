# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
r"""Four mistakes from the guided projects' "If it goes wrong" tables, made on
purpose so that each table row shows the real message.
Run from the code folder:  ..\.venv\Scripts\python ch10_mistakes.py
"""
import asyncio
import sqlite3

from mcp import Client

from ch10_chat import ask

N8N_MCP = "http://localhost:5678/mcp/"


def show(label, action):
    try:
        action()
        print(f"{label}: no error")
    except Exception as error:
        while isinstance(error, ExceptionGroup):   # errors raised inside the MCP client
            error = error.exceptions[0]
        print(f"{label}: {type(error).__name__}: {error}")


async def call_tool(path, tool):
    async with Client(N8N_MCP + path) as client:
        await client.call_tool(tool, {})


show("Project 2, a webhook id that doesn't exist",
     lambda: ask("ch10-p2-no-such-id", "m-1", "Salom"))
show("ch10_runs.py, a database path that doesn't exist",
     lambda: sqlite3.connect("file:C:/no/such/folder/database.sqlite?mode=ro",
                             uri=True).execute("SELECT 1"))
show("Project 3, a tool name the server doesn't have",
     lambda: asyncio.run(call_tool("tashkent-weather-2", "Tashkent_weather")))
show("Project 3, a path no workflow uses",
     lambda: asyncio.run(call_tool("tashkent-wether", "Get_Tashkent_weather")))

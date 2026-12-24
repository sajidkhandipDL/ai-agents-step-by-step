# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Read n8n's own record of recent runs: which nodes ran, how long each took,
which tools the AI Agent called, and its answer.

n8n keeps every execution in its SQLite database. The run data is stored
in "flatted" format, a JSON array in which repeated values are written once
and referred to by position; flatted() below rebuilds the object.
Usage:  python ch10_runs.py "<workflow name>" [how many runs, default 1]
Set N8N_USER_FOLDER to the folder n8n was started with (Section 10.3).
"""
import json
import os
import sqlite3
import sys

FOLDER = os.environ.get("N8N_USER_FOLDER", r"..\n8n\data")
DB = os.path.join(FOLDER, ".n8n", "database.sqlite")


def flatted(text):
    table = json.loads(text)
    done = {}

    def build(index):
        if index in done:
            return done[index]
        value = table[index]
        if isinstance(value, dict):
            out = {}
            done[index] = out
            for key, ref in value.items():
                out[key] = build(int(ref)) if isinstance(ref, str) else ref
            return out
        if isinstance(value, list):
            out = []
            done[index] = out
            out.extend(build(int(ref)) if isinstance(ref, str) else ref
                       for ref in value)
            return out
        return value

    return build(0)


def runs(workflow_name, count=1):
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute(
        "SELECT e.id, e.status, e.startedAt, e.stoppedAt, d.data "
        "FROM execution_entity e JOIN execution_data d ON d.executionId = e.id "
        "JOIN workflow_entity w ON w.id = e.workflowId "
        "WHERE w.name = ? ORDER BY e.id DESC LIMIT ?",
        (workflow_name, count)).fetchall()
    for run_id, status, started, stopped, data in reversed(rows):
        result = flatted(data)["resultData"]
        nodes = result["runData"]
        print(f"Execution {run_id}: {status}, {started} to {stopped}")
        for name, node_runs in nodes.items():
            times = ", ".join(f"{r['executionTime']} ms" for r in node_runs)
            print(f"  {name}: {times}")
        agent = nodes.get("AI Agent", [{}])[0]
        try:
            out = agent["data"]["main"][0][0]["json"]
        except (KeyError, IndexError, TypeError):
            out = {}
        for step in out.get("intermediateSteps", []):
            action = step["action"]
            print(f"  tool call: {action['tool']} {json.dumps(action['toolInput'], ensure_ascii=False)}")
            print(f"    result: {str(step['observation'])[:240]}")
        if "error" in result:
            print("  error:", result["error"].get("message"))
        print("  answer:", out.get("output"))


if __name__ == "__main__":
    runs(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)

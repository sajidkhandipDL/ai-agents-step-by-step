# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What the Git connector may reach, and what its hints do not tell you.

Section 16.11. The Filesystem server in Section 16.9 is scoped by the
folders you pass it, and it has to be passed something. The Git server
is scoped by an option, `--repository`, and the option can be left
off, so this asks the same two questions twice: once of a server that
was pointed at one repository, and once of the same server started
without the option.

Each arm prints three things:

  every tool the server offers, with the two hints that decide what a
  filter can do with it, so the counts below can be recounted by hand;
  the three groups those hints divide the tools into, worked out from
  the hints themselves and not from any list in this file;
  and `git_log` asked for three repositories, one of them the allowed
  one, with the answer or the refusal that came back.

The third group, the tools that say read-only no and destructive no,
is the one worth looking at, and `WRITERS` below is used only to check
that group against the six tools whose own descriptions say they
change the repository. If those two ever stop agreeing, the run says
so rather than printing a number that looks right.

Be exact about what that last line proves and what it does not. The
three groups are worked out from the hints the server sends, so they
are measured. `WRITERS` is a list typed into this file from Appendix
B.2.3, which read the descriptions on November 18, 2026; nothing here
re-reads a description. So the line that says all five change the
repository is this file agreeing with that appendix, not the server
agreeing with either.

  python ch16_git_scope.py --allowed <repo> --also <repo> [--also ...] \\
      -- <server command...>

Nothing here writes to any repository: `git_log` only reads.
"""
import argparse
import asyncio
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

# The six tools whose own descriptions say they change the repository.
# Appendix B, B.2.3 lists them. Nothing below counts with this list; it
# is compared with what the hints say, and a disagreement is printed.
WRITERS = ("git_add", "git_commit", "git_reset", "git_checkout",
           "git_create_branch", "git_merge")


def hint(tool, name):
    """One annotation, or None when the server gave no annotations."""
    notes = getattr(tool, "annotations", None)
    return None if notes is None else getattr(notes, name, None)


async def run(command, allowed, also):
    server = StdioServerParameters(command=command[0], args=command[1:])
    async with Client(server) as client:
        info = client.server_info
        print(f"server: {info.name} {info.version}")
        listing = await client.list_tools()
        read_only, destructive, neither = [], [], []
        print(f"tools: {len(listing.tools)}")
        for tool in listing.tools:
            says_read = hint(tool, "read_only_hint")
            says_destroy = hint(tool, "destructive_hint")
            print(f"  {tool.name:20s} read_only_hint {str(says_read):5s} "
                  f"destructive_hint {says_destroy}")
            if says_read:
                read_only.append(tool.name)
            elif says_destroy:
                destructive.append(tool.name)
            else:
                neither.append(tool.name)
        print(f"read_only_hint true ({len(read_only)}): "
              f"{', '.join(read_only)}")
        print(f"destructive_hint true ({len(destructive)}): "
              f"{', '.join(destructive)}")
        print(f"neither ({len(neither)}): {', '.join(neither)}")
        expected = [n for n in WRITERS if n not in destructive]
        if sorted(neither) == sorted(expected):
            print(f"all {len(neither)} of them are tools whose own "
                  f"description says they change the repository")
        else:
            print(f"DISAGREES with the six writers in this file: "
                  f"{', '.join(sorted(set(neither) ^ set(expected)))}")

        for path in ([allowed] + list(also)):
            result = await client.call_tool(
                "git_log", {"repo_path": path, "max_count": 1})
            text = result.content[0].text if result.content else ""
            first = " ".join(text.split())[:150] if text else ""
            state = "is_error" if getattr(result, "is_error", False) else "ok"
            print(f"\nasked git_log for: {path}")
            print(f"  {state}: {first}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--allowed", required=True)
    parser.add_argument("--also", action="append", default=[])
    parser.add_argument("command", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    command = options.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        raise SystemExit("usage: ch16_git_scope.py --allowed <repo> "
                         "-- <server command>")
    asyncio.run(run(command, options.allowed, options.also))


if __name__ == "__main__":
    sys.exit(main())

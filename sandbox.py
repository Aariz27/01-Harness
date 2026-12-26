"""macOS Seatbelt sandbox for bash commands."""

import subprocess
from pathlib import Path

PROJECT = Path.cwd().resolve() # So again, this is just creating the current project path, which is important in sandboxing because that's the only area we want the agent to be able to edit within



def build_profile(mode="workspace-write", protected=()):
    rules = [
        "(version 1)",
        "(allow default)",
        "(deny network*)",
        "(deny file-write*)",
        '(allow file-write* (literal "/dev/null"))',
        '(allow file-write* (subpath "/private/tmp"))',
    ]

    if mode == "workspace-write":
        rules.append(f'(allow file-write* (subpath "{PROJECT}"))') # punch a hole so the agent can write inside your project folder (01-Harness).
        rules.append(f'(deny file-write* (subpath "{PROJECT / ".git"}"))') # lock .git back up so it can't mess up your git history.

    for p in protected: # loops through every file in PROTECTED (agent.py, .env, sandbox.py, etc.).
        resolved = Path(p).resolve()
        rules.append(f'(deny file-read* (literal "{resolved}"))') #  macOS blocks reading that exact file (literal = exact file, subpath = whole folder)
        rules.append(f'(deny file-write* (literal "{resolved}"))') # macOS blocks writing/deleting that exact file.

    return "\n".join(rules)


def run_sandboxed(command, mode="workspace-write", protected=()):
    profile = build_profile(mode=mode, protected=protected) # gets the rulebook string.
    result = subprocess.run(
        ["sandbox-exec", "-p", profile, "/bin/sh", "-c", command], # run it as so: sandbox-exec -p "<rulebook>" /bin/sh -c "ls -la"
        capture_output=True, # store output in terminal
        text=True,
    )
    return result.stdout + result.stderr #returns the output (or "Operation not permitted" if macOS blocked it)

"""Late injection: a small block appended just before we send. 

It goes at the end of the message list so as to not break the cached tokens.
"""

import os
import subprocess
from datetime import datetime
from todos import todos_prompt

SEEN = {} # path -> mtime when the agent last read it so for example:
# After the agent reads two files, SEEN in memory looks like:
#     {
#         "agent.py": 1766258000.5,
#         "tools.py": 1766258120.0,
#     }


def note_read(path):
    SEEN[path] = os.path.getmtime(path) # Whenever the agent reads a file (for instance, inside read_file in tools.py), you'd call note_read(path) therfore we need to include this in the read_file function

def stale_files():
    return [p for p, mtime in SEEN.items() if os.path.getmtime(p) != mtime]

def git_branch():
    result = subprocess.run(
        "git branch --show-current", shell=True, capture_output=True, text=True # rund the command in the terminal. capture_ouptut means that the output from the command goes straight into the terminal or error stream and setting text to True will auto-decode the output from raw bytes into a python string.
    )
    return result.stdout.strip() or "(detached)" # strip the whitespace from the output, if its empty -> print detached

def todo_note():
    """Wrap the todo list in <todo> tags only when there are todos."""
    text = todos_prompt()
    if not text:
        return ""
    return f"\n<todo>\n{text}\n</todo>"


def reminder(): # now we add this into the agents.py file in the messages part
    """The block we append to the users message on every turn."""
    return {
        "role": "user",
        "content": (
            "<env>\n"
            f"time: {datetime.now():%Y-%m-%d %H:%M}\n"
            f"git branch: {git_branch()}\n"
            "</env>"
            f"{todo_note()}"
            f"{stale_note()}"
        ),
    }


def stale_note():
    """Warn about files that changed on disk since the agent read them."""
    changed = stale_files() #stale file returns a list of file paths whose modified time on disk no longer matches whats in SEEN 
    if not changed:
        return ""
    return (
        "\n<system-reminder>\n"
        "These files changed on disk since you read them. Read them again before editing:\n"
        + "\n".join(changed)
        + "\n</system-reminder>"
    )
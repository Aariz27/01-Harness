"""Which tool calls need a human.

The sanbox decides what is *possible*. These rules only decide what is worth interrupting you for - so read only commands run silently, and the risky ones still stop and ask.
"""

import re
from fnmatch import fnmatch
from pathlib import Path

PROJECT = Path.cwd().resolve()

PROTECTED = {
        (PROJECT / name).resolve()
        for name in ["agent.py", "llm.py", "run.py", "tools.py", "context.py", "todos.py", "skills.py",
        "permissions.py", ".env"]
    }

# last matching rule wins, so put the catch-all first.
BASH_RULES = {
    "*": "ask",
    # read-only: let them through
    "ls*": "allow",
    "pwd": "allow",
    "cd *": "allow",
    "echo *": "allow",
    "sort*": "allow",
    "uniq*": "allow",
    "cut *": "allow",
    "basename *": "allow",
    "dirname *": "allow",
    "date*": "allow",
    "env": "allow",
    "cat *": "allow",
    "head *": "allow",
    "tail *": "allow",
    "wc *": "allow",
    "file *": "allow",
    "which *": "allow",
    "grep *": "allow",
    "rg *": "allow",
    "git log*": "allow",
    "git show*": "allow",
    "git ls-files*": "allow",
    "pytest*": "allow",
    "python -m pytest*": "allow",
    # risky: never, even if the user says yes
    "rm *": "deny",
    "sudo *": "deny",
    "chmod *": "deny",
    "chown *": "deny",
    "curl *": "deny",
    "wget *": "deny",
    "git push*": "deny",
    "git reset*": "deny",
    "git clean*": "deny",
}

SEPARATORS = re.compile(r"&&|\|\||;|\|")


def decide(command):
    """Rate every part of a compound command; the strictest verdict wins."""
    verdicts = [] # intialise an empty list. Each sub-command will get one verdict ("allow", "ask", or "deny")
    for part in SEPARATORS.split(command): # splits it based on the seperators so "ls -la && rm -rf /" becomes ["ls -la ", " rm -rf /"]
        part = part.strip() # removes the trailing spaces from a command e.g. "ls -la  " -> "ls -la" 
        if not part: # Checks if part is an empty string "" (which happens if the command had a trailing ; like "ls;")
            continue # if so, then continue
        action = "ask" # Sets the default verdict for this part to "ask", just in case nothing matches.
        for pattern, rule in BASH_RULES.items(): #  Loops through every key-value pair in BASH_RULES from top to bottom. For example: pattern = "ls*", rule = "allow".
            if fnmatch(part, pattern): # Checks if part matches the wildcard pattern (* means "anything"). For example, fnmatch("ls -la", "ls*") is True; fnmatch("ls -la", "rm *") is False.
                action = rule  # Whenever a pattern matches, overwrite action with that rule. Because we keep looping to the bottom of BASH_RULES, if two rules match (like "*" at the top and "ls*" below it), the later one overwrites the earlier one.
        verdicts.append(action) # Now that we checked part against all of BASH_RULES, save its final action into verdicts. Then the  outer loop moves to the next 'part'.

    # strictest verdict wins: deny > ask > allow
    if "deny" in verdicts:
        return "deny" # After all parts have been checked, look inside verdicts. If "deny" appears anywhere in that list then vset verdict to "deny"
    if "ask" in verdicts or not verdicts:
        return "ask"  # Otherwise (there were no "deny"s), if "ask" appears anywhere in verdicts, OR if verdicts is  completely empty return "ask
    return "allow" # If we reached this line, there were no "deny"s and no "ask"s — meaning every part was "allow" — so return "allow".


"""Which tool calls need a human.

The sanbox decides what is *possible*. These rules only decide what is worth interrupting you for - so read only commands run silently, and the risky ones still stop and ask.
"""

import re
from fnmatch import fnmatch
from pathlib import Path

from plans import PLAN_FILE, is_plan_mode

PROJECT = Path.cwd().resolve() #This is just the current path of the agent so the current working directory

# This is a list of files that we don't want the agent to be able to inspect in any way, edit in any way or write in any way because that would give it the ability to edit its source code which we don't want, and so we create this protected list to basically be able to check that anytime these are present in the command or rather the path at the agent is calling to, it automatically denies it
PROTECTED = {
    (PROJECT / name).resolve()
    for name in [
        "agent.py", "llm.py", "run.py", "tools.py", "context.py",
        "todos.py", "skills.py", "permissions.py", "plans.py", "sandbox.py", "subagents.py", ".env",
    ]
}

MODE = "auto" # So this is now necessary because we've added a plan mode
READ_ONLY_TOOLS = {"read_file", "read_skill", "search_web", "write_todos", "enter_plan_mode", "submit_plan"}
FILE_TOOLS = {"read_file", "write_file", "str_replace"}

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
    "*agent.py*": "deny",
    "*llm.py*": "deny",
    "*run.py*": "deny",
    "*tools.py*": "deny",
    "*context.py*": "deny",
    "*todos.py*": "deny",
    "*skills.py*": "deny",
    "*permissions.py*": "deny",
    "*plans.py*": "deny",
    "*sandbox.py*": "deny",
    "*subagents.py*": "deny",
    "*.env*": "deny",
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


def check_permission(name, args): # So this will be wired into the agent py file right before a tool is called because this function will take in the name of that tool and the arguments
    path = args.get("path") # We know that arguments is a dictionary because of the way we wrote the schematic for the tool called inside the toolspy file, and so now what McCalling get path, what we're basically checking is the value for the key that's named path, which is the actual obvious like it's the path name, the actual path.
    if name in FILE_TOOLS and path: # Only run these checks if the tool is one of {"read_file", "write_file", "str_replace"} and path is not None or empty.
        resolved = Path(path).resolve() # Turns whatever messy path the agent passed (like "./agent.py" or "../../etc/passwd") into its one true, full path
        if not resolved.is_relative_to(PROJECT): # is this file outside my project folder?
            return "deny"
        if resolved in PROTECTED:
            return "deny"

    if is_plan_mode(): # So this is where we use the helper function
        if name in READ_ONLY_TOOLS:
            return "allow"
        if name in {"write_file", "str_replace"} and path:
            if Path(path).resolve() == PLAN_FILE: # So the fact that the agent wants to write or edit has to be the plan file which we already dictated the path name within the plan.py file
                return "allow"
            return "deny" # So the agent cannot write or edit any file other than the plan file when in plan mode
        if name == "bash":
            if decide(args.get("command", "")) == "allow": # So this is used to ensure it doesn't break if the model decides to call the bash tool and it doesn't provide a command
                return "allow" 
            return "deny" # Since we already wrote a custom permission function for the Bash tool, you just can call on that one and use it, which is what we're doing
        return "deny"

# Okay, so the following checks are all just returned to the agent loop as the verdict to decide whether to run the tool or not turbo mode will allow every tool strict mode will ask for every tool 
    if MODE == "turbo": 
        return "allow"

    if MODE == "strict":
        return "ask"

    if name == "bash":
        return decide(args.get("command", ""))

    return "allow"
# So the main use of this function is actually just returns the verdict of allow or ask for every tool call and like for the bash one it's pretty much just using the initial bash command that we already had


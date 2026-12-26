import os
import shlex
import subprocess
import dotenv
import httpx

from skills import read_skill
from context import note_read
from todos import write_todos
from plans import enter_plan_mode, is_plan_mode, submit_plan
from permissions import PROTECTED
from sandbox import run_sandboxed
from subagents import run_subagent

dotenv.load_dotenv()

BASH_TOOL = {
    "type": "function",
    "function": {
        "name": "bash",
        "description": "Execute a shell command and return its output",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The shell command to execute"
                }
            },
            "required": ["command"]
        }
    }
}

def bash(command: str) -> str:
    mode = "read-only" if is_plan_mode() else "workspace-write" # If plan mode is on, use "read-only"; otherwise use "workspace-write". Then hand the command to run_sandboxed.
    return run_sandboxed(command, mode=mode, protected=PROTECTED)
    # shell=True runs it through the system shell.
    # capture_output=True saves the command’s output instead of printing it directly.
    # text=True gives you that output as regular strings, rather than bytes.

    

READ_FILE_TOOL = {
    "type": "function",
    "function": {
        "name": "read_file",
        "description": "Read a file and return its contents",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The path to the file to read"
                }
            },
            "required": ["path"]
        }
    }
}


def read_file(path: str) -> str:
    """Read a file and return its contents."""
    note_read(path)
    with open(path) as f:
        return f.read()

READ_SKILL_TOOL = {
    "type": "function",
    "function": {
        "name" : "read_skill",
        "description" : "Open a skill and return its full instructions.",
        "parameters" : {
            "type": "object",
            "properties" : {
                "name" : {
                    "type" : "string",
                    "description" : "Name of the skill to open"
                }
            },
            "required" : ["name"]
        }
    }
}

def write_file(path: str, content: str) -> str:
    """Create a file,or overwrite it if it already exists."""
    with open(path, "w") as f:
        f.write(content)
    return f"Wrote {path}"

WRITE_FILE_TOOL = {
    "type": "function",
    "function": {
        "name" : "write_file",
        "description" : "Create a file,or overwrite it if it already exists.",
        "parameters" : {
            "type": "object",
            "properties" : {
                "path" : {
                    "type" : "string",
                    "description" : "The path to the file to write or overwrite."
                },
                "content" : {
                    "type" : "string",
                    "description" : "The content to be written."
                }
            },
            "required" : ["path", "content"]
        }
    }
}

def str_replace (path, old_str, new_str, allow_multi_edit=False):
    """Swap exact text in a file. old_str must match exactly once"""
    with open(path) as f:
        content = f.read()

    count = content.count(old_str)
    if count == 0:
        return f"Error: old_str was not found in {path}"
    if count > 1 and not allow_multi_edit:
        return(
            f"Error: old_str matches {count} times in {path}"
            "Add surrounding lines to make it unique, "
            "or set allow_multi_edit to replace them all."
        )

    with open(path, "w") as f:
        f.write(content.replace(old_str, new_str))
    return f"Replaced {count} match(es) in {path}"


STR_REPLACE_TOOL = {
    "type": "function",
    "function": {
        "name": "str_replace",
        "description": "Swap exact text in a file. old_str must match exactly once unless allow_multi_edit is true.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The path to the file to edit."
                },
                "old_str": {
                    "type": "string",
                    "description": "The exact text to find and replace."
                },
                "new_str": {
                    "type": "string",
                    "description": "The replacement text."
                },
                "allow_multi_edit": {
                    "type": "boolean",
                    "description": "Whether to replace all occurrences if old_str matches more than once. Defaults to false."
                }
            },
            "required": ["path", "old_str", "new_str"]
        }
    }
}

def search_web(query: str, max_results: int = 5, search_depth: str = "basic") -> str:
    """Search the web using the Tavily API and return formatted results."""
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return "Error: TAVILY_API_KEY is not set in environment."

    try:
        response = httpx.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "query": query,
                "max_results": max_results,
                "search_depth": search_depth,
                "include_answer": True,
            },
            timeout=15.0,
        )
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError as e:
        return f"Error searching the web: {e}"

    parts = []
    if data.get("answer"):
        parts.append(f"Answer: {data['answer']}")

    results = data.get("results", [])
    for i, item in enumerate(results, 1):
        title = item.get("title", "Untitled")
        url = item.get("url", "")
        content = item.get("content", "")
        parts.append(f"{i}. {title}\n   URL: {url}\n   {content}")

    return "\n\n".join(parts) if parts else "No results found."


SEARCH_WEB_TOOL = {
    "type": "function",
    "function": {
        "name": "search_web",
        "description": "Search the web for up-to-date information using Tavily.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query."
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of search results to return (default 5)."
                },
                "search_depth": {
                    "type": "string",
                    "enum": ["basic", "advanced"],
                    "description": "Search depth: 'basic' for fast results or 'advanced' for deeper results (default 'basic')."
                }
            },
            "required": ["query"]
        }
    }
}

#   • Python dict = JSON "object"
#   • Python list = JSON "array"
#   Since write_todo(todos) takes a LIST OF DICTIONARIES, "todos" should be "type": "array", and
#   its "items" should be "type": "object":


WRITE_TODOS_TOOL = {
    "type": "function",
    "function": {
        "name": "write_todos",
        "description": "Replace the todo list. At most one task may be in_progress.",
        "parameters": {
            "type": "object",
            "properties": {
                "todos": {
                    "type": "array",
                    "description": "The full list of todo items.",
                    "items" : {
                        "type" : "object",
                        "properties" : {
                            "content" : {
                                "type" : "string",
                                "description" : "What needs to be done."
                            },
                            "activeForm": {
                                "type": "string", "description": "Present-continuous (-ing) form of the task, e.g. 'Reading agent.py'."
                            },
                            "status" : {
                                "type" : "string",
                                "enum" : ["pending", "in_progress", "done"],
                                "description" : "Current status of the task."
                            }
                        },
                        "required" : ["content", "activeForm", "status"]
                    }
                }
            },
            "required": ["todos"]
        }
    }
}

# The actual function for the enter plan mode and the submit plan tool, the functions for these are inside the plan.py file
ENTER_PLAN_MODE_TOOL = {
    "type": "function",
    "function": {
        "name": "enter_plan_mode",
        "description": "Enter plan mode to inspect the codebase and write plan.md before making changes.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
}

# So what you'll notice is for the function above and the function below we're not passing any parameters at all because we defined them in the permissions py file. so for the enter plan mode, it doesn't really need to pass in anything and just submit a plan that function already submits the only plan file that exists, which is the plan MD file. So the agent doesn't necessarily have to pass that parameter to it because the function to submit already picks the only one that will exist.

SUBMIT_PLAN_TOOL = {
    "type": "function",
    "function": {
        "name": "submit_plan",
        "description": "Submit plan.md to the user for approval, editing, or rejection.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
}

def browser(command: str) -> str: #Takes the playwright-cli subcommand string from the model, e.g. "fill e2 'hello world'" or "open https://example.com --headed --browser=chrome".
    args = shlex.split(command) # shlex is Python's built-in shell-style splitter. Unlike plain .split(), it keeps quoted text together as one item: • Plain .split(): "fill e2 'hello world'".split() → ["fill", "e2", "'hello", "world'"] (broken!) • shlex.split(): shlex.split("fill e2 'hello world'") → ["fill", "e2", "hello world"] (clean!)
    result = subprocess.run(
        ["playwright-cli", *args], # A single * unpacks a list into another list (just like ** unpacks a dict into key=value).
        capture_output=True,
        text=True,
    )
    return result.stdout + result.stderr


BROWSER_TOOL = {
    "type": "function",
    "function": {
        "name": "browser",
        "description": "Run a playwright-cli command to control a real browser (e.g. 'open https://example.com --headed --browser=chrome', 'snapshot', 'click e1', 'screenshot --filename=page.png', 'close').",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The playwright-cli subcommand and arguments (without the leading 'playwright-cli')."
                }
            },
            "required": ["command"]
        }
    }
}

RUN_SUBAGENT_TOOL = {
    "type": "function",
    "function": {
        "name": "run_subagent",
        "description": "Delegate an isolated subtask to a fresh subagent with no shared conversation history and get back its concise final answer.",
        "parameters": {
            "type": "object",
            "properties": {
                "task": {
                    "type": "string",
                    "description": "Clear description of the task for the subagent to complete."
                },
                "system_prompt": {
                    "type": "string",
                    "description": "Optional custom system prompt for the subagent."
                }
            },
            "required": ["task"]
        }
    }
}

TOOL_SCHEMAS = [
    BASH_TOOL,
    READ_FILE_TOOL,
    READ_SKILL_TOOL,
    WRITE_FILE_TOOL,
    STR_REPLACE_TOOL,
    SEARCH_WEB_TOOL,
    WRITE_TODOS_TOOL,
    ENTER_PLAN_MODE_TOOL,
    SUBMIT_PLAN_TOOL,
    BROWSER_TOOL,
    RUN_SUBAGENT_TOOL,
]

CRITICAL_TOOLS = ["read_file", "str_replace", "write_file"]

TOOLS = {
    "bash": bash,
    "read_file": read_file,
    "read_skill": read_skill,
    "write_file" : write_file,
    "str_replace": str_replace,
    "search_web": search_web,
    "write_todos": write_todos,
    "enter_plan_mode": enter_plan_mode,
    "submit_plan": submit_plan,
    "browser": browser,
    "run_subagent": run_subagent,
}
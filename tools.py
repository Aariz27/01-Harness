import os
import subprocess

import dotenv
import httpx

from skills import read_skill

from context import note_read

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
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    # shell=True runs it through the system shell.
    # capture_output=True saves the command’s output instead of printing it directly.
    # text=True gives you that output as regular strings, rather than bytes.

    return result.stdout + result.stderr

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

TOOL_SCHEMAS = [BASH_TOOL, READ_FILE_TOOL, READ_SKILL_TOOL, WRITE_FILE_TOOL, STR_REPLACE_TOOL, SEARCH_WEB_TOOL]

TOOLS = {
    "bash": bash,
    "read_file": read_file,
    "read_skill": read_skill,
    "write_file" : write_file,
    "str_replace": str_replace,
    "search_web": search_web,
}
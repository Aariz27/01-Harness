import subprocess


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
    with open(path) as f:
        return f.read()


TOOL_SCHEMAS = [BASH_TOOL, READ_FILE_TOOL]

TOOLS = {
    "bash": bash,
    "read_file": read_file
}
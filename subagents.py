# The maing agent can call on sub-agents to do tasks. The sub-agents are orchestrated by the main agent

# Things we will need to consider:
# Tools and permissions of the subagents
# Memory for sub-agents
# Multi-agent workflows
# Race conditions & lock-files

import json

WITHHELD_TOOLS = {"run_subagent", "enter_plan_mode", "submit_plan", "write_todos"} # tools we dont want subagents to have
MAX_TURNS = 10

SUBAGENT_SYSTEM_PROMPT = """
You are a focused subagent working on a single delegated task.
Use the tools available to complete the task, then return a concise final answer.
Do not narrate tool use.
"""


def run_subagent(task: str, system_prompt: str | None = None) -> str: # task is the only cumpolsory argument
    from llm import call_llm
    from permissions import check_permission
    from tools import TOOL_SCHEMAS, TOOLS

    sub_schemas = [] # initalise an empty list which will hold the tool schemas this subagent has access to 
    for schema in TOOL_SCHEMAS:
        if schema["function"]["name"] not in WITHHELD_TOOLS:
            sub_schemas.append(schema) # add the tool schema to sub_schemas if the sub-agent is allowed to use it

    sub_messages = [
        {"role": "system", "content": system_prompt or SUBAGENT_SYSTEM_PROMPT}, # SUBAGENT_SYSTEM_PROMPT is a fallback if the main agent does not pass a system_prompt
        {"role": "user", "content": task}, # the main agent in this case acts as the 'user' for the sake of the chat completions endpoint requirment
    ]

    for _ in range(MAX_TURNS):
        message, _ = call_llm(sub_messages, tools=sub_schemas) # call the call_llm() function from the llm.py file and pass it the sub_messages as the messages arg and the sub_schemas as the tools arg.
        sub_messages.append(message.model_dump(exclude_none=True)) # append the models output to the messages list, in this case obv the sub_messages list

        if not message.tool_calls: # if there's no tool calls
            return message.content or ""

        for tool_call in message.tool_calls: # same shape as agent.py 
            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)

            if name in WITHHELD_TOOLS:
                result = f"Tool '{name}' is not available to subagents." # dont give sub-agents tools they are not allowed
            else:
                verdict = check_permission(name, args) # so if it is allowed to access a certain tool, the use of that tool is subject to the same permission checks as the main agent
                if verdict == "deny":
                    result = f"Permission denied for {name}({args})."
                elif verdict == "ask":
                    answer = input(f"[subagent] Allow {name}({args})? [y/n]: ").strip().lower()
                    if answer == "y":
                        result = TOOLS[name](**args)
                    else:
                        result = f"User denied {name}({args})."
                else:
                    result = TOOLS[name](**args)

            sub_messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

    return "Subagent reached max turns without a final answer." # this entire loop can run for max of 10 turns
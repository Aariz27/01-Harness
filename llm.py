from openai import OpenAI
import dotenv
from tools import TOOL_SCHEMAS
import os

from skills import skills_prompt

dotenv.load_dotenv()

client = OpenAI(
    base_url=dotenv.get_key(".env", "BASE_URL"),
    api_key=dotenv.get_key(".env", "OPENAI_API_KEY")
)

# user_input = input("Enter your prompt: ")


SYSTEM_PROMPT = f"""
You are a coding assistant.
Use the bash tool to inspect files.
Answer back to the user when inspection is done.

Do not narrate tool use. When a tool is needed, call it immediately.
After receiving the result, reply with only the concise answer.

If a tool is not needed then do not call any.

Your current working directory is: {os.getcwd()}

You have skills available. Each one is a set of instructions for a task. 

If a skill matches what the user wants, call read_skill first and follow it.

The skills you have available and what they do are: 
{skills_prompt()}
"""

# messages = [
#     {"role": "system", "content": SYSTEM_PROMPT},
#     {"role": "user", "content": user_input}
# ]

def call_llm(messages, tools=None): # optional tools param so maing agent can access all tools
    response = client.chat.completions.create(
        model="qwen3-coder-30b-a3b-instruct",
        messages=messages,
        tools=TOOL_SCHEMAS if tools is None else tools,
    )

    message = response.choices[0].message # sets the message variable to the first message in the response.choices list, which is the model's response to the user's input. The model's response is a message object that contains the model's output, any tool calls it made, and other metadata about the response. For example, if the model's response is "Hello, world!", then message.content would be "Hello, world!" and message.tool_calls would be an empty list because the model did not call any tools. 
    
    # If the model's response is a tool call, then message.content would be None and message.tool_calls would be a list of tool calls that the model wants to make. For example, if it wants to call the bash tool to run the command "pwd", then message.content would be None and message.tool_calls would be [{"name": "bash", "arguments": {"command": "pwd"}}] because the model is calling the bash tool with the argument "command" set to "pwd".

    response_usage = response.usage
    usage = {
        "prompt_tokens": response_usage.prompt_tokens if response_usage else None,
        "completion_tokens": response_usage.completion_tokens if response_usage else None,
        "total_tokens": response_usage.total_tokens if response_usage else None,
        "cached_tokens": (
            response_usage.prompt_tokens_details.cached_tokens
            if response_usage and response_usage.prompt_tokens_details
            else None
        ),
    }

    # print("Response:")
    # print(message.content)


    return message, usage # this returns message and usage to the agent.py file

# the structure of a tool call response:
# {
#   "tool_calls": [
#     {
#       "type": "function",
#       "function": {
#         "name": "bash",
#         "arguments": "{\"command\":\"pwd\"}"
#       }
#     }
#   ]
# }
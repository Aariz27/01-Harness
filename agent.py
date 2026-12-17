from llm import SYSTEM_PROMPT, call_llm
from tools import TOOLS
import json

user_input = input("Enter your prompt: ")

messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": user_input}
]

while True:
    message, usage = call_llm(messages) # right now, messages is just the user input and the system propmt 

    #call_llm takes in that messages list and sends it to the model, the model decides to call a tool, the tool gets run, the output is printed and we get back message and usage.


    messages.append(message.model_dump(exclude_none=True))
    # this appends the models output to the messages list, thats why its "message."
    # message.model_dump(exclude_none=True) is us calling a method on the message object
    # the method that we called is model_dump, which is a method that returns a dictionary representation of the message object
    # exclude_none=True is a parameter that tells the method to exclude any keys that have a value of None from the dictionary representation of the message object
    # this conversion is necessary because call_llm takes in that messages list and because its using chat.completions.create, it needs the messages to be in a specific format, which is a list of dictionaries, where each dictionary represents a message and has the keys "role" and "content"
    # the "role" and "content" keys are required by the OpenAI API, and they are added in by the model_dump method, which is why we need to call it on the message object before appending it to the messages list

    # on the very first round of calling we have not appended the tool call output so we just keep going, but because there was a tool call request, message.tool_calls is not empty

    if message.content: # checks if the model has returened a message to the user, if it has, it prints it out. Note this does not break the loop.
        print("\n Agent: ", message.content, "\n")

    if not message.tool_calls: # if there are no tool calls, it breaks the loop and ends the program
        # this also means that the model can keep calling tools and returning messages to the user until it decides that it has enough information to answer the user's question, at which point it will return a message to the user and not call any tools, which will break the loop and end the program. So it like the while true, is bascially while 'model is calling tools' == true
        break

    # assuming the model calls a tool, then message.tool_calls would not be empty, it would be a list of tool calls, for example, if the model calls the bash tool, then message.tool_calls would be [{"name": "bash", "arguments": {"command": "pwd"}}] as this is how OpenAI returns tool calls. 

    # so we dont break out, we continue down

        # during all those tool calls, the model is not returning any messages to the user, but because we defined 
    for tool_call in message.tool_calls:
        args = json.loads(tool_call.function.arguments)
        result = TOOLS[tool_call.function.name](**args) # we now run the tool call, and get the results, so if the model called the bash tool with the command "pwd", then result would be the output of running "pwd" in the shell, which is the current working directory.
        print(f"\nTool: {tool_call.function.name}({args})\nResults: {result}\n")

        # here is where we now append that tool call reusult to messages
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": result,
        })

        # anoter round of this loop will start now, it will go on until no more tool requests are made. But this time, the messages list contains the tool call results, so the model can use those results to make more tool calls or to return a message to the user.
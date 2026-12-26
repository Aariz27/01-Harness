from llm import SYSTEM_PROMPT, call_llm
from tools import TOOLS
import json
from context import reminder
from permissions import check_permission


messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        ]
# The terminal frontend calls this directly; the input prompt runs only in the CLI entry point below.
def run_agent(user_input, on_event=None):
    messages.append({"role": "user", "content": user_input})
    turn = 0

    while True:
        rem = reminder()
        if on_event:
            on_event({"type": "reminder", "turn": turn + 1, "content": rem["content"]})
        message, usage = call_llm(messages + [rem]) # right now, messages is just the user input and the system propmt
        turn += 1

        if on_event:
            # Report usage for every model response, including responses that request tools.
            on_event({"type": "usage", "turn": turn, "usage": usage})

        #call_llm takes in that messages list and sends it to the model, the model decides to call a tool, the tool gets run, the tool output is printed and we get back message and usage.


        messages.append(message.model_dump(exclude_none=True))
        # this appends the models output to the messages list, thats why its "message." cause its the var we just assigned to the call_llm(messages) output.
        # message.model_dump(exclude_none=True) is us calling a method on the message object
        # the method that we called is model_dump, which is a method that returns a dictionary representation of the message object
        # exclude_none=True is a parameter that tells the method to exclude any keys that have a value of None from the dictionary representation of the message object
        # this conversion is necessary because call_llm takes in that messages list and because its using chat.completions.create, it needs the messages to be in a specific format, which is a list of dictionaries, where each dictionary represents a message and has the keys "role" and "content"
        # the "role" and "content" keys are required by the OpenAI API, and they are added in by the model_dump method, which is why we need to call it on the message object before appending it to the messages list

        # on the very first round of calling we have not appended the tool call output so we just keep going, but because there was a tool call request, message.tool_calls is not empty

        if message.content and not on_event: # checks if the model has returened a message to the user, if it has, it prints it out. Note this does not break the loop.
            print("\n Agent: ", message.content, "\n")

        if not message.tool_calls: # if there are no tool calls, it breaks the loop and ends the program
            # this also means that the model can keep calling tools and returning messages to the user until it decides that it has enough information to answer the user's question, at which point it will return a message to the user and not call any tools, which will break the loop and end the program. So it like the while true, is bascially while 'model is calling tools' == true
            if on_event:
                # The frontend renders only the completed answer, not intermediate tool-planning text.
                on_event({"type": "final_answer", "content": message.content})
            break

        # assuming the model calls a tool, then message.tool_calls would not be empty, it would be [{"name": "bash", "arguments": {"command": "pwd"}}] as this is how OpenAI returns tool calls.

        # so we dont break out, we continue down

            # during all those tool calls, the model is not returning any messages to the user, but because we defined
        for tool_call in message.tool_calls:
            args = json.loads(tool_call.function.arguments)
            name = tool_call.function.name

            if on_event:
                # Structured events let the frontend show tool arguments and results separately.
                on_event({
                    "type": "tool_call",
                    "turn": turn,
                    "name": name,
                    "arguments": args,
                })

            verdict = check_permission(name, args) # So this is the function that we created in the permission file to do the permission check 
            if verdict == "deny":
                result = f"Permission denied for {name}({args})." # So this will obviously just deny the tool call, but it doesn't exit the loop. So the model the model will read that the permission has been denied, but now the user can input a new prompt if there are no more tool calls to be made
            elif verdict == "ask":
                answer = input(f"Allow {name}({args})? [y/n]: ").strip().lower() # It asks the user when the verdict is to ask, and then if the answer is yes from the user, it just runs it if the answer is no, it denies it and tells the agent and if it's none of these things, which means that the check permissions function doesn't return deny or ask, so it returns allow then the tool call will just run as normal
                if answer == "y":
                    result = TOOLS[name](**args)
                else:
                    result = f"User denied {name}({args})."
            else:
                result = TOOLS[name](**args)

            if on_event:
                on_event({
                    "type": "tool_result",
                    "turn": turn,
                    "name": name,
                    "result": result,
                })
            else:
                print(f"\nTool: {name}({args})\nResults: {result}\n")
                print(f"Usage: {usage}")

            # here is where we now append that tool call result to messages
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

            # anoter round of this loop will start now, it will go on until no more tool requests are made. But this time, the messages list contains the tool call results, so the model can use those results to make more tool calls or to return a message to the user.

    
    run_agent(input("Enter your prompt: "), on_event=on_event)
    return message.content


if __name__ == "__main__":
    run_agent(input("Enter your prompt: "))

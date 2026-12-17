import json
from collections.abc import Callable

from llm import SYSTEM_PROMPT, call_llm
from tools import TOOLS

AgentEvent = dict[str, object]
EventHandler = Callable[[AgentEvent], None]


def run_agent(user_input: str, on_event: EventHandler | None = None) -> str | None:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ]
    turn = 0

    while True:
        message, usage = call_llm(messages)
        turn += 1

        if on_event:
            on_event({"type": "usage", "turn": turn, "usage": usage})

        messages.append(message.model_dump(exclude_none=True))

        if not message.tool_calls:
            if on_event:
                on_event({"type": "final_answer", "content": message.content})
            return message.content

        for tool_call in message.tool_calls:
            name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)

            if on_event:
                on_event({
                    "type": "tool_call",
                    "turn": turn,
                    "name": name,
                    "arguments": arguments,
                })

            result = TOOLS[name](**arguments)

            if on_event:
                on_event({
                    "type": "tool_result",
                    "turn": turn,
                    "name": name,
                    "result": result,
                })

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

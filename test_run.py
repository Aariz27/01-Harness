import unittest
from types import SimpleNamespace
from unittest.mock import patch

from rich.console import Console

import agent
from run import run_prompt


def make_message(content: str | None, tool_calls: list[object]) -> SimpleNamespace:
    return SimpleNamespace(
        content=content,
        tool_calls=tool_calls,
        model_dump=lambda exclude_none: {"role": "assistant", "content": content},
    )


class TerminalFrontendTests(unittest.TestCase):
    def test_renders_usage_tools_and_final_answer(self) -> None:
        tool_call = SimpleNamespace(
            id="call-1",
            function=SimpleNamespace(
                name="read_file",
                arguments='{"path":"sample.txt"}',
            ),
        )
        responses = [
            (
                make_message(None, [tool_call]),
                {
                    "prompt_tokens": 20,
                    "completion_tokens": 3,
                    "total_tokens": 23,
                    "cached_tokens": 5,
                },
            ),
            (
                make_message("Finished", []),
                {
                    "prompt_tokens": 30,
                    "completion_tokens": 2,
                    "total_tokens": 32,
                    "cached_tokens": 8,
                },
            ),
        ]
        console = Console(record=True, width=120, color_system=None)

        with patch.object(agent, "call_llm", side_effect=responses), patch.dict(
            agent.TOOLS, {"read_file": lambda **kwargs: "sample contents"}
        ):
            answer = run_prompt("inspect sample.txt", console)

        output = console.export_text()
        self.assertEqual(answer, "Finished")
        self.assertIn("Cached input", output)
        self.assertIn("Uncached input", output)
        self.assertIn("Session total", output)
        self.assertIn("37", output)
        self.assertIn("Tool call", output)
        self.assertIn("read_file", output)
        self.assertIn("sample contents", output)
        self.assertIn("Agent final answer", output)
        self.assertIn("Finished", output)

    def test_shows_cached_usage_as_unavailable_when_not_reported(self) -> None:
        responses = [
            (
                make_message("Done", []),
                {
                    "prompt_tokens": 10,
                    "completion_tokens": 2,
                    "total_tokens": 12,
                    "cached_tokens": None,
                },
            )
        ]
        console = Console(record=True, width=120, color_system=None)

        with patch.object(agent, "call_llm", side_effect=responses):
            run_prompt("hello", console)

        output = console.export_text()
        self.assertIn("Cached input", output)
        self.assertIn("n/a", output)


if __name__ == "__main__":
    unittest.main()

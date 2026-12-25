from functools import lru_cache
import json
import os
import urllib.request
from urllib.parse import urlparse

import dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from agent import run_agent
from todos import active_form, todos_prompt

USAGE_FIELDS = (
    "prompt_tokens",
    "cached_tokens",
    "fresh_prompt_tokens",
    "completion_tokens",
    "total_tokens",
)


def _format_count(value: int | None) -> str:
    return f"{value:,}" if value is not None else "n/a"


def _fresh_prompt_tokens(usage: dict[str, int | None]) -> int | None:
    prompt_tokens = usage.get("prompt_tokens")
    cached_tokens = usage.get("cached_tokens")
    if prompt_tokens is None:
        return None
    if cached_tokens is None:
        return prompt_tokens
    if not 0 <= cached_tokens <= prompt_tokens:
        return None
    return prompt_tokens - cached_tokens


@lru_cache(maxsize=1)
def _get_context_window() -> int | None:
    """Query LM Studio's /api/v0/models once for the loaded model's context length."""
    base_url = dotenv.get_key(".env", "BASE_URL") or os.getenv("BASE_URL")
    if not base_url:
        return None
    parsed = urlparse(base_url)
    if not parsed.scheme or not parsed.netloc:
        return None
    models_url = f"{parsed.scheme}://{parsed.netloc}/api/v0/models"
    try:
        with urllib.request.urlopen(models_url, timeout=0.5) as resp:
            data = json.loads(resp.read())
    except Exception:
        return None

    for model in data.get("data", []):
        if model.get("state") == "loaded":
            return model.get("loaded_context_length") or model.get("max_context_length")
    return None


def _format_context_used(tokens: int | None, context_window: int | None) -> str:
    if tokens is None:
        return "n/a"
    if context_window:
        pct = (tokens / context_window) * 100
        return f"{tokens:,} / {context_window:,} ({pct:.1f}%)"
    return f"{tokens:,}"


def _update_totals(totals: dict[str, int | None], usage: dict[str, int | None]) -> None:
    values = {
        "prompt_tokens": usage.get("prompt_tokens"),
        "cached_tokens": usage.get("cached_tokens"),
        "fresh_prompt_tokens": _fresh_prompt_tokens(usage),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
    }

    for field, value in values.items():
        if value is not None:
            totals[field] = (totals[field] or 0) + value


def _show_usage(
    console: Console,
    turn: int,
    usage: dict[str, int | None],
    totals: dict[str, int | None],
) -> None:
    _update_totals(totals, usage)
    call_values = {
        "prompt_tokens": usage.get("prompt_tokens"),
        "cached_tokens": usage.get("cached_tokens"),
        "fresh_prompt_tokens": _fresh_prompt_tokens(usage),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
    }

    table = Table(title=f"Token usage · model call {turn}", expand=True)
    table.add_column("Scope", style="bold")
    table.add_column("Prompt / input", justify="right")
    table.add_column("Cached input", justify="right")
    table.add_column("Uncached input", justify="right")
    table.add_column("Completion / output", justify="right")
    table.add_column("Context used", justify="right")
    table.add_column("Total", justify="right")

    context_window = _get_context_window()
    current_context = call_values["total_tokens"] or call_values["prompt_tokens"]
    context_str = _format_context_used(current_context, context_window)

    def values_row(values: dict[str, int | None]) -> list[str]:
        formatted = [_format_count(values[field]) for field in USAGE_FIELDS]
        return [*formatted[:-1], context_str, formatted[-1]]

    table.add_row(f"Call {turn}", *values_row(call_values))
    table.add_row("Session total", *values_row(totals), style="cyan")
    console.print(table)


def _render_event(
    console: Console,
    event: dict[str, object],
    totals: dict[str, int | None],
) -> None:
    event_type = event["type"]

    if event_type == "reminder":
        console.print(
            Panel(
                Text(str(event["content"]), style="dim"),
                title=f"Context · model call {event['turn']}",
                border_style="dim",
            )
        )
    elif event_type == "usage":
        _show_usage(console, event["turn"], event["usage"], totals)
    elif event_type == "tool_call":
        arguments = json.dumps(event["arguments"], indent=2, ensure_ascii=False)
        console.print(
            Panel(
                Syntax(arguments, "json", word_wrap=True),
                title=f"Tool call · {event['name']} · model call {event['turn']}",
                border_style="yellow",
            )
        )
    elif event_type == "tool_result":
        console.print(
            Panel(
                Text(str(event["result"])),
                title=f"Tool result · {event['name']}",
                border_style="yellow",
            )
        )
        if event["name"] == "write_todos" and todos_prompt():
            current = active_form()
            console.print(
                Panel(
                    Text(todos_prompt()),
                    title="Todo list",
                    subtitle=f"Active: {current}" if current else None,
                    border_style="magenta",
                )
            )
    elif event_type == "final_answer":
        answer = event["content"]
        content = Markdown(answer) if isinstance(answer, str) and answer else Text(
            "The model returned no final text."
        )
        console.print(Panel(content, title="Agent final answer", border_style="green"))


def run_prompt(prompt: str, console: Console) -> str | None:
    totals = dict.fromkeys(USAGE_FIELDS)
    return run_agent(prompt, lambda event: _render_event(console, event, totals))


def main() -> None:
    console = Console()
    console.print(
        Panel(
            "Token usage, tool activity, and the final answer are shown as separate sections.",
            title="Coding agent",
            border_style="blue",
        )
    )
    prompt = console.input("[bold cyan]You[/] › ").strip()
    if not prompt:
        console.print("[yellow]Enter a prompt before starting the agent.[/]")
        return

    run_prompt(prompt, console)


if __name__ == "__main__":
    main()


import json

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from agent import run_agent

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
    if (
        prompt_tokens is None
        or cached_tokens is None
        or not 0 <= cached_tokens <= prompt_tokens
    ):
        return None
    return prompt_tokens - cached_tokens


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
    table.add_column("Total", justify="right")

    def values_row(values: dict[str, int | None]) -> list[str]:
        return [_format_count(values[field]) for field in USAGE_FIELDS]

    table.add_row(f"Call {turn}", *values_row(call_values))
    table.add_row("Session total", *values_row(totals), style="cyan")
    console.print(table)


def _render_event(
    console: Console,
    event: dict[str, object],
    totals: dict[str, int | None],
) -> None:
    event_type = event["type"]

    if event_type == "usage":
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

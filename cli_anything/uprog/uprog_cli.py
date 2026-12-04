"""Click CLI and REPL for Bolid UProg (CLI-Anything harness)."""

from __future__ import annotations

import json
import shlex
import sys
from functools import wraps
from typing import Any, Callable

import click

from . import __version__
from .core import (
    UProgError,
    click_control,
    get_status,
    inspect_controls,
    launch_uprog,
    read_control,
    send_keys_to_uprog,
    set_control_text,
)


def _emit(ctx: click.Context, data: Any, human_fn: Callable[[Any], None]) -> None:
    if ctx.obj and ctx.obj.get("json"):
        click.echo(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        human_fn(data)


def _handle_errors(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        ctx = click.get_current_context()
        try:
            return fn(*args, **kwargs)
        except UProgError as exc:
            if ctx.obj and ctx.obj.get("json"):
                click.echo(json.dumps({"error": str(exc)}, ensure_ascii=False))
            else:
                click.echo(f"Error: {exc}", err=True)
            ctx.exit(1)

    return wrapper


@click.group(invoke_without_command=True)
@click.option("--json", "as_json", is_flag=True, help="Output structured JSON.")
@click.version_option(version=__version__, prog_name="cli-anything-uprog")
@click.pass_context
def main(ctx: click.Context, as_json: bool) -> None:
    """Bolid UProg CLI -- Agent-native control for UProg on Windows.

    Run without a subcommand to enter interactive REPL mode.
    """
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    ctx.ensure_object(dict)
    ctx.obj["json"] = as_json
    if ctx.invoked_subcommand is None:
        ctx.invoke(repl)


@main.command()
@click.pass_context
@_handle_errors
def status(ctx: click.Context) -> None:
    """Check if UProg is running and show window/status bar info."""
    data = get_status()

    def _human(d: dict[str, Any]) -> None:
        if not d.get("running"):
            click.echo(f"UProg is not running: {d.get('error', '')}")
            return
        click.echo(f"Running: {d['title']} (handle={d['handle']})")
        if d.get("status_bar"):
            click.echo("StatusBar: " + " | ".join(d["status_bar"]))

    _emit(ctx, data, _human)


@main.command()
@click.option("--path", default=None, help="Path to UProg.exe (or set UPROG_PATH).")
@click.option("--wait", default=5.0, show_default=True, help="Seconds to wait for window.")
@click.pass_context
@_handle_errors
def launch(ctx: click.Context, path: str | None, wait: float) -> None:
    """Launch UProg.exe if not already running."""
    data = launch_uprog(path=path, wait_seconds=wait)
    _emit(ctx, data, lambda d: click.echo(f"{d['status']}: {d['title']}"))


@main.command()
@click.option("--all", "include_all", is_flag=True, help="Include non-interactive container controls.")
@click.pass_context
@_handle_errors
def inspect(ctx: click.Context, include_all: bool) -> None:
    """List visible controls in the UProg window."""
    items = inspect_controls(include_all=include_all)

    def _human(rows: list[dict[str, Any]]) -> None:
        click.echo(f"Controls ({len(rows)}):")
        for r in rows:
            extra = f" help={r['help']!r}" if r.get("help") else ""
            click.echo(f"  [{r['index']}] {r['type']}: name={r['name']!r}{extra}")

    _emit(ctx, items, _human)


@main.command()
@click.option("--index", "-i", type=int, default=None, help="Control index from inspect.")
@click.option("--name", "-n", type=str, default=None, help="Control name (exact or substring).")
@click.option("--all", "include_all", is_flag=True, help="Search across all controls.")
@click.pass_context
@_handle_errors
def click_cmd(ctx: click.Context, index: int | None, name: str | None, include_all: bool) -> None:
    """Click a button, menu item, tab, or tree item."""
    data = click_control(index=index, name=name, double=False, include_all=include_all)
    _emit(ctx, data, lambda d: click.echo(f"Clicked [{d['control']['index']}] {d['control']['type']} {d['control']['name']!r}"))


main.add_command(click_cmd, name="click")


@main.command("double-click")
@click.option("--index", "-i", type=int, default=None, help="Control index from inspect.")
@click.option("--name", "-n", type=str, default=None, help="Control name (exact or substring).")
@click.option("--all", "include_all", is_flag=True, help="Search across all controls.")
@click.pass_context
@_handle_errors
def double_click_cmd(ctx: click.Context, index: int | None, name: str | None, include_all: bool) -> None:
    """Double-click a tree item or list entry."""
    data = click_control(index=index, name=name, double=True, include_all=include_all)
    _emit(ctx, data, lambda d: click.echo(f"Double-clicked [{d['control']['index']}] {d['control']['name']!r}"))


@main.command("set-text")
@click.option("--index", "-i", type=int, default=None, help="Control index from inspect.")
@click.option("--name", "-n", type=str, default=None, help="Control name (exact or substring).")
@click.option("--all", "include_all", is_flag=True, help="Search across all controls.")
@click.argument("value")
@click.pass_context
@_handle_errors
def set_text_cmd(
    ctx: click.Context,
    index: int | None,
    name: str | None,
    include_all: bool,
    value: str,
) -> None:
    """Set text in an input field."""
    data = set_control_text(value=value, index=index, name=name, include_all=include_all)
    _emit(ctx, data, lambda d: click.echo(f"Set text on [{d['control']['index']}] -> {d['value']!r}"))


@main.command()
@click.option("--index", "-i", type=int, default=None, help="Control index from inspect.")
@click.option("--name", "-n", type=str, default=None, help="Control name (exact or substring).")
@click.option("--all", "include_all", is_flag=True, help="Search across all controls.")
@click.pass_context
@_handle_errors
def read(ctx: click.Context, index: int | None, name: str | None, include_all: bool) -> None:
    """Read text from a control."""
    data = read_control(index=index, name=name, include_all=include_all)
    _emit(ctx, data, lambda d: click.echo(d["text"]))


@main.command()
@click.argument("sequence")
@click.pass_context
@_handle_errors
def keys(ctx: click.Context, sequence: str) -> None:
    """Send keystrokes to UProg (e.g. '{TAB}', '{ENTER}', '^o')."""
    data = send_keys_to_uprog(sequence)
    _emit(ctx, data, lambda d: click.echo(f"Sent keys: {d['keys']}"))


@main.command()
@click.pass_context
def repl(ctx: click.Context) -> None:
    """Start interactive REPL session."""
    click.echo("cli-anything-uprog REPL (type 'help' or 'exit')")
    while True:
        try:
            line = input("uprog> ").strip()
        except (EOFError, KeyboardInterrupt):
            click.echo()
            break
        if not line:
            continue
        if line in {"exit", "quit"}:
            break
        if line == "help":
            click.echo(main.get_help(ctx))
            continue
        try:
            args = shlex.split(line)
        except ValueError as exc:
            click.echo(f"Parse error: {exc}", err=True)
            continue
        try:
            main.main(args=args, prog_name="cli-anything-uprog", standalone_mode=False, obj=ctx.obj)
        except SystemExit:
            pass
        except Exception as exc:
            click.echo(f"Error: {exc}", err=True)


if __name__ == "__main__":
    main()

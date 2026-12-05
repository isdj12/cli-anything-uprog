"""Click CLI and REPL for Bolid UProg (CLI-Anything harness)."""

from __future__ import annotations

import json
import shlex
import sys
from functools import wraps
from typing import Any, Callable

import click

from . import __version__, cnu, core
from .core import DEFAULT_DEPTH, UProgError


def _configure_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _render(ctx: click.Context, payload: Any, format_text: Callable[[Any], None]) -> None:
    if ctx.obj and ctx.obj.get("json"):
        click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        format_text(payload)


def _catch_errors(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def guarded(*args: Any, **kwargs: Any) -> Any:
        ctx = click.get_current_context()
        try:
            return fn(*args, **kwargs)
        except UProgError as exc:
            if ctx.obj and ctx.obj.get("json"):
                click.echo(json.dumps({"error": str(exc)}, ensure_ascii=False))
            else:
                click.echo(f"Error: {exc}", err=True)
            ctx.exit(1)

    return guarded


@click.group(invoke_without_command=True)
@click.option("--json", "as_json", is_flag=True, help="Output structured JSON.")
@click.version_option(version=__version__, prog_name="cli-anything-uprog")
@click.pass_context
def main(ctx: click.Context, as_json: bool) -> None:
    """Bolid UProg CLI -- Agent-native control for UProg.exe and .cnu configs.

    AI Agents: run 'cli-anything-uprog --json guide' first for step-by-step workflows.
    Always pass '--json' for structured output, use 'cnu' for offline .cnu files,
    and use 'type' (not 'keys') for Cyrillic text or Windows file paths.
    """
    _configure_utf8()
    ctx.ensure_object(dict)
    if as_json or "json" not in ctx.obj:
        ctx.obj["json"] = as_json
    if ctx.invoked_subcommand is None:
        ctx.invoke(start_repl)


@main.command("status")
@click.pass_context
@_catch_errors
def show_status(ctx: click.Context) -> None:
    """Check if UProg is running and show window/status bar details."""
    state = core.check_status()

    def format_status(s: dict[str, Any]) -> None:
        if not s.get("running"):
            click.echo(f"UProg is not running: {s.get('error', '')}")
            return
        click.echo(f"Running: {s['title']} (handle={s['handle']})")
        if s.get("dialogs"):
            click.echo("Open dialogs: " + ", ".join(s["dialogs"]))
        if s.get("status_bar"):
            click.echo("StatusBar: " + " | ".join(s["status_bar"]))

    _render(ctx, state, format_status)


@main.command()
@click.option("--path", default=None, help="Path to UProg.exe (or set UPROG_PATH).")
@click.option("--wait", default=5.0, show_default=True, help="Seconds to wait for window.")
@click.pass_context
@_catch_errors
def launch(ctx: click.Context, path: str | None, wait: float) -> None:
    """Launch UProg.exe if not already running."""
    win = core.launch(path=path, timeout=wait)
    _render(ctx, win, lambda w: click.echo(f"{w['status']}: {w['title']}"))


@main.command()
@click.option(
    "--depth",
    "-d",
    type=int,
    default=DEFAULT_DEPTH,
    show_default=True,
    help="Max UI tree depth (0 for unlimited).",
)
@click.option("--all", "include_all", is_flag=True, help="Include non-interactive container controls.")
@click.pass_context
@_catch_errors
def inspect(ctx: click.Context, depth: int, include_all: bool) -> None:
    """List visible controls in the UProg window."""
    controls = core.inspect_controls(include_all=include_all, depth=depth)

    def format_controls(rows: list[dict[str, Any]]) -> None:
        click.echo(f"Controls ({len(rows)}):")
        for r in rows:
            parent = f" parent={r['parent']!r}" if r.get("parent") else ""
            current = f" text={r['text']!r}" if r.get("text") else ""
            extra = f" help={r['help']!r}" if r.get("help") else ""
            click.echo(f"  [{r['index']}] {r['type']}: name={r['name']!r}{current}{parent}{extra}")

    _render(ctx, controls, format_controls)


@main.command("click")
@click.option("--index", "-i", type=int, default=None, help="Control index from inspect.")
@click.option("--name", "-n", type=str, default=None, help="Control name (exact or substring).")
@click.option("--depth", "-d", type=int, default=DEFAULT_DEPTH, show_default=True, help="UI scan depth.")
@click.option("--all", "include_all", is_flag=True, help="Search across all controls.")
@click.pass_context
@_catch_errors
def single_click(
    ctx: click.Context,
    index: int | None,
    name: str | None,
    depth: int,
    include_all: bool,
) -> None:
    """Click a button, menu item, tab, or tree item."""
    event = core.click_control(index=index, name=name, double=False, include_all=include_all, depth=depth)
    _render(
        ctx,
        event,
        lambda e: click.echo(f"Clicked [{e['control']['index']}] {e['control']['type']} {e['control']['name']!r}"),
    )


@main.command("double-click")
@click.option("--index", "-i", type=int, default=None, help="Control index from inspect.")
@click.option("--name", "-n", type=str, default=None, help="Control name (exact or substring).")
@click.option("--depth", "-d", type=int, default=DEFAULT_DEPTH, show_default=True, help="UI scan depth.")
@click.option("--all", "include_all", is_flag=True, help="Search across all controls.")
@click.pass_context
@_catch_errors
def double_click(
    ctx: click.Context,
    index: int | None,
    name: str | None,
    depth: int,
    include_all: bool,
) -> None:
    """Double-click a tree item or list entry."""
    event = core.click_control(index=index, name=name, double=True, include_all=include_all, depth=depth)
    _render(
        ctx,
        event,
        lambda e: click.echo(f"Double-clicked [{e['control']['index']}] {e['control']['name']!r}"),
    )


@main.command("set-text")
@click.option("--index", "-i", type=int, default=None, help="Control index from inspect.")
@click.option("--name", "-n", type=str, default=None, help="Control name (exact or substring).")
@click.option("--depth", "-d", type=int, default=DEFAULT_DEPTH, show_default=True, help="UI scan depth.")
@click.option("--all", "include_all", is_flag=True, help="Search across all controls.")
@click.argument("text")
@click.pass_context
@_catch_errors
def set_text(
    ctx: click.Context,
    index: int | None,
    name: str | None,
    depth: int,
    include_all: bool,
    text: str,
) -> None:
    """Set text in an input field."""
    event = core.fill_control(text=text, index=index, name=name, include_all=include_all, depth=depth)
    _render(ctx, event, lambda e: click.echo(f"Set text on [{e['control']['index']}] -> {e['value']!r}"))


@main.command("type")
@click.option("--index", "-i", type=int, default=None, help="Optional target control index.")
@click.option("--name", "-n", type=str, default=None, help="Optional target control name.")
@click.option("--depth", "-d", type=int, default=DEFAULT_DEPTH, show_default=True, help="UI scan depth.")
@click.option("--enter", is_flag=True, help="Press Enter after pasting text.")
@click.option("--clear", is_flag=True, help="Clear existing field text before pasting.")
@click.argument("text")
@click.pass_context
@_catch_errors
def type_text(
    ctx: click.Context,
    index: int | None,
    name: str | None,
    depth: int,
    enter: bool,
    clear: bool,
    text: str,
) -> None:
    """Paste arbitrary Unicode/Cyrillic text or file paths via clipboard."""
    event = core.paste_text(text=text, enter=enter, clear=clear, index=index, name=name, depth=depth)
    _render(ctx, event, lambda e: click.echo(f"Typed: {e['text']!r}"))


@main.command()
@click.option("--index", "-i", type=int, default=None, help="Control index from inspect.")
@click.option("--name", "-n", type=str, default=None, help="Control name (exact or substring).")
@click.option("--depth", "-d", type=int, default=DEFAULT_DEPTH, show_default=True, help="UI scan depth.")
@click.option("--all", "include_all", is_flag=True, help="Search across all controls.")
@click.pass_context
@_catch_errors
def read(
    ctx: click.Context,
    index: int | None,
    name: str | None,
    depth: int,
    include_all: bool,
) -> None:
    """Read text from a control."""
    content = core.read_control(index=index, name=name, include_all=include_all, depth=depth)
    _render(ctx, content, lambda c: click.echo(c["text"]))


@main.command("keys")
@click.argument("sequence")
@click.pass_context
@_catch_errors
def press_keys(ctx: click.Context, sequence: str) -> None:
    """Send keystrokes to UProg (e.g. '{TAB}', '{ENTER}', '^o')."""
    event = core.send_keys(sequence)
    _render(ctx, event, lambda e: click.echo(f"Sent keys: {e['keys']}"))


@main.command("open")
@click.argument("file_path")
@click.option("--delay", default=0.8, show_default=True, help="Seconds to wait for Open dialog.")
@click.pass_context
@_catch_errors
def open_file(ctx: click.Context, file_path: str, delay: float) -> None:
    """Open a .cnu configuration file inside UProg."""
    event = core.open_cnu(path=file_path, delay=delay)
    _render(ctx, event, lambda e: click.echo(f"Opened: {e['path']}"))


@main.command("save")
@click.argument("file_path", required=False, default=None)
@click.option("--delay", default=0.8, show_default=True, help="Seconds to wait for Save dialog.")
@click.pass_context
@_catch_errors
def save_file(ctx: click.Context, file_path: str | None, delay: float) -> None:
    """Save current configuration in UProg (optionally to FILE_PATH)."""
    event = core.save_cnu(path=file_path, delay=delay)
    _render(ctx, event, lambda e: click.echo(f"Saved: {e['path'] or '(active file)'}"))


@main.group("cnu")
def cnu_group() -> None:
    """Inspect, generate, and manage Bolid .cnu configuration files directly."""


@cnu_group.command("templates")
@click.option("--based", default=None, help="Path to BASED.CNU (auto-detected if omitted).")
@click.option("--type", "device_type", type=int, default=None, help="Filter by DeviceType code.")
@click.pass_context
@_catch_errors
def show_templates(ctx: click.Context, based: str | None, device_type: int | None) -> None:
    """List device templates from UProg's BASED.CNU."""
    templates = cnu.list_templates(based_path=based, device_type=device_type)

    def format_templates(rows: list[dict[str, Any]]) -> None:
        click.echo(f"Templates ({len(rows)}):")
        for r in rows:
            click.echo(
                f"  [{r['section']}] DeviceType={r['device_type']} "
                f"Version={r['device_version']} Length={r['length']} Lines={r['line_count']}"
            )

    _render(ctx, templates, format_templates)


@cnu_group.command("read")
@click.argument("file_path")
@click.pass_context
@_catch_errors
def read_cnu(ctx: click.Context, file_path: str) -> None:
    """Parse and display devices inside a .cnu file."""
    devices = cnu.parse_file(file_path)

    def format_devices(rows: list[dict[str, Any]]) -> None:
        click.echo(f"Devices ({len(rows)}):")
        for r in rows:
            click.echo(
                f"  [{r['section']}] Address={r['address']} DeviceType={r['device_type']} "
                f"Version={r['device_version']} Length={r['length']} Lines={r['line_count']}"
            )

    _render(ctx, devices, format_devices)


@cnu_group.command("create")
@click.argument("file_path")
@click.option("--type", "device_type", type=int, required=True, help="Bolid DeviceType code (e.g. 14 for C2000-4).")
@click.option("--address", "-a", type=int, default=1, show_default=True, help="RS-485 device address (1..127).")
@click.option("--version", "-v", type=int, default=None, help="Firmware version code (e.g. 123).")
@click.option("--based", default=None, help="Optional path to BASED.CNU template file.")
@click.option("--append", is_flag=True, help="Append device to existing .cnu file instead of overwriting.")
@click.pass_context
@_catch_errors
def create_cnu(
    ctx: click.Context,
    file_path: str,
    device_type: int,
    address: int,
    version: int | None,
    based: str | None,
    append: bool,
) -> None:
    """Create a .cnu configuration file (virtual board) from BASED.CNU or defaults."""
    created = cnu.create_board(
        output=file_path,
        device_type=device_type,
        address=address,
        version=version,
        based_path=based,
        append=append,
    )
    _render(
        ctx,
        created,
        lambda c: click.echo(
            f"Saved {c['path']} (devices={c['devices']}, "
            f"added DeviceType={c['added']['device_type']} at address {c['added']['address']})"
        ),
    )


@main.command("guide")
@click.pass_context
def show_guide(ctx: click.Context) -> None:
    """Show AI agent workflow playbook for operating UProg and .cnu files."""
    playbook = {
        "rules": [
            "Always run commands via cli-anything-uprog --json <subcommand>; never write temporary .py scripts.",
            "Re-run 'inspect' after every click on a menu, tab, tree node, or dialog button because UProg dynamically rebuilds controls.",
            "Modal dialogs opened by UProg appear at the top of 'inspect' and in 'status.dialogs'.",
            "Always use 'type' (clipboard paste) instead of 'keys' for Cyrillic text or Windows file paths containing backslashes.",
        ],
        "workflows": {
            "offline_cnu_board": [
                "cli-anything-uprog --json cnu templates",
                "cli-anything-uprog --json cnu create board.cnu --type 14 --address 1",
                "cli-anything-uprog --json cnu read board.cnu",
                "cli-anything-uprog --json open board.cnu",
            ],
            "live_device_rs485": [
                "cli-anything-uprog --json status",
                "cli-anything-uprog --json launch",
                "cli-anything-uprog --json inspect",
                "cli-anything-uprog --json double-click --name COM1",
                "cli-anything-uprog --json inspect",
            ],
            "edit_and_save": [
                "cli-anything-uprog --json click --name <tab_or_button>",
                "cli-anything-uprog --json inspect",
                "cli-anything-uprog --json set-text --index <idx> <new_text>",
                "cli-anything-uprog --json save output.cnu",
            ],
        },
    }

    def format_guide(g: dict[str, Any]) -> None:
        click.echo("Agent Rules:")
        for rule in g["rules"]:
            click.echo(f"  - {rule}")
        click.echo("\nWorkflows:")
        for title, steps in g["workflows"].items():
            click.echo(f"  [{title}]")
            for step in steps:
                click.echo(f"    {step}")

    _render(ctx, playbook, format_guide)


@main.command("repl")
@click.pass_context
def start_repl(ctx: click.Context) -> None:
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

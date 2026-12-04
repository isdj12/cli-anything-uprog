"""Core pywinauto UI Automation backend for Bolid UProg."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from typing import Any

INTERACTIVE_TYPES = {
    "Button",
    "MenuItem",
    "TabItem",
    "Edit",
    "ComboBox",
    "CheckBox",
    "RadioButton",
    "TreeItem",
    "ListItem",
    "DataItem",
}

DEFAULT_UPROG_PATHS = [
    r"C:\Program Files (x86)\Bolid\UProg\UProg.exe",
    r"C:\Program Files\Bolid\UProg\UProg.exe",
    r"C:\Bolid\UProg\UProg.exe",
]


class UProgError(RuntimeError):
    """Raised when UProg cannot be found or automated."""


def _import_pywinauto() -> tuple[Any, Any, Any]:
    if os.name != "nt":
        raise UProgError("UProg GUI automation requires Windows (os.name == 'nt').")
    try:
        from pywinauto import Application, Desktop, keyboard
    except ImportError as exc:
        raise UProgError(
            "pywinauto is not installed. Run: pip install pywinauto"
        ) from exc
    return Application, Desktop, keyboard


def find_uprog_window() -> Any:
    """Locate the running UProg top-level window via UIA."""
    Application, Desktop, _ = _import_pywinauto()
    windows = Desktop(backend="uia").windows()
    for exact in (True, False):
        for win in windows:
            title = (win.window_text() or "").strip()
            low = title.lower()
            matched = (low == "uprog") if exact else ("uprog" in low and "cli-anything" not in low)
            if matched:
                app = Application(backend="uia").connect(handle=win.handle)
                return app.window(handle=win.handle)
    raise UProgError("UProg window not found. Launch UProg first with 'launch'.")


def find_uprog_executable(explicit_path: str | None = None) -> str:
    """Resolve UProg.exe path from explicit argument, env var, or default locations."""
    candidates = [
        explicit_path,
        os.environ.get("UPROG_PATH"),
        *DEFAULT_UPROG_PATHS,
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(Path(candidate))
    raise UProgError(
        "UProg.exe not found. Pass --path or set UPROG_PATH environment variable."
    )


def launch_uprog(path: str | None = None, wait_seconds: float = 2.0) -> dict[str, Any]:
    """Start UProg.exe if not already running and return window info."""
    try:
        win = find_uprog_window()
        return {
            "status": "already_running",
            "title": win.window_text(),
            "handle": win.handle,
        }
    except UProgError:
        pass

    exe_path = find_uprog_executable(path)
    subprocess.Popen([exe_path], cwd=str(Path(exe_path).parent))
    deadline = time.time() + max(wait_seconds, 1.0)
    while time.time() < deadline:
        try:
            win = find_uprog_window()
            return {
                "status": "launched",
                "path": exe_path,
                "title": win.window_text(),
                "handle": win.handle,
            }
        except UProgError:
            time.sleep(0.3)

    raise UProgError(f"Started {exe_path}, but UProg window did not appear in time.")


def _extract_control_info(el: Any, index: int) -> dict[str, Any]:
    info = el.element_info
    rect = info.rectangle
    name = (info.name or "").strip()
    help_text = ""
    try:
        legacy = el.legacy_properties()
        help_text = (legacy.get("Help") or legacy.get("Description") or "").strip()
    except Exception:
        pass

    return {
        "index": index,
        "type": info.control_type or "",
        "name": name,
        "automation_id": info.automation_id or "",
        "help": help_text,
        "rect": [rect.left, rect.top, rect.right, rect.bottom] if rect else [],
        "enabled": bool(info.enabled),
    }


def _collect_controls(win: Any, include_all: bool = False) -> list[tuple[Any, dict[str, Any]]]:
    results: list[tuple[Any, dict[str, Any]]] = []
    for el in win.descendants():
        ct = el.element_info.control_type or ""
        if not include_all and ct not in INTERACTIVE_TYPES:
            continue
        idx = len(results)
        results.append((el, _extract_control_info(el, idx)))
    return results


def inspect_controls(include_all: bool = False) -> list[dict[str, Any]]:
    """Return a list of UI controls in the active UProg window."""
    win = find_uprog_window()
    return [meta for _, meta in _collect_controls(win, include_all=include_all)]


def _resolve_control(
    index: int | None,
    name: str | None,
    include_all: bool = False,
) -> tuple[Any, dict[str, Any]]:
    if index is None and not name:
        raise UProgError("Specify either --index or --name.")

    win = find_uprog_window()
    controls = _collect_controls(win, include_all=include_all)

    if index is not None:
        if 0 <= index < len(controls):
            return controls[index]
        raise UProgError(f"Control index {index} out of range (0..{len(controls) - 1}).")

    needle = name.lower()
    for el, meta in controls:
        if meta["name"].lower() == needle:
            return el, meta
    for el, meta in controls:
        if needle in meta["name"].lower():
            return el, meta
    raise UProgError(f"No control matching name {name!r} found.")


def click_control(
    index: int | None = None,
    name: str | None = None,
    double: bool = False,
    include_all: bool = False,
) -> dict[str, Any]:
    """Click (or double-click) a control in UProg."""
    el, meta = _resolve_control(index=index, name=name, include_all=include_all)
    if double:
        el.double_click_input()
    else:
        el.click_input()
    return {"action": "double_click" if double else "click", "control": meta}


def set_control_text(
    value: str,
    index: int | None = None,
    name: str | None = None,
    include_all: bool = False,
) -> dict[str, Any]:
    """Set text in an input control."""
    el, meta = _resolve_control(index=index, name=name, include_all=include_all)
    el.set_focus()
    try:
        el.set_edit_text(value)
    except Exception:
        _, _, keyboard = _import_pywinauto()
        keyboard.send_keys("^a{BACKSPACE}")
        keyboard.send_keys(value, with_spaces=True)
    return {"action": "set_text", "value": value, "control": meta}


def read_control(
    index: int | None = None,
    name: str | None = None,
    include_all: bool = False,
) -> dict[str, Any]:
    """Read text/value from a control."""
    el, meta = _resolve_control(index=index, name=name, include_all=include_all)
    text = (el.window_text() or "").strip()
    if not text:
        try:
            text = " | ".join(t for t in el.texts() if t)
        except Exception:
            pass
    return {"action": "read", "text": text, "control": meta}


def send_keys_to_uprog(keys: str) -> dict[str, Any]:
    """Focus UProg window and send keystrokes (pywinauto send_keys syntax)."""
    _, _, keyboard = _import_pywinauto()
    win = find_uprog_window()
    win.set_focus()
    keyboard.send_keys(keys, with_spaces=True)
    return {"action": "keys", "keys": keys}


def get_status() -> dict[str, Any]:
    """Return running status, window title, and status bar text if present."""
    try:
        win = find_uprog_window()
    except UProgError as exc:
        return {"running": False, "error": str(exc)}

    status_texts: list[str] = []
    for el in win.descendants():
        if (el.element_info.control_type or "") == "StatusBar":
            try:
                status_texts = [t.strip() for t in el.texts() if t and t.strip()]
            except Exception:
                pass
            break

    return {
        "running": True,
        "title": win.window_text(),
        "handle": win.handle,
        "status_bar": status_texts,
    }

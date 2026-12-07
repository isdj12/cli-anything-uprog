"""Core pywinauto UI Automation backend for Bolid UProg."""

from __future__ import annotations

from collections import deque
import os
import subprocess
import time
from pathlib import Path
from typing import Any

INTERACTIVE_TYPES = {
    "Button",
    "Menu",
    "MenuBar",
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

DEFAULT_DEPTH = 4
DEEP_FALLBACK_DEPTH = 7

DEFAULT_PATHS = [
    r"C:\Program Files (x86)\Bolid\UProg\UProg.exe",
    r"C:\Program Files\Bolid\UProg\UProg.exe",
    r"C:\Bolid\UProg\UProg.exe",
]


class UProgError(RuntimeError):
    """Raised when UProg cannot be found or automated."""


def _uia() -> tuple[Any, Any, Any]:
    if os.name != "nt":
        raise UProgError("UProg GUI automation requires Windows (os.name == 'nt').")
    try:
        from pywinauto import Application, Desktop, keyboard
    except ImportError as exc:
        raise UProgError(
            "pywinauto is not installed. Run: pip install pywinauto"
        ) from exc
    return Application, Desktop, keyboard


def _is_uprog(title: str, exact: bool) -> bool:
    low = title.strip().lower()
    if exact:
        return low == "uprog"
    return "uprog" in low and "cli-anything" not in low


def _clip(text: str) -> None:
    """Place Unicode text into the Windows clipboard via Win32 ctypes."""
    if os.name != "nt":
        raise UProgError("Clipboard automation requires Windows (os.name == 'nt').")

    import ctypes
    from ctypes import wintypes

    gmem_moveable = 0x0002
    cf_unicodetext = 13

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)

    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL

    raw = text.encode("utf-16-le") + b"\x00\x00"
    hmem = kernel32.GlobalAlloc(gmem_moveable, len(raw))
    if not hmem:
        raise UProgError("Failed to allocate clipboard memory.")
    ptr = kernel32.GlobalLock(hmem)
    if not ptr:
        kernel32.GlobalFree(hmem)
        raise UProgError("Failed to lock clipboard memory.")
    try:
        ctypes.memmove(ptr, raw, len(raw))
    finally:
        kernel32.GlobalUnlock(hmem)

    opened = False
    for _ in range(5):
        if user32.OpenClipboard(None):
            opened = True
            break
        time.sleep(0.02)
    if not opened:
        kernel32.GlobalFree(hmem)
        raise UProgError("Failed to open Windows clipboard.")

    transferred = False
    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(cf_unicodetext, hmem):
            raise UProgError("Failed to write text to clipboard.")
        transferred = True
    finally:
        user32.CloseClipboard()
        if not transferred:
            kernel32.GlobalFree(hmem)


def _dialogs(main_win: Any) -> list[Any]:
    """Return active popup/modal windows belonging to the same UProg process."""
    try:
        _, Desktop, _ = _uia()
        pid = main_win.process_id()
        windows = Desktop(backend="uia").windows()
    except Exception:
        return []
    found: list[Any] = []
    for win in windows:
        try:
            if win.handle != main_win.handle and win.process_id() == pid and win.is_visible():
                found.append(win)
        except Exception:
            continue
    return found


def window() -> Any:
    """Locate the running UProg top-level window via UIA."""
    Application, Desktop, _ = _uia()
    windows = Desktop(backend="uia").windows()
    for exact in (True, False):
        for win in windows:
            if _is_uprog(win.window_text() or "", exact=exact):
                app = Application(backend="uia").connect(handle=win.handle)
                return app.window(handle=win.handle)
    raise UProgError("UProg window not found. Run 'cli-anything-uprog launch' first.")


def exe_path(path: str | None = None) -> str:
    """Resolve UProg.exe path from explicit argument, env var, or defaults."""
    candidates = [
        path,
        os.environ.get("UPROG_PATH"),
        *DEFAULT_PATHS,
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(Path(candidate))
    raise UProgError(
        "UProg.exe not found. Pass --path or set UPROG_PATH environment variable."
    )


def launch(path: str | None = None, timeout: float = 2.0) -> dict[str, Any]:
    """Start UProg.exe if not already running and return window metadata."""
    try:
        win = window()
        return {
            "status": "already_running",
            "title": win.window_text(),
            "handle": win.handle,
        }
    except UProgError:
        pass

    binary = exe_path(path)
    subprocess.Popen([binary], cwd=str(Path(binary).parent))
    deadline = time.time() + max(timeout, 1.0)
    while time.time() < deadline:
        try:
            win = window()
            return {
                "status": "launched",
                "path": binary,
                "title": win.window_text(),
                "handle": win.handle,
            }
        except UProgError:
            time.sleep(0.3)

    raise UProgError(f"Started {binary}, but UProg window did not appear in time.")


def _meta(el: Any, index: int, parent: str = "") -> dict[str, Any]:
    uia = el.element_info
    rect = uia.rectangle
    ct = uia.control_type or ""
    name = (uia.name or "").strip()
    help_text = ""
    try:
        legacy = el.legacy_properties()
        help_text = (legacy.get("Help") or legacy.get("Description") or "").strip()
    except Exception:
        pass

    desc: dict[str, Any] = {
        "index": index,
        "type": ct,
        "name": name,
        "parent": parent,
        "automation_id": uia.automation_id or "",
        "help": help_text,
        "rect": [rect.left, rect.top, rect.right, rect.bottom] if rect else [],
        "enabled": bool(uia.enabled),
    }
    if ct in {"Edit", "ComboBox"}:
        try:
            current_text = (el.window_text() or "").strip()
            if current_text and current_text != name:
                desc["text"] = current_text
        except Exception:
            pass
    return desc


def _walk(root: Any, max_depth: int) -> list[tuple[Any, str]]:
    """Breadth-first walk via children() so deep VCL tables never hang inspect."""
    if max_depth <= 0:
        return [(el, "") for el in root.descendants()]

    collected: list[tuple[Any, str]] = []
    queue: deque[tuple[Any, str, int]] = deque([(root, "", 0)])
    while queue:
        node, parent_name, level = queue.popleft()
        if level >= max_depth:
            continue
        try:
            children = node.children()
        except Exception:
            continue
        for child in children:
            collected.append((child, parent_name))
            child_name = (child.element_info.name or "").strip() or parent_name
            queue.append((child, child_name, level + 1))
    return collected


def _roots(main_win: Any) -> list[tuple[Any, str]]:
    """Return active same-process modal dialogs first, followed by main window."""
    roots = [(dlg, (dlg.window_text() or "Dialog").strip()) for dlg in _dialogs(main_win)]
    roots.append((main_win, ""))
    return roots


def _scan(
    win: Any,
    include_all: bool = False,
    depth: int = DEFAULT_DEPTH,
) -> list[tuple[Any, dict[str, Any]]]:
    controls: list[tuple[Any, dict[str, Any]]] = []
    for root, root_label in _roots(win):
        for el, parent in _walk(root, max_depth=depth):
            ct = el.element_info.control_type or ""
            if not include_all and ct not in INTERACTIVE_TYPES:
                continue
            owner = parent or root_label
            controls.append((el, _meta(el, len(controls), parent=owner)))
    return controls


def inspect(
    include_all: bool = False,
    depth: int = DEFAULT_DEPTH,
) -> list[dict[str, Any]]:
    """Return UI controls in the active UProg window up to the given depth."""
    win = window()
    return [meta for _, meta in _scan(win, include_all=include_all, depth=depth)]


def _by_name(
    controls: list[tuple[Any, dict[str, Any]]],
    name: str,
) -> tuple[Any, dict[str, Any]] | None:
    needle = name.lower()
    for el, meta in controls:
        if meta["name"].lower() == needle:
            return el, meta
    for el, meta in controls:
        if needle in meta["name"].lower():
            return el, meta
    return None


def _find(
    index: int | None,
    name: str | None,
    include_all: bool = False,
    depth: int = DEFAULT_DEPTH,
) -> tuple[Any, dict[str, Any]]:
    if index is None and not name:
        raise UProgError("Specify either --index or --name.")

    win = window()
    controls = _scan(win, include_all=include_all, depth=depth)

    if index is not None:
        if 0 <= index < len(controls):
            return controls[index]
        raise UProgError(f"Control index {index} out of range (0..{len(controls) - 1}).")

    assert name is not None
    found = _by_name(controls, name)
    if found is not None:
        return found

    if 0 < depth < DEEP_FALLBACK_DEPTH:
        deeper = _scan(win, include_all=include_all, depth=DEEP_FALLBACK_DEPTH)
        found = _by_name(deeper, name)
        if found is not None:
            return found

    raise UProgError(f"No control matching name {name!r} found.")


def click(
    index: int | None = None,
    name: str | None = None,
    double: bool = False,
    include_all: bool = False,
    depth: int = DEFAULT_DEPTH,
) -> dict[str, Any]:
    """Click (or double-click) a control in UProg."""
    el, meta = _find(index=index, name=name, include_all=include_all, depth=depth)
    if double:
        el.double_click_input()
    else:
        el.click_input()
    return {"action": "double_click" if double else "click", "control": meta}


def fill(
    text: str,
    index: int | None = None,
    name: str | None = None,
    include_all: bool = False,
    depth: int = DEFAULT_DEPTH,
) -> dict[str, Any]:
    """Fill text into an input control (with clipboard fallback for Cyrillic)."""
    el, meta = _find(index=index, name=name, include_all=include_all, depth=depth)
    el.set_focus()
    try:
        el.set_edit_text(text)
    except Exception:
        _, _, keyboard = _uia()
        _clip(text)
        keyboard.send_keys("^a^v")
    return {"action": "set_text", "value": text, "control": meta}


def _focus() -> Any:
    """Focus active modal dialog of UProg if open, otherwise main UProg window."""
    Application, _, _ = _uia()
    main_win = window()
    dialogs = _dialogs(main_win)
    if dialogs:
        try:
            dlg_app = Application(backend="uia").connect(handle=dialogs[0].handle)
            target = dlg_app.window(handle=dialogs[0].handle)
            target.set_focus()
            return target
        except Exception:
            pass
    try:
        main_win.set_focus()
    except Exception:
        pass
    return main_win


def paste(
    text: str,
    enter: bool = False,
    clear: bool = False,
    index: int | None = None,
    name: str | None = None,
    depth: int = DEFAULT_DEPTH,
) -> dict[str, Any]:
    """Paste Unicode/Cyrillic text or file paths via Windows clipboard."""
    _, _, keyboard = _uia()
    control_meta: dict[str, Any] | None = None
    if index is not None or name:
        el, control_meta = _find(index=index, name=name, depth=depth)
        el.set_focus()
    else:
        _focus()

    _clip(text)
    if clear:
        keyboard.send_keys("^a{BACKSPACE}")
    keyboard.send_keys("^v")
    if enter:
        time.sleep(0.15)
        keyboard.send_keys("{ENTER}")

    out: dict[str, Any] = {"action": "type", "text": text, "enter": enter}
    if control_meta is not None:
        out["control"] = control_meta
    return out


def read(
    index: int | None = None,
    name: str | None = None,
    include_all: bool = False,
    depth: int = DEFAULT_DEPTH,
) -> dict[str, Any]:
    """Read text from a control."""
    el, meta = _find(index=index, name=name, include_all=include_all, depth=depth)
    text = (el.window_text() or "").strip()
    if not text:
        try:
            text = " | ".join(t for t in el.texts() if t)
        except Exception:
            pass
    return {"action": "read", "text": text, "control": meta}


def keys(seq: str) -> dict[str, Any]:
    """Focus active UProg window/dialog and send keystrokes (pywinauto syntax)."""
    _, _, keyboard = _uia()
    _focus()
    keyboard.send_keys(seq, with_spaces=True)
    return {"action": "keys", "keys": seq}


def _send_path(keyboard: Any, path: Path, delay: float) -> None:
    time.sleep(max(delay, 0.2))
    _clip(str(path))
    keyboard.send_keys("^v")
    time.sleep(0.15)
    keyboard.send_keys("{ENTER}")


def open_file(path: str, delay: float = 0.8) -> dict[str, Any]:
    """Open a .cnu file in UProg via Ctrl+O dialog and clipboard path paste."""
    resolved = Path(path).expanduser().resolve()
    if not resolved.is_file():
        raise UProgError(f"Configuration file not found: {resolved}")

    launch()
    _, _, keyboard = _uia()
    win = window()
    win.set_focus()
    keyboard.send_keys("^o")
    _send_path(keyboard, resolved, delay)
    return {"action": "open", "path": str(resolved)}


def save_file(path: str | None = None, delay: float = 0.8) -> dict[str, Any]:
    """Save active UProg configuration (optionally specifying destination .cnu path)."""
    _, _, keyboard = _uia()
    win = window()
    win.set_focus()
    keyboard.send_keys("^s")
    if path:
        resolved = Path(path).expanduser().resolve()
        resolved.parent.mkdir(parents=True, exist_ok=True)
        _send_path(keyboard, resolved, delay)
        return {"action": "save", "path": str(resolved)}
    return {"action": "save", "path": None}


def status() -> dict[str, Any]:
    """Return running status, window title, open dialogs, and status bar text."""
    try:
        win = window()
    except UProgError as exc:
        return {
            "running": False,
            "error": str(exc),
            "hint": "Run 'cli-anything-uprog --json launch' to start UProg.exe, or 'cli-anything-uprog --json cnu --help' for offline .cnu files.",
        }

    dialogs = [(d.window_text() or "Dialog").strip() for d in _dialogs(win)]

    status_texts: list[str] = []
    for el, _ in _walk(win, max_depth=3):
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
        "dialogs": dialogs,
        "status_bar": status_texts,
    }

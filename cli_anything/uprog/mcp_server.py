"""Stdio Model Context Protocol (MCP) server for Bolid UProg and .cnu files."""

from __future__ import annotations

import json
import sys
from typing import Any, BinaryIO

from . import __version__, cnu, core
from .core import DEFAULT_DEPTH, UProgError

SUPPORTED_VERSIONS = {"2024-11-05", "2025-03-26"}
DEFAULT_PROTOCOL_VERSION = "2024-11-05"

SERVER_INSTRUCTIONS = (
    "Control Bolid UProg (UProg.exe) and .cnu device configurations on Windows. "
    "1) For offline .cnu virtual boards, use uprog_cnu_templates, uprog_cnu_create, and uprog_cnu_read "
    "(instant, no GUI needed), then uprog_open if the user wants it loaded in UProg. "
    "2) For live GUI / RS-485 COM port automation, call uprog_status -> uprog_launch -> uprog_inspect. "
    "3) Always call uprog_inspect again after clicking tabs, menus, tree nodes, or dialog buttons. "
    "4) Use uprog_type (clipboard paste) instead of uprog_keys for Cyrillic text or Windows file paths."
)

PLAYBOOK: dict[str, Any] = {
    "rules": [
        "Prefer MCP tools (uprog_*) or cli-anything-uprog CLI subcommands; never write ad-hoc .py scripts.",
        "Re-run uprog_inspect after every click on a menu, tab, tree node, or dialog button because UProg dynamically rebuilds controls.",
        "Modal dialogs opened by UProg appear first in uprog_inspect and in uprog_status.dialogs.",
        "Always use uprog_type (clipboard paste) instead of uprog_keys for Cyrillic text or Windows file paths containing backslashes.",
    ],
    "workflows": {
        "offline_cnu_board": [
            "uprog_cnu_templates()",
            "uprog_cnu_create(file_path='board.cnu', device_type=14, address=1)",
            "uprog_cnu_read(file_path='board.cnu')",
            "uprog_open(file_path='board.cnu')",
        ],
        "live_device_rs485": [
            "uprog_status()",
            "uprog_launch()",
            "uprog_inspect()",
            "uprog_click(name='COM1', double=True)",
            "uprog_inspect()",
        ],
        "edit_and_save": [
            "uprog_click(name='<tab_or_button>')",
            "uprog_inspect()",
            "uprog_set_text(index=<idx>, text='<new_text>')",
            "uprog_save(file_path='output.cnu')",
        ],
    },
}


def _tools() -> list[dict[str, Any]]:
    return [
        {
            "name": "uprog_guide",
            "description": "Return step-by-step rules and workflows for automating Bolid UProg and .cnu files.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "uprog_status",
            "description": "Check whether UProg.exe is running and list its window title, open modal dialogs, and status bar.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "uprog_launch",
            "description": "Start UProg.exe on Windows if not already running.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Optional explicit path to UProg.exe."},
                    "wait": {"type": "number", "description": "Seconds to wait for window.", "default": 5.0},
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_inspect",
            "description": "List interactive UI controls in UProg (active modal dialogs appear first; Edit/ComboBox include current text).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "depth": {
                        "type": "integer",
                        "description": "Max UI tree scan depth (default 4 for speed; 0 for unlimited).",
                        "default": DEFAULT_DEPTH,
                    },
                    "include_all": {
                        "type": "boolean",
                        "description": "Include non-interactive container controls.",
                        "default": False,
                    },
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_click",
            "description": "Click or double-click a UI control by index (from uprog_inspect) or name. Re-run uprog_inspect afterwards.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Control index from uprog_inspect."},
                    "name": {"type": "string", "description": "Control name (exact or substring match)."},
                    "double": {"type": "boolean", "description": "Double-click instead of single-click.", "default": False},
                    "depth": {"type": "integer", "description": "UI scan depth.", "default": DEFAULT_DEPTH},
                    "include_all": {"type": "boolean", "default": False},
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_set_text",
            "description": "Fill text into an input field by index or name (automatically falls back to clipboard for Cyrillic).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to set in the control."},
                    "index": {"type": "integer", "description": "Control index from uprog_inspect."},
                    "name": {"type": "string", "description": "Control name (exact or substring match)."},
                    "depth": {"type": "integer", "default": DEFAULT_DEPTH},
                    "include_all": {"type": "boolean", "default": False},
                },
                "required": ["text"],
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_type",
            "description": "Paste Unicode/Cyrillic text or Windows file paths into UProg via clipboard (Ctrl+V).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Unicode text or Windows path to paste."},
                    "enter": {"type": "boolean", "description": "Press Enter after pasting.", "default": False},
                    "clear": {"type": "boolean", "description": "Select all and clear before pasting.", "default": False},
                    "index": {"type": "integer", "description": "Optional target control index."},
                    "name": {"type": "string", "description": "Optional target control name."},
                    "depth": {"type": "integer", "default": DEFAULT_DEPTH},
                },
                "required": ["text"],
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_read",
            "description": "Read text content from a UI control by index or name.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Control index from uprog_inspect."},
                    "name": {"type": "string", "description": "Control name (exact or substring match)."},
                    "depth": {"type": "integer", "default": DEFAULT_DEPTH},
                    "include_all": {"type": "boolean", "default": False},
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_keys",
            "description": "Send keyboard shortcuts or navigation keys (pywinauto syntax, e.g. '{ENTER}', '{TAB}', '{ESC}', '^n'). Do not use for Cyrillic paths; use uprog_type.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "sequence": {"type": "string", "description": "Key sequence in pywinauto format."}
                },
                "required": ["sequence"],
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_open",
            "description": "Open a .cnu configuration file in UProg.exe (launches UProg if needed and handles Cyrillic paths safely).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the .cnu file to open."},
                    "delay": {"type": "number", "description": "Seconds to wait for Open dialog.", "default": 0.8},
                },
                "required": ["file_path"],
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_save",
            "description": "Save active configuration in UProg.exe (optionally specifying destination .cnu file_path).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Optional destination .cnu file path."},
                    "delay": {"type": "number", "description": "Seconds to wait for Save dialog.", "default": 0.8},
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_cnu_templates",
            "description": "List factory Bolid device templates from UProg's BASED.CNU file (no GUI required).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "based": {"type": "string", "description": "Optional explicit path to BASED.CNU."},
                    "device_type": {"type": "integer", "description": "Optional Bolid DeviceType code filter (e.g. 14)."},
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_cnu_read",
            "description": "Parse and inspect all devices and parameters inside a .cnu file (no GUI required).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the .cnu file."}
                },
                "required": ["file_path"],
                "additionalProperties": False,
            },
        },
        {
            "name": "uprog_cnu_create",
            "description": "Create a .cnu virtual board file (or append a device) directly from BASED.CNU template or defaults (no GUI required).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Output .cnu file path."},
                    "device_type": {"type": "integer", "description": "Bolid DeviceType code (e.g. 14 for C2000-4)."},
                    "address": {"type": "integer", "description": "RS-485 address (1..127).", "default": 1},
                    "version": {"type": "integer", "description": "Optional firmware version code (e.g. 123)."},
                    "based": {"type": "string", "description": "Optional explicit path to BASED.CNU."},
                    "append": {"type": "boolean", "description": "Append device to existing .cnu file.", "default": False},
                },
                "required": ["file_path", "device_type"],
                "additionalProperties": False,
            },
        },
    ]


def _opt_int(raw: Any) -> int | None:
    return int(raw) if raw is not None else None


def _run(name: str, args: dict[str, Any]) -> Any:
    if name == "uprog_guide":
        return PLAYBOOK
    if name == "uprog_status":
        return core.status()
    if name == "uprog_launch":
        return core.launch(path=args.get("path"), timeout=float(args.get("wait", 5.0)))
    if name == "uprog_inspect":
        return core.inspect(
            include_all=bool(args.get("include_all", False)),
            depth=int(args.get("depth", DEFAULT_DEPTH)),
        )
    if name == "uprog_click":
        return core.click(
            index=_opt_int(args.get("index")),
            name=args.get("name"),
            double=bool(args.get("double", False)),
            include_all=bool(args.get("include_all", False)),
            depth=int(args.get("depth", DEFAULT_DEPTH)),
        )
    if name == "uprog_set_text":
        return core.fill(
            text=str(args["text"]),
            index=_opt_int(args.get("index")),
            name=args.get("name"),
            include_all=bool(args.get("include_all", False)),
            depth=int(args.get("depth", DEFAULT_DEPTH)),
        )
    if name == "uprog_type":
        return core.paste(
            text=str(args["text"]),
            enter=bool(args.get("enter", False)),
            clear=bool(args.get("clear", False)),
            index=_opt_int(args.get("index")),
            name=args.get("name"),
            depth=int(args.get("depth", DEFAULT_DEPTH)),
        )
    if name == "uprog_read":
        return core.read(
            index=_opt_int(args.get("index")),
            name=args.get("name"),
            include_all=bool(args.get("include_all", False)),
            depth=int(args.get("depth", DEFAULT_DEPTH)),
        )
    if name == "uprog_keys":
        return core.keys(str(args["sequence"]))
    if name == "uprog_open":
        return core.open_file(path=str(args["file_path"]), delay=float(args.get("delay", 0.8)))
    if name == "uprog_save":
        return core.save_file(path=args.get("file_path"), delay=float(args.get("delay", 0.8)))
    if name == "uprog_cnu_templates":
        return cnu.templates(based=args.get("based"), device_type=_opt_int(args.get("device_type")))
    if name == "uprog_cnu_read":
        return cnu.load(str(args["file_path"]))
    if name == "uprog_cnu_create":
        return cnu.create(
            output=str(args["file_path"]),
            device_type=int(args["device_type"]),
            address=int(args.get("address", 1)),
            version=_opt_int(args.get("version")),
            based=args.get("based"),
            append=bool(args.get("append", False)),
        )
    raise KeyError(f"Unknown tool: {name}")


def _ok(req_id: Any, body: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": body}


def _err(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def dispatch(request: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 MCP message and return response (or None for notifications)."""
    method = request.get("method", "")
    has_id = "id" in request
    req_id = request.get("id")
    params = request.get("params") or {}

    if not has_id:
        return None

    if method == "initialize":
        client_ver = str(params.get("protocolVersion") or DEFAULT_PROTOCOL_VERSION)
        negotiated = client_ver if client_ver in SUPPORTED_VERSIONS else DEFAULT_PROTOCOL_VERSION
        return _ok(
            req_id,
            {
                "protocolVersion": negotiated,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "cli-anything-uprog", "version": __version__},
                "instructions": SERVER_INSTRUCTIONS,
            },
        )

    if method == "ping":
        return _ok(req_id, {})

    if method == "tools/list":
        return _ok(req_id, {"tools": _tools()})

    if method == "tools/call":
        tool_name = str(params.get("name") or "")
        tool_args = params.get("arguments") or {}
        try:
            payload = _run(tool_name, tool_args)
            return _ok(
                req_id,
                {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            )
        except KeyError:
            return _err(req_id, -32602, f"Unknown tool: {tool_name}")
        except (UProgError, ValueError, TypeError) as exc:
            return _ok(
                req_id,
                {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)}, ensure_ascii=False)}],
                    "isError": True,
                },
            )

    if method == "resources/list":
        return _ok(req_id, {"resources": []})

    return _err(req_id, -32601, f"Method not found: {method}")


def _read(stream: BinaryIO) -> tuple[dict[str, Any] | None, bool]:
    """Read one JSON-RPC message supporting both NDJSON and Content-Length framing."""
    while True:
        line = stream.readline()
        if not line:
            return None, False
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                header_line = stream.readline()
                if not header_line or not header_line.strip():
                    break
            body = stream.read(length)
            if not body:
                return None, True
            return json.loads(body.decode("utf-8")), True
        return json.loads(stripped.decode("utf-8")), False


def _write(stream: BinaryIO, message: dict[str, Any], use_headers: bool) -> None:
    encoded = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if use_headers:
        header = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii")
        stream.write(header + encoded)
    else:
        stream.write(encoded + b"\n")
    stream.flush()


def config(python_exe: str | None = None) -> dict[str, Any]:
    """Build ready-to-use mcpServers config entry using current Python interpreter."""
    exe = python_exe or sys.executable
    return {
        "mcpServers": {
            "cli-anything-uprog": {
                "command": exe,
                "args": ["-m", "cli_anything.uprog.uprog_cli", "mcp"],
            }
        }
    }


def serve(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> None:
    """Run blocking MCP JSON-RPC 2.0 loop over stdio."""
    reader = stdin or sys.stdin.buffer
    writer = stdout or sys.stdout.buffer
    while True:
        try:
            frame, use_headers = _read(reader)
        except json.JSONDecodeError as exc:
            _write(writer, _err(None, -32700, f"Parse error: {exc}"), False)
            continue
        if frame is None:
            break
        response = dispatch(frame)
        if response is not None:
            _write(writer, response, use_headers)


if __name__ == "__main__":
    serve()

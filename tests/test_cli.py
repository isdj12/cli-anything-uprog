"""Tests for cli-anything-uprog CLI commands and .cnu handling."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from click.testing import CliRunner

from cli_anything.uprog import cnu, core, mcp_server
from cli_anything.uprog.uprog_cli import main


def test_help() -> None:
    runner = CliRunner()
    out = runner.invoke(main, ["--help"])
    assert out.exit_code == 0
    for cmd in ("status", "launch", "inspect", "click", "double-click", "set-text", "type", "open", "save", "cnu", "guide", "mcp", "mcp-config"):
        assert cmd in out.output


def test_guide_json() -> None:
    runner = CliRunner()
    out = runner.invoke(main, ["--json", "guide"])
    assert out.exit_code == 0
    payload = json.loads(out.output)
    assert "rules" in payload
    assert "offline_cnu_board" in payload["workflows"]


def test_version() -> None:
    runner = CliRunner()
    out = runner.invoke(main, ["--version"])
    assert out.exit_code == 0
    assert "0.1.0" in out.output


def test_status_json() -> None:
    runner = CliRunner()
    out = runner.invoke(main, ["--json", "status"])
    assert out.exit_code == 0
    payload = json.loads(out.output)
    assert payload["running"] is False


def test_target_title_match() -> None:
    assert core._is_uprog("UProg", exact=True)
    assert not core._is_uprog("UProg 4.1.2", exact=True)
    assert core._is_uprog("UProg 4.1.2 - С2000-КДЛ", exact=False)
    assert not core._is_uprog("cli-anything-uprog", exact=False)


def test_missing_exe() -> None:
    try:
        core.exe_path("/nonexistent/UProg.exe")
    except core.UProgError:
        return
    raise AssertionError("Expected UProgError for missing executable")


def test_cnu_cli_lifecycle() -> None:
    runner = CliRunner()
    with tempfile.TemporaryDirectory() as tmp:
        based = Path(tmp) / "BASED.CNU"
        based.write_text(
            "[1]\r\n"
            "DeviceType=14\r\n"
            "DeviceVersion=123\r\n"
            "Address=1\r\n"
            "NewConfiguration=1\r\n"
            "LengthConfiguration=8\r\n"
            "Line1=0  0  0  30  10  120  0  0  \r\n"
            "LineCount=1\r\n",
            encoding="cp1251",
        )

        tpl_out = runner.invoke(main, ["--json", "cnu", "templates", "--based", str(based)])
        assert tpl_out.exit_code == 0
        templates = json.loads(tpl_out.output)
        assert len(templates) == 1
        assert templates[0]["device_type"] == 14

        board = Path(tmp) / "кириллица" / "virtual_board.cnu"
        create_out = runner.invoke(
            main,
            [
                "--json",
                "cnu",
                "create",
                str(board),
                "--type",
                "14",
                "--address",
                "3",
                "--based",
                str(based),
            ],
        )
        assert create_out.exit_code == 0
        created = json.loads(create_out.output)
        assert created["devices"] == 1
        assert created["added"]["address"] == 3
        assert board.is_file()

        # Append a second device without BASED.CNU (fallback defaults)
        append_out = runner.invoke(
            main,
            [
                "--json",
                "cnu",
                "create",
                str(board),
                "--type",
                "34",
                "--address",
                "5",
                "--version",
                "200",
                "--append",
            ],
        )
        assert append_out.exit_code == 0
        appended = json.loads(append_out.output)
        assert appended["devices"] == 2

        read_out = runner.invoke(main, ["--json", "cnu", "read", str(board)])
        assert read_out.exit_code == 0
        devices = json.loads(read_out.output)
        assert len(devices) == 2
        assert devices[0]["address"] == 3
        assert devices[0]["fields"]["Line1"].startswith("0  0  0  30  10  120")
        assert devices[1]["device_type"] == 34
        assert devices[1]["address"] == 5


def test_walk_controls_depth() -> None:
    class FakeMeta:
        def __init__(self, control_type: str, name: str) -> None:
            self.control_type = control_type
            self.name = name
            self.automation_id = ""
            self.rectangle = None
            self.enabled = True

    class FakeNode:
        def __init__(self, control_type: str, name: str, kids: list["FakeNode"] | None = None) -> None:
            self.element_info = FakeMeta(control_type, name)
            self._kids = kids or []

        def children(self) -> list["FakeNode"]:
            return self._kids

        def legacy_properties(self) -> dict[str, str]:
            return {}

    deep_leaf = FakeNode("Button", "DeepLeaf")
    lvl3 = FakeNode("Pane", "Panel3", [deep_leaf])
    lvl2 = FakeNode("Pane", "Panel2", [lvl3])
    top_btn = FakeNode("Button", "Connect")
    root = FakeNode("Window", "UProg", [top_btn, lvl2])

    shallow = core._scan(root, depth=2)
    assert [m["name"] for _, m in shallow] == ["Connect"]

    deeper = core._scan(root, depth=4)
    assert [m["name"] for _, m in deeper] == ["Connect", "DeepLeaf"]
    assert deeper[1][1]["parent"] == "Panel3"


def test_mcp_config() -> None:
    runner = CliRunner()
    out = runner.invoke(main, ["mcp-config", "--python", "python"])
    assert out.exit_code == 0
    cfg = json.loads(out.output)
    srv = cfg["mcpServers"]["cli-anything-uprog"]
    assert srv["command"] == "python"
    assert srv["args"] == ["-m", "cli_anything.uprog.uprog_cli", "mcp"]


def test_mcp_stdio_session() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        board = Path(tmp) / "mcp_board.cnu"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1.0"}},
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "uprog_cnu_create",
                    "arguments": {"file_path": str(board), "device_type": 14, "address": 2, "version": "123"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "uprog_cnu_read", "arguments": {"file_path": str(board)}},
            },
        ]
        raw_in = "\n".join(json.dumps(m) for m in messages).encode("utf-8") + b"\n"
        stdin = io.BytesIO(raw_in)
        stdout = io.BytesIO()
        mcp_server.serve(stdin=stdin, stdout=stdout)

        lines = [json.loads(line) for line in stdout.getvalue().decode("utf-8").splitlines() if line.strip()]
        assert len(lines) == 4  # Notification produces no response

        init_reply = lines[0]["result"]
        assert init_reply["protocolVersion"] == "2025-03-26"
        assert "uprog_cnu_create" in init_reply["instructions"]

        tools = lines[1]["result"]["tools"]
        tool_names = {t["name"] for t in tools}
        assert "uprog_status" in tool_names
        assert "uprog_inspect" in tool_names
        assert "uprog_type" in tool_names
        assert "uprog_cnu_create" in tool_names
        assert len(tools) == 14

        create_reply = lines[2]["result"]
        assert create_reply["isError"] is False
        created_payload = json.loads(create_reply["content"][0]["text"])
        assert created_payload["added"]["address"] == 2
        assert created_payload["added"]["device_version"] == 123

        read_reply = lines[3]["result"]
        assert read_reply["isError"] is False
        devices = json.loads(read_reply["content"][0]["text"])
        assert len(devices) == 1
        assert devices[0]["device_type"] == 14


def test_mcp_subprocess_roundtrip() -> None:
    req = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2024-11-05"},
        }
    ) + "\n"
    proc = subprocess.run(
        [sys.executable, "-m", "cli_anything.uprog.uprog_cli", "mcp"],
        input=req.encode("utf-8"),
        capture_output=True,
        timeout=5,
        check=True,
    )
    resp = json.loads(proc.stdout.decode("utf-8").strip())
    assert resp["id"] == 1
    assert resp["result"]["serverInfo"]["name"] == "cli-anything-uprog"

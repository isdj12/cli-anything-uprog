"""Tests for cli-anything-uprog CLI commands and .cnu handling."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from click.testing import CliRunner

from cli_anything.uprog import cnu, core
from cli_anything.uprog.uprog_cli import main


def test_help() -> None:
    runner = CliRunner()
    out = runner.invoke(main, ["--help"])
    assert out.exit_code == 0
    for cmd in ("status", "launch", "inspect", "click", "double-click", "set-text", "type", "open", "save", "cnu", "guide"):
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
    assert core._is_target_title("UProg", exact=True)
    assert not core._is_target_title("UProg 4.1.2", exact=True)
    assert core._is_target_title("UProg 4.1.2 - С2000-КДЛ", exact=False)
    assert not core._is_target_title("cli-anything-uprog", exact=False)


def test_missing_exe() -> None:
    try:
        core.find_exe("/nonexistent/UProg.exe")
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
    class FakeInfo:
        def __init__(self, control_type: str, name: str) -> None:
            self.control_type = control_type
            self.name = name
            self.automation_id = ""
            self.rectangle = None
            self.enabled = True

    class FakeNode:
        def __init__(self, control_type: str, name: str, kids: list["FakeNode"] | None = None) -> None:
            self.element_info = FakeInfo(control_type, name)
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

    shallow = core._scan_controls(root, depth=2)
    assert [m["name"] for _, m in shallow] == ["Connect"]

    deeper = core._scan_controls(root, depth=4)
    assert [m["name"] for _, m in deeper] == ["Connect", "DeepLeaf"]
    assert deeper[1][1]["parent"] == "Panel3"

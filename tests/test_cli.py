"""Smoke tests for cli-anything-uprog CLI interface."""

from click.testing import CliRunner

from cli_anything.uprog.uprog_cli import main


def test_help() -> None:
    runner = CliRunner()
    res = runner.invoke(main, ["--help"])
    assert res.exit_code == 0
    assert "inspect" in res.output
    assert "click" in res.output


def test_version() -> None:
    runner = CliRunner()
    res = runner.invoke(main, ["--version"])
    assert res.exit_code == 0
    assert "0.1.0" in res.output


def test_status_json_non_windows() -> None:
    runner = CliRunner()
    res = runner.invoke(main, ["--json", "status"])
    assert res.exit_code == 0
    assert '"running": false' in res.output

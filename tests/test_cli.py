"""Smoke tests for the investolab CLI entry points."""

from __future__ import annotations

from click.testing import CliRunner

from investolab import __version__
from investolab.cli.main import cli


def test_hello_command_succeeds() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["hello"])

    assert result.exit_code == 0, result.output
    assert "investolab" in result.output
    assert __version__ in result.output


def test_version_flag_returns_package_version() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])

    assert result.exit_code == 0, result.output
    assert __version__ in result.output


def test_cli_help_lists_hello_command() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])

    assert result.exit_code == 0, result.output
    assert "hello" in result.output

#!/usr/bin/env python

"""Tests for `tasks3` package."""

import shutil
import subprocess

import pytest

from click.testing import CliRunner

import tasks3 as package_tasks3
from tasks3 import tasks3, cli


@pytest.fixture
def cli_runner():
    return CliRunner()


def test_command_line_interface_main(cli_runner):
    """Test the CLI (tasks3)"""
    main_result = cli_runner.invoke(cli.main)
    assert main_result.exit_code == 0
    assert package_tasks3.__doc__ in main_result.output


def test_command_line_interface_version(cli_runner):
    """Test the CLI (tasks3 --version)"""
    version_result = cli_runner.invoke(cli.main, ["--version"])
    assert version_result.exit_code == 0
    assert package_tasks3.__version__ in version_result.output


def test_command_line_interface_main_help(cli_runner):
    """Test the CLI (tasks3 --help)"""
    help_result = cli_runner.invoke(cli.main, ["--help"])
    assert help_result.exit_code == 0
    assert "--help     Show this message and exit." in help_result.output


@pytest.mark.parametrize("shell", ["bash", "zsh", "fish", "powershell"])
def test_shell_script(cli_runner, shell):
    result = cli_runner.invoke(cli.shell, [shell])
    assert result.exit_code == 0, result.output
    assert "tasks3 show -o oneline" in result.output


@pytest.mark.parametrize("executable", ["pwsh", "powershell"])
def test_powershell_directory_changes(cli_runner, tmp_path, executable):
    """Show tasks once per directory change and keep the user's prompt."""
    if not shutil.which(executable):
        pytest.skip(f"{executable} is not installed")

    result = cli_runner.invoke(cli.shell, ["powershell"])
    assert result.exit_code == 0, result.output
    (tmp_path / "project files").mkdir()
    script = """
$ErrorActionPreference = 'Stop'
function prompt { 'custom>' }
function tasks3 {
    $global:LASTEXITCODE = 0
    "$($args -join ' ') in $($PWD.Provider.Name)"
}
"""
    # Reloading a profile should not wrap the prompt a second time.
    script += result.output * 2
    script += """
$global:LASTEXITCODE = 42
prompt
cd 'project files'
prompt
prompt
Push-Location Env:
prompt
Pop-Location
prompt
$LASTEXITCODE
"""
    completed = subprocess.run(
        [executable, "-NoProfile", "-NonInteractive", "-Command", script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.splitlines() == [
        "custom>",
        "show -o oneline in FileSystem",
        "custom>",
        "custom>",
        "custom>",
        "show -o oneline in FileSystem",
        "custom>",
        "42",
    ]

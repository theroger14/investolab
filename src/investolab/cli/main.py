"""Investolab CLI entry point."""

from __future__ import annotations

import click
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from investolab import __version__
from investolab.cli.data_cmd import db_status_cmd, fetch_cmd, fetch_macro_cmd

console = Console()

BANNER = r"""
 ___                  _        _      _
|_ _|_ ____   _____ ___| |_ ___ | |    __ _| |__
 | || '_ \ \ / / _ \ __| __/ _ \| |   / _` | '_ \
 | || | | \ V /  __\__ \ || (_) | |__| (_| | |_) |
|___|_| |_|\_/ \___|___/\__\___/|_____\__,_|_.__/
"""


@click.group(
    help="Quantitative analysis CLI for US and Mexican (BMV) stocks, ETFs, and FIBRAs.",
    context_settings={"help_option_names": ["-h", "--help"]},
)
@click.version_option(__version__, "-V", "--version", prog_name="investolab")
def cli() -> None:
    """Investolab top-level command group."""


@cli.command()
def hello() -> None:
    """Print a welcome banner and the installed version."""
    banner_text = Text(BANNER, style="bold cyan")
    body = Text.assemble(
        ("investolab ", "bold white"),
        (f"v{__version__}\n", "bold green"),
        ("Quantitative analysis for US & BMV markets.\n", "white"),
        ("Run ", "dim"),
        ("`investolab --help`", "bold yellow"),
        (" to get started.", "dim"),
    )
    console.print(banner_text)
    console.print(Panel(body, border_style="cyan", expand=False))


cli.add_command(fetch_cmd)
cli.add_command(fetch_macro_cmd)
cli.add_command(db_status_cmd)


if __name__ == "__main__":
    cli()

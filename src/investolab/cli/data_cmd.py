"""CLI commands for the data ingestion layer (``investolab fetch`` etc.)."""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from investolab.data import yfinance_fetcher as yfetch
from investolab.data.banxico import get_cetes_28d, get_usdmxn_fix
from investolab.data.storage import Storage
from investolab.data.universe import WATCHLISTS, get_all_tickers, get_watchlist

console = Console()


def _resolve_tickers(
    tickers_csv: str | None,
    watchlist: str | None,
) -> list[str]:
    """Resolve CLI ``--tickers`` and ``--watchlist`` flags into a flat symbol list."""
    if tickers_csv and watchlist:
        raise click.UsageError("Pass --tickers OR --watchlist, not both.")

    if tickers_csv:
        return [s.strip() for s in tickers_csv.split(",") if s.strip()]

    if watchlist:
        try:
            return [t.symbol for t in get_watchlist(watchlist)]
        except KeyError as exc:
            raise click.BadParameter(str(exc), param_hint="--watchlist") from exc

    # default: every curated symbol
    return [t.symbol for t in get_all_tickers()]


def _period_from_days(days: int) -> str:
    """Map a day count to the closest yfinance period spec."""
    if days <= 5:
        return "5d"
    if days <= 31:
        return "1mo"
    if days <= 93:
        return "3mo"
    if days <= 186:
        return "6mo"
    if days <= 365:
        return "1y"
    if days <= 730:
        return "2y"
    if days <= 1825:
        return "5y"
    return "10y"


@click.command("fetch")
@click.option("--tickers", "tickers_csv", default=None, help="Comma-separated symbols.")
@click.option(
    "--watchlist",
    type=click.Choice(list(WATCHLISTS.keys()), case_sensitive=False),
    default=None,
    help="Use one of the curated watchlists.",
)
@click.option("--days", type=int, default=365, show_default=True, help="History to download.")
@click.option(
    "--include-fundamentals",
    is_flag=True,
    default=False,
    help="Also fetch fundamentals snapshot per ticker.",
)
@click.option(
    "--db",
    "db_path",
    type=click.Path(path_type=Path),
    default=None,
    help="Override DB path (default: ~/.investolab/db.sqlite).",
)
def fetch_cmd(
    tickers_csv: str | None,
    watchlist: str | None,
    days: int,
    include_fundamentals: bool,
    db_path: Path | None,
) -> None:
    """Download prices (and optionally fundamentals) into the local SQLite cache."""
    symbols = _resolve_tickers(tickers_csv, watchlist)
    if not symbols:
        console.print("[yellow]No tickers selected.[/yellow]")
        return

    period = _period_from_days(days)
    storage = Storage(db_path)

    console.print(
        Panel.fit(
            f"Downloading [bold cyan]{len(symbols)}[/bold cyan] symbols "
            f"for period [bold]{period}[/bold]",
            border_style="cyan",
        )
    )

    result = yfetch.fetch_prices(symbols, period=period)

    total_rows = 0
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Persisting prices", total=len(result.frames))
        for symbol, df in result.frames.items():
            market = yfetch.market_for(symbol)
            rows = yfetch.frame_to_price_rows(df, ticker=symbol, market=market)
            total_rows += storage.upsert_prices(rows)
            progress.update(task, advance=1)

    console.print(
        f"Stored [green]{total_rows}[/green] price rows for "
        f"[green]{len(result.frames)}[/green] tickers."
    )
    if result.failed:
        console.print(f"[yellow]Failed:[/yellow] {', '.join(result.failed)}")

    if include_fundamentals:
        console.print(Panel.fit("Fetching fundamentals", border_style="magenta"))
        ok = 0
        failed_f: list[str] = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            console=console,
            transient=True,
        ) as progress:
            task = progress.add_task("Fundamentals", total=len(symbols))
            for symbol in symbols:
                try:
                    yfetch.fetch_fundamentals(symbol, storage=storage)
                    ok += 1
                except Exception as exc:
                    failed_f.append(f"{symbol} ({exc.__class__.__name__})")
                progress.update(task, advance=1)
        console.print(
            f"Fundamentals: [green]{ok}[/green] ok, [yellow]{len(failed_f)}[/yellow] failed."
        )
        if failed_f:
            console.print("\n".join(f"  • {entry}" for entry in failed_f))


@click.command("fetch-macro")
@click.option(
    "--db",
    "db_path",
    type=click.Path(path_type=Path),
    default=None,
    help="Override DB path.",
)
@click.option("--force-refresh", is_flag=True, help="Bypass the 24h cache.")
def fetch_macro_cmd(db_path: Path | None, force_refresh: bool) -> None:
    """Refresh Banxico macro series (Cetes 28d, USDMXN FIX)."""
    storage = Storage(db_path)
    cetes = get_cetes_28d(storage=storage, force_refresh=force_refresh)
    fx = get_usdmxn_fix(storage=storage, force_refresh=force_refresh)

    table = Table(title="Macro snapshot", show_header=True, header_style="bold")
    table.add_column("Series")
    table.add_column("Date")
    table.add_column("Value", justify="right")
    table.add_column("Source")
    table.add_row("Cetes 28d (%)", cetes.date.isoformat(), f"{cetes.value:.4f}", cetes.source)
    table.add_row("USDMXN FIX", fx.date.isoformat(), f"{fx.value:.4f}", fx.source)
    console.print(table)


@click.command("db-status")
@click.option(
    "--db",
    "db_path",
    type=click.Path(path_type=Path),
    default=None,
    help="Override DB path.",
)
def db_status_cmd(db_path: Path | None) -> None:
    """Show row counts and date ranges for every table in the local cache."""
    storage = Storage(db_path)
    summary = storage.table_summary()

    table = Table(
        title=f"Database: {storage.path}",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("Table")
    table.add_column("Rows", justify="right")
    table.add_column("Earliest")
    table.add_column("Latest")

    for entry in summary:
        rows = entry["rows"]
        rows_text = f"[green]{rows}[/green]" if rows else "[dim]0[/dim]"
        table.add_row(
            entry["table"],
            rows_text,
            str(entry.get("earliest", "—")),
            str(entry.get("latest", "—")),
        )
    console.print(table)

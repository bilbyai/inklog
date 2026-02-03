"""CLI entrypoint for Papertrail."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer

from papertrail.models import ScraperMode
from papertrail.scrapers import get_scraper, list_scrapers
from papertrail.tui.app import run_tui
from papertrail.utils.dates import parse_iso_date

app = typer.Typer(add_completion=False, help="Papertrail scrapers")


def _parse_overrides(values: list[str]) -> dict[str, bool]:
    overrides: dict[str, bool] = {}
    for raw in values:
        if "=" not in raw:
            raise typer.BadParameter(f"Invalid --set value '{raw}'. Use key=value.")
        key, value = raw.split("=", 1)
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes", "y"}:
            overrides[key.strip()] = True
        elif normalized in {"false", "0", "no", "n"}:
            overrides[key.strip()] = False
        else:
            raise typer.BadParameter(f"Invalid boolean for '{key}'. Use true/false or 1/0.")
    return overrides


def _resolve_options(scraper_id: str, overrides: dict[str, bool]) -> dict[str, bool]:
    scraper = get_scraper(scraper_id)
    if scraper is None:
        return overrides
    options = {opt.key: opt.default for opt in scraper.meta.options}
    options.update(overrides)
    return options


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    """Launch TUI when no command is provided."""
    if ctx.invoked_subcommand is None:
        run_tui()


@app.command()
def tui() -> None:
    """Launch the TUI."""
    run_tui()


@app.command()
def list() -> None:
    """List available scrapers."""
    for scraper in list_scrapers():
        typer.echo(f"{scraper.meta.id}: {scraper.meta.title}")


@app.command()
def run(
    scraper_id: str = typer.Argument(..., help="Scraper identifier"),
    start_date: str | None = typer.Argument(None, help="Start date (YYYY-MM-DD)"),
    end_date: str | None = typer.Argument(None, help="End date (YYYY-MM-DD)"),
    output_dir: Path | None = typer.Option(None, "--output", "-o"),
    set_option: list[str] = typer.Option(
        None, "--set", help="Override options, e.g. key=true", show_default=False
    ),
) -> None:
    """Run a scraper from the CLI."""
    scraper = get_scraper(scraper_id)
    if scraper is None:
        raise typer.BadParameter(f"Unknown scraper '{scraper_id}'.")

    if scraper.meta.mode == ScraperMode.MARKDOWN:
        typer.echo("Markdown mode is not implemented yet.")
        raise typer.Exit(1)

    overrides = _parse_overrides(set_option or [])
    options = _resolve_options(scraper_id, overrides)

    if scraper.meta.supports_date_range:
        if not start_date or not end_date:
            raise typer.BadParameter("start_date and end_date are required.")
        start = parse_iso_date(start_date)
        end = parse_iso_date(end_date)
        if start > end:
            raise typer.BadParameter("start_date must be before or equal to end_date.")
    else:
        start = None
        end = None

    resolved_output_dir = output_dir or scraper.meta.default_output_dir

    result = asyncio.run(
        scraper.run(
            start_date=start,
            end_date=end,
            output_dir=resolved_output_dir,
            options=options,
        )
    )

    typer.echo(f"Completed. Successful: {result.successful}, Failed: {result.failed}.")


if __name__ == "__main__":
    app()

"""CLI entrypoint for Inklog."""

from __future__ import annotations

import asyncio
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path
from typing import cast

import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, TaskID, TextColumn
from rich.table import Table

from inklog.models import DownloadResult, DownloadStatus, ScraperMode
from inklog.scrapers import get_scraper, list_scrapers
from inklog.scrapers.file_downloader import FileDownloaderScraper
from inklog.tui.app import run_tui
from inklog.utils.concurrency import set_max_concurrent
from inklog.utils.dates import parse_iso_date
from inklog.utils.filename_rules import count_matching_dates

app = typer.Typer(add_completion=False, help="Inklog: Document Scraper CLI")
console = Console()


def _get_version() -> str:
    try:
        return package_version("inklog")
    except PackageNotFoundError:
        return "unknown"


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(_get_version())
        raise typer.Exit()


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


def _split_scraper_target(scraper_id: str) -> tuple[str, str | None]:
    if ":" not in scraper_id:
        return scraper_id, None
    base_id, _, doc_key = scraper_id.partition(":")
    if not base_id or not doc_key:
        raise typer.BadParameter("Invalid scraper id. Use <scraper_id> or <scraper_id:doc_type>.")
    return base_id, doc_key


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(
        None,
        "--version",
        "-v",
        callback=_version_callback,
        is_eager=True,
        help="Show the CLI version and exit.",
    ),
) -> None:
    """Launch TUI when no command is provided."""
    if ctx.invoked_subcommand is None:
        run_tui()


@app.command()
def tui() -> None:
    """Launch the TUI."""
    run_tui()


@app.command("list")
def list_scrapers_command(
    query: str | None = typer.Argument(
        None,
        help="Optional ID search (case-insensitive substring).",
    ),
) -> None:
    """List available scrapers and document types."""
    table = Table(title="Document Types")
    table.add_column("ID", style="cyan")
    table.add_column("Label", style="white")
    table.add_column("Example URL", style="magenta")

    needle = query.casefold() if query else None

    def matches(row_id: str) -> bool:
        if needle is None:
            return True
        return needle in row_id.casefold()

    for scraper in list_scrapers():
        if isinstance(scraper, FileDownloaderScraper):
            for doc_type in scraper.doc_types:
                full_id = f"{scraper.meta.id}:{doc_type.key}"
                if not matches(full_id):
                    continue
                table.add_row(
                    full_id,
                    doc_type.label,
                    doc_type.example_url,
                )
        else:
            if not matches(scraper.meta.id):
                continue
            table.add_row(scraper.meta.id, scraper.meta.title, "")

    console.print(table)


@app.command()
def info(scraper_id: str = typer.Argument(..., help="Scraper identifier")) -> None:
    """Show scraper details."""
    base_id, doc_key = _split_scraper_target(scraper_id)
    scraper = get_scraper(base_id)
    if scraper is None:
        raise typer.BadParameter(f"Unknown scraper '{base_id}'.")

    console.print(scraper.meta.title)
    console.print(scraper.meta.description)
    console.print("")

    if isinstance(scraper, FileDownloaderScraper):
        if doc_key:
            doc_keys = [doc.key for doc in scraper.doc_types]
            if doc_key not in doc_keys:
                valid = ", ".join(doc_keys)
                raise typer.BadParameter(f"Unknown doc type '{doc_key}'. Valid options: {valid}.")
        table = Table(title="Document Types")
        table.add_column("ID", style="cyan")
        table.add_column("Label", style="green")
        table.add_column("Example URL", style="magenta")
        for doc_type in scraper.doc_types:
            if doc_key and doc_type.key != doc_key:
                continue
            table.add_row(doc_type.key, doc_type.label, doc_type.example_url)
        console.print(table)
    else:
        if doc_key:
            raise typer.BadParameter("Doc type selection is not supported for this scraper.")
        console.print("Example URLs: None")


@app.command()
def run(
    scraper_id: str = typer.Argument(..., help="Scraper identifier"),
    start_date: str | None = typer.Argument(None, help="Start date (YYYY-MM-DD)"),
    end_date: str | None = typer.Argument(None, help="End date (YYYY-MM-DD)"),
    output_dir: Path | None = typer.Option(None, "--output", "-o"),
    max_concurrent: int | None = typer.Option(
        None,
        "--max-concurrent",
        "-c",
        help="Max concurrent downloads (global)",
    ),
    set_option: list[str] = typer.Option(
        None, "--set", help="Override options, e.g. key=true", show_default=False
    ),
) -> None:
    """Run a scraper from the CLI."""
    base_id, doc_key = _split_scraper_target(scraper_id)
    scraper = get_scraper(base_id)
    if scraper is None:
        raise typer.BadParameter(f"Unknown scraper '{base_id}'.")

    if scraper.meta.mode == ScraperMode.MARKDOWN:
        typer.echo("Markdown mode is not implemented yet.")
        raise typer.Exit(1)

    if max_concurrent is not None:
        try:
            set_max_concurrent(max_concurrent)
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc

    if doc_key and set_option:
        raise typer.BadParameter("--set cannot be used with a doc type target.")

    overrides = _parse_overrides(set_option or [])
    options = _resolve_options(base_id, overrides)

    if doc_key:
        if not isinstance(scraper, FileDownloaderScraper):
            raise typer.BadParameter("Doc type selection is not supported for this scraper.")
        doc_keys = [doc.key for doc in scraper.doc_types]
        if doc_key not in doc_keys:
            valid = ", ".join(doc_keys)
            raise typer.BadParameter(f"Unknown doc type '{doc_key}'. Valid options: {valid}.")
        options = {key: key == doc_key for key in doc_keys}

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
    label_map, label_order = _label_info(scraper)
    progress = Progress(
        TextColumn("{task.fields[id]}", style="bold cyan"),
        BarColumn(
            bar_width=28,
            style="bright_blue",
            complete_style="green",
            finished_style="green",
            pulse_style="magenta",
        ),
        TextColumn("[green]Found {task.fields[found]}[/green]"),
        TextColumn("[yellow]Not Found {task.fields[not_found]}[/yellow]"),
        TextColumn("[blue]Skipped {task.fields[skipped]}[/blue]"),
        TextColumn("[red]Failed {task.fields[failed]}[/red]"),
        transient=True,
        console=console,
    )

    selected_doc_types = []
    if isinstance(scraper, FileDownloaderScraper):
        selected_doc_types = [
            doc_type for doc_type in scraper.doc_types if options.get(doc_type.key)
        ]
    total_per_row_map: dict[str, int] = {}
    if scraper.meta.supports_date_range and start and end:
        for doc_type in selected_doc_types:
            total_per_row_map[doc_type.key] = count_matching_dates(
                doc_type.url_rules,
                start,
                end,
            )
    else:
        for doc_type in selected_doc_types:
            total_per_row_map[doc_type.key] = 1

    task_ids: dict[str, TaskID] = {}
    for doc_type in selected_doc_types:
        full_id = f"{base_id}:{doc_type.key}"
        task_ids[full_id] = progress.add_task(
            "",
            total=total_per_row_map.get(doc_type.key, 0),
            id=full_id,
            found=0,
            not_found=0,
            skipped=0,
            failed=0,
        )

    def on_result(result: DownloadResult) -> None:
        if isinstance(scraper, FileDownloaderScraper):
            full_id = f"{base_id}:{result.document.doc_type}"
        else:
            full_id = base_id
        task_id = task_ids.get(full_id)
        if task_id is not None:
            task = progress.tasks[task_id]
            found = task.fields.get("found", 0)
            not_found = task.fields.get("not_found", 0)
            skipped = task.fields.get("skipped", 0)
            failed = task.fields.get("failed", 0)
            if result.status == DownloadStatus.SUCCESS:
                found += 1
            elif result.status == DownloadStatus.NOT_FOUND:
                not_found += 1
            elif result.status == DownloadStatus.SKIPPED:
                skipped += 1
            else:
                failed += 1
            progress.update(
                cast(TaskID, task_id),
                advance=1,
                found=found,
                not_found=not_found,
                skipped=skipped,
                failed=failed,
            )

        if result.status == DownloadStatus.FAILED:
            label = label_map.get(result.document.doc_type, result.document.doc_type)
            line = f"[red]FAILED[/red] [{label}] {result.document.filename}"
            if result.error:
                line = f"{line} ({result.error})"
            console.print(line)

    with progress:
        result = asyncio.run(
            scraper.run(
                start_date=start,
                end_date=end,
                output_dir=resolved_output_dir,
                options=options,
                on_result=on_result,
            )
        )

    _print_summary(result.results, label_map, label_order)


if __name__ == "__main__":
    app()


def _status_label(status: DownloadStatus) -> str:
    if status == DownloadStatus.SUCCESS:
        return "[green]FOUND[/green]"
    if status == DownloadStatus.NOT_FOUND:
        return "[yellow]NOT FOUND[/yellow]"
    if status == DownloadStatus.SKIPPED:
        return "[blue]SKIPPED[/blue]"
    return "[red]FAILED[/red]"


def _print_summary(
    results: list[DownloadResult],
    label_map: dict[str, str],
    label_order: list[str],
) -> None:
    counts: dict[str, dict[DownloadStatus, int]] = {}
    for result in results:
        label = label_map.get(result.document.doc_type, result.document.doc_type)
        status_counts = counts.setdefault(
            label,
            {
                DownloadStatus.SUCCESS: 0,
                DownloadStatus.NOT_FOUND: 0,
                DownloadStatus.SKIPPED: 0,
                DownloadStatus.FAILED: 0,
            },
        )
        status_counts[result.status] += 1

    summary_table = Table(title="Summary")
    summary_table.add_column("Label", style="white")
    summary_table.add_column("Found", style="green", justify="right")
    summary_table.add_column("Not Found", style="yellow", justify="right")
    summary_table.add_column("Skipped", style="blue", justify="right")
    summary_table.add_column("Failed", style="red", justify="right")

    seen_labels: set[str] = set()
    for key in label_order:
        label = label_map.get(key, key)
        if label not in counts:
            continue
        status = counts[label]
        seen_labels.add(label)
        summary_table.add_row(
            label,
            str(status[DownloadStatus.SUCCESS]),
            str(status[DownloadStatus.NOT_FOUND]),
            str(status[DownloadStatus.SKIPPED]),
            str(status[DownloadStatus.FAILED]),
        )

    for label, status in counts.items():
        if label in seen_labels:
            continue
        summary_table.add_row(
            label,
            str(status[DownloadStatus.SUCCESS]),
            str(status[DownloadStatus.NOT_FOUND]),
            str(status[DownloadStatus.SKIPPED]),
            str(status[DownloadStatus.FAILED]),
        )

    found = sum(status[DownloadStatus.SUCCESS] for status in counts.values())
    not_found = sum(status[DownloadStatus.NOT_FOUND] for status in counts.values())
    skipped = sum(status[DownloadStatus.SKIPPED] for status in counts.values())
    failed = sum(status[DownloadStatus.FAILED] for status in counts.values())
    summary_table.add_section()
    summary_table.add_row(
        "Total",
        str(found),
        str(not_found),
        str(skipped),
        str(failed),
    )

    console.print("\n")
    console.print(summary_table)


def _label_info(scraper) -> tuple[dict[str, str], list[str]]:
    label_map = {option.key: option.label for option in scraper.meta.options}
    label_order = [option.key for option in scraper.meta.options]
    return label_map, label_order

"""Textual TUI for Papertrail."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import webbrowser

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Checkbox,
    Footer,
    Header,
    Input,
    Label,
    ListItem,
    ListView,
    RichLog,
    Static,
)

from papertrail.models import DownloadResult, DownloadStatus, Scraper, ScraperMode
from papertrail.scrapers import list_scrapers
from papertrail.scrapers.file_downloader import FileDownloaderScraper
from papertrail.utils.dates import parse_iso_date


@dataclass
class RunConfig:
    start_date: str | None
    end_date: str | None
    output_dir: str
    options: dict[str, bool]


@dataclass
class TuiRow:
    title: str
    description: str
    example_url: str | None
    scraper: Scraper
    options_override: dict[str, bool] | None


class RunScraperScreen(ModalScreen[RunConfig | None]):
    def __init__(
        self,
        scraper: Scraper,
        options_override: dict[str, bool] | None,
        title: str | None = None,
    ) -> None:
        super().__init__()
        self.scraper = scraper
        self.options_override = options_override
        self.title = title
        self.error_message = Static("")

    def compose(self) -> ComposeResult:
        meta = self.scraper.meta
        title = self.title or meta.title
        with Container():
            yield Label(f"Run: {title}")
            if meta.supports_date_range:
                yield Input(placeholder="Start date (YYYY-MM-DD)", id="start_date")
                yield Input(placeholder="End date (YYYY-MM-DD)", id="end_date")
            yield Input(
                value=str(meta.default_output_dir), placeholder="Output dir", id="output_dir"
            )

            if meta.options and self.options_override is None:
                yield Label("Options")
                for option in meta.options:
                    yield Checkbox(
                        option.label,
                        value=option.default,
                        id=f"opt_{option.key}",
                    )
            if self.options_override is not None:
                yield Label("Options: fixed to selected document type")

            yield self.error_message
            with Horizontal():
                yield Button("Run", id="run")
                yield Button("Cancel", id="cancel")

    def _set_error(self, message: str) -> None:
        self.error_message.update(message)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return

        meta = self.scraper.meta
        start_date = None
        end_date = None
        if meta.supports_date_range:
            start_value = self.query_one("#start_date", Input).value.strip()
            end_value = self.query_one("#end_date", Input).value.strip()
            if not start_value or not end_value:
                self._set_error("Start and end dates are required.")
                return
            try:
                parse_iso_date(start_value)
                parse_iso_date(end_value)
            except ValueError as exc:
                self._set_error(str(exc))
                return
            start_date = start_value
            end_date = end_value

        output_dir = self.query_one("#output_dir", Input).value.strip()
        if not output_dir:
            self._set_error("Output directory is required.")
            return

        if self.options_override is not None:
            options = dict(self.options_override)
        else:
            options: dict[str, bool] = {}
            for option in meta.options:
                checkbox = self.query_one(f"#opt_{option.key}", Checkbox)
                options[option.key] = checkbox.value

        self.dismiss(
            RunConfig(
                start_date=start_date,
                end_date=end_date,
                output_dir=output_dir,
                options=options,
            )
        )


class PapertrailApp(App):
    CSS = """
    Screen {
        layout: vertical;
    }

    #main {
        height: 1fr;
    }

    #scraper_list {
        width: 40%;
    }

    #details {
        width: 60%;
        padding: 1;
    }

    #status_log {
        height: 8;
    }
    #status_summary {
        height: 3;
    }
    """

    BINDINGS = [("q", "quit", "Quit")]

    def __init__(self) -> None:
        super().__init__()
        self.scrapers: list[Scraper] = list(list_scrapers())
        self.rows: list[TuiRow] = []
        self.selected_row: TuiRow | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="main"):
            with Vertical():
                yield Label("Scrapers")
                yield ListView(id="scraper_list")
            with Vertical(id="details"):
                yield Label("Details")
                yield Static("Select a scraper.", id="details_text")
                yield Button("Open example URL", id="open_example", disabled=True)
                yield Button("Run", id="run")
                yield RichLog(id="status_log")
                yield Static("", id="status_summary")
        yield Footer()

    def on_mount(self) -> None:
        list_view = self.query_one("#scraper_list", ListView)
        self.rows = _build_rows(self.scrapers)
        for row in self.rows:
            list_view.append(ListItem(Label(row.title)))
        if self.rows:
            list_view.index = 0

    def _update_details(self) -> None:
        details = self.query_one("#details_text", Static)
        if not self.selected_row:
            details.update("Select a scraper.")
            self._update_open_button(None)
            return

        row = self.selected_row
        meta = row.scraper.meta
        mode_line = f"Mode: {meta.mode.value}"
        range_line = "Date range required" if meta.supports_date_range else "No date range"
        detail_text = f"{row.title}\n\n{row.description}\n\n{mode_line}\n{range_line}"
        if row.options_override is None:
            option_lines = "\n".join(f"- {opt.label}" for opt in meta.options) or "None"
            example_lines = self._example_url_lines(row.scraper)
            detail_text += f"\n\nOptions:\n{option_lines}\n\nExample URLs:\n{example_lines}"
        else:
            if row.example_url:
                detail_text += f"\n\nExample URL:\n{row.example_url}"
        details.update(detail_text)
        self._update_open_button(row.example_url)

    def _example_url_lines(self, scraper: Scraper) -> str:
        if not isinstance(scraper, FileDownloaderScraper):
            return "None"
        lines = [f"- {doc.label}: {doc.example_url}" for doc in scraper.doc_types]
        return "\n".join(lines) if lines else "None"

    def _update_open_button(self, example_url: str | None) -> None:
        button = self.query_one("#open_example", Button)
        if example_url:
            button.disabled = False
            button.label = "Open example URL"
        else:
            button.disabled = True
            button.label = "No example URL"

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        index = event.list_view.index
        if index is None or index >= len(self.rows):
            self.selected_row = None
        else:
            self.selected_row = self.rows[index]
        self._update_details()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "open_example":
            if self.selected_row and self.selected_row.example_url:
                webbrowser.open(self.selected_row.example_url)
            return
        if event.button.id != "run":
            return
        if not self.selected_row:
            return

        if self.selected_row.scraper.meta.mode == ScraperMode.MARKDOWN:
            self.query_one("#status_summary", Static).update(
                "Markdown mode is not implemented yet."
            )
            return

        config = await self.push_screen(
            RunScraperScreen(
                self.selected_row.scraper,
                self.selected_row.options_override,
                self.selected_row.title,
            )
        )
        if config is None:
            return
        await self._run_scraper(config)

    async def _run_scraper(self, config: RunConfig) -> None:
        if not self.selected_row:
            return
        status_log = self.query_one("#status_log", RichLog)
        status_summary = self.query_one("#status_summary", Static)
        status_log.clear()
        status_summary.update("Running...")

        start_date = parse_iso_date(config.start_date) if config.start_date else None
        end_date = parse_iso_date(config.end_date) if config.end_date else None
        output_dir = Path(config.output_dir)

        label_map, label_order = _label_info(self.selected_row.scraper)

        def on_result(result: DownloadResult) -> None:
            label = label_map.get(result.document.doc_type, result.document.doc_type)
            if result.status == DownloadStatus.SUCCESS:
                status_log.write(f"FOUND [{label}] {result.document.filename}")
            elif result.status == DownloadStatus.NOT_FOUND:
                status_log.write(f"NOT FOUND [{label}] {result.document.filename}")
            else:
                error = f" ({result.error})" if result.error else ""
                status_log.write(f"FAILED [{label}] {result.document.filename}{error}")

        try:
            result = await self.selected_row.scraper.run(
                start_date=start_date,
                end_date=end_date,
                output_dir=output_dir,
                options=config.options,
                on_result=on_result,
            )
        except Exception as exc:
            status_summary.update(f"Error: {exc}")
            return

        summary_lines = _summary_lines(result.results, label_map, label_order)
        status_summary.update("Completed.\n" + "\n".join(summary_lines))


def run_tui() -> None:
    app = PapertrailApp()
    app.run()


def _label_info(scraper: Scraper | None) -> tuple[dict[str, str], list[str]]:
    if not scraper:
        return {}, []
    label_map = {option.key: option.label for option in scraper.meta.options}
    label_order = [option.key for option in scraper.meta.options]
    return label_map, label_order


def _summary_lines(
    results: list[DownloadResult],
    label_map: dict[str, str],
    label_order: list[str],
) -> list[str]:
    counts: dict[str, dict[DownloadStatus, int]] = {}
    for result in results:
        label = label_map.get(result.document.doc_type, result.document.doc_type)
        status_counts = counts.setdefault(
            label,
            {
                DownloadStatus.SUCCESS: 0,
                DownloadStatus.NOT_FOUND: 0,
                DownloadStatus.FAILED: 0,
            },
        )
        status_counts[result.status] += 1

    lines = []
    seen_labels: set[str] = set()
    for key in label_order:
        label = label_map.get(key, key)
        if label not in counts:
            continue
        status = counts[label]
        seen_labels.add(label)
        lines.append(
            f"{label}: Found {status[DownloadStatus.SUCCESS]}, Not found {status[DownloadStatus.NOT_FOUND]}, "
            f"Failed {status[DownloadStatus.FAILED]}"
        )

    for label, status in counts.items():
        if label in seen_labels:
            continue
        lines.append(
            f"{label}: Found {status[DownloadStatus.SUCCESS]}, Not found {status[DownloadStatus.NOT_FOUND]}, "
            f"Failed {status[DownloadStatus.FAILED]}"
        )

    total_found = sum(status[DownloadStatus.SUCCESS] for status in counts.values())
    total_not_found = sum(status[DownloadStatus.NOT_FOUND] for status in counts.values())
    total_failed = sum(status[DownloadStatus.FAILED] for status in counts.values())
    lines.append(f"Total: Found {total_found}, Not found {total_not_found}, Failed {total_failed}.")
    return lines


def _build_rows(scrapers: list[Scraper]) -> list[TuiRow]:
    rows: list[TuiRow] = []
    for scraper in scrapers:
        if isinstance(scraper, FileDownloaderScraper):
            option_keys = [option.key for option in scraper.meta.options]
            for doc_type in scraper.doc_types:
                options_override = {key: key == doc_type.key for key in option_keys}
                rows.append(
                    TuiRow(
                        title=doc_type.label,
                        description=f"{doc_type.description}\nSource: {scraper.meta.title}",
                        example_url=doc_type.example_url,
                        scraper=scraper,
                        options_override=options_override,
                    )
                )
        else:
            rows.append(
                TuiRow(
                    title=scraper.meta.title,
                    description=scraper.meta.description,
                    example_url=None,
                    scraper=scraper,
                    options_override=None,
                )
            )
    return rows

"""Textual TUI for Inklog."""

from __future__ import annotations

import asyncio
import webbrowser
from dataclasses import dataclass
from datetime import date, datetime

from rich.progress_bar import ProgressBar
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.reactive import reactive
from textual.screen import ModalScreen
from textual.validation import Number
from textual.widgets import (
    Button,
    DataTable,
    Footer,
    Header,
    Input,
    Label,
    Static,
)

from inklog.models import DownloadResult, DownloadStatus, Scraper
from inklog.scrapers import list_scrapers
from inklog.scrapers.file_downloader import FileDownloaderScraper
from inklog.utils.concurrency import get_max_concurrent, set_max_concurrent
from inklog.utils.dates import parse_iso_date
from inklog.utils.filename_rules import count_matching_dates


@dataclass
class RunConfig:
    start_date: str
    end_date: str


@dataclass
class TuiRow:
    row_id: str
    doc_id: str
    label: str
    description: str
    example_url: str | None
    scraper: Scraper
    options_override: dict[str, bool] | None


@dataclass
class RowState:
    total: int
    completed: int = 0
    found: int = 0
    not_found: int = 0
    skipped: int = 0
    failed: int = 0


class DateRangeScreen(ModalScreen[RunConfig | None]):
    CSS = """
    DateRangeScreen {
        align: center middle;
    }

    #date_range_modal {
        width: 80;
        height: 40;
        padding: 2 4;
    }
    """

    def __init__(self) -> None:
        super().__init__()
        self.error_message = Static("")

    def compose(self) -> ComposeResult:
        with Vertical(id="date_range_modal"):
            yield Label("Run selected document types")
            yield Input(placeholder="Start date (YYYY-MM-DD)", id="start_date_input")
            yield Input(
                placeholder="End date (YYYY-MM-DD)",
                id="end_date_input",
                value=datetime.now().strftime("%Y-%m-%d"),
            )  # defaults to today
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

        start_value = self.query_one("#start_date_input", Input).value.strip()
        end_value = self.query_one("#end_date_input", Input).value.strip()
        if not start_value or not end_value:
            self._set_error("Start and end dates are required.")
            return
        try:
            parse_iso_date(start_value)
            parse_iso_date(end_value)
        except ValueError as exc:
            self._set_error(str(exc))
            return

        self.dismiss(RunConfig(start_date=start_value, end_date=end_value))


class MaxConcurrentScreen(ModalScreen[int | None]):
    CSS = """
    MaxConcurrentScreen {
        align: center middle;
    }

    #max_concurrent_dialog {
        width: 80;
        height: 16;
        padding: 2 4;
    }
    """

    BINDINGS = [("enter", "submit", "Submit"), ("escape", "cancel", "Cancel")]

    def __init__(self, current_value: int) -> None:
        super().__init__()
        self.current_value: int = current_value
        self.error_message = Static("")

    def compose(self) -> ComposeResult:
        with Vertical(id="max_concurrent_dialog"):
            yield Label("Set max concurrent downloads (e.g., 16)")
            yield Label("This controls how many downloads can run at the same time.")
            yield Input(
                value=str(self.current_value),
                id="max_concurrent_input",
                type="integer",
                placeholder="16",
                validators=[Number(minimum=1, maximum=1000)],
            )
            yield self.error_message
            with Horizontal():
                yield Button("Save", id="save")
                yield Button("Cancel", id="cancel")

    # def on_mount(self) -> None:
    #     self.call_after_refresh(self._focus_input)

    # def _focus_input(self) -> None:
    #     input_widget = self.query_one("#max_concurrent", Input)
    #     self.set_focus(input_widget)
    #     input_widget.cursor_position = len(input_widget.value)

    def _submit_value(self) -> None:
        raw_value = self.query_one("#max_concurrent_input", Input).value.strip()
        if not raw_value.isdigit():
            self.error_message.update("Enter a positive integer.")
            return
        value = int(raw_value)
        if value < 1:
            self.error_message.update("Enter a value of 1 or more.")
            return
        self.dismiss(value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return

        if event.button.id == "save":
            self._submit_value()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "max_concurrent_input":
            self._submit_value()

    def action_submit(self) -> None:
        self._submit_value()

    def action_cancel(self) -> None:
        self.dismiss(None)


class InklogApp(App):
    max_concurrent_value = reactive(0)

    TITLE = "inklog"
    SUB_TITLE = "Download files from the internet"

    CSS = """
    Screen {
        layout: vertical;
    }

    #doc_table {
        height: 1fr;
    }

    #max_concurrent {
        height: 1;
    }

    #status {
        height: 2;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit", show=True),
        Binding("space", "toggle_select", "Toggle", show=True),
        Binding("enter", "run_selected", "Run", show=True),
        Binding("o", "open_url", "Open URL", show=True),
        Binding("m", "edit_max", "Max concurrent", show=True),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.scrapers: list[Scraper] = list(list_scrapers())
        self.rows_by_key: dict[str, TuiRow] = {}
        self.row_states: dict[str, RowState] = {}
        self.selected_keys: set[str] = set()
        self.table: DataTable | None = None
        self.highlighted_row_id: str | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("", id="max_concurrent")
        yield DataTable(id="doc_table")
        yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#doc_table", DataTable)
        self.max_concurrent_value = get_max_concurrent()
        self.table = table
        table.cursor_type = "row"
        table.zebra_stripes = True
        self._configure_table()
        self._render_max_concurrent()
        self.set_focus(table)

    def watch_max_concurrent_value(self, value: int) -> None:
        self._render_max_concurrent()

    # def on_key(self, event) -> None:
    #     if isinstance(self.screen, (DateRangeScreen, MaxConcurrentScreen)):
    #         return
    #     if event.key == "enter":
    #         event.prevent_default()
    #         self.run_worker(self.action_run_selected())
    #     elif event.key == "space":
    #         event.prevent_default()
    #         self.action_toggle_select()

    def _configure_table(self) -> None:
        if not self.table:
            return
        self.table.clear()
        self.table.add_column("Selected", key="selected", width=9)
        self.table.add_column("ID", key="id", width=24)
        self.table.add_column("Label", key="label", width=46)
        self.table.add_column("Example URL", key="url")
        self.table.add_column("Found", key="found", width=7)
        self.table.add_column("Not Found", key="not_found", width=10)
        self.table.add_column("Skipped", key="skipped", width=8)
        self.table.add_column("Failed", key="failed", width=7)
        self.table.add_column("Progress", key="progress", width=22)

        rows = _build_rows(self.scrapers)
        self.selected_keys = set()
        self.row_states = {}
        self.rows_by_key = {row.row_id: row for row in rows}
        for row in rows:
            self.row_states[row.row_id] = RowState(total=0)
            self.table.add_row(
                "",
                row.doc_id,
                row.label,
                row.example_url or "",
                "0",
                "0",
                "0",
                "0",
                _progress_bar(0, 1),
                key=row.row_id,
            )

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        row_id = _row_id(event.row_key)
        self.highlighted_row_id = row_id
        row = self.rows_by_key.get(row_id)
        status = self.query_one("#status", Static)
        if not row:
            status.update("")
            return
        status.update(row.description)

    def action_toggle_select(self) -> None:
        if not self.table:
            return
        if not self.highlighted_row_id:
            return
        row_id = self.highlighted_row_id
        if row_id not in self.rows_by_key:
            return
        if row_id in self.selected_keys:
            self.selected_keys.remove(row_id)
            self.table.update_cell(row_id, "selected", "")
        else:
            self.selected_keys.add(row_id)
            self.table.update_cell(row_id, "selected", "✓")

    async def action_run_selected(self) -> None:
        if not self.selected_keys:
            self.query_one("#status", Static).update("Select at least one row.")
            return
        config = await self.push_screen(DateRangeScreen())
        if config is None:
            return
        await self._run_selected(config)

    def action_open_url(self) -> None:
        if not self.table:
            return
        if not self.highlighted_row_id:
            return
        row_id = self.highlighted_row_id
        row = self.rows_by_key.get(row_id)
        if row and row.example_url:
            webbrowser.open(row.example_url)

    async def action_edit_max(self) -> None:
        current = get_max_concurrent()
        new_value = await self.push_screen(MaxConcurrentScreen(current))
        if new_value is None:
            return
        set_max_concurrent(new_value)
        # self._render_max_concurrent()
        self.max_concurrent_value = new_value

    async def _run_selected(self, config: RunConfig) -> None:
        if not self.table:
            return
        status = self.query_one("#status", Static)
        status.update("Running...")

        start = parse_iso_date(config.start_date)
        end = parse_iso_date(config.end_date)
        if start > end:
            status.update("Start date must be before or equal to end date.")
            return

        total_dates = _date_count(start, end)
        for row_id in self.selected_keys:
            state = self.row_states[row_id]
            row = self.rows_by_key.get(row_id)
            total = total_dates
            if row and isinstance(row.scraper, FileDownloaderScraper):
                doc_type = next(
                    (doc for doc in row.scraper.doc_types if doc.key == row.row_id),
                    None,
                )
                if doc_type:
                    total = count_matching_dates(doc_type.url_rules, start, end)
            state.total = total
            state.completed = 0
            state.found = 0
            state.not_found = 0
            state.skipped = 0
            state.failed = 0
            self._update_row(row_id)

        tasks = []
        for row_id in self.selected_keys:
            row = self.rows_by_key[row_id]
            tasks.append(self._run_row(row, start, end))

        await asyncio.gather(*tasks)
        status.update("Completed.")

    async def _run_row(self, row: TuiRow, start: date, end: date) -> None:
        options = _options_for_row(row)

        def on_result(result: DownloadResult) -> None:
            state = self.row_states[row.row_id]
            state.completed += 1
            if result.status == DownloadStatus.SUCCESS:
                state.found += 1
            elif result.status == DownloadStatus.NOT_FOUND:
                state.not_found += 1
            elif result.status == DownloadStatus.SKIPPED:
                state.skipped += 1
            else:
                state.failed += 1
            self._update_row(row.row_id)

        try:
            await row.scraper.run(
                start_date=start,
                end_date=end,
                output_dir=row.scraper.meta.default_output_dir,
                options=options,
                on_result=on_result,
            )
        except Exception as exc:
            self.query_one("#status", Static).update(f"Error while running {row.label}: {exc}")

    def _update_row(self, row_id: str) -> None:
        if not self.table:
            return
        state = self.row_states[row_id]
        self.table.update_cell(row_id, "found", str(state.found))
        self.table.update_cell(row_id, "not_found", str(state.not_found))
        self.table.update_cell(row_id, "skipped", str(state.skipped))
        self.table.update_cell(row_id, "failed", str(state.failed))
        self.table.update_cell(row_id, "progress", _progress_bar(state.completed, state.total))

    def _render_max_concurrent(self) -> None:
        value = get_max_concurrent()
        self.query_one("#max_concurrent", Static).update(
            f"Max concurrent downloads: {value} (press M to change)"
        )


def run_tui() -> None:
    app = InklogApp()
    app.run()


def _build_rows(scrapers: list[Scraper]) -> list[TuiRow]:
    rows: list[TuiRow] = []
    for scraper in scrapers:
        if isinstance(scraper, FileDownloaderScraper):
            option_keys = [option.key for option in scraper.meta.options]
            for doc_type in scraper.doc_types:
                options_override = {key: key == doc_type.key for key in option_keys}
                rows.append(
                    TuiRow(
                        row_id=doc_type.key,
                        doc_id=doc_type.key,
                        label=doc_type.label,
                        description=f"{doc_type.description}\nSource: {scraper.meta.title}",
                        example_url=doc_type.example_url,
                        scraper=scraper,
                        options_override=options_override,
                    )
                )
        else:
            rows.append(
                TuiRow(
                    row_id=scraper.meta.id,
                    doc_id=scraper.meta.id,
                    label=scraper.meta.title,
                    description=scraper.meta.description,
                    example_url=None,
                    scraper=scraper,
                    options_override=None,
                )
            )
    return rows


def _row_id(row_key: object) -> str:
    if hasattr(row_key, "value"):
        return getattr(row_key, "value") or ""
    return str(row_key)


def _date_count(start: date, end: date) -> int:
    return (end - start).days + 1


def _options_for_row(row: TuiRow) -> dict[str, bool]:
    if row.options_override is not None:
        return dict(row.options_override)
    return {option.key: option.default for option in row.scraper.meta.options}


def _progress_bar(completed: int, total: int) -> ProgressBar:
    safe_total = total if total > 0 else 1
    return ProgressBar(total=safe_total, completed=completed, width=20)

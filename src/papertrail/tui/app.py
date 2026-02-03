"""Textual TUI for Papertrail."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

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
    Static,
)

from papertrail.models import Scraper, ScraperMode
from papertrail.scrapers import list_scrapers
from papertrail.utils.dates import parse_iso_date


@dataclass
class RunConfig:
    start_date: str | None
    end_date: str | None
    output_dir: str
    options: dict[str, bool]


class RunScraperScreen(ModalScreen[RunConfig | None]):
    def __init__(self, scraper: Scraper) -> None:
        super().__init__()
        self.scraper = scraper
        self.error_message = Static("")

    def compose(self) -> ComposeResult:
        meta = self.scraper.meta
        with Container():
            yield Label(f"Run: {meta.title}")
            if meta.supports_date_range:
                yield Input(placeholder="Start date (YYYY-MM-DD)", id="start_date")
                yield Input(placeholder="End date (YYYY-MM-DD)", id="end_date")
            yield Input(
                value=str(meta.default_output_dir), placeholder="Output dir", id="output_dir"
            )

            if meta.options:
                yield Label("Options")
                for option in meta.options:
                    yield Checkbox(
                        option.label,
                        value=option.default,
                        id=f"opt_{option.key}",
                    )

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

    #status {
        height: 6;
    }
    """

    BINDINGS = [("q", "quit", "Quit")]

    def __init__(self) -> None:
        super().__init__()
        self.scrapers: list[Scraper] = list(list_scrapers())
        self.selected_scraper: Scraper | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="main"):
            with Vertical():
                yield Label("Scrapers")
                yield ListView(id="scraper_list")
            with Vertical(id="details"):
                yield Label("Details")
                yield Static("Select a scraper.", id="details_text")
                yield Button("Run", id="run")
                yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        list_view = self.query_one("#scraper_list", ListView)
        for scraper in self.scrapers:
            list_view.append(ListItem(Label(scraper.meta.title)))
        if self.scrapers:
            list_view.index = 0

    def _update_details(self) -> None:
        details = self.query_one("#details_text", Static)
        if not self.selected_scraper:
            details.update("Select a scraper.")
            return

        meta = self.selected_scraper.meta
        mode_line = f"Mode: {meta.mode.value}"
        range_line = "Date range required" if meta.supports_date_range else "No date range"
        option_lines = "\n".join(f"- {opt.label}" for opt in meta.options) or "None"
        details.update(
            f"{meta.title}\n\n{meta.description}\n\n{mode_line}\n{range_line}\n\nOptions:\n{option_lines}"
        )

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        index = event.list_view.index
        if index is None or index >= len(self.scrapers):
            self.selected_scraper = None
        else:
            self.selected_scraper = self.scrapers[index]
        self._update_details()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id != "run":
            return
        if not self.selected_scraper:
            return

        if self.selected_scraper.meta.mode == ScraperMode.MARKDOWN:
            self.query_one("#status", Static).update("Markdown mode is not implemented yet.")
            return

        config = await self.push_screen(RunScraperScreen(self.selected_scraper))
        if config is None:
            return
        await self._run_scraper(config)

    async def _run_scraper(self, config: RunConfig) -> None:
        if not self.selected_scraper:
            return
        status = self.query_one("#status", Static)
        status.update("Running...")

        start_date = parse_iso_date(config.start_date) if config.start_date else None
        end_date = parse_iso_date(config.end_date) if config.end_date else None
        output_dir = Path(config.output_dir)

        try:
            result = await self.selected_scraper.run(
                start_date=start_date,
                end_date=end_date,
                output_dir=output_dir,
                options=config.options,
            )
        except Exception as exc:
            status.update(f"Error: {exc}")
            return

        status.update(f"Completed. Successful: {result.successful}, Failed: {result.failed}.")


def run_tui() -> None:
    app = PapertrailApp()
    app.run()

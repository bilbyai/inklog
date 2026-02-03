"""Template scraper for new sources."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from papertrail.models import ScrapeResult, ScraperMeta, ScraperMode


class TemplateScraper:
    meta = ScraperMeta(
        id="template",
        title="Template Scraper",
        description="Scaffold for new scrapers.",
        mode=ScraperMode.FILE,
        supports_date_range=True,
        default_output_dir=Path("downloads/template"),
    )

    async def run(
        self,
        start_date: date | None,
        end_date: date | None,
        output_dir: Path,
        options: dict[str, bool],
        on_result=None,
    ) -> ScrapeResult:
        return ScrapeResult(
            scraper_id=self.meta.id,
            mode=self.meta.mode,
            output_dir=output_dir,
            start_date=start_date,
            end_date=end_date,
            successful=0,
            failed=0,
            results=[],
        )


SCRAPER = TemplateScraper()

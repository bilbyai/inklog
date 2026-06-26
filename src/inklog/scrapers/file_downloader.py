"""Shared file downloader scraper logic."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

from inklog.models import (
    DocTypeConfig,
    DocumentInfo,
    DownloadResult,
    FileDownloaderConfig,
    OptionSpec,
    Scraper,
    ScrapeResult,
    ScraperMeta,
)
from inklog.utils.async_download import download_documents
from inklog.utils.filename_rules import render_template, select_rule


def _options_from_doc_types(doc_types: list[DocTypeConfig]) -> list[OptionSpec]:
    return [
        OptionSpec(
            key=doc_type.key,
            label=doc_type.label,
            description=doc_type.description,
            default=doc_type.default_enabled,
        )
        for doc_type in doc_types
    ]


def build_meta(config: FileDownloaderConfig) -> ScraperMeta:
    meta = config.meta
    return ScraperMeta(
        id=meta.id,
        title=meta.title,
        description=meta.description,
        mode=meta.mode,
        supports_date_range=meta.supports_date_range,
        default_output_dir=meta.default_output_dir,
        options=_options_from_doc_types(config.doc_types),
    )


class FileDownloaderScraper(Scraper):
    def __init__(self, config: FileDownloaderConfig) -> None:
        self._config = config
        self.meta = build_meta(config)

    @property
    def doc_types(self) -> list[DocTypeConfig]:
        return list(self._config.doc_types)

    async def run(
        self,
        start_date: date | None,
        end_date: date | None,
        output_dir: Path,
        options: dict[str, bool],
        on_result: Callable[[DownloadResult], None] | None = None,
    ) -> ScrapeResult:
        if self.meta.supports_date_range:
            if start_date is None or end_date is None:
                raise ValueError("start_date and end_date are required for this scraper")
            if start_date > end_date:
                raise ValueError("start_date must be before or equal to end_date")
        else:
            start_date = None
            end_date = None

        doc_map = {doc_type.key: doc_type for doc_type in self._config.doc_types}
        selected_keys = [key for key, enabled in options.items() if enabled]
        selected_types = [doc_map[key] for key in selected_keys if key in doc_map]
        if not selected_types:
            raise ValueError("At least one document type must be selected")

        documents: list[DocumentInfo] = []
        if start_date and end_date:
            current_date = start_date
            while current_date <= end_date:
                documents.extend(_build_documents(selected_types, current_date))
                current_date += timedelta(days=1)
        else:
            documents.extend(_build_documents(selected_types, None))

        results = await download_documents(
            documents,
            output_dir=output_dir,
            verify_ssl=self._config.verify_ssl,
            on_result=on_result,
        )

        successful = sum(1 for result in results if result.success)
        failed = len(results) - successful

        return ScrapeResult(
            scraper_id=self.meta.id,
            mode=self.meta.mode,
            output_dir=output_dir,
            start_date=start_date,
            end_date=end_date,
            successful=successful,
            failed=failed,
            results=results,
        )


def _build_documents(
    doc_types: list[DocTypeConfig],
    target_date: date | None,
) -> list[DocumentInfo]:
    documents: list[DocumentInfo] = []
    for doc_type in doc_types:
        if target_date is None:
            raise ValueError("target_date is required for file downloads")
        try:
            rule = select_rule(doc_type.url_rules, target_date)
        except ValueError:
            continue
        url = render_template(rule.template, target_date)
        iso_date = target_date.strftime("%Y-%m-%d")
        filename = f"{doc_type.filename} - {iso_date}.pdf"
        local_path = Path(doc_type.output_subdir) / filename
        documents.append(
            DocumentInfo(
                doc_type=doc_type.key,
                date=target_date,
                url=url,
                filename=filename,
                local_path=local_path,
            )
        )
    return documents

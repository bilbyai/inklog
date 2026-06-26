"""Shared data models for scrapers and UI."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from pathlib import Path
from typing import Protocol


class ScraperMode(str, Enum):
    """Scraper output mode."""

    FILE = "file"
    MARKDOWN = "markdown"


class DownloadStatus(str, Enum):
    """Status for download results."""

    SUCCESS = "success"
    SKIPPED = "skipped"
    FAILED = "failed"
    NOT_FOUND = "not_found"


@dataclass(frozen=True)
class OptionSpec:
    """User-configurable scraper option."""

    key: str
    label: str
    description: str
    default: bool = False


@dataclass(frozen=True)
class ScraperMeta:
    """Metadata used by CLI and TUI."""

    id: str
    title: str
    description: str
    mode: ScraperMode
    supports_date_range: bool
    default_output_dir: Path
    options: list[OptionSpec] = field(default_factory=list)


@dataclass(frozen=True)
class FilenameRule:
    """Date-bound filename template rule."""

    start_date: date
    end_date: date
    template: str
    warning: str | None = None

    def matches(self, target_date: date) -> bool:
        return self.start_date <= target_date <= self.end_date


@dataclass(frozen=True)
class DocTypeConfig:
    """Configuration for a file-based document type."""

    key: str
    label: str
    filename: str
    description: str
    output_subdir: str
    url_rules: list[FilenameRule]
    example_url: str
    default_enabled: bool = False


@dataclass(frozen=True)
class FileDownloaderConfig:
    """Configuration for file downloader scrapers."""

    meta: ScraperMeta
    doc_types: list[DocTypeConfig]
    max_concurrent: int = 10
    verify_ssl: bool = True


@dataclass(frozen=True)
class DocumentInfo:
    """Information for a single downloadable document."""

    doc_type: str
    date: date
    url: str
    filename: str
    local_path: Path


@dataclass
class DownloadResult:
    """Result of a download attempt."""

    document: DocumentInfo
    success: bool
    status: DownloadStatus
    error: str | None = None
    file_size: int | None = None


@dataclass
class ScrapeResult:
    """Summary of a scraper run."""

    scraper_id: str
    mode: ScraperMode
    output_dir: Path
    start_date: date | None
    end_date: date | None
    successful: int
    failed: int
    results: list[DownloadResult]
    errors: list[str] = field(default_factory=list)
    artifacts: list[Path] = field(default_factory=list)


class Scraper(Protocol):
    """Scraper interface."""

    meta: ScraperMeta

    async def run(
        self,
        start_date: date | None,
        end_date: date | None,
        output_dir: Path,
        options: dict[str, bool],
        on_result: Callable[[DownloadResult], None] | None = None,
    ) -> ScrapeResult: ...

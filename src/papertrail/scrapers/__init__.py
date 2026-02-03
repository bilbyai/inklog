"""Scraper registry and discovery."""

from __future__ import annotations

from collections.abc import Iterable
from importlib import import_module
from pkgutil import iter_modules

from papertrail.models import Scraper


def _discover_scrapers() -> dict[str, Scraper]:
    scrapers: dict[str, Scraper] = {}
    for module_info in iter_modules(__path__):
        if module_info.name.startswith("_") or module_info.name == "template":
            continue
        module = import_module(f"{__name__}.{module_info.name}")
        scraper = getattr(module, "SCRAPER", None)
        if scraper is None:
            continue
        scrapers[scraper.meta.id] = scraper
    return scrapers


def list_scrapers() -> Iterable[Scraper]:
    return _discover_scrapers().values()


def get_scraper(scraper_id: str) -> Scraper | None:
    return _discover_scrapers().get(scraper_id)

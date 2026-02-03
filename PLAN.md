# Project Plan (Reference Version 2026-02-03)

1) Goals & scope
- Build a uvx-published CLI + TUI tool for analysts to download data from defined sources.
- Phase 1: file downloads (PDF/EPUB).
- Phase 2 (TBD): webpage scrape + markdown conversion.

2) Package layout
- Use src/ layout.
- Proposed structure:
  - src/papertrail/
    - cli.py (CLI entrypoint; default launches TUI)
    - tui/ (Textual app, screens, widgets)
    - scrapers/
      - __init__.py (registry + auto-discovery)
      - malaysia_parliament.py (v1 scraper)
      - template.py (scaffold for new scrapers)
    - models.py (ScraperMeta, ScrapeResult, FilenameRule, DocumentInfo)
    - utils/ (date parsing, filename rule matching, async helpers)

3) Packaging & uvx
- Update pyproject.toml:
  - project.scripts: papertrail = "papertrail.cli:app"
  - deps: textual, httpx, aiofiles, rich, typer
  - dev extras: ruff, pytest, pytest-asyncio
  - ruff + pytest config
- Ensure README.md is present and clear for PyPI.

4) Scraper interface
- ScraperMeta fields:
  - id, title, description
  - mode (file | markdown)
  - supports_date_range (UI behavior)
  - default_output_dir
- Scraper protocol/base:
  - run(start_date, end_date, output_dir, **kwargs) -> ScrapeResult

5) Filename rules (core requirement)
- FilenameRule model:
  - start_date, end_date, template
  - match(date) and render(date)
- Each doc type has a list of rules:
  - pick rule based on target date
  - generate URL + filename using the rule
- Start with current known templates; leave structured placeholders for historical changes.

6) Async downloader
- Follow the reference project's pattern:
  - httpx.AsyncClient + asyncio.Semaphore
  - one task per document
  - asyncio.gather
  - aiofiles for file writes
  - validate PDF magic bytes
- Return per-file results and aggregated counts.

7) Malaysia Parliament scraper (v1: full set)
- Document types: JDR, JBL, DR, JLDN
- Each doc type:
  - base URL template
  - filename rule list
- Date range iteration -> DocumentInfo list -> async download
- Provide toggles for doc types in CLI/TUI.

8) CLI
- papertrail (no args) launches the TUI.
- papertrail list
- papertrail run <scraper_id> <start_date> <end_date> [options]
- Strict ISO YYYY-MM-DD validation.
- If mode is markdown, show "TBD not implemented".

9) TUI (Textual)
- Left panel: scraper list.
- Right panel: details + options.
- Run dialog for:
  - start/end date
  - output dir
  - doc type toggles (Malaysia)
- Status panel for progress and results.
- Keybindings: Enter run, R refresh, Q quit.

10) README
- Purpose and workflow.
- uvx usage:
  - uvx papertrail (TUI)
  - uvx papertrail list
  - uvx papertrail run malaysia_parliament 2025-11-01 2025-11-30
- Enforce YYYY-MM-DD date rule.
- How to add a scraper (copy template, register).
- Modes: file supported, markdown TBD.
- Dev setup: uv sync, uv run pytest, uv run ruff ...

11) Testing (minimal)
- ISO date parsing.
- Filename rule matching.
- Registry discovery.
- Optional async downloader test with mocked responses.

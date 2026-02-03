"""Malaysia Parliament scraper configuration."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from papertrail.models import (
    DocTypeConfig,
    FileDownloaderConfig,
    FilenameRule,
    ScraperMeta,
    ScraperMode,
)
from papertrail.scrapers.file_downloader import FileDownloaderScraper

DOC_TYPES = [
    DocTypeConfig(
        key="lower_house_hansard",
        label="Malaysian Parliament - Lower House - Official Report (Hansard) (Dewan Rakyat - Penyata Rasmi)",
        filename="Malaysian Parliament - Lower House - Official Report (Hansard) (Dewan Rakyat - Penyata Rasmi)",
        description="Hansard documents from the lower house of Malaysian parliament. (Not PQ)",
        example_url="https://parlimen.gov.my/hansard-dewan-rakyat.html?uweb=dr&",
        output_subdir="lower_house/hansard",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/hindex/pdf/DR-{DDMMYYYY}.pdf",
            ),
        ],
        default_enabled=True,
    ),
    DocTypeConfig(
        key="lower_house_oral_answers",
        label="Malaysian Parliament - Lower House - Oral Answers (Dewan Rakyat - Jawapan Lisan)",
        filename="Malaysian Parliament - Lower House - Oral Answers (Dewan Rakyat - Jawapan Lisan)",
        description="Oral answers from the lower house of Malaysian parliament. (Is PQ)",
        example_url="https://parlimen.gov.my/jawapan-lisan-dr.html?uweb=dr&",
        output_subdir="lower_house/oral_answers",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/jindex/pdf/JDR{DDMMYYYY}.pdf",
            ),
        ],
        default_enabled=True,
    ),
    DocTypeConfig(
        key="lower_house_written_answers",
        label="Malaysian Parliament - Lower House - Written Answers (Dewan Rakyat - Jawapan Bukan Lisan)",
        filename="Malaysian Parliament - Lower House - Written Answers (Dewan Rakyat - Jawapan Bukan Lisan)",
        description="Written answers from the lower house of Malaysian parliament. (Is PQ)",
        example_url="https://parlimen.gov.my/jawapan-bukan-lisan-dr.html?uweb=dr&",
        output_subdir="lower_house/written_answers",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/jindex/pdf/JBL{DDMMYYYY}.pdf",
            ),
        ],
        default_enabled=True,
    ),
    DocTypeConfig(
        key="upper_house_hansard",
        label="Malaysian Parliament - Upper House - Official Report (Hansard) (Dewan Negara - Penyata Rasmi)",
        filename="Malaysian Parliament - Upper House - Official Report (Hansard) (Dewan Negara - Penyata Rasmi)",
        description="Hansard documents from the upper house of Malaysian parliament. (Not PQ)",
        example_url="https://parlimen.gov.my/hansard-dewan-negara.html?uweb=dn",
        output_subdir="upper_house/hansard",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/hindex/pdf/DN-{DDMMYYYY}.pdf",
            ),
        ],
        default_enabled=True,
    ),
    DocTypeConfig(
        key="upper_house_oral_answers",
        label="Malaysian Parliament - Upper House - Oral Answers (Dewan Negara - Jawapan Lisan)",
        filename="Malaysian Parliament - Upper House - Oral Answers (Dewan Negara - Jawapan Lisan)",
        description="Oral answers from the upper house of Malaysian parliament. (Not PQ)",
        example_url="https://parlimen.gov.my/jawapan-lisan-dn.html?uweb=dn&",
        output_subdir="upper_house/oral_answers",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/hindex/pdf/JLDN-{DDMMYYYY}.pdf",
            ),
        ],
        default_enabled=True,
    ),
    DocTypeConfig(
        key="upper_house_written_answers",
        label="Malaysian Parliament - Upper House - Written Answers (Dewan Negara - Jawapan Bertulis)",
        filename="Malaysian Parliament - Upper House - Written Answers (Dewan Negara - Jawapan Bertulis)",
        description="Written answers from the upper house of Malaysian parliament. (Is PQ)",
        example_url="https://parlimen.gov.my/jawapan-bukan-lisan-dn.html?uweb=dn&",
        output_subdir="upper_house/written_answers",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/jindex/pdf/JBLDN{DDMMYYYY}.pdf",
            ),
        ],
        default_enabled=True,
    ),
]

CONFIG = FileDownloaderConfig(
    meta=ScraperMeta(
        id="malaysia_parliament",
        title="Malaysia Parliament (PDFs)",
        description="Malaysian Parliament's Upper and Lower house document.",
        mode=ScraperMode.FILE,
        supports_date_range=True,
        default_output_dir=Path("downloads/malaysia_parliament"),
    ),
    doc_types=DOC_TYPES,
    max_concurrent=10,
    verify_ssl=False,
)

SCRAPER = FileDownloaderScraper(CONFIG)

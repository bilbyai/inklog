"""Malaysia Parliament scraper configuration."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from inklog.models import (
    DocTypeConfig,
    FileDownloaderConfig,
    FilenameRule,
    ScraperMeta,
    ScraperMode,
)
from inklog.scrapers.file_downloader import FileDownloaderScraper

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
                start_date=date(2019, 4, 11),
                end_date=date(2019, 4, 11),
                template="https://parlimen.gov.my/files/jindex/pdf/Pertanyaan%20Jawapan%20Bukan%20Lisan%2022019.pdf"
            ),
            FilenameRule(
                start_date=date(2019, 7, 18),
                end_date=date(2019, 7, 18),
                template="https://parlimen.gov.my/files/jindex/pdf/Jawapan%20Bertulis%20dikemaskini%20pada%2018%20Sept%202019.pdf"
            ),
            FilenameRule(
                start_date=date(2019, 12, 5),
                end_date=date(2019, 12, 5),
                template="https://parlimen.gov.my/files/jindex/pdf/Kemaskini%20Jawapan%20Bukan%20Lisan%2017%20Disember%202019%201%20PM.pdf"
            ),
            FilenameRule(
                start_date=date(2020, 8, 28),
                end_date=date(2020, 8, 28),
                template="https://parlimen.gov.my/files/jindex/pdf/Telah%20dikemaskini%20pada%209%20September%202020.pdf"
            ),
            FilenameRule(
                start_date=date(2020, 12, 17),
                end_date=date(2020, 12, 17),
                template="https://parlimen.gov.my/files/jindex/pdf/JDR_BERTULIS.pdf"
            ),
            FilenameRule(
                start_date=date(2021, 10, 15),
                end_date=date(2021, 10, 15),
                template="https://parlimen.gov.my/files/jindex/pdf/JDRBERTULIS.pdf"
            ),
            FilenameRule(
                start_date=date(2021, 12, 16),
                end_date=date(2021, 12, 16),
                template="https://parlimen.gov.my/files/jindex/pdf/JDRBL16122021.pdf"
            ),
            FilenameRule(
                start_date=date(2022, 3, 25),
                end_date=date(2022, 3, 25),
                template="https://parlimen.gov.my/files/jindex/pdf/JBL25032022.pdf"
            ),
            FilenameRule(
                start_date=date(2022, 8, 8),
                end_date=date(2022, 8, 8),
                template="https://parlimen.gov.my/files/jindex/pdf/Jawapan%20Bukan%20Lisan%20(Bertulis).pdf"
            ),
            FilenameRule(
                start_date=date(2023, 4, 5),
                end_date=date(2023, 4, 5),
                template="https://parlimen.gov.my/files/jindex/pdf/JBL05042023.pdf"
            ),
            FilenameRule(
                start_date=date(2023, 6, 16),
                end_date=date(2023, 6, 16),
                template="https://parlimen.gov.my/files/jindex/pdf/JBL%20DR%20M2P2P15.pdf"
            ),
            FilenameRule(
                start_date=date(2023, 11, 30),
                end_date=date(2023, 11, 30),
                template="https://parlimen.gov.my/files/jindex/pdf/JBL30112023.pdf"
            ),
            FilenameRule(
                start_date=date(2024, 3, 27),
                end_date=date(2024, 3, 27),
                template="https://parlimen.gov.my/files/jindex/pdf/JDRBL27032024.pdf"
            ),
            FilenameRule(
                start_date=date(2024, 7, 18),
                end_date=date(2024, 7, 18),
                template="https://parlimen.gov.my/files/jindex/pdf/JBL18072024.pdf"
            ),
            FilenameRule(
                start_date=date(2024, 12, 12),
                end_date=date(2024, 12, 12),
                template="https://parlimen.gov.my/files/jindex/pdf/JBL12122024.pdf"
            ),
            FilenameRule(
                start_date=date(2024, 3, 6),
                end_date=date(2024, 3, 6),
                template="https://parlimen.gov.my/files/jindex/pdf/BERTULIS%20M1P4P15.pdf"
            ),
            FilenameRule(
                start_date=date(2024, 8, 28),
                end_date=date(2024, 8, 28),
                template="https://parlimen.gov.my/files/jindex/pdf/JBDR2107202528082025.pdf"
            ),
            FilenameRule(
                start_date=date(2024, 12, 4),
                end_date=date(2024, 12, 4),
                template="https://parlimen.gov.my/files/jindex/pdf/JBDR0610202504122025NEWLATEST.pdf"
            ),
            FilenameRule(
                start_date=date(2025, 1, 1),
                end_date=date(2100, 12, 31),
                # Guess for future documents, we literally can't predict the future
                template="https://www.parlimen.gov.my/files/jindex/pdf/JBL{DDMMYYYY}.pdf",
                warning="This rule is a guess and may not work for future documents."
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

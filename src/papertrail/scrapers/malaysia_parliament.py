"""Malaysia Parliament PDF scraper."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from papertrail.models import (
    DocumentInfo,
    FilenameRule,
    OptionSpec,
    ScrapeResult,
    ScraperMeta,
    ScraperMode,
)
from papertrail.utils.async_download import download_documents
from papertrail.utils.filename_rules import render_template, select_rule


@dataclass(frozen=True)
class DocumentTypeSpec:
    key: str
    label: str
    output_subdir: str
    url_rules: list[FilenameRule]

    def url_for(self, target_date: date) -> str:
        rule = select_rule(self.url_rules, target_date)
        return render_template(rule.template, target_date)

    def filename_for(self, target_date: date) -> str:
        iso_date = target_date.strftime("%Y-%m-%d")
        return f"{self.label} - {iso_date}.pdf"


DOC_TYPES: dict[str, DocumentTypeSpec] = {
    "jawapan_lisan_rakyat": DocumentTypeSpec(
        key="jawapan_lisan_rakyat",
        label="Dewan Rakyat - Jawapan Lisan (Oral Answers)",
        output_subdir="rakyat/jindex",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/jindex/pdf/JDR{DDMMYYYY}.pdf",
            ),
        ],
    ),
    "jawapan_bukan_lisan_rakyat": DocumentTypeSpec(
        key="jawapan_bukan_lisan_rakyat",
        label="Dewan Rakyat - Jawapan Bukan Lisan (Non-Oral Answers)",
        output_subdir="rakyat/jindex_bukan",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/jindex/pdf/JBL{DDMMYYYY}.pdf",
            ),
        ],
    ),
    "penyata_rasmi_rakyat": DocumentTypeSpec(
        key="penyata_rasmi_rakyat",
        label="Dewan Rakyat - Penyata Rasmi (Official Report)",
        output_subdir="rakyat/hindex",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/hindex/pdf/DR-{DDMMYYYY}.pdf",
            ),
        ],
    ),
    "jawapan_bertulis_negara": DocumentTypeSpec(
        key="jawapan_bertulis_negara",
        label="Dewan Negara - Jawapan Bertulis (Written Answers)",
        output_subdir="negara/jindex",
        url_rules=[
            FilenameRule(
                start_date=date(1900, 1, 1),
                end_date=date(2100, 12, 31),
                template="https://www.parlimen.gov.my/files/jindex/pdf/JLDN{DDMMYYYY}.pdf",
            ),
        ],
    ),
}


class MalaysiaParliamentScraper:
    meta = ScraperMeta(
        id="malaysia_parliament",
        title="Malaysia Parliament (PDFs)",
        description="Download Dewan Rakyat and Dewan Negara PDFs.",
        mode=ScraperMode.FILE,
        supports_date_range=True,
        default_output_dir=Path("downloads/malaysia_parliament"),
        options=[
            OptionSpec(
                key="jawapan_lisan_rakyat",
                label="Jawapan Lisan (Rakyat)",
                description="Dewan Rakyat oral answers.",
                default=True,
            ),
            OptionSpec(
                key="jawapan_bukan_lisan_rakyat",
                label="Jawapan Bukan Lisan (Rakyat)",
                description="Dewan Rakyat non-oral answers.",
                default=False,
            ),
            OptionSpec(
                key="penyata_rasmi_rakyat",
                label="Penyata Rasmi (Rakyat)",
                description="Dewan Rakyat official report.",
                default=True,
            ),
            OptionSpec(
                key="jawapan_bertulis_negara",
                label="Jawapan Bertulis (Negara)",
                description="Dewan Negara written answers.",
                default=False,
            ),
        ],
    )

    async def run(
        self,
        start_date: date | None,
        end_date: date | None,
        output_dir: Path,
        options: dict[str, bool],
    ) -> ScrapeResult:
        if start_date is None or end_date is None:
            raise ValueError("start_date and end_date are required for this scraper")
        if start_date > end_date:
            raise ValueError("start_date must be before or equal to end_date")

        selected_keys = [key for key, enabled in options.items() if enabled]
        selected_types = [DOC_TYPES[key] for key in selected_keys if key in DOC_TYPES]
        if not selected_types:
            raise ValueError("At least one document type must be selected")

        documents: list[DocumentInfo] = []
        current_date = start_date
        while current_date <= end_date:
            for doc_type in selected_types:
                url = doc_type.url_for(current_date)
                filename = doc_type.filename_for(current_date)
                local_path = Path(doc_type.output_subdir) / filename
                documents.append(
                    DocumentInfo(
                        doc_type=doc_type.key,
                        date=current_date,
                        url=url,
                        filename=filename,
                        local_path=local_path,
                    )
                )
            current_date += timedelta(days=1)

        results = await download_documents(
            documents,
            output_dir=output_dir,
            max_concurrent=10,
            verify_ssl=False,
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


SCRAPER = MalaysiaParliamentScraper()

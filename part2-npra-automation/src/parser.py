from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pdfplumber

HEADER_ALIASES: dict[str, str] = {
    "no. pendaftaran mal": "registration_no",
    "no pendaftaran mal": "registration_no",
    "nama produk": "product_name",
    "pemegang": "holder",
    "pengilang": "manufacturer",
    "status": "status",
    "kategori": "category",
    "tarikh daftar": "register_date",
    "tarikh luput": "expiry_date",
}


def _clean_cell(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.split())


def _detect_header_map(row: list[str | None]) -> dict[str, int] | None:
    """Map canonical schema fields to column indices from a PDF table header row."""
    col_map: dict[str, int] = {}
    for idx, raw_cell in enumerate(row):
        normalized = _clean_cell(raw_cell).lower()
        if normalized in HEADER_ALIASES:
            col_map[HEADER_ALIASES[normalized]] = idx

    if "registration_no" in col_map and "product_name" in col_map:
        return col_map
    return None


def parse_npra_pdf(
    pdf_path: Path,
    dca_number: str,
) -> list[dict[str, Any]]:
    """Extract all approved-product rows from an NPRA Quest3 PDF."""
    extracted_at = datetime.now(timezone.utc).isoformat()
    records: list[dict[str, Any]] = []
    active_col_map: dict[str, int] | None = None

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables() or []
            for table in tables:
                for row in table:
                    if not row:
                        continue

                    maybe_header = _detect_header_map(row)
                    if maybe_header is not None:
                        active_col_map = maybe_header
                        continue

                    if active_col_map is None:
                        continue

                    def get_field(field: str) -> str:
                        idx = active_col_map.get(field)
                        if idx is None or idx >= len(row):
                            return ""
                        return _clean_cell(row[idx])

                    reg_no = get_field("registration_no")
                    product_name = get_field("product_name")
                    if not reg_no or not product_name:
                        continue

                    records.append(
                        {
                            "registration_no": reg_no,
                            "product_name": product_name,
                            "holder": get_field("holder"),
                            "manufacturer": get_field("manufacturer"),
                            "status": get_field("status"),
                            "category": get_field("category"),
                            "register_date": get_field("register_date"),
                            "expiry_date": get_field("expiry_date"),
                            "source_pdf": pdf_path.name,
                            "dca_number": dca_number,
                            "created_at": extracted_at,
                        }
                    )

    return records

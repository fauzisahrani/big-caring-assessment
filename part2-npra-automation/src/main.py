from __future__ import annotations

import argparse
from pathlib import Path

from db import (
    export_artifacts,
    get_connection,
    init_db,
    insert_document_and_products,
    is_document_processed,
)
from parser import parse_npra_pdf
from scraper import discover_npra_pdfs, download_pdf

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "npra_products.db"
DOWNLOADS_DIR = ROOT_DIR / "downloads"
EXPORTS_DIR = ROOT_DIR / "exports"


def run_pipeline(export: bool = True) -> None:
    conn = get_connection(DB_PATH)
    init_db(conn)

    try:
        print("Scanning live NPRA Quest3 page for PDFs (DCA404 onwards)...")
        docs = discover_npra_pdfs()
        print(f"[DISCOVERED] {len(docs)} candidate PDFs on NPRA page.")

        new_docs_found = 0
        total_records_inserted = 0
        skipped_existing = 0

        for doc in docs:
            if is_document_processed(conn, doc.pdf_url):
                skipped_existing += 1
                continue

            print(f"[DOWNLOADING] {doc.dca_number}: {doc.pdf_url}")
            pdf_path, file_hash = download_pdf(doc, DOWNLOADS_DIR)

            if is_document_processed(conn, doc.pdf_url, file_hash):
                skipped_existing += 1
                continue

            new_docs_found += 1
            records = parse_npra_pdf(pdf_path, doc.dca_number)
            inserted = insert_document_and_products(
                conn=conn,
                document_title=doc.title,
                pdf_url=doc.pdf_url,
                file_hash=file_hash,
                dca_number=doc.dca_number,
                records=records,
            )
            total_records_inserted += inserted
            print(
                f"  -> Parsed {len(records)} rows from {doc.filename}; inserted {inserted} new records."
            )

        print("\n=== NPRA Pipeline Summary ===")
        print(f"[NEW DOCS FOUND] {new_docs_found}")
        print(f"[RECORDS INSERTED] {total_records_inserted}")
        print(f"[SKIPPED EXISTING] {skipped_existing}")

        if export:
            csv_path, summary_path = export_artifacts(conn, EXPORTS_DIR)
            print(f"[EXPORTED] {csv_path}")
            print(f"[EXPORTED] {summary_path}")
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="NPRA Quest3 Approved Products Scraper & SQLite Monitor"
    )
    parser.add_argument(
        "--export",
        action="store_true",
        default=True,
        help="Generate CSV and JSON summary exports in exports/ (enabled by default).",
    )
    parser.add_argument(
        "--no-export",
        action="store_false",
        dest="export",
        help="Skip generating export files.",
    )
    args = parser.parse_args()
    run_pipeline(export=args.export)


if __name__ == "__main__":
    main()

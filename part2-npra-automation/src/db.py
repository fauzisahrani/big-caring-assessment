from __future__ import annotations

import csv
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def get_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS processed_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_title TEXT,
                pdf_url TEXT UNIQUE,
                file_hash TEXT,
                dca_number TEXT,
                processed_at TIMESTAMP,
                record_count INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                registration_no TEXT NOT NULL,
                product_name TEXT,
                holder TEXT,
                manufacturer TEXT,
                status TEXT,
                category TEXT,
                register_date TEXT,
                expiry_date TEXT,
                source_pdf TEXT,
                dca_number TEXT,
                created_at TIMESTAMP,
                UNIQUE(registration_no, dca_number)
            )
            """
        )


def is_document_processed(
    conn: sqlite3.Connection,
    pdf_url: str,
    file_hash: str | None = None,
) -> bool:
    if file_hash:
        row = conn.execute(
            "SELECT 1 FROM processed_documents WHERE pdf_url = ? OR file_hash = ? LIMIT 1",
            (pdf_url, file_hash),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT 1 FROM processed_documents WHERE pdf_url = ? LIMIT 1",
            (pdf_url,),
        ).fetchone()
    return row is not None


def insert_document_and_products(
    conn: sqlite3.Connection,
    document_title: str,
    pdf_url: str,
    file_hash: str,
    dca_number: str,
    records: list[dict[str, Any]],
) -> int:
    """Persist products and processed_documents atomically; returns inserted row count."""
    now_iso = datetime.now(timezone.utc).isoformat()
    inserted = 0

    with conn:
        for rec in records:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO products (
                    registration_no,
                    product_name,
                    holder,
                    manufacturer,
                    status,
                    category,
                    register_date,
                    expiry_date,
                    source_pdf,
                    dca_number,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec["registration_no"],
                    rec["product_name"],
                    rec["holder"],
                    rec["manufacturer"],
                    rec["status"],
                    rec["category"],
                    rec["register_date"],
                    rec["expiry_date"],
                    rec["source_pdf"],
                    rec["dca_number"],
                    rec["created_at"],
                ),
            )
            inserted += cursor.rowcount

        conn.execute(
            """
            INSERT INTO processed_documents (
                document_title,
                pdf_url,
                file_hash,
                dca_number,
                processed_at,
                record_count
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (document_title, pdf_url, file_hash, dca_number, now_iso, inserted),
        )

    return inserted


def export_artifacts(conn: sqlite3.Connection, exports_dir: Path) -> tuple[Path, Path]:
    """Generate exports/sample_products.csv and exports/db_summary.json."""
    exports_dir.mkdir(parents=True, exist_ok=True)
    csv_path = exports_dir / "sample_products.csv"
    summary_path = exports_dir / "db_summary.json"

    rows = conn.execute(
        """
        SELECT
            id,
            registration_no,
            product_name,
            holder,
            manufacturer,
            status,
            category,
            register_date,
            expiry_date,
            source_pdf,
            dca_number,
            created_at
        FROM products
        ORDER BY id ASC
        """
    ).fetchall()

    fieldnames = [
        "id",
        "registration_no",
        "product_name",
        "holder",
        "manufacturer",
        "status",
        "category",
        "register_date",
        "expiry_date",
        "source_pdf",
        "dca_number",
        "created_at",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(r))

    total_docs = conn.execute(
        "SELECT COUNT(*) AS cnt FROM processed_documents"
    ).fetchone()["cnt"]
    total_products = len(rows)

    dca_breakdown = [
        dict(r)
        for r in conn.execute(
            """
            SELECT
                dca_number,
                document_title,
                record_count,
                processed_at
            FROM processed_documents
            ORDER BY dca_number ASC
            """
        ).fetchall()
    ]

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_documents_processed": total_docs,
        "total_products_stored": total_products,
        "breakdown_by_dca": dca_breakdown,
        "sample_records": [dict(r) for r in rows[:20]],
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return csv_path, summary_path

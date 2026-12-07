from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from playwright.sync_api import sync_playwright

NPRA_BASE_URL = "https://www.npra.gov.my"
NPRA_TARGET_URL = (
    "https://www.npra.gov.my/index.php/en/informationen/"
    "new-products-indication/new-products-approved-quest3.html"
)
MIN_DCA_NUMBER = 404  # January 2025 (DCA404)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


@dataclass(frozen=True)
class NpraDocumentLink:
    dca_number: str
    dca_numeric: int
    title: str
    pdf_url: str
    filename: str


def _extract_dca_number(text: str, href: str) -> tuple[str, int] | None:
    """Extract canonical DCA number (e.g., ('DCA404', 404)) from link text or URL."""
    for source in (text, href):
        match = re.search(r"(?:DCA|PBKD)[-_\s]*(\d{3,4})", source, re.IGNORECASE)
        if match:
            num = int(match.group(1))
            return f"DCA{num}", num
    return None


def _safe_filename(pdf_url: str, dca_number: str) -> str:
    parsed = urlparse(pdf_url)
    raw_name = unquote(Path(parsed.path).name)
    if raw_name.lower().endswith(".pdf"):
        return re.sub(r'[<>:"/\\|?*]+', "_", raw_name)
    return f"{dca_number}.pdf"


def discover_npra_pdfs(min_dca: int = MIN_DCA_NUMBER) -> list[NpraDocumentLink]:
    """Use Playwright to discover all Quest3 approved-product PDFs from DCA404 onwards."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=USER_AGENT)
        page = context.new_page()
        try:
            page.goto(NPRA_TARGET_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_selector("a[href*='.pdf']", timeout=30000)

            raw_links = page.locator("a").evaluate_all(
                "els => els.map(e => ({ text: (e.innerText || '').trim(), href: e.getAttribute('href') || '' }))"
            )
        finally:
            context.close()
            browser.close()

    discovered: dict[str, NpraDocumentLink] = {}
    for item in raw_links:
        href = (item.get("href") or "").strip()
        text = (item.get("text") or "").strip()
        if ".pdf" not in href.lower():
            continue

        resolved_url = urljoin(NPRA_BASE_URL, href)
        dca_info = _extract_dca_number(text, resolved_url)
        if not dca_info:
            continue

        dca_number, dca_numeric = dca_info
        if dca_numeric < min_dca:
            continue

        if resolved_url not in discovered:
            discovered[resolved_url] = NpraDocumentLink(
                dca_number=dca_number,
                dca_numeric=dca_numeric,
                title=text or dca_number,
                pdf_url=resolved_url,
                filename=_safe_filename(resolved_url, dca_number),
            )

    return sorted(discovered.values(), key=lambda d: d.dca_numeric)


def download_pdf(
    doc: NpraDocumentLink,
    downloads_dir: Path,
    max_retries: int = 3,
) -> tuple[Path, str]:
    """Download a PDF with retries and return (local_path, sha256_hex)."""
    downloads_dir.mkdir(parents=True, exist_ok=True)
    target_path = downloads_dir / doc.filename

    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(
                doc.pdf_url,
                headers={"User-Agent": USER_AGENT},
                timeout=60,
            )
            resp.raise_for_status()
            content = resp.content
            if not content.startswith(b"%PDF"):
                raise ValueError(f"Downloaded content is not a valid PDF: {doc.pdf_url}")

            target_path.write_bytes(content)
            file_hash = hashlib.sha256(content).hexdigest()
            return target_path, file_hash
        except Exception as exc:
            last_error = exc
            if attempt < max_retries:
                time.sleep(1.5 * attempt)

    raise RuntimeError(f"Failed to download {doc.pdf_url}: {last_error}")

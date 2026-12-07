# Big Caring Group — AI/Automation Engineer Take-Home Assessment

Complete monorepo implementing both parts of the Big Caring Group Digital Health Take-Home Assessment:

1. **Part 1 (`part1-healthlink/`):** HealthLink Patient Portal ("Book a Doctor Consultation") — Node.js + Express + TypeScript REST API and Angular 19 standalone SPA.
2. **Part 2 (`part2-npra-automation/`):** NPRA Quest3 Regulatory Data Automation — Playwright scraper, dynamic `pdfplumber` PDF table parser, SQLite persistence, and recurring idempotent monitor.

---

## Repository Structure

```text
big-caring-assessment/
├── README.md                     # Setup, architecture, and run instructions
├── SUBMISSION_CHECKLIST.md       # Non-code deliverables template (HIGH5, Reflection, MyHA review)
├── part1-healthlink/
│   ├── backend/                  # Express + TypeScript REST API (port 3001)
│   └── frontend/                 # Angular 19 standalone SPA (port 4200)
└── part2-npra-automation/
    ├── downloads/                # Downloaded NPRA Quest3 PDFs (DCA404+)
    ├── exports/                  # Generated sample_products.csv and db_summary.json
    ├── src/                      # scraper.py, parser.py, db.py, main.py
    ├── npra_products.db          # SQLite database
    └── requirements.txt
```

---

## Prerequisites

- **Node.js** 18+ (tested with Node v26.13.0) and **npm**
- **Python** 3.11+ (tested with Python 3.12.10)
- **Playwright Chromium** (`python -m playwright install chromium`)

---

## Part 1: HealthLink Patient Portal

### Architecture Decisions
- **Backend (`part1-healthlink/backend`):** Express + TypeScript with CORS enabled and file-backed JSON persistence (`data.json`) so seeded doctors/consultations and newly booked consultations persist across restarts with zero native C++ build dependencies.
- **Frontend (`part1-healthlink/frontend`):** Angular 19 standalone components with `HttpClient`, reactive state updates after booking, and custom SCSS matching the target mockup (HealthLink navbar, Hero banner, `Available Doctors` list, `My Consultations` timeline, and `Book Consultation` slide-over drawer).

### API Endpoints (`http://localhost:3001`)
| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `GET` | `/doctors` | List available doctors and time slots |
| `GET` | `/consultations` | List consultations (Scheduled first, newest first) |
| `POST` | `/consultations` | Validate payload (`doctorId`, `type`, `preferredTime`, `reason` <= 500 chars) and create a `Scheduled` consultation |

### Running Part 1 Locally

**1. Start the Backend API:**
```bash
cd part1-healthlink/backend
npm install
npm run build
npm start
# API runs at http://localhost:3001
```

**2. Start the Angular Frontend:**
```bash
cd part1-healthlink/frontend
npm install
npm start
# App runs at http://localhost:4200
```

---

## Part 2: NPRA Regulatory Data Automation

### Architecture Decisions
- **Scraper (`src/scraper.py`):** Uses headless Playwright Chromium to discover all Quest3 approved-product PDFs on `npra.gov.my` from **January 2025 (`DCA404`)** through the latest available meeting, resolving relative URLs and downloading with retry logic and SHA-256 hashing.
- **PDF Table Parser (`src/parser.py`):** Inspecting the live NPRA PDFs revealed a real-world schema shift between meetings (e.g., `DCA404` has 10 columns including `No. Rujukan`, whereas `DCA426` has 9 columns without `No. Rujukan`). The parser dynamically maps columns from the header row on each table/page and carries that mapping across multi-page tables, normalizing multi-line cells cleanly.
- **Idempotency & Database (`src/db.py`):** Uses SQLite (`npra_products.db`) with `processed_documents` (tracking `pdf_url` and `file_hash`) and `products` (`UNIQUE(registration_no, dca_number)`). Repeated runs skip already-processed PDFs and insert zero duplicates.

### Database Schema (`npra_products.db`)
- **`processed_documents`**: `id`, `document_title`, `pdf_url` (UNIQUE), `file_hash`, `dca_number`, `processed_at`, `record_count`
- **`products`**: `id`, `registration_no`, `product_name`, `holder`, `manufacturer`, `status`, `category`, `register_date`, `expiry_date`, `source_pdf`, `dca_number`, `created_at` (`UNIQUE(registration_no, dca_number)`)

### Running Part 2

```bash
cd part2-npra-automation
pip install -r requirements.txt
python -m playwright install chromium

# Initial backfill + automatic export to exports/sample_products.csv & exports/db_summary.json
python src/main.py

# Subsequent recurring monitor runs (skips existing documents, processes only new PDFs)
python src/main.py
```

# Contractor Directory

A web app for browsing New York home-renovation contractors. Contractor data is imported from Excel or CSV files into a SQL database, then searched, sorted, paged and filtered by category and county, with every query running on the server.

**Stack:** Python, Flask, SQLite, JavaScript, jQuery, DataTables, pytest, GitHub Actions

![Directory filtered to Suffolk County, with one contractor's counties expanded](docs/screenshot-directory.jpg)

## Background

The requirements came from a senior software architect who mentored me. Version 1 (2025) was a browser-only page: rows pasted from a spreadsheet went into an in-memory DataTables grid, with nothing saved. He reviewed it and pointed out that pasting a whole sheet failed because of invisible empty columns.

Version 2 (this repo) implements the full spec:

| Requirement | How it's done |
| --- | --- |
| Import Excel data into a SQL `Contractor` table | `POST /upload` reads `.xlsx`/`.csv` with openpyxl and saves all rows in a single transaction |
| Log every upload (name, size, modified time, records loaded, upload time) | `upload_log` table, shown on the page |
| Reject bad files with "incompatible file format" | Wrong file types, corrupt files and missing columns are rejected **and** logged |
| Pagination, sorting, description search | DataTables in server-side mode; `/api/contractors` turns each request into a parameterized SQL query with `LIMIT/OFFSET` |
| Category dropdown | `/api/categories` (`SELECT DISTINCT`-style `GROUP BY`, with counts) |
| Counties-served dropdown with duplicates removed | Counties are normalized into their own table, so the list is distinct by design |
| Collapsible "counties served" per record | Click the Counties cell to expand a detail row |
| Bug from review: trailing empty columns | Importer trims empty trailing cells; covered by a test |

## Database design

```
contractors (id, name, website, phone, address, description, category, created_at)
    UNIQUE (name, phone)  -- re-uploading a file updates rows instead of duplicating them
counties (id, name UNIQUE)
contractor_counties (contractor_id, county_id)  -- many-to-many
upload_log (id, file_name, file_size_bytes, file_modified, records_loaded,
            records_skipped, status, message, uploaded_at)
```

The spreadsheet stores counties as text like `"Suffolk, Nassau"`. Splitting that into a join table makes "who serves Suffolk?" an indexed lookup instead of a `LIKE '%Suffolk%'` scan, which would also wrongly match a county whose name contains another's.

![Upload panel showing a successful import and a rejected file](docs/screenshot-upload.jpg)

## Run it locally

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. On first run the database is created and loaded with `data/sample_contractors.xlsx` (100 fictional contractors). Try uploading that file again; the rows are updated, not duplicated.

## Tests

```bash
python -m pytest
```

There are 16 tests covering the importer (xlsx and csv, column order, trailing empty columns, skipped rows, bad files) and the API (upload logging, re-upload upserts, filters, sorting, paging, and SQL-injection-safe search). They run on every push through GitHub Actions.

## API

| Method | Path | Returns |
| --- | --- | --- |
| GET | `/api/contractors` | DataTables server-side response; also takes `category` and `county` |
| GET | `/api/categories` | Categories with counts |
| GET | `/api/counties` | Distinct counties with counts |
| GET | `/api/uploads` | Last 20 upload log entries |
| POST | `/upload` | Multipart `file` (+ optional `lastModified` in ms) |

## Project structure

```
app.py                      entry point (python app.py / gunicorn app:app)
schema.sql                  tables and indexes
contractors/
    __init__.py             app factory, first-run seeding
    db.py                   SQLite connection per request
    importer.py             spreadsheet parsing, validation, upsert
    routes.py               page + JSON API
    templates/index.html
    static/app.js           ContractorTable and UploadPanel classes
scripts/generate_sample_data.py
tests/
```

## Data

All contractors in `data/sample_contractors.xlsx` are made up: phone numbers use the 555 exchange and websites use the reserved `.example` domain. Regenerate them with `python scripts/generate_sample_data.py`.

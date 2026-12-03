"""Read contractor spreadsheets (.xlsx or .csv) and load them into the database."""
import csv
import io
import sqlite3
import zipfile
from dataclasses import dataclass, field

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

# Spreadsheet header -> database column. Headers are matched case-insensitively.
COLUMNS = {
    "name": "name",
    "website": "website",
    "phone": "phone",
    "address": "address",
    "description": "description",
    "counties served": "counties",
    "category": "category",
}
REQUIRED = ("name", "category")


class IncompatibleFileError(ValueError):
    """The file is not a spreadsheet with the expected contractor columns."""


@dataclass
class ImportResult:
    loaded: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)


def _clean(value) -> str:
    return "" if value is None else str(value).strip()


def _trim_trailing_empty(row: list[str]) -> list[str]:
    """Drop empty cells at the end of a row.

    A whole sheet copied from Excel often carries invisible empty columns on the
    right; they used to make imports fail.
    """
    while row and row[-1] == "":
        row.pop()
    return row


def read_rows(data: bytes, filename: str) -> list[list[str]]:
    """Return every row of the first sheet as a list of strings."""
    lower = filename.lower()
    if lower.endswith(".csv"):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise IncompatibleFileError("incompatible file format") from exc
        rows = csv.reader(io.StringIO(text))
        return [_trim_trailing_empty([_clean(c) for c in r]) for r in rows]
    if lower.endswith(".xlsx"):
        try:
            wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        except (InvalidFileException, zipfile.BadZipFile, KeyError, OSError, ValueError) as exc:
            raise IncompatibleFileError("incompatible file format") from exc
        ws = wb.worksheets[0]
        rows = [_trim_trailing_empty([_clean(c) for c in r]) for r in ws.iter_rows(values_only=True)]
        wb.close()
        return rows
    raise IncompatibleFileError("incompatible file format")


def map_header(header: list[str]) -> dict[str, int]:
    """Map each database column to its position in the header row."""
    positions = {}
    for i, title in enumerate(header):
        key = COLUMNS.get(title.strip().lower())
        if key:
            positions[key] = i
    missing = [k for k in COLUMNS.values() if k not in positions]
    if missing:
        raise IncompatibleFileError(
            "incompatible file format: missing column(s) " + ", ".join(missing)
        )
    return positions


def parse(data: bytes, filename: str) -> tuple[list[dict], ImportResult]:
    rows = read_rows(data, filename)
    rows = [r for r in rows if any(r)]  # ignore blank lines
    if not rows:
        raise IncompatibleFileError("incompatible file format: file is empty")

    positions = map_header(rows[0])
    result = ImportResult()
    records = []
    for line_no, row in enumerate(rows[1:], start=2):
        record = {
            key: (row[idx] if idx < len(row) else "") for key, idx in positions.items()
        }
        missing = [k for k in REQUIRED if not record[k]]
        if missing:
            result.skipped += 1
            result.errors.append(f"row {line_no}: missing {', '.join(missing)}")
            continue
        record["counties"] = sorted(
            {c.strip() for c in record["counties"].split(",") if c.strip()}
        )
        records.append(record)
    return records, result


def save(conn: sqlite3.Connection, records: list[dict]) -> int:
    """Insert or update contractors and their counties. Returns rows saved."""
    saved = 0
    with conn:  # one transaction: all rows load or none do
        for r in records:
            cur = conn.execute(
                """
                INSERT INTO contractors (name, website, phone, address, description, category)
                VALUES (:name, :website, :phone, :address, :description, :category)
                ON CONFLICT (name, phone) DO UPDATE SET
                    website = excluded.website,
                    address = excluded.address,
                    description = excluded.description,
                    category = excluded.category
                RETURNING id
                """,
                r,
            )
            contractor_id = cur.fetchone()[0]
            conn.execute(
                "DELETE FROM contractor_counties WHERE contractor_id = ?", (contractor_id,)
            )
            for county in r["counties"]:
                conn.execute("INSERT OR IGNORE INTO counties (name) VALUES (?)", (county,))
                conn.execute(
                    """
                    INSERT OR IGNORE INTO contractor_counties (contractor_id, county_id)
                    SELECT ?, id FROM counties WHERE name = ?
                    """,
                    (contractor_id, county),
                )
            saved += 1
    return saved


def log_upload(conn, *, file_name, size, modified, loaded, skipped, status, message):
    with conn:
        conn.execute(
            """
            INSERT INTO upload_log
                (file_name, file_size_bytes, file_modified, records_loaded,
                 records_skipped, status, message)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (file_name, size, modified, loaded, skipped, status, message),
        )

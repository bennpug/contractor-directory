import io

import pytest
from openpyxl import Workbook

from contractors import create_app

HEADER = ["Name", "Website", "Phone", "Address", "Description", "Counties Served", "Category"]


@pytest.fixture
def app(tmp_path):
    return create_app({"DATABASE": str(tmp_path / "test.sqlite"), "SEED_ON_START": False, "TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()


def make_xlsx(rows, header=HEADER, trailing_empty_cols=0) -> bytes:
    wb = Workbook()
    ws = wb.active
    pad = [None] * trailing_empty_cols
    ws.append(list(header) + pad)
    for r in rows:
        ws.append(list(r) + pad)
    if trailing_empty_cols:  # force Excel to record the empty columns
        ws.cell(row=1, column=len(header) + trailing_empty_cols).value = ""
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


SAMPLE = [
    ["Harbor Roofing", "harborroofing.example", "(631) 555-0101", "1 Main St, Commack, NY",
     "Roof replacement and gutters", "Suffolk, Nassau", "Roofing"],
    ["Empire Electric", "empireelectric.example", "(718) 555-0102", "2 Broadway, Astoria, NY",
     "Panel upgrades and EV chargers", "Queens", "Electrical"],
    ["Summit Kitchens", "summitkitchens.example", "(914) 555-0103", "3 Central Ave, Yonkers, NY",
     "Custom cabinetry", "Westchester, Rockland", "Kitchen Remodeling"],
]


def upload(client, data: bytes, name="contractors.xlsx"):
    return client.post(
        "/upload",
        data={"file": (io.BytesIO(data), name), "lastModified": "1764633600000"},
        content_type="multipart/form-data",
    )

import pytest

from contractors import importer
from tests.conftest import HEADER, SAMPLE, make_xlsx


def test_parses_xlsx_rows_and_splits_counties():
    records, result = importer.parse(make_xlsx(SAMPLE), "c.xlsx")
    assert len(records) == 3
    assert result.skipped == 0
    assert records[0]["counties"] == ["Nassau", "Suffolk"]


def test_ignores_trailing_empty_columns():
    # The bug from code review: copying a whole sheet brings invisible empty columns.
    records, _ = importer.parse(make_xlsx(SAMPLE, trailing_empty_cols=5), "c.xlsx")
    assert len(records) == 3


def test_header_columns_can_be_in_any_order_and_case():
    header = [h.upper() for h in reversed(HEADER)]
    rows = [list(reversed(r)) for r in SAMPLE]
    records, _ = importer.parse(make_xlsx(rows, header=header), "c.xlsx")
    assert records[1]["name"] == "Empire Electric"


def test_csv_is_supported():
    lines = [",".join(HEADER)] + [",".join(f'"{c}"' for c in r) for r in SAMPLE]
    records, _ = importer.parse("\n".join(lines).encode(), "c.csv")
    assert len(records) == 3


def test_rows_missing_required_fields_are_skipped():
    rows = SAMPLE + [["", "x.example", "", "", "", "", "Roofing"]]
    records, result = importer.parse(make_xlsx(rows), "c.xlsx")
    assert len(records) == 3
    assert result.skipped == 1
    assert "missing name" in result.errors[0]


def test_missing_column_is_incompatible():
    with pytest.raises(importer.IncompatibleFileError, match="incompatible file format"):
        importer.parse(make_xlsx(SAMPLE, header=HEADER[:-1]), "c.xlsx")


@pytest.mark.parametrize("name, data", [("notes.txt", b"hello"), ("broken.xlsx", b"not a zip")])
def test_wrong_file_type_is_incompatible(name, data):
    with pytest.raises(importer.IncompatibleFileError):
        importer.parse(data, name)

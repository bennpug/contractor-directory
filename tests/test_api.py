from tests.conftest import SAMPLE, make_xlsx, upload


def test_upload_loads_rows_and_logs_it(client):
    res = upload(client, make_xlsx(SAMPLE))
    assert res.status_code == 200
    assert res.get_json()["loaded"] == 3

    log = client.get("/api/uploads").get_json()
    assert log[0]["status"] == "success"
    assert log[0]["records_loaded"] == 3
    assert log[0]["file_name"] == "contractors.xlsx"
    assert log[0]["file_size_bytes"] > 0
    assert log[0]["file_modified"].startswith("2025-12-02")


def test_bad_upload_is_rejected_and_logged(client):
    res = upload(client, b"not a spreadsheet", name="notes.txt")
    assert res.status_code == 400
    assert "incompatible file format" in res.get_json()["message"]
    log = client.get("/api/uploads").get_json()
    assert log[0]["status"] == "error"
    assert client.get("/api/contractors").get_json()["recordsTotal"] == 0


def test_reupload_updates_instead_of_duplicating(client):
    upload(client, make_xlsx(SAMPLE))
    changed = [r[:] for r in SAMPLE]
    changed[0][4] = "Now also skylights"
    upload(client, make_xlsx(changed))
    body = client.get("/api/contractors?search[value]=skylights").get_json()
    assert body["recordsTotal"] == 3
    assert body["recordsFiltered"] == 1


def test_filter_by_category_and_county(client):
    upload(client, make_xlsx(SAMPLE))
    by_cat = client.get("/api/contractors?category=Electrical").get_json()
    assert [r["name"] for r in by_cat["data"]] == ["Empire Electric"]

    by_county = client.get("/api/contractors?county=Rockland").get_json()
    assert [r["name"] for r in by_county["data"]] == ["Summit Kitchens"]


def test_sorting_and_paging(client):
    upload(client, make_xlsx(SAMPLE))
    desc = client.get("/api/contractors?order[0][column]=0&order[0][dir]=desc").get_json()
    assert [r["name"] for r in desc["data"]] == ["Summit Kitchens", "Harbor Roofing", "Empire Electric"]

    page2 = client.get("/api/contractors?start=1&length=1").get_json()
    assert len(page2["data"]) == 1
    assert page2["data"][0]["name"] == "Harbor Roofing"


def test_sql_injection_in_search_is_harmless(client):
    upload(client, make_xlsx(SAMPLE))
    body = client.get("/api/contractors?search[value]=' OR 1=1 --").get_json()
    assert body["recordsFiltered"] == 0
    assert client.get("/api/contractors").get_json()["recordsTotal"] == 3


def test_dropdown_lists_are_distinct_with_counts(client):
    upload(client, make_xlsx(SAMPLE))
    counties = client.get("/api/counties").get_json()
    assert [c["name"] for c in counties] == ["Nassau", "Queens", "Rockland", "Suffolk", "Westchester"]
    categories = client.get("/api/categories").get_json()
    assert {c["name"]: c["count"] for c in categories}["Roofing"] == 1


def test_home_page_renders(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Contractor Directory" in res.data

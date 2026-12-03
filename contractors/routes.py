"""Web page and JSON API."""
from datetime import datetime, timezone

from flask import Blueprint, jsonify, render_template, request

from . import importer
from .db import get_db

bp = Blueprint("contractors", __name__)

# DataTables column index -> SQL column. Whitelisted so user input never reaches SQL text.
SORTABLE = {
    0: "c.name",
    1: "c.website",
    2: "c.phone",
    3: "c.address",
    4: "c.description",
    5: "counties",
    6: "c.category",
}


@bp.get("/")
def index():
    return render_template("index.html")


def _int_arg(name: str, default: int, low: int, high: int) -> int:
    try:
        value = int(request.args.get(name, default))
    except (TypeError, ValueError):
        return default
    return max(low, min(high, value))


@bp.get("/api/contractors")
def list_contractors():
    """Server-side endpoint for DataTables: paging, sorting and filtering run in SQL."""
    db = get_db()
    draw = _int_arg("draw", 0, 0, 10**9)
    start = _int_arg("start", 0, 0, 10**9)
    length = _int_arg("length", 25, 1, 100)
    order_col = SORTABLE.get(_int_arg("order[0][column]", 0, 0, 6), "c.name")
    order_dir = "DESC" if request.args.get("order[0][dir]") == "desc" else "ASC"
    search = request.args.get("search[value]", "").strip()
    category = request.args.get("category", "").strip()
    county = request.args.get("county", "").strip()

    where, params = [], []
    if search:
        where.append("(c.name LIKE ? OR c.description LIKE ?)")
        params += [f"%{search}%", f"%{search}%"]
    if category:
        where.append("c.category = ?")
        params.append(category)
    if county:
        where.append(
            """c.id IN (SELECT cc.contractor_id FROM contractor_counties cc
                        JOIN counties k ON k.id = cc.county_id WHERE k.name = ?)"""
        )
        params.append(county)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    total = db.execute("SELECT COUNT(*) FROM contractors").fetchone()[0]
    filtered = db.execute(
        f"SELECT COUNT(*) FROM contractors c {where_sql}", params
    ).fetchone()[0]

    rows = db.execute(
        f"""
        SELECT c.id, c.name, c.website, c.phone, c.address, c.description, c.category,
               COALESCE((SELECT GROUP_CONCAT(name, ', ') FROM (
                   SELECT k.name FROM contractor_counties cc
                   JOIN counties k ON k.id = cc.county_id
                   WHERE cc.contractor_id = c.id ORDER BY k.name)), '') AS counties
        FROM contractors c
        {where_sql}
        ORDER BY {order_col} {order_dir}, c.id
        LIMIT ? OFFSET ?
        """,
        params + [length, start],
    ).fetchall()

    return jsonify(
        draw=draw,
        recordsTotal=total,
        recordsFiltered=filtered,
        data=[dict(r) for r in rows],
    )


@bp.get("/api/categories")
def categories():
    rows = get_db().execute(
        "SELECT category, COUNT(*) AS n FROM contractors GROUP BY category ORDER BY category"
    ).fetchall()
    return jsonify([{"name": r["category"], "count": r["n"]} for r in rows])


@bp.get("/api/counties")
def counties():
    rows = get_db().execute(
        """
        SELECT k.name, COUNT(cc.contractor_id) AS n
        FROM counties k JOIN contractor_counties cc ON cc.county_id = k.id
        GROUP BY k.id ORDER BY k.name
        """
    ).fetchall()
    return jsonify([{"name": r["name"], "count": r["n"]} for r in rows])


@bp.get("/api/uploads")
def uploads():
    rows = get_db().execute(
        "SELECT * FROM upload_log ORDER BY id DESC LIMIT 20"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.post("/upload")
def upload():
    db = get_db()
    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify(status="error", message="No file selected."), 400

    data = file.read()
    modified = None
    ms = request.form.get("lastModified", "")
    if ms.isdigit():  # the browser sends the file's modification time in ms
        modified = datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).isoformat(
            timespec="seconds"
        )

    log = dict(file_name=file.filename, size=len(data), modified=modified)
    try:
        records, result = importer.parse(data, file.filename)
        loaded = importer.save(db, records)
    except importer.IncompatibleFileError as exc:
        importer.log_upload(
            db, **log, loaded=0, skipped=0, status="error", message=str(exc)
        )
        return jsonify(status="error", message=str(exc)), 400

    message = f"Loaded {loaded} record(s)."
    if result.skipped:
        message += f" Skipped {result.skipped}: " + "; ".join(result.errors[:5])
    importer.log_upload(
        db, **log, loaded=loaded, skipped=result.skipped, status="success", message=message
    )
    return jsonify(status="success", loaded=loaded, skipped=result.skipped, message=message)

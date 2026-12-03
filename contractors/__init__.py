"""Contractor Directory: a Flask + SQLite app for browsing home-renovation contractors."""
import os
from pathlib import Path

from flask import Flask

from . import db


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE=os.environ.get(
            "DATABASE_PATH", str(Path(app.instance_path) / "contractors.sqlite")
        ),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,  # 5 MB upload limit
        SEED_FILE=str(Path(__file__).resolve().parent.parent / "data" / "sample_contractors.xlsx"),
        SEED_ON_START=True,
    )
    if test_config:
        app.config.update(test_config)

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    with db.connect(app.config["DATABASE"]) as conn:
        db.init_db(conn)
        if app.config["SEED_ON_START"]:
            _seed_if_empty(conn, app.config["SEED_FILE"])

    app.teardown_appcontext(db.close_db)

    from .routes import bp

    app.register_blueprint(bp)
    return app


def _seed_if_empty(conn, seed_file: str) -> None:
    """Load the sample spreadsheet on first run so the demo is never empty."""
    from . import importer

    if conn.execute("SELECT COUNT(*) FROM contractors").fetchone()[0]:
        return
    path = Path(seed_file)
    if not path.exists():
        return
    records, _ = importer.parse(path.read_bytes(), path.name)
    importer.save(conn, records)

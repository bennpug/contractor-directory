-- Contractor Directory schema (SQLite)

CREATE TABLE IF NOT EXISTS contractors (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    website     TEXT,
    phone       TEXT,
    address     TEXT,
    description TEXT,
    category    TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (name, phone)
);

-- Counties are stored once and linked to contractors (many-to-many),
-- so "which contractors serve Suffolk?" is an indexed join instead of a text search.
CREATE TABLE IF NOT EXISTS counties (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS contractor_counties (
    contractor_id INTEGER NOT NULL REFERENCES contractors(id) ON DELETE CASCADE,
    county_id     INTEGER NOT NULL REFERENCES counties(id)    ON DELETE CASCADE,
    PRIMARY KEY (contractor_id, county_id)
);

-- One row per upload attempt, successful or not.
CREATE TABLE IF NOT EXISTS upload_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name       TEXT    NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    file_modified   TEXT,
    records_loaded  INTEGER NOT NULL DEFAULT 0,
    records_skipped INTEGER NOT NULL DEFAULT 0,
    status          TEXT    NOT NULL CHECK (status IN ('success', 'error')),
    message         TEXT,
    uploaded_at     TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_contractors_category ON contractors(category);
CREATE INDEX IF NOT EXISTS idx_contractors_name     ON contractors(name);
CREATE INDEX IF NOT EXISTS idx_cc_county            ON contractor_counties(county_id);

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from .models import Detection


SCHEMA = """
CREATE TABLE IF NOT EXISTS detections (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    slug              TEXT UNIQUE NOT NULL,
    technique_id      TEXT NOT NULL,
    tactic            TEXT,
    status            TEXT NOT NULL DEFAULT 'idea',
    hypothesis        TEXT,
    data_source       TEXT,
    threat_context    TEXT,
    sigma_rule_path   TEXT,
    test_data_path    TEXT,
    last_spl          TEXT,
    validation_status TEXT,
    critique_output   TEXT,
    notes             TEXT,
    created_at        TEXT NOT NULL,
    updated_at        TEXT NOT NULL
);
"""

_COLUMNS = (
    "id", "slug", "technique_id", "tactic", "status",
    "hypothesis", "data_source", "threat_context",
    "sigma_rule_path", "test_data_path",
    "last_spl", "validation_status", "critique_output", "notes",
    "created_at", "updated_at",
)


def _row_to_detection(row: sqlite3.Row) -> Detection:
    d = dict(row)
    return Detection(**d)


@contextmanager
def _conn(db_path: Path) -> Generator[sqlite3.Connection, None, None]:
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db(db_path: Path) -> None:
    with _conn(db_path) as con:
        con.executescript(SCHEMA)


def insert(db_path: Path, d: Detection) -> Detection:
    sql = """
        INSERT INTO detections
            (slug, technique_id, tactic, status, hypothesis, data_source,
             threat_context, sigma_rule_path, test_data_path,
             last_spl, validation_status, critique_output, notes,
             created_at, updated_at)
        VALUES
            (:slug, :technique_id, :tactic, :status, :hypothesis, :data_source,
             :threat_context, :sigma_rule_path, :test_data_path,
             :last_spl, :validation_status, :critique_output, :notes,
             :created_at, :updated_at)
    """
    with _conn(db_path) as con:
        cur = con.execute(sql, {k: getattr(d, k) for k in _COLUMNS if k != "id"})
        d.id = cur.lastrowid
    return d


def get(db_path: Path, slug: str) -> Optional[Detection]:
    with _conn(db_path) as con:
        row = con.execute("SELECT * FROM detections WHERE slug = ?", (slug,)).fetchone()
    return _row_to_detection(row) if row else None


def list_all(db_path: Path, status: Optional[str] = None) -> list[Detection]:
    with _conn(db_path) as con:
        if status:
            rows = con.execute(
                "SELECT * FROM detections WHERE status = ? ORDER BY updated_at DESC", (status,)
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM detections ORDER BY status, updated_at DESC"
            ).fetchall()
    return [_row_to_detection(r) for r in rows]


def update(db_path: Path, d: Detection) -> None:
    d.touch()
    sql = """
        UPDATE detections SET
            technique_id = :technique_id, tactic = :tactic, status = :status,
            hypothesis = :hypothesis, data_source = :data_source,
            threat_context = :threat_context, sigma_rule_path = :sigma_rule_path,
            test_data_path = :test_data_path, last_spl = :last_spl,
            validation_status = :validation_status, critique_output = :critique_output,
            notes = :notes, updated_at = :updated_at
        WHERE slug = :slug
    """
    with _conn(db_path) as con:
        con.execute(sql, {k: getattr(d, k) for k in _COLUMNS if k != "id"})

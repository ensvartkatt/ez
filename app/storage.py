from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from typing import Any, Iterable


SCHEMA = """
CREATE TABLE IF NOT EXISTS delta_state (
    endpoint TEXT PRIMARY KEY,
    delta_link TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS aggregates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    window_start TEXT NOT NULL,
    window_end TEXT NOT NULL,
    summary_json TEXT NOT NULL,
    notable_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_outputs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aggregate_id INTEGER NOT NULL,
    output_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(aggregate_id) REFERENCES aggregates(id)
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aggregate_id INTEGER NOT NULL,
    payload_json TEXT NOT NULL,
    sent_at TEXT NOT NULL,
    FOREIGN KEY(aggregate_id) REFERENCES aggregates(id)
);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def db_cursor(db_path: str) -> Iterable[sqlite3.Cursor]:
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        yield cursor
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: str) -> None:
    with db_cursor(db_path) as cursor:
        cursor.executescript(SCHEMA)


def get_delta_link(db_path: str, endpoint: str) -> str | None:
    with db_cursor(db_path) as cursor:
        row = cursor.execute(
            "SELECT delta_link FROM delta_state WHERE endpoint = ?",
            (endpoint,),
        ).fetchone()
        return row["delta_link"] if row else None


def set_delta_link(db_path: str, endpoint: str, delta_link: str | None) -> None:
    with db_cursor(db_path) as cursor:
        cursor.execute(
            "INSERT INTO delta_state(endpoint, delta_link, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(endpoint) DO UPDATE SET delta_link = excluded.delta_link, updated_at = excluded.updated_at",
            (endpoint, delta_link, utc_now()),
        )


def insert_aggregate(
    db_path: str, window_start: str, window_end: str, summary: dict[str, Any], notable: list[str]
) -> int:
    with db_cursor(db_path) as cursor:
        cursor.execute(
            "INSERT INTO aggregates(window_start, window_end, summary_json, notable_json, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (window_start, window_end, json.dumps(summary), json.dumps(notable), utc_now()),
        )
        return int(cursor.lastrowid)


def insert_ai_output(db_path: str, aggregate_id: int, output: dict[str, Any]) -> None:
    with db_cursor(db_path) as cursor:
        cursor.execute(
            "INSERT INTO ai_outputs(aggregate_id, output_json, created_at) VALUES (?, ?, ?)",
            (aggregate_id, json.dumps(output), utc_now()),
        )


def insert_alert(db_path: str, aggregate_id: int, payload: dict[str, Any]) -> None:
    with db_cursor(db_path) as cursor:
        cursor.execute(
            "INSERT INTO alerts(aggregate_id, payload_json, sent_at) VALUES (?, ?, ?)",
            (aggregate_id, json.dumps(payload), utc_now()),
        )


def latest_aggregate(db_path: str) -> dict[str, Any] | None:
    with db_cursor(db_path) as cursor:
        row = cursor.execute(
            "SELECT * FROM aggregates ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "window_start": row["window_start"],
            "window_end": row["window_end"],
            "summary": json.loads(row["summary_json"]),
            "notable": json.loads(row["notable_json"]),
        }


def latest_ai_output(db_path: str) -> dict[str, Any] | None:
    with db_cursor(db_path) as cursor:
        row = cursor.execute(
            "SELECT output_json FROM ai_outputs ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        return json.loads(row["output_json"]) if row else None


def latest_alert(db_path: str) -> dict[str, Any] | None:
    with db_cursor(db_path) as cursor:
        row = cursor.execute(
            "SELECT payload_json, sent_at FROM alerts ORDER BY sent_at DESC LIMIT 1"
        ).fetchone()
        if not row:
            return None
        payload = json.loads(row["payload_json"])
        payload["sent_at"] = row["sent_at"]
        return payload


def alerts_within(db_path: str, since: datetime) -> list[dict[str, Any]]:
    with db_cursor(db_path) as cursor:
        rows = cursor.execute(
            "SELECT payload_json, sent_at FROM alerts WHERE sent_at >= ? ORDER BY sent_at DESC",
            (since.astimezone(timezone.utc).isoformat(),),
        ).fetchall()
        results = []
        for row in rows:
            payload = json.loads(row["payload_json"])
            payload["sent_at"] = row["sent_at"]
            results.append(payload)
        return results


def aggregates_last_24h(db_path: str) -> list[dict[str, Any]]:
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    with db_cursor(db_path) as cursor:
        rows = cursor.execute(
            "SELECT window_start, window_end, summary_json, notable_json, created_at "
            "FROM aggregates WHERE created_at >= ? ORDER BY created_at ASC",
            (since.isoformat(),),
        ).fetchall()
        return [
            {
                "window_start": row["window_start"],
                "window_end": row["window_end"],
                "summary": json.loads(row["summary_json"]),
                "notable": json.loads(row["notable_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

"""SQLite persistence for experiments."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from src.config import get_settings


CREATE_EXPERIMENTS = """
CREATE TABLE IF NOT EXISTS experiments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    model TEXT,
    runtime TEXT DEFAULT 'ollama',
    dataset TEXT,
    subset TEXT,
    system_prompt TEXT,
    user_prompt TEXT,
    temperature REAL,
    max_tokens INTEGER,
    raw_response TEXT,
    eval_scores TEXT,
    perf_metrics TEXT,
    warnings TEXT,
    errors TEXT,
    tags TEXT
);
"""


def _get_conn(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = db_path or get_settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    """Create tables if they don't exist."""
    with _get_conn(db_path) as conn:
        conn.execute(CREATE_EXPERIMENTS)
        conn.commit()


def save_experiment(
    name: str,
    model: str,
    runtime: str = "ollama",
    dataset: Optional[str] = None,
    subset: Optional[str] = None,
    system_prompt: str = "",
    user_prompt: str = "",
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    raw_response: str = "",
    eval_scores: Optional[dict] = None,
    perf_metrics: Optional[dict] = None,
    warnings: Optional[list[str]] = None,
    errors: Optional[list[str]] = None,
    tags: Optional[list[str]] = None,
    db_path: Optional[Path] = None,
) -> int:
    """Insert a new experiment row. Returns the new row id."""
    with _get_conn(db_path) as conn:
        conn.execute(CREATE_EXPERIMENTS)
        cur = conn.execute(
            """INSERT INTO experiments
               (name, created_at, model, runtime, dataset, subset,
                system_prompt, user_prompt, temperature, max_tokens,
                raw_response, eval_scores, perf_metrics, warnings, errors, tags)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                name,
                datetime.now(timezone.utc).isoformat(),
                model,
                runtime,
                dataset,
                subset,
                system_prompt,
                user_prompt,
                temperature,
                max_tokens,
                raw_response,
                json.dumps(eval_scores or {}),
                json.dumps(perf_metrics or {}),
                json.dumps(warnings or []),
                json.dumps(errors or []),
                json.dumps(tags or []),
            ),
        )
        conn.commit()
        return cur.lastrowid  # type: ignore[return-value]


def list_experiments(db_path: Optional[Path] = None) -> list[dict]:
    """Return all experiments as list of dicts, newest first."""
    try:
        with _get_conn(db_path) as conn:
            conn.execute(CREATE_EXPERIMENTS)
            rows = conn.execute(
                "SELECT * FROM experiments ORDER BY created_at DESC"
            ).fetchall()
            result = []
            for row in rows:
                d = dict(row)
                for k in ("eval_scores", "perf_metrics", "warnings", "errors", "tags"):
                    try:
                        d[k] = json.loads(d[k]) if d[k] else {}
                    except (json.JSONDecodeError, TypeError):
                        pass
                result.append(d)
            return result
    except Exception:
        return []


def get_experiment(exp_id: int, db_path: Optional[Path] = None) -> Optional[dict]:
    try:
        with _get_conn(db_path) as conn:
            row = conn.execute(
                "SELECT * FROM experiments WHERE id=?", (exp_id,)
            ).fetchone()
            if row is None:
                return None
            d = dict(row)
            for k in ("eval_scores", "perf_metrics", "warnings", "errors", "tags"):
                try:
                    d[k] = json.loads(d[k]) if d[k] else {}
                except (json.JSONDecodeError, TypeError):
                    pass
            return d
    except Exception:
        return None

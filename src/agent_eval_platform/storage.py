"""评测结果存储：MVP 默认 SQLite，PostgreSQL 表结构见 db/postgres_schema.sql。

存储接口与实现分离，后续接 PostgreSQL 时实现同一协议即可，
不强制依赖 PG 才能跑评测。
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Protocol


class ReportStorage(Protocol):
    def save(self, report: dict[str, Any]) -> int: ...
    def latest_baseline(self, caseset_version: str,
                        target: str) -> dict[str, Any] | None: ...


class SqliteStorage:
    def __init__(self, db_path: str | Path = "reports/eval.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS eval_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                caseset_version TEXT NOT NULL,
                target TEXT NOT NULL,
                mode TEXT NOT NULL,
                dimensions TEXT NOT NULL,
                report TEXT NOT NULL,
                is_baseline INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )""")
        self._conn.commit()

    def save(self, report: dict[str, Any], is_baseline: bool = False) -> int:
        if is_baseline:
            self._conn.execute(
                "UPDATE eval_runs SET is_baseline=0 "
                "WHERE caseset_version=? AND target=?",
                (report["caseset_version"], report["target"]))
        cursor = self._conn.execute(
            "INSERT INTO eval_runs (caseset_version, target, mode, dimensions, "
            "report, is_baseline, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (report["caseset_version"], report["target"], report["mode"],
             json.dumps(report["dimensions"]), json.dumps(report, ensure_ascii=False),
             int(is_baseline), report["generated_at"]))
        self._conn.commit()
        return int(cursor.lastrowid)

    def latest_baseline(self, caseset_version: str,
                        target: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT report FROM eval_runs WHERE caseset_version=? AND target=? "
            "AND is_baseline=1 ORDER BY id DESC LIMIT 1",
            (caseset_version, target)).fetchone()
        return json.loads(row[0]) if row else None

    def close(self) -> None:
        self._conn.close()

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from backend.data_contracts import SAFE_ID_PATTERN, SHA256_PATTERN

DEFAULT_DB_PATH = Path("data/db/mycelium_vintages.db")
DEFAULT_SOURCES_REGISTRY = Path("data/registry/sources.v1.json")


class VintageStore:
    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH):
        self.db_path = Path(db_path) if isinstance(db_path, str) else db_path
        self._is_memory = str(self.db_path) == ":memory:"
        self._memory_conn: sqlite3.Connection | None = None
        if not self._is_memory:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _get_connection(self) -> tuple[sqlite3.Connection, bool]:
        if self._is_memory:
            if self._memory_conn is None:
                self._memory_conn = sqlite3.connect(":memory:")
                self._memory_conn.row_factory = sqlite3.Row
            return self._memory_conn, False
        else:
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row
            return conn, True

    def close(self) -> None:
        if self._memory_conn is not None:
            self._memory_conn.close()
            self._memory_conn = None

    def _init_schema(self) -> None:
        conn, is_owned = self._get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS macro_series (
                        series_id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        provider TEXT NOT NULL,
                        native_unit TEXT NOT NULL,
                        frequency TEXT NOT NULL,
                        max_age_days INTEGER NOT NULL,
                        registered_at TEXT NOT NULL
                    );
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS raw_snapshots (
                        payload_hash TEXT PRIMARY KEY,
                        series_id TEXT NOT NULL,
                        provider TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        retrieved_at TEXT NOT NULL,
                        FOREIGN KEY(series_id) REFERENCES macro_series(series_id)
                    );
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS macro_observations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        series_id TEXT NOT NULL,
                        observation_date TEXT NOT NULL,
                        vintage_date TEXT NOT NULL,
                        value REAL NOT NULL,
                        raw_snapshot_hash TEXT NOT NULL,
                        FOREIGN KEY(series_id) REFERENCES macro_series(series_id),
                        FOREIGN KEY(raw_snapshot_hash) REFERENCES raw_snapshots(payload_hash),
                        UNIQUE(series_id, observation_date, vintage_date)
                    );
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS ingestion_manifests (
                        manifest_id TEXT PRIMARY KEY,
                        series_id TEXT NOT NULL,
                        raw_payload_hash TEXT NOT NULL,
                        event_hash TEXT NOT NULL,
                        causal_trace_hash TEXT NOT NULL,
                        ingested_at TEXT NOT NULL,
                        FOREIGN KEY(series_id) REFERENCES macro_series(series_id),
                        FOREIGN KEY(raw_payload_hash) REFERENCES raw_snapshots(payload_hash)
                    );
                """)
        finally:
            if is_owned:
                conn.close()

    def seed_from_registry(self, registry_path: Path = DEFAULT_SOURCES_REGISTRY) -> int:
        if not registry_path.exists():
            return 0
        with open(registry_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        registered_count = 0
        now_iso = datetime.now(timezone.utc).isoformat()
        conn, is_owned = self._get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                for source in data.get("sources", []):
                    series_id = source["series_id"]
                    title = source.get("title", series_id)
                    provider = source["provider"]
                    native_unit = source.get("native_unit", "index")
                    frequency = source.get("native_frequency", "M")
                    max_age_days = source.get("freshness_policy", {}).get("max_age_days", 30)

                    cursor.execute("""
                        INSERT OR REPLACE INTO macro_series
                        (series_id, title, provider, native_unit, frequency, max_age_days, registered_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (series_id, title, provider, native_unit, frequency, max_age_days, now_iso))
                    registered_count += 1
        finally:
            if is_owned:
                conn.close()

        return registered_count

    def save_raw_snapshot(
        self,
        series_id: str,
        provider: str,
        payload_json: str,
        payload_hash: str,
        retrieved_at: str | None = None,
    ) -> None:
        if not SAFE_ID_PATTERN.fullmatch(series_id):
            raise ValueError(f"Invalid series_id: {series_id}")
        if not SHA256_PATTERN.fullmatch(payload_hash):
            raise ValueError(f"Invalid SHA-256 payload_hash: {payload_hash}")

        retrieved_at = retrieved_at or datetime.now(timezone.utc).isoformat()
        conn, is_owned = self._get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR IGNORE INTO raw_snapshots
                    (payload_hash, series_id, provider, payload_json, retrieved_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (payload_hash, series_id, provider, payload_json, retrieved_at))
        finally:
            if is_owned:
                conn.close()

    def save_observations(
        self,
        series_id: str,
        observations: list[dict[str, Any]],
        raw_snapshot_hash: str,
        vintage_date: str | None = None,
    ) -> int:
        if not SAFE_ID_PATTERN.fullmatch(series_id):
            raise ValueError(f"Invalid series_id: {series_id}")
        if not SHA256_PATTERN.fullmatch(raw_snapshot_hash):
            raise ValueError(f"Invalid SHA-256 raw_snapshot_hash: {raw_snapshot_hash}")

        vintage_date = vintage_date or date.today().isoformat()
        inserted = 0
        conn, is_owned = self._get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                for obs in observations:
                    obs_date = str(obs["date"])
                    val = float(obs["value"])
                    cursor.execute("""
                        INSERT OR REPLACE INTO macro_observations
                        (series_id, observation_date, vintage_date, value, raw_snapshot_hash)
                        VALUES (?, ?, ?, ?, ?)
                    """, (series_id, obs_date, vintage_date, val, raw_snapshot_hash))
                    inserted += 1
        finally:
            if is_owned:
                conn.close()

        return inserted

    def save_manifest(
        self,
        manifest_id: str,
        series_id: str,
        raw_payload_hash: str,
        event_hash: str,
        causal_trace_hash: str,
        ingested_at: str | None = None,
    ) -> None:
        ingested_at = ingested_at or datetime.now(timezone.utc).isoformat()
        conn, is_owned = self._get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO ingestion_manifests
                    (manifest_id, series_id, raw_payload_hash, event_hash, causal_trace_hash, ingested_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (manifest_id, series_id, raw_payload_hash, event_hash, causal_trace_hash, ingested_at))
        finally:
            if is_owned:
                conn.close()

    def get_series_observations(
        self, series_id: str, as_of_date: str | None = None
    ) -> list[dict[str, Any]]:
        conn, is_owned = self._get_connection()
        try:
            cursor = conn.cursor()
            if as_of_date:
                cursor.execute("""
                    SELECT series_id, observation_date, vintage_date, value, raw_snapshot_hash
                    FROM macro_observations o1
                    WHERE series_id = ?
                      AND vintage_date <= ?
                      AND vintage_date = (
                          SELECT MAX(vintage_date)
                          FROM macro_observations o2
                          WHERE o2.series_id = o1.series_id
                            AND o2.observation_date = o1.observation_date
                            AND o2.vintage_date <= ?
                      )
                    ORDER BY observation_date ASC
                """, (series_id, as_of_date, as_of_date))
            else:
                cursor.execute("""
                    SELECT series_id, observation_date, vintage_date, value, raw_snapshot_hash
                    FROM macro_observations o1
                    WHERE series_id = ?
                      AND vintage_date = (
                          SELECT MAX(vintage_date)
                          FROM macro_observations o2
                          WHERE o2.series_id = o1.series_id
                            AND o2.observation_date = o1.observation_date
                      )
                    ORDER BY observation_date ASC
                """, (series_id,))

            rows = cursor.fetchall()
            return [
                {
                    "series_id": row["series_id"],
                    "observation_date": row["observation_date"],
                    "vintage_date": row["vintage_date"],
                    "value": row["value"],
                    "raw_snapshot_hash": row["raw_snapshot_hash"],
                }
                for row in rows
            ]
        finally:
            if is_owned:
                conn.close()

    def get_series_vintages_summary(self, series_id: str) -> dict[str, Any]:
        conn, is_owned = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_records,
                    COUNT(DISTINCT vintage_date) as vintage_count,
                    MIN(vintage_date) as min_vintage,
                    MAX(vintage_date) as max_vintage,
                    MIN(observation_date) as min_obs_date,
                    MAX(observation_date) as max_obs_date
                FROM macro_observations
                WHERE series_id = ?
            """, (series_id,))
            row = cursor.fetchone()
            if not row or row["total_records"] == 0:
                return {
                    "series_id": series_id,
                    "total_records": 0,
                    "vintage_count": 0,
                    "min_vintage": None,
                    "max_vintage": None,
                    "min_obs_date": None,
                    "max_obs_date": None,
                }
            return {
                "series_id": series_id,
                "total_records": row["total_records"],
                "vintage_count": row["vintage_count"],
                "min_vintage": row["min_vintage"],
                "max_vintage": row["max_vintage"],
                "min_obs_date": row["min_obs_date"],
                "max_obs_date": row["max_obs_date"],
            }
        finally:
            if is_owned:
                conn.close()

    def get_all_vintages_summary(self) -> dict[str, Any]:
        conn, is_owned = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT series_id, title, provider FROM macro_series ORDER BY series_id")
            series_rows = cursor.fetchall()
            
            series_summaries = []
            total_observations = 0
            for s in series_rows:
                summary = self.get_series_vintages_summary(s["series_id"])
                summary["title"] = s["title"]
                summary["provider"] = s["provider"]
                series_summaries.append(summary)
                total_observations += summary["total_records"]

            return {
                "series_count": len(series_rows),
                "total_observations": total_observations,
                "series": series_summaries,
            }
        finally:
            if is_owned:
                conn.close()

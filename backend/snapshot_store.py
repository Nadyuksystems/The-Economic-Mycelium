from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .data_contracts import RawSnapshotRecord, SAFE_ID_PATTERN, SHA256_PATTERN


class SnapshotStoreError(RuntimeError):
    pass


class SnapshotIntegrityError(SnapshotStoreError):
    pass


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    ).encode("utf-8")


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


class SnapshotStore:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def write(
        self,
        *,
        source_id: str,
        adapter_version: str,
        retrieved_at: datetime,
        payload: Any,
    ) -> RawSnapshotRecord:
        if not SAFE_ID_PATTERN.fullmatch(source_id):
            raise SnapshotStoreError("source_id contains unsupported characters")
        if not SAFE_ID_PATTERN.fullmatch(adapter_version):
            raise SnapshotStoreError(
                "adapter_version contains unsupported characters"
            )
        if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
            raise SnapshotStoreError("retrieved_at must be timezone-aware")

        try:
            content = canonical_json_bytes(payload)
        except (TypeError, ValueError) as exc:
            raise SnapshotStoreError(f"snapshot payload is not valid JSON: {exc}") from None

        checksum = sha256_bytes(content)
        timestamp = (
            retrieved_at.astimezone(timezone.utc)
            .strftime("%Y%m%dT%H%M%S.%fZ")
        )
        relative_path = Path(source_id) / f"{timestamp}-{checksum}.json"
        target = (self.root / relative_path).resolve()
        if self.root not in target.parents:
            raise SnapshotStoreError("snapshot target escapes the configured root")

        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            existing = target.read_bytes()
            if existing != content:
                raise SnapshotIntegrityError(
                    "existing snapshot path has different content"
                )
        else:
            temp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
            try:
                with temp.open("xb") as handle:
                    handle.write(content)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temp, target)
            except Exception:
                temp.unlink(missing_ok=True)
                raise

        return RawSnapshotRecord(
            source_id=source_id,
            retrieved_at=retrieved_at,
            adapter_version=adapter_version,
            checksum=checksum,
            relative_path=relative_path.as_posix(),
        )

    def read(
        self,
        relative_path: str,
        expected_checksum: str,
    ) -> Any:
        if not SHA256_PATTERN.fullmatch(expected_checksum):
            raise SnapshotIntegrityError("expected checksum is not valid SHA-256 hex")

        target = (self.root / relative_path).resolve()
        if self.root not in target.parents:
            raise SnapshotStoreError("snapshot path escapes the configured root")

        try:
            content = target.read_bytes()
        except OSError as exc:
            raise SnapshotStoreError(f"could not read snapshot: {exc}") from None

        actual_checksum = sha256_bytes(content)
        if actual_checksum != expected_checksum:
            raise SnapshotIntegrityError(
                f"snapshot checksum mismatch: expected {expected_checksum}, "
                f"got {actual_checksum}"
            )

        try:
            return json.loads(content)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise SnapshotIntegrityError(
                "snapshot content is not valid UTF-8 JSON"
            ) from None


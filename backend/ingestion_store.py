from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from .data_contracts import IngestionManifest, LatestGoodRecord
from .snapshot_store import (
    SnapshotIntegrityError,
    SnapshotStoreError,
    canonical_json_bytes,
    sha256_bytes,
)


class IngestionStore:
    """Persist immutable ingestion manifests and one atomic latest-good pointer."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def _resolve(self, relative_path: Path) -> Path:
        target = (self.root / relative_path).resolve()
        if self.root not in target.parents:
            raise SnapshotStoreError("ingestion path escapes the configured root")
        return target

    @staticmethod
    def _write_immutable(target: Path, content: bytes) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if target.read_bytes() != content:
                raise SnapshotIntegrityError(
                    "existing ingestion manifest has different content"
                )
            return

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

    @staticmethod
    def _replace_atomic(target: Path, content: bytes) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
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

    def persist_and_promote(
        self,
        manifest: IngestionManifest,
        *,
        promoted_at: datetime,
    ) -> LatestGoodRecord:
        manifest_content = canonical_json_bytes(manifest.model_dump(mode="json"))
        manifest_checksum = sha256_bytes(manifest_content)
        manifest_relative = (
            Path("ingestion")
            / manifest.source_id
            / (
                f"{manifest.ingestion_id}-"
                f"{manifest.raw_snapshot_checksum[:16]}.json"
            )
        )
        manifest_target = self._resolve(manifest_relative)
        self._write_immutable(manifest_target, manifest_content)

        latest = LatestGoodRecord(
            source_id=manifest.source_id,
            manifest_path=manifest_relative.as_posix(),
            manifest_checksum=manifest_checksum,
            raw_snapshot_checksum=manifest.raw_snapshot_checksum,
            promoted_at=promoted_at,
        )
        latest_content = canonical_json_bytes(latest.model_dump(mode="json"))
        latest_target = self._resolve(
            Path("latest-good") / f"{manifest.source_id}.json"
        )
        self._replace_atomic(latest_target, latest_content)
        return latest

    def load_latest(self, source_id: str) -> LatestGoodRecord | None:
        target = self._resolve(Path("latest-good") / f"{source_id}.json")
        if not target.exists():
            return None
        try:
            return LatestGoodRecord.model_validate_json(
                target.read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            raise SnapshotIntegrityError(
                f"latest-good pointer for '{source_id}' is invalid"
            ) from None

    def load_manifest(self, latest: LatestGoodRecord) -> IngestionManifest:
        target = self._resolve(Path(latest.manifest_path))
        try:
            content = target.read_bytes()
        except OSError as exc:
            raise SnapshotStoreError(
                f"could not read ingestion manifest: {exc}"
            ) from None
        actual_checksum = sha256_bytes(content)
        if actual_checksum != latest.manifest_checksum:
            raise SnapshotIntegrityError(
                "ingestion manifest checksum does not match latest-good pointer"
            )
        try:
            payload = json.loads(content)
            return IngestionManifest.model_validate(payload)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            raise SnapshotIntegrityError(
                "ingestion manifest is not valid UTF-8 contract JSON"
            ) from None

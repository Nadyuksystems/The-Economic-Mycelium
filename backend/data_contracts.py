from __future__ import annotations

import math
import re
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
SAFE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class ValidationIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    severity: Literal["error", "warning", "info"]
    code: str = Field(min_length=1)
    message: str = Field(min_length=1)


class FreshnessPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_age_days: int = Field(ge=0)


class SourceDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    provider: Literal["FRED", "BEA", "BLS"]
    series_id: str
    title: str
    description: str
    native_unit: str
    native_frequency: str
    expected_release_cadence: str
    freshness_policy: FreshnessPolicy
    revision_policy: Literal["preserve_vintages", "latest_only"]
    adapter_id: str
    normalization_rule_id: str
    enabled: bool = True

    @field_validator(
        "source_id",
        "series_id",
        "adapter_id",
        "normalization_rule_id",
    )
    @classmethod
    def validate_safe_identifier(cls, value: str) -> str:
        if not SAFE_ID_PATTERN.fullmatch(value):
            raise ValueError("identifier contains unsupported characters")
        return value


class SourceRegistry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    registry_version: str
    sources: list[SourceDefinition]

    @model_validator(mode="after")
    def validate_unique_sources(self) -> SourceRegistry:
        source_ids = [source.source_id for source in self.sources]
        provider_series = [
            (source.provider, source.series_id) for source in self.sources
        ]
        if len(source_ids) != len(set(source_ids)):
            raise ValueError("source registry contains duplicate source_id values")
        if len(provider_series) != len(set(provider_series)):
            raise ValueError(
                "source registry contains duplicate provider/series_id values"
            )
        return self


class ObservationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    observation_id: str
    source_id: str
    series_id: str
    observation_date: date
    published_at: datetime | None = None
    retrieved_at: datetime
    vintage_date: date | None = None
    value: float
    unit: str
    frequency: str
    seasonal_adjustment: str | None = None
    revision_status: Literal["initial", "revised", "unknown"] = "unknown"
    raw_snapshot_checksum: str
    adapter_version: str
    validation_status: Literal["valid", "warning", "error"]
    validation_issues: list[ValidationIssue] = Field(default_factory=list)

    @field_validator("observation_id", "source_id", "series_id", "adapter_version")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        if not SAFE_ID_PATTERN.fullmatch(value):
            raise ValueError("identifier contains unsupported characters")
        return value

    @field_validator("value")
    @classmethod
    def validate_finite_value(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("observation value must be finite")
        return value

    @field_validator("raw_snapshot_checksum")
    @classmethod
    def validate_checksum(cls, value: str) -> str:
        if not SHA256_PATTERN.fullmatch(value):
            raise ValueError("raw_snapshot_checksum must be lowercase SHA-256 hex")
        return value

    @field_validator("retrieved_at")
    @classmethod
    def validate_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("retrieved_at must be timezone-aware")
        return value

    @model_validator(mode="after")
    def validate_status_matches_issues(self) -> ObservationRecord:
        severities = {issue.severity for issue in self.validation_issues}
        expected_status = (
            "error"
            if "error" in severities
            else "warning"
            if "warning" in severities
            else "valid"
        )
        if self.validation_status != expected_status:
            raise ValueError(
                "validation_status does not match validation_issues severity"
            )
        return self


class RawSnapshotRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    retrieved_at: datetime
    adapter_version: str
    checksum: str
    relative_path: str

    @field_validator("source_id", "adapter_version")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        if not SAFE_ID_PATTERN.fullmatch(value):
            raise ValueError("identifier contains unsupported characters")
        return value

    @field_validator("checksum")
    @classmethod
    def validate_checksum(cls, value: str) -> str:
        if not SHA256_PATTERN.fullmatch(value):
            raise ValueError("checksum must be lowercase SHA-256 hex")
        return value

    @field_validator("retrieved_at")
    @classmethod
    def validate_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("retrieved_at must be timezone-aware")
        return value


class IngestionManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    manifest_version: str = "v1"
    ingestion_id: str
    source_id: str
    registry_version: str
    adapter_version: str
    retrieved_at: datetime
    raw_snapshot_checksum: str
    raw_snapshot_path: str
    observation_ids: list[str]
    event_checksum: str
    causal_trace_checksum: str
    validation_status: Literal["valid", "warning", "error"]
    validation_issues: list[ValidationIssue] = Field(default_factory=list)

    @field_validator(
        "ingestion_id",
        "source_id",
        "registry_version",
        "adapter_version",
    )
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        if not SAFE_ID_PATTERN.fullmatch(value):
            raise ValueError("identifier contains unsupported characters")
        return value

    @field_validator(
        "raw_snapshot_checksum",
        "event_checksum",
        "causal_trace_checksum",
    )
    @classmethod
    def validate_checksum(cls, value: str) -> str:
        if not SHA256_PATTERN.fullmatch(value):
            raise ValueError("checksum must be lowercase SHA-256 hex")
        return value

    @field_validator("retrieved_at")
    @classmethod
    def validate_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("retrieved_at must be timezone-aware")
        return value

    @model_validator(mode="after")
    def validate_status_matches_issues(self) -> IngestionManifest:
        severities = {issue.severity for issue in self.validation_issues}
        expected_status = (
            "error"
            if "error" in severities
            else "warning"
            if "warning" in severities
            else "valid"
        )
        if self.validation_status != expected_status:
            raise ValueError(
                "validation_status does not match validation_issues severity"
            )
        return self


class LatestGoodRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    manifest_path: str
    manifest_checksum: str
    raw_snapshot_checksum: str
    promoted_at: datetime

    @field_validator("source_id")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        if not SAFE_ID_PATTERN.fullmatch(value):
            raise ValueError("identifier contains unsupported characters")
        return value

    @field_validator("manifest_checksum", "raw_snapshot_checksum")
    @classmethod
    def validate_checksum(cls, value: str) -> str:
        if not SHA256_PATTERN.fullmatch(value):
            raise ValueError("checksum must be lowercase SHA-256 hex")
        return value

    @field_validator("promoted_at")
    @classmethod
    def validate_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("promoted_at must be timezone-aware")
        return value

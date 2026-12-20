from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .source_registry import SourceRegistry, load_source_registry


class SeriesFreshnessInfo(BaseModel):
    """Freshness evaluation result for a single registered macro series."""

    model_config = ConfigDict(extra="forbid")

    source_id: str
    provider: str
    series_id: str
    title: str
    latest_observation_date: str | None = None
    age_days: int | None = None
    max_age_days: int
    status: Literal["FRESH", "STALE_WARNING", "EXPIRED_CRITICAL", "UNOBSERVED"]
    expected_release_cadence: str


class RegistryFreshnessReport(BaseModel):
    """Aggregated freshness health report across all enabled source registry series."""

    model_config = ConfigDict(extra="forbid")

    evaluated_at: str
    total_sources: int = Field(ge=0)
    fresh_count: int = Field(ge=0)
    warning_count: int = Field(ge=0)
    critical_count: int = Field(ge=0)
    unobserved_count: int = Field(ge=0)
    overall_health: Literal["healthy", "degraded", "critical"]
    sources: list[SeriesFreshnessInfo]


# Representative observation dates for offline fixture demos / explicit test packs only.
# Default evaluation uses an empty map (all UNOBSERVED) so the UI never fabricates Fresh.
FIXTURE_OBSERVATION_DATES = {
    "FEDFUNDS": "2026-06-01",
    "DCOILWTICO": "2026-06-15",
    "MORTGAGE30US": "2026-06-18",
    "T10Y2Y": "2026-06-20",
    "CPIAUCSL": "2026-06-10",
    "UNRATE": "2026-06-05",
    "BAMLH0A0HYM2": "2026-06-22",
    "GDP": "2026-06-01",
    "PCE": "2026-06-10",
    "PPIACO": "2026-06-12",
    "ECI": "2026-06-15",
    "CES0000000001": "2026-06-05",
}

# Back-compat alias for older imports/tests.
_DEFAULT_FIXTURE_DATES = FIXTURE_OBSERVATION_DATES


def observation_dates_from_vintages(data_root=None) -> dict[str, str]:
    """Return series_id -> max observation date from the local vintage store.

    Series with no stored observations are omitted (treated as UNOBSERVED).
    """
    from pathlib import Path

    from .vintage_store import VintageStore

    root = Path(data_root) if data_root is not None else Path(__file__).resolve().parents[1] / "data"
    store = VintageStore(root / "db" / "mycelium_vintages.db")
    store.seed_from_registry()
    summary = store.get_all_vintages_summary()
    dates: dict[str, str] = {}
    for entry in summary.get("series", []):
        series_id = entry.get("series_id")
        max_obs = entry.get("max_obs_date")
        if series_id and max_obs:
            dates[str(series_id)] = str(max_obs)
    return dates


def evaluate_registry_freshness(
    registry: SourceRegistry | None = None,
    eval_date: datetime | None = None,
    custom_dates: dict[str, str] | None = None,
) -> RegistryFreshnessReport:
    """Evaluate SLA freshness for all enabled sources in the registry.

    When custom_dates is omitted, every series is UNOBSERVED. Callers that want
    fixture or vintage ages must pass them explicitly — never invent Fresh.
    """

    reg = registry or load_source_registry()
    ref_time = eval_date or datetime.now(timezone.utc)
    dates_map = custom_dates if custom_dates is not None else {}

    infos: list[SeriesFreshnessInfo] = []
    fresh = 0
    warning = 0
    critical = 0
    unobserved = 0

    for source in reg.sources:
        if not source.enabled:
            continue

        obs_date_str = dates_map.get(source.series_id)
        max_days = source.freshness_policy.max_age_days

        if not obs_date_str:
            status = "UNOBSERVED"
            age = None
            unobserved += 1
        else:
            try:
                obs_dt = datetime.fromisoformat(obs_date_str).replace(tzinfo=timezone.utc)
                age = max(0, (ref_time - obs_dt).days)
                if age <= max_days:
                    status = "FRESH"
                    fresh += 1
                elif age <= int(max_days * 1.5):
                    status = "STALE_WARNING"
                    warning += 1
                else:
                    status = "EXPIRED_CRITICAL"
                    critical += 1
            except ValueError:
                status = "UNOBSERVED"
                age = None
                unobserved += 1

        infos.append(
            SeriesFreshnessInfo(
                source_id=source.source_id,
                provider=source.provider,
                series_id=source.series_id,
                title=source.title,
                latest_observation_date=obs_date_str,
                age_days=age,
                max_age_days=max_days,
                status=status,
                expected_release_cadence=source.expected_release_cadence,
            )
        )

    if critical > 0 or unobserved > (len(infos) // 2):
        overall = "critical"
    elif warning > 0 or unobserved > 0:
        overall = "degraded"
    else:
        overall = "healthy"

    return RegistryFreshnessReport(
        evaluated_at=ref_time.isoformat(),
        total_sources=len(infos),
        fresh_count=fresh,
        warning_count=warning,
        critical_count=critical,
        unobserved_count=unobserved,
        overall_health=overall,
        sources=infos,
    )

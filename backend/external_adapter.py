from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field

from .contracts import EconomicEvent, EventShock, ScenarioResult, SourceProvenance

UNMAPPED_SIGNAL_NOTICE = "No supported external signal mapping detected for this series_id."

# Deterministic series_id -> shock rule table, same style as SHOCK_RULES in
# event_mapper.py. Each rule scales a signal's value_change into a 0..1 shock
# magnitude via a fixed divisor (the value_change that would produce a full
# 1.0 shock). No live lookup, no inference — table membership only.
SIGNAL_RULES: tuple[dict, ...] = (
    {
        "series_id": "FEDFUNDS",
        "rule_id": "external-signal-fedfunds-v0",
        "node_id": "rates",
        "scale_divisor": 2.0,
        "description": "federal funds policy-rate change",
    },
    {
        "series_id": "DCOILWTICO",
        "rule_id": "external-signal-dcoilwtico-v0",
        "node_id": "energy",
        "scale_divisor": 50.0,
        "description": "WTI crude oil spot price change",
    },
    {
        "series_id": "MORTGAGE30US",
        "rule_id": "external-signal-mortgage30us-v0",
        "node_id": "housing",
        "scale_divisor": 3.0,
        "description": "30-year fixed mortgage rate change",
    },
    {
        "series_id": "T10Y2Y",
        "rule_id": "external-signal-t10y2y-v0",
        "node_id": "credit",
        "scale_divisor": 1.5,
        "description": "10Y-2Y Treasury yield spread change",
    },
    {
        "series_id": "CPIAUCSL",
        "rule_id": "external-signal-cpiaucls-v0",
        "node_id": "inflation",
        "scale_divisor": 5.0,
        "description": "Consumer Price Index change",
    },
    {
        "series_id": "UNRATE",
        "rule_id": "external-signal-unrate-v0",
        "node_id": "labor",
        "scale_divisor": 2.0,
        "description": "unemployment rate change",
    },
    {
        "series_id": "BAMLH0A0HYM2",
        "rule_id": "external-signal-bamlh0a0hym2-v0",
        "node_id": "market_sentiment",
        "scale_divisor": 3.0,
        "description": "high-yield option-adjusted spread change",
    },
    {
        "series_id": "GDP",
        "rule_id": "external-signal-bea-gdp-v0",
        "node_id": "consumer",
        "scale_divisor": 3.0,
        "description": "Real GDP change",
    },
    {
        "series_id": "PCE",
        "rule_id": "external-signal-bea-pce-v0",
        "node_id": "inflation",
        "scale_divisor": 4.0,
        "description": "Personal Consumption Expenditures price change",
    },
    {
        "series_id": "PPIACO",
        "rule_id": "external-signal-bls-ppiaco-v0",
        "node_id": "commodities",
        "scale_divisor": 10.0,
        "description": "Producer Price Index change",
    },
    {
        "series_id": "ECI",
        "rule_id": "external-signal-bls-eci-v0",
        "node_id": "labor",
        "scale_divisor": 2.0,
        "description": "Employment Cost Index change",
    },
    {
        "series_id": "CES0000000001",
        "rule_id": "external-signal-bls-ces-v0",
        "node_id": "labor",
        "scale_divisor": 250.0,
        "description": "nonfarm payroll employment change",
    },
)

_RULE_BY_SERIES_ID = {rule["series_id"]: rule for rule in SIGNAL_RULES}


def get_signal_rule(series_id: str) -> dict | None:
    """Return a copy of the versioned deterministic mapping rule, if any."""

    rule = _RULE_BY_SERIES_ID.get(series_id)
    return dict(rule) if rule is not None else None


class ExternalSignal(BaseModel):
    """A single structured external-style reading. V0 sources these only
    from static local fixture files (e.g. fixtures/sample_external_signals.json)
    — never a network call."""

    model_config = ConfigDict(extra="forbid")

    source: str
    series_id: str
    value_change: float
    unit: str
    as_of_date: str


class SignalNormalizationResult(BaseModel):
    """Deterministic external-signal-to-event mapping result, mirroring
    EventMapping's matched/unmatched shape for the structured-signal case.
    No live data, no external calls, no inference — a fixed rule table only."""

    model_config = ConfigDict(extra="forbid")

    matched: bool
    interpreted_signal: str
    event: EconomicEvent
    normalization_confidence: float = Field(ge=0, le=1)
    unmapped_series_id: str | None = None


class SignalIngestionRequest(BaseModel):
    """Request body for POST /signal/ingest: a single explicit, structured
    ExternalSignal (from a static fixture or a manually entered reading).
    No network I/O — unlike LiveSignalFetchRequest below."""

    model_config = ConfigDict(extra="forbid")

    signal: ExternalSignal


class LiveSignalFetchRequest(BaseModel):
    """Request body for POST /signal/fetch-live: only a series_id. The
    backend resolves the live reading itself via backend/fred_client.py —
    the caller never supplies or sees an API key."""

    model_config = ConfigDict(extra="forbid")

    series_id: str


class SignalIngestionResult(BaseModel):
    """Shared success shape for both /signal/ingest and /signal/fetch-live,
    so the frontend needs only one result renderer regardless of whether the
    signal came from a static fixture or a live fetch."""

    model_config = ConfigDict(extra="forbid")

    normalization: SignalNormalizationResult
    scenario: ScenarioResult


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _signal_provenance(signal: ExternalSignal) -> SourceProvenance:
    return SourceProvenance(
        id=f"external-{signal.source}-{signal.series_id}-{signal.as_of_date}",
        title=f"{signal.source} {signal.series_id} reading",
        source_type="market",
        publisher=signal.source,
        retrieved_at=datetime.fromisoformat(signal.as_of_date).replace(tzinfo=timezone.utc),
        reliability=0.5,
        notes=(
            "External signal reading normalized via the same deterministic "
            "rule table used for static fixtures. Origin (static fixture vs. "
            "live fetch) is tracked by the caller, not this provenance record."
        ),
    )


def _unmapped_result(signal: ExternalSignal) -> SignalNormalizationResult:
    event = EconomicEvent(
        id="external-signal-unmapped-v0",
        label="Unmapped external signal",
        origin="external_signal",
        summary=UNMAPPED_SIGNAL_NOTICE,
        description=(
            f"series_id '{signal.series_id}' from source '{signal.source}' has no "
            "supported normalization rule, so no shock was fabricated."
        ),
        shocks=[],
        confidence=0,
        source_provenance=[_signal_provenance(signal)],
    )
    return SignalNormalizationResult(
        matched=False,
        interpreted_signal=UNMAPPED_SIGNAL_NOTICE,
        event=event,
        normalization_confidence=0,
        unmapped_series_id=signal.series_id,
    )


def normalize_signal(signal: ExternalSignal) -> SignalNormalizationResult:
    """Deterministically normalize a structured ExternalSignal into the
    existing EconomicEvent/EventShock shape. Unmapped series_ids never
    fabricate a shock — they return an explicit unmatched result instead,
    mirroring event_mapper.map_event_text's "unmapped text never fabricates
    a causal trace" rule."""

    rule = _RULE_BY_SERIES_ID.get(signal.series_id)
    if rule is None:
        return _unmapped_result(signal)

    magnitude = _clamp(abs(signal.value_change) / rule["scale_divisor"])
    provenance = _signal_provenance(signal)

    event = EconomicEvent(
        id=f"external-signal-{signal.series_id.lower()}-v0",
        label=f"External signal: {signal.series_id}",
        origin="external_signal",
        summary=(
            f"{signal.source} {signal.series_id} moved {signal.value_change:+g} "
            f"{signal.unit} as of {signal.as_of_date}."
        ),
        description=(
            f"Normalized via the {rule['description']} rule. This module "
            "(external_adapter.py) is a deterministic normalizer only — it "
            "does not fetch data itself; whether the input reading came "
            "from a static fixture or a live source is the caller's concern."
        ),
        shocks=[
            EventShock(
                nodeId=rule["node_id"],
                shock=magnitude,
                delay=0,
                duration=1,
                note=(
                    f"Derived from {signal.source} {signal.series_id} "
                    f"({rule['description']}), value_change={signal.value_change:+g} "
                    f"{signal.unit}."
                ),
            )
        ],
        confidence=0.5,
        source_provenance=[provenance],
    )

    return SignalNormalizationResult(
        matched=True,
        interpreted_signal=(
            f"Mapped {signal.series_id} to node '{rule['node_id']}' "
            f"({rule['description']}) with shock magnitude {magnitude:.2f}."
        ),
        event=event,
        normalization_confidence=0.5,
        unmapped_series_id=None,
    )

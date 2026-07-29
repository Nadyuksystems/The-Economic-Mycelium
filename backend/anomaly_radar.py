from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .contracts import AnomalyRadarReport, MacroAnomalyAlert

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURES_PATH = PROJECT_ROOT / "backend" / "fixtures" / "sample_external_signals.json"

SERIES_BASELINE_STATS: dict[str, dict[str, Any]] = {
    "FEDFUNDS": {"mean": 2.50, "std": 1.20, "unit": "pct_points", "node_id": "rates"},
    "DCOILWTICO": {"mean": 65.0, "std": 12.0, "unit": "USD/barrel", "node_id": "energy"},
    "MORTGAGE30US": {"mean": 5.20, "std": 1.10, "unit": "pct_points", "node_id": "housing"},
    "T10Y2Y": {"mean": 0.40, "std": 0.75, "unit": "pct_points", "node_id": "credit"},
    "CPIAUCSL": {"mean": 3.00, "std": 1.40, "unit": "pct_points", "node_id": "inflation"},
    "UNRATE": {"mean": 4.10, "std": 0.95, "unit": "pct_points", "node_id": "labor"},
    "BAMLH0A0HYM2": {"mean": 4.20, "std": 1.60, "unit": "pct_points", "node_id": "market_sentiment"},
    "GDP": {"mean": 2.10, "std": 1.40, "unit": "pct_points", "node_id": "consumer"},
    "PCE": {"mean": 2.60, "std": 1.10, "unit": "pct_points", "node_id": "inflation"},
    "PPIACO": {"mean": 210.0, "std": 18.0, "unit": "index_points", "node_id": "commodities"},
    "ECI": {"mean": 3.20, "std": 0.75, "unit": "pct_points", "node_id": "labor"},
    "CES0000000001": {"mean": 175.0, "std": 75.0, "unit": "thousands", "node_id": "labor"},
}


def calculate_z_score(value: float, mean: float, std: float) -> float:
    if std <= 0:
        return 0.0
    return _round_2((value - mean) / std)


def scan_anomaly_radar(custom_signals: list[dict[str, Any]] | None = None) -> AnomalyRadarReport:
    signals = custom_signals
    if signals is None and FIXTURES_PATH.exists():
        try:
            signals = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
        except Exception:
            signals = []

    if signals is None:
        signals = []

    alerts: list[MacroAnomalyAlert] = []
    highest_severity = "CALM"

    for sig in signals:
        series_id = sig.get("series_id")
        if not series_id or series_id not in SERIES_BASELINE_STATS:
            continue

        stats = SERIES_BASELINE_STATS[series_id]
        val_change = float(sig.get("value_change", 0.0))
        unit = sig.get("unit", stats["unit"])
        as_of_date = sig.get("as_of_date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))

        # Calculate Z-score relative to historical baseline change magnitude
        z_score = calculate_z_score(abs(val_change), stats["mean"], stats["std"])
        abs_z = abs(z_score)

        anomaly_type: str | None = None
        severity: str | None = None
        summary: str = ""

        if abs_z >= 3.0 or abs(val_change) >= 5.0:
            anomaly_type = "VOLATILITY_SPIKE"
            severity = "CRITICAL"
            summary = f"Critical statistical anomaly in {series_id}: value change {val_change:+.2f} ({unit}) reflects Z-score {z_score:+.2f}."
        elif abs_z >= 2.0 or abs(val_change) >= 2.5:
            anomaly_type = "REGIME_SHIFT" if abs(val_change) >= 3.0 else "VOLATILITY_SPIKE"
            severity = "WARNING"
            summary = f"Elevated volatility in {series_id}: value change {val_change:+.2f} ({unit}) exceeds 2-sigma threshold (Z-score {z_score:+.2f})."
        elif abs_z >= 1.2 or abs(val_change) >= 1.0:
            anomaly_type = "THRESHOLD_BREACH"
            severity = "INFO"
            summary = f"Moderate shift in {series_id}: value change {val_change:+.2f} ({unit}) registered (Z-score {z_score:+.2f})."

        if severity:
            alert = MacroAnomalyAlert(
                alert_id=f"alert-{series_id.lower()}-{len(alerts)+1}",
                series_id=series_id,
                node_id=stats["node_id"],
                anomaly_type=anomaly_type,  # type: ignore[arg-type]
                severity=severity,  # type: ignore[arg-type]
                z_score=z_score,
                value_change=val_change,
                unit=unit,
                detected_at=as_of_date,
                summary=summary,
            )
            alerts.append(alert)

            if severity == "CRITICAL":
                highest_severity = "CRITICAL"
            elif severity == "WARNING" and highest_severity != "CRITICAL":
                highest_severity = "WARNING"
            elif severity == "INFO" and highest_severity not in ("CRITICAL", "WARNING"):
                highest_severity = "INFO"

    contagion_risk = highest_severity in ("WARNING", "CRITICAL")
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    return AnomalyRadarReport(
        timestamp=now_str,
        contagion_risk_flag=contagion_risk,
        monitored_series_count=len(SERIES_BASELINE_STATS),
        highest_severity=highest_severity,  # type: ignore[arg-type]
        active_alerts=alerts,
    )


def _round_2(val: float) -> float:
    return math.floor(val * 100 + 0.5) / 100

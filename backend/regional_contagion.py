from __future__ import annotations

import math
from typing import Any

from .contracts import (
    RegionalContagionMetrics,
    RegionalContagionReport,
    RegionalContagionSimRequest,
)

REGIONAL_NODES: dict[str, dict[str, Any]] = {
    "reg_us": {
        "id": "reg_us",
        "name": "United States",
        "currency_code": "USD",
        "base_sovereign_yield_bps": 420.0,
        "fx_peg_type": "FLOATING",
        "trade_openness_pct": 27.5,
        "lambda_fx": 0.0,
        "beta_sentiment": 0.2,
        "gamma_spread": 2.0,
        "theta_export": 1.5,
    },
    "reg_eu": {
        "id": "reg_eu",
        "name": "Eurozone",
        "currency_code": "EUR",
        "base_sovereign_yield_bps": 240.0,
        "fx_peg_type": "FLOATING",
        "trade_openness_pct": 52.0,
        "lambda_fx": 0.8,
        "beta_sentiment": 0.5,
        "gamma_spread": 4.5,
        "theta_export": 2.5,
    },
    "reg_cn": {
        "id": "reg_cn",
        "name": "China",
        "currency_code": "CNY",
        "base_sovereign_yield_bps": 220.0,
        "fx_peg_type": "MANAGED_FLOAT",
        "trade_openness_pct": 38.0,
        "lambda_fx": 0.4,
        "beta_sentiment": 0.6,
        "gamma_spread": 3.0,
        "theta_export": 3.5,
    },
    "reg_jp": {
        "id": "reg_jp",
        "name": "Japan",
        "currency_code": "JPY",
        "base_sovereign_yield_bps": 110.0,
        "fx_peg_type": "FLOATING",
        "trade_openness_pct": 31.0,
        "lambda_fx": 1.2,
        "beta_sentiment": 0.4,
        "gamma_spread": 2.5,
        "theta_export": 2.0,
    },
    "reg_uk": {
        "id": "reg_uk",
        "name": "United Kingdom",
        "currency_code": "GBP",
        "base_sovereign_yield_bps": 410.0,
        "fx_peg_type": "FLOATING",
        "trade_openness_pct": 64.0,
        "lambda_fx": 0.9,
        "beta_sentiment": 0.5,
        "gamma_spread": 5.0,
        "theta_export": 2.8,
    },
    "reg_em": {
        "id": "reg_em",
        "name": "Emerging Markets",
        "currency_code": "EMFX",
        "base_sovereign_yield_bps": 680.0,
        "fx_peg_type": "MANAGED_FLOAT",
        "trade_openness_pct": 58.0,
        "lambda_fx": 1.8,
        "beta_sentiment": 0.9,
        "gamma_spread": 8.5,
        "theta_export": 4.2,
    },
}

TRADE_SPILLOVER_MATRIX: dict[str, dict[str, float]] = {
    "reg_us": {"reg_eu": 0.18, "reg_cn": 0.22, "reg_jp": 0.12, "reg_uk": 0.08, "reg_em": 0.25},
    "reg_eu": {"reg_us": 0.22, "reg_cn": 0.25, "reg_jp": 0.08, "reg_uk": 0.15, "reg_em": 0.20},
    "reg_cn": {"reg_us": 0.28, "reg_eu": 0.24, "reg_jp": 0.14, "reg_uk": 0.06, "reg_em": 0.22},
    "reg_jp": {"reg_us": 0.26, "reg_eu": 0.14, "reg_cn": 0.28, "reg_uk": 0.04, "reg_em": 0.20},
    "reg_uk": {"reg_us": 0.20, "reg_eu": 0.42, "reg_cn": 0.10, "reg_jp": 0.05, "reg_em": 0.15},
    "reg_em": {"reg_us": 0.32, "reg_eu": 0.22, "reg_cn": 0.28, "reg_jp": 0.10, "reg_uk": 0.05},
}


def get_regional_nodes() -> dict[str, dict[str, Any]]:
    return REGIONAL_NODES


def get_trade_spillover_matrix() -> dict[str, dict[str, float]]:
    return TRADE_SPILLOVER_MATRIX


def simulate_regional_contagion(
    req: RegionalContagionSimRequest | None = None,
    active_stress: float = 0.0,
) -> RegionalContagionReport:
    if req is None:
        req = RegionalContagionSimRequest()

    us_rate_shock = max(req.us_rate_shock_bps, active_stress * 300.0)
    trade_shock = max(req.global_trade_shock_pct, active_stress * 40.0)
    sentiment = max(req.risk_off_sentiment, active_stress)

    metrics_map: dict[str, RegionalContagionMetrics] = {}
    stress_scores: list[float] = []

    for reg_id, info in REGIONAL_NODES.items():
        openness = info["trade_openness_pct"]
        lam = info["lambda_fx"]
        beta = info["beta_sentiment"]
        gamma = info["gamma_spread"]
        theta = info["theta_export"]
        base_yield = info["base_sovereign_yield_bps"]

        # 1. Bilateral trade spillover incoming sum
        trade_spillover_sum = sum(
            TRADE_SPILLOVER_MATRIX.get(other_id, {}).get(reg_id, 0.0)
            for other_id in REGIONAL_NODES
            if other_id != reg_id
        )

        # 2. Trade contraction percentage
        trade_contraction = min(
            100.0,
            _round_2(trade_shock * (openness / 50.0) + trade_spillover_sum * sentiment * 25.0),
        )

        # 3. FX Volatility percentage
        fx_vol = min(
            50.0,
            _round_2(lam * (us_rate_shock / 100.0) + beta * sentiment * 15.0 + trade_contraction * 0.15),
        )

        # 4. Sovereign Spread widening (bps)
        spread_widening = min(
            2000.0,
            _round_2(gamma * fx_vol * 12.0 + theta * trade_contraction * 8.0 + sentiment * 150.0),
        )
        total_sovereign_spread = _round_2(base_yield + spread_widening)

        # 5. Regional Contagion Stress Score [0.0, 1.0]
        raw_score = (
            0.40 * (trade_contraction / 50.0)
            + 0.35 * (spread_widening / 500.0)
            + 0.25 * (fx_vol / 25.0)
        )
        contagion_score = _round_2(max(0.0, min(1.0, raw_score)))
        stress_scores.append(contagion_score)

        # 6. Risk Level classification
        if contagion_score < 0.25:
            risk_level = "CALM"
        elif contagion_score < 0.50:
            risk_level = "MODERATE_SPILLOVER"
        elif contagion_score < 0.75:
            risk_level = "HIGH_CONTAGION"
        else:
            risk_level = "SOVEREIGN_CRISIS"

        metrics_map[reg_id] = RegionalContagionMetrics(
            region_id=reg_id,
            region_name=info["name"],
            sovereign_spread_bps=total_sovereign_spread,
            fx_volatility_pct=fx_vol,
            trade_contraction_pct=trade_contraction,
            contagion_stress_score=contagion_score,
            risk_level=risk_level,
        )

    # Contagion Spillover Index (CSI)
    csi = _round_2(sum(stress_scores) / len(stress_scores)) if stress_scores else 0.0

    # Top vulnerable regions sorted by contagion score descending
    sorted_regions = sorted(
        metrics_map.keys(),
        key=lambda r: metrics_map[r].contagion_stress_score,
        reverse=True,
    )
    top_vulnerable = [r for r in sorted_regions if metrics_map[r].contagion_stress_score > 0.3][:3]
    if not top_vulnerable and sorted_regions:
        top_vulnerable = [sorted_regions[0]]

    return RegionalContagionReport(
        scenario_id="v3.3-regional-contagion-sim",
        contagion_spillover_index=csi,
        regional_metrics=metrics_map,
        top_vulnerable_regions=top_vulnerable,
        trade_spillover_matrix=TRADE_SPILLOVER_MATRIX,
    )


def _round_2(val: float) -> float:
    return math.floor(val * 100 + 0.5) / 100

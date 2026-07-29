from typing import Dict, List
from backend.contracts import (
    DebtMaturityProfile,
    FinancialFragilityMetrics,
    FragilityAssessmentReport,
)

# Realistic sector debt maturity & coupon profiles across 24 GICS sectors
SECTOR_DEBT_PROFILES: Dict[str, Dict] = {
    "gics_software": {"1y": 0.15, "3y": 0.35, "5y": 0.50, "coupon": 4.2, "icr_base": 8.5},
    "gics_hardware_semi": {"1y": 0.20, "3y": 0.40, "5y": 0.40, "coupon": 4.5, "icr_base": 6.2},
    "gics_it_services": {"1y": 0.25, "3y": 0.45, "5y": 0.30, "coupon": 4.8, "icr_base": 5.4},
    "gics_banks": {"1y": 0.40, "3y": 0.35, "5y": 0.25, "coupon": 3.8, "icr_base": 3.8},
    "gics_diversified_financials": {"1y": 0.35, "3y": 0.40, "5y": 0.25, "coupon": 5.1, "icr_base": 4.1},
    "gics_insurance": {"1y": 0.15, "3y": 0.30, "5y": 0.55, "coupon": 4.6, "icr_base": 5.8},
    "gics_oil_gas_exploration": {"1y": 0.30, "3y": 0.45, "5y": 0.25, "coupon": 6.5, "icr_base": 3.2},
    "gics_oil_gas_equipment": {"1y": 0.35, "3y": 0.45, "5y": 0.20, "coupon": 7.2, "icr_base": 2.6},
    "gics_renewable_energy": {"1y": 0.28, "3y": 0.42, "5y": 0.30, "coupon": 5.8, "icr_base": 3.4},
    "gics_aerospace_defense": {"1y": 0.12, "3y": 0.28, "5y": 0.60, "coupon": 4.0, "icr_base": 6.5},
    "gics_building_products": {"1y": 0.32, "3y": 0.48, "5y": 0.20, "coupon": 5.9, "icr_base": 2.9},
    "gics_transportation": {"1y": 0.25, "3y": 0.45, "5y": 0.30, "coupon": 5.4, "icr_base": 3.6},
    "gics_automotive": {"1y": 0.35, "3y": 0.40, "5y": 0.25, "coupon": 6.2, "icr_base": 2.5},
    "gics_retail": {"1y": 0.38, "3y": 0.42, "5y": 0.20, "coupon": 6.0, "icr_base": 2.8},
    "gics_hotels_leisure": {"1y": 0.40, "3y": 0.40, "5y": 0.20, "coupon": 6.8, "icr_base": 2.2},
    "gics_food_beverage": {"1y": 0.15, "3y": 0.35, "5y": 0.50, "coupon": 4.1, "icr_base": 7.2},
    "gics_household_products": {"1y": 0.12, "3y": 0.38, "5y": 0.50, "coupon": 4.3, "icr_base": 7.8},
    "gics_pharmaceuticals": {"1y": 0.10, "3y": 0.30, "5y": 0.60, "coupon": 3.9, "icr_base": 8.0},
    "gics_biotechnology": {"1y": 0.22, "3y": 0.38, "5y": 0.40, "coupon": 5.5, "icr_base": 4.5},
    "gics_healthcare_equipment": {"1y": 0.14, "3y": 0.36, "5y": 0.50, "coupon": 4.2, "icr_base": 6.8},
    "gics_metals_mining": {"1y": 0.30, "3y": 0.45, "5y": 0.25, "coupon": 5.8, "icr_base": 3.1},
    "gics_chemicals": {"1y": 0.26, "3y": 0.44, "5y": 0.30, "coupon": 5.2, "icr_base": 3.7},
    "gics_utilities": {"1y": 0.20, "3y": 0.35, "5y": 0.45, "coupon": 4.4, "icr_base": 3.0},
    "gics_reits": {"1y": 0.42, "3y": 0.38, "5y": 0.20, "coupon": 5.6, "icr_base": 1.9},
}


def calculate_sector_fragility(
    sector_id: str,
    sector_name: str,
    leverage_ratio: float,
    stress_level: float,
    rate_shock_bps: float = 150.0,
) -> FinancialFragilityMetrics:
    profile_raw = SECTOR_DEBT_PROFILES.get(
        sector_id,
        {"1y": 0.25, "3y": 0.45, "5y": 0.30, "coupon": 5.0, "icr_base": 3.5},
    )

    maturity_profile = DebtMaturityProfile(
        short_term_1y_pct=profile_raw["1y"],
        medium_term_3y_pct=profile_raw["3y"],
        long_term_5y_pct=profile_raw["5y"],
        avg_coupon_rate_pct=profile_raw["coupon"],
    )

    icr_base = profile_raw["icr_base"]
    refi_spread_bps = rate_shock_bps * (0.8 + 0.4 * (leverage_ratio / 3.0))

    # Earnings stress elasticity (EBITDA erosion under propagation stress)
    ebitda_decay = max(0.05, 1.0 - (0.5 * stress_level))

    # Refinancing interest expense inflation on short-term expiring debt
    interest_expense_multiplier = 1.0 + (
        maturity_profile.short_term_1y_pct * (refi_spread_bps / 10000.0) / (maturity_profile.avg_coupon_rate_pct / 100.0)
    )

    icr_stressed = max(0.1, (icr_base * ebitda_decay) / interest_expense_multiplier)
    icr_stressed = round(icr_stressed, 2)

    # Financial Fragility Index (FFI) math: FFI in [0, 1]
    leverage_component = min(1.0, leverage_ratio / 5.0) * 0.35
    icr_component = max(0.0, min(1.0, (2.5 - icr_stressed) / 2.5)) * 0.45
    refi_component = min(1.0, maturity_profile.short_term_1y_pct * (stress_level + 0.2)) * 0.20

    fragility_score = round(min(1.0, max(0.0, leverage_component + icr_component + refi_component)), 3)

    if icr_stressed < 1.0 or fragility_score >= 0.75:
        distress_flag = "DEBT_DISTRESS"
    elif icr_stressed < 1.5 or fragility_score >= 0.55:
        distress_flag = "ELEVATED_RISK"
    elif icr_stressed < 2.5 or fragility_score >= 0.35:
        distress_flag = "WATCHLIST"
    else:
        distress_flag = "SAFE"

    return FinancialFragilityMetrics(
        sector_id=sector_id,
        sector_name=sector_name,
        leverage_ratio=leverage_ratio,
        icr_base=icr_base,
        icr_stressed=icr_stressed,
        refinancing_spread_bps=round(refi_spread_bps, 1),
        maturity_profile=maturity_profile,
        fragility_score=fragility_score,
        distress_flag=distress_flag,
    )


def assess_financial_fragility(
    scenario_result: dict, rate_shock_bps: float = 150.0
) -> FragilityAssessmentReport:
    scenario_id = scenario_result.get("scenario_id", "custom-run")

    # Extract node stress values from scenario view
    node_stresses: Dict[str, float] = {}
    macro_stresses: List[float] = []

    nodes = scenario_result.get("view", {}).get("nodes", [])
    for n in nodes:
        node_id = n.get("id")
        stress = n.get("stress", 0.0)
        node_stresses[node_id] = stress
        macro_stresses.append(stress)

    macro_avg_stress = (
        round(sum(macro_stresses) / len(macro_stresses), 3) if macro_stresses else 0.0
    )

    sectors = scenario_result.get("view", {}).get("sectors", [])
    if not sectors:
        # Fallback if sectors are not present directly in view
        from backend.sample_data import load_graph
        full_graph = load_graph()
        sectors = [s.model_dump() for s in full_graph.sectors]

    sector_metrics: Dict[str, FinancialFragilityMetrics] = {}
    high_fragility: List[str] = []
    distressed_debt_est_bn = 0.0

    for s in sectors:
        s_id = s.get("id")
        s_name = s.get("label") or s.get("gics_sector", s_id)
        lev = s.get("leverage_ratio", 2.5)
        stress = node_stresses.get(s_id, macro_avg_stress)

        metrics = calculate_sector_fragility(
            sector_id=s_id,
            sector_name=s_name,
            leverage_ratio=lev,
            stress_level=stress,
            rate_shock_bps=rate_shock_bps,
        )
        sector_metrics[s_id] = metrics

        if metrics.distress_flag in ("ELEVATED_RISK", "DEBT_DISTRESS"):
            high_fragility.append(s_id)
            distressed_debt_est_bn += round(lev * 18.5, 1)

    return FragilityAssessmentReport(
        scenario_id=scenario_id,
        macro_stress_level=macro_avg_stress,
        sector_metrics=sector_metrics,
        high_fragility_sectors=high_fragility,
        distressed_debt_volume_est_bn=round(distressed_debt_est_bn, 1),
    )

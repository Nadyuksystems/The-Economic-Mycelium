"""Static registry of documented historical scenarios for calibration V0.

Each entry pairs an ordinary EconomicEvent-shaped shock input (same shape as
backend/sample_data.py's event fixtures) with a human-written `expected`
block describing which existing graph nodes/clusters a documented historical
episode should stress and the order stress should reach them in.

This module invents no new nodes, edges, or engine logic. It is a fixed
local fixture, exactly like sample_data.py's JSON-backed events.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .contracts import EconomicEvent, EventShock, SourceProvenance


HISTORICAL_PROVENANCE = SourceProvenance(
    id="historical-calibration-v0-reference",
    title="Human-authored historical scenario reference (V0)",
    source_type="sample",
    publisher="Economic Mycelium",
    reliability=0.5,
    notes=(
        "Documented historical expectation written by a human for calibration "
        "purposes. Not live market data, not a backtest, not a price series."
    ),
)


class HistoricalExpectation(BaseModel):
    """A human-written expectation for how stress should route through the
    existing graph for a documented historical episode."""

    model_config = ConfigDict(extra="forbid")

    expected_stressed_nodes: list[str] = Field(min_length=1)
    expected_clusters: list[str] = Field(min_length=1)
    expected_causal_pathway: list[str] = Field(min_length=1)
    notes: str


class HistoricalScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event: EconomicEvent
    expected: HistoricalExpectation


HISTORICAL_SCENARIOS: list[HistoricalScenario] = [
    HistoricalScenario(
        event=EconomicEvent(
            id="2008-housing-crisis-v0",
            label="2008 Housing Crisis",
            origin="housing",
            summary=(
                "A local sample shock representing the 2008 housing-and-credit "
                "crisis: simultaneous direct pressure on Housing, Credit, "
                "Regional Banks, and Homebuilders."
            ),
            description=(
                "This is a stylized historical-calibration shock, not a "
                "backtest of 2008 prices or outcomes. It is not calibrated to "
                "live data and does not imply market-action guidance."
            ),
            shocks=[
                EventShock(
                    nodeId="housing",
                    shock=0.80,
                    delay=0,
                    duration=2,
                    note="Housing demand and affordability collapse first-order.",
                ),
                EventShock(
                    nodeId="credit",
                    shock=0.55,
                    delay=0,
                    duration=2,
                    note="Credit conditions tighten sharply alongside the housing shock.",
                ),
                EventShock(
                    nodeId="regional_banks",
                    shock=0.60,
                    delay=0,
                    duration=2,
                    note="Regional bank funding and asset-quality pressure rises directly.",
                ),
                EventShock(
                    nodeId="homebuilders",
                    shock=0.45,
                    delay=0,
                    duration=1,
                    note="Builder activity is pressured directly by the housing collapse.",
                ),
            ],
            confidence=0.7,
            source_provenance=[HISTORICAL_PROVENANCE],
        ),
        expected=HistoricalExpectation(
            expected_stressed_nodes=["housing", "credit", "regional_banks", "homebuilders"],
            expected_clusters=["credit_cycle", "credit_intermediaries", "rate_sensitive"],
            expected_causal_pathway=["housing", "homebuilders", "labor"],
            notes=(
                "Documented expectation: a 2008-style housing/credit shock should "
                "leave Housing, Credit, Regional Banks, and Homebuilders as the "
                "most stressed nodes, with the Credit Cycle, Credit Intermediaries, "
                "and Rate Sensitive clusters most elevated. Stress should also "
                "reach Labor downstream through the existing Homebuilders to Labor "
                "construction-employment edge. The routed change in Labor's own "
                "stress value can be small or even slightly negative at the "
                "default 2-wave propagation depth (baseline decay/resilience can "
                "outweigh a weak two-hop signal) -- what this scenario checks is "
                "that the graph *routes* an attributable path there at all, not "
                "that it forecasts a magnitude or direction for Labor stress."
            ),
        ),
    ),
    HistoricalScenario(
        event=EconomicEvent(
            id="1973-oil-shock-v0",
            label="1973 Oil Shock",
            origin="energy",
            summary=(
                "A local sample shock representing the 1973 oil embargo: direct "
                "pressure on Energy and Commodities input-cost nodes."
            ),
            description=(
                "This is a stylized historical-calibration shock, not a "
                "backtest of 1970s prices or outcomes. It is not calibrated to "
                "live data and does not imply market-action guidance."
            ),
            shocks=[
                EventShock(
                    nodeId="energy",
                    shock=0.85,
                    delay=0,
                    duration=2,
                    note="Energy prices spike directly from the embargo shock.",
                ),
                EventShock(
                    nodeId="commodities",
                    shock=0.55,
                    delay=0,
                    duration=2,
                    note="Broad commodity input costs rise alongside energy.",
                ),
            ],
            confidence=0.65,
            source_provenance=[HISTORICAL_PROVENANCE],
        ),
        expected=HistoricalExpectation(
            expected_stressed_nodes=["energy", "commodities", "inflation"],
            expected_clusters=["input_costs", "price_level"],
            expected_causal_pathway=["energy", "commodities", "inflation"],
            notes=(
                "Documented expectation: a 1973-style oil/commodity input-cost "
                "shock should leave Energy and Commodities as the most stressed "
                "nodes, with the Input Costs cluster most elevated, and should "
                "route downstream into Inflation through the existing "
                "input-cost-pass-through edges. V0's graph has only a weak "
                "Inflation to Rates policy-reaction edge (weight 0.1), so this "
                "scenario deliberately stops the expected pathway at Inflation "
                "rather than asserting a Rates reaction, which is not a clean, "
                "reliably material two-hop result at the default propagation "
                "depth."
            ),
        ),
    ),
]


def load_historical_scenarios() -> list[HistoricalScenario]:
    return list(HISTORICAL_SCENARIOS)


def find_historical_scenario(scenario_id: str) -> HistoricalScenario:
    for scenario in HISTORICAL_SCENARIOS:
        if scenario.event.id == scenario_id:
            return scenario

    raise KeyError(scenario_id)

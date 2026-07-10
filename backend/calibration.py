"""Historical Calibration Framework V0 comparator.

Pure, deterministic diffing of an already-computed ScenarioViewModel against a
human-written `HistoricalExpectation`. No engine logic lives here: the
unmodified run_scenario/run_stress_propagation engine has already produced
the ScenarioViewModel by the time calibrate() runs. This module only
compares set overlaps and checks an ordered subsequence -- no scoring
formulas, no fuzzy matching, no ML.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from .contracts import ScenarioViewModel
from .historical_scenarios import HistoricalExpectation


Verdict = Literal["match", "partial", "mismatch"]

_VERDICT_RANK: dict[Verdict, int] = {"mismatch": 0, "partial": 1, "match": 2}


class CalibrationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verdict: Verdict

    node_verdict: Verdict
    matched_stressed_nodes: list[str]
    missing_stressed_nodes: list[str]
    extra_stressed_nodes: list[str]

    cluster_verdict: Verdict
    matched_clusters: list[str]
    missing_clusters: list[str]
    extra_clusters: list[str]

    pathway_verdict: Verdict
    pathway_holds: bool
    pathway_missing_nodes: list[str]
    observed_effect_order: list[str]

    summary: str


def calibrate(
    scenario_view: ScenarioViewModel,
    expected: HistoricalExpectation,
) -> CalibrationResult:
    node_verdict, matched_nodes, missing_nodes, extra_nodes = _diff_stressed_nodes(
        scenario_view, expected
    )
    cluster_verdict, matched_clusters, missing_clusters, extra_clusters = _diff_clusters(
        scenario_view, expected
    )
    pathway_verdict, pathway_holds, pathway_missing, observed_order = _diff_causal_pathway(
        scenario_view, expected
    )

    overall_verdict = min(
        (node_verdict, cluster_verdict, pathway_verdict),
        key=lambda verdict: _VERDICT_RANK[verdict],
    )

    summary = (
        f"stressed_nodes={node_verdict} "
        f"(missing={missing_nodes or 'none'}), "
        f"clusters={cluster_verdict} "
        f"(missing={missing_clusters or 'none'}), "
        f"causal_pathway={pathway_verdict} "
        f"(holds={pathway_holds}, missing={pathway_missing or 'none'})"
    )

    return CalibrationResult(
        verdict=overall_verdict,
        node_verdict=node_verdict,
        matched_stressed_nodes=matched_nodes,
        missing_stressed_nodes=missing_nodes,
        extra_stressed_nodes=extra_nodes,
        cluster_verdict=cluster_verdict,
        matched_clusters=matched_clusters,
        missing_clusters=missing_clusters,
        extra_clusters=extra_clusters,
        pathway_verdict=pathway_verdict,
        pathway_holds=pathway_holds,
        pathway_missing_nodes=pathway_missing,
        observed_effect_order=observed_order,
        summary=summary,
    )


def _diff_stressed_nodes(
    scenario_view: ScenarioViewModel,
    expected: HistoricalExpectation,
) -> tuple[Verdict, list[str], list[str], list[str]]:
    expected_ids = list(dict.fromkeys(expected.expected_stressed_nodes))
    actual_ids = {node.id for node in scenario_view.top_stressed_nodes}

    matched = [node_id for node_id in expected_ids if node_id in actual_ids]
    missing = [node_id for node_id in expected_ids if node_id not in actual_ids]
    extra = sorted(actual_ids - set(expected_ids))

    return _set_overlap_verdict(matched, missing), matched, missing, extra


def _diff_clusters(
    scenario_view: ScenarioViewModel,
    expected: HistoricalExpectation,
) -> tuple[Verdict, list[str], list[str], list[str]]:
    expected_clusters = list(dict.fromkeys(expected.expected_clusters))
    top_k = len(expected_clusters)
    actual_top_clusters = {
        cluster.cluster for cluster in scenario_view.cluster_stress_summary[:top_k]
    }

    matched = [cluster for cluster in expected_clusters if cluster in actual_top_clusters]
    missing = [cluster for cluster in expected_clusters if cluster not in actual_top_clusters]
    extra = sorted(actual_top_clusters - set(expected_clusters))

    return _set_overlap_verdict(matched, missing), matched, missing, extra


def _diff_causal_pathway(
    scenario_view: ScenarioViewModel,
    expected: HistoricalExpectation,
) -> tuple[Verdict, bool, list[str], list[str]]:
    trace = scenario_view.causal_trace
    reached_nodes = [
        node for node in trace.node_changes if node.classification in ("direct", "downstream")
    ]
    # Stable sort: ties (equal effect_order) keep node_changes' original
    # order, which mirrors the graph's fixed node ordering.
    observed_order = [
        node.node_id
        for node in sorted(reached_nodes, key=lambda node: node.effect_order)
    ]
    observed_set = set(observed_order)

    pathway_missing = [
        node_id for node_id in expected.expected_causal_pathway if node_id not in observed_set
    ]

    if pathway_missing:
        verdict: Verdict = "mismatch"
        return verdict, False, pathway_missing, observed_order

    pathway_holds = _is_subsequence(expected.expected_causal_pathway, observed_order)
    verdict = "match" if pathway_holds else "partial"
    return verdict, pathway_holds, [], observed_order


def _set_overlap_verdict(matched: list[str], missing: list[str]) -> Verdict:
    if not missing:
        return "match"
    if matched:
        return "partial"
    return "mismatch"


def _is_subsequence(expected: list[str], actual: list[str]) -> bool:
    """True if every id in `expected` appears in `actual`, in the same
    relative order (not necessarily contiguous)."""
    position = 0

    for node_id in expected:
        try:
            position = actual.index(node_id, position) + 1
        except ValueError:
            return False

    return True

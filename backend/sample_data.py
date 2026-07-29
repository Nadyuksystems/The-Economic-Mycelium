from __future__ import annotations

import json
import math
from copy import deepcopy
from pathlib import Path
from typing import Any

from .contracts import EconomicEvent, EconomicGraph, SourceProvenance


PROJECT_ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = PROJECT_ROOT / "src" / "data" / "economicGraph.json"
EVENT_PATHS = (
    PROJECT_ROOT / "src" / "data" / "fedRateHikeEvent.json",
    PROJECT_ROOT / "src" / "data" / "portStrikeEvent.json",
    PROJECT_ROOT / "src" / "data" / "riskOffSentimentEvent.json",
)
SCORE_FIELDS = (
    "stress",
    "liquidity",
    "inflation_heat",
    "credit_stress",
    "volatility",
    "growth_pressure",
    "resilience",
)
SAMPLE_PROVENANCE = SourceProvenance(
    id="local-v0-sample",
    title="Economic Mycelium V0 local sample data",
    source_type="sample",
    publisher="Economic Mycelium",
    reliability=0.4,
    notes="Static local fixture. No live external data, API keys, or database."
)


def load_graph() -> EconomicGraph:
    raw_graph = _read_json(GRAPH_PATH)
    normalized_graph = normalize_graph_payload(raw_graph)
    normalized_graph["provenance"] = [SAMPLE_PROVENANCE.model_dump(mode="json")]

    nodes = normalized_graph.get("nodes", [])
    edges = normalized_graph.get("edges", [])

    sectors = [n for n in nodes if n.get("gics_code") is not None]
    corridors = [n for n in nodes if n.get("type") in ("corridor", "supply_chain")]
    sc_edges = [
        e for e in edges
        if e.get("throughput_capacity_pct") is not None or e.get("transit_delay_days") is not None
        or e.get("chokepoint_type") is not None
        or e.get("relationship_type") in ("maritime_rerouting", "cargo_diversion", "import_shipping_cost", "intermodal_dwell_delay", "fab_lead_times", "chip_shortage_assembly")
    ]

    normalized_graph["sectors"] = sectors
    normalized_graph["corridors"] = corridors
    normalized_graph["supply_chain_edges"] = sc_edges

    return EconomicGraph.model_validate(normalized_graph)


def load_events() -> list[EconomicEvent]:
    events = []

    for event_path in EVENT_PATHS:
        raw_event = _read_json(event_path)
        normalized_event = normalize_event_payload(raw_event)
        normalized_event["source_provenance"] = [
            SAMPLE_PROVENANCE.model_dump(mode="json")
        ]
        events.append(EconomicEvent.model_validate(normalized_event))

    return events


def find_event(event_id: str) -> EconomicEvent:
    for event in load_events():
        if event.id == event_id:
            return event

    raise KeyError(event_id)


def normalize_graph_payload(payload: dict[str, Any]) -> dict[str, Any]:
    graph = deepcopy(payload)
    node_scale = _node_scale(graph.get("nodes", []))

    for node in graph.get("nodes", []):
        for field in SCORE_FIELDS:
            node[field] = _normalize_score(node[field], node_scale)
        if "gics_code" in node and "parent_cluster" not in node:
            node["parent_cluster"] = node.get("cluster", "macro")

    return graph


def normalize_event_payload(payload: dict[str, Any]) -> dict[str, Any]:
    event = deepcopy(payload)
    event_scale = _event_scale(event)

    for shock in event.get("shocks", []):
        shock["shock"] = _normalize_score(shock["shock"], event_scale)

    return event


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _node_scale(nodes: list[dict[str, Any]]) -> float:
    for node in nodes:
        if any(float(node[field]) > 1 for field in SCORE_FIELDS):
            return 100

    return 1


def _event_scale(event: dict[str, Any]) -> float:
    for shock in event.get("shocks", []):
        if float(shock["shock"]) > 1:
            return 100

    return 1


def _normalize_score(value: float, scale: float) -> float:
    return _round_like_javascript(max(0, min(1, float(value) / scale)))


def _round_like_javascript(value: float) -> float:
    return math.floor(value * 100 + 0.5) / 100

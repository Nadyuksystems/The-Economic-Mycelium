"""Declarative Input-Output Pack loader for global and regional packs under packs/."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import EconomicEdge, EconomicGraph, EconomicNode, EdgeDirection, NodeType, SourceProvenance
from .dynamics.operators import NetworkOperators, build_operators_from_io_flows

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKS_DIR = PROJECT_ROOT / "packs"


def list_available_packs(packs_dir: Path = PACKS_DIR) -> list[dict[str, Any]]:
    """Discover all declarative packs containing a pack.json manifest."""
    if not packs_dir.exists():
        return []
    manifests: list[dict[str, Any]] = []
    for entry in sorted(packs_dir.iterdir()):
        manifest_path = entry / "pack.json"
        if entry.is_dir() and manifest_path.exists():
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifests.append(
                {
                    "pack_id": data["pack_id"],
                    "name": data["name"],
                    "version": data.get("version", "0.1.0"),
                    "node_count": len(data.get("nodes", [])),
                    "has_io_flows": (entry / data.get("io_flows_file", "io_flows.json")).exists(),
                    "provenance": data.get("provenance", {}),
                }
            )
    return manifests


def load_pack_operators(pack_id: str, packs_dir: Path = PACKS_DIR) -> NetworkOperators:
    """Load an I-O pack into exact Leontief (A) and Ghosh (G) NetworkOperators."""
    pack_dir = packs_dir / pack_id
    manifest_path = pack_dir / "pack.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Pack '{pack_id}' not found at {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    io_path = pack_dir / manifest.get("io_flows_file", "io_flows.json")
    if not io_path.exists():
        raise FileNotFoundError(f"Pack '{pack_id}' is missing I-O flow file {io_path}")

    io_data = json.loads(io_path.read_text(encoding="utf-8"))
    node_order: list[str] = io_data["node_order"]
    node_meta = {n["id"]: n for n in manifest["nodes"]}
    n = len(node_order)
    idx_map = {nid: idx for idx, nid in enumerate(node_order)}

    z = np.zeros((n, n), dtype=np.float64)
    delays = np.zeros((n, n), dtype=np.int32)
    for item in io_data["flows"]:
        k = idx_map[item["source"]]
        i = idx_map[item["target"]]
        z[k, i] = float(item["flow"])
        delays[k, i] = int(item.get("delay", 0))

    y = np.asarray(io_data["gross_output_y"], dtype=np.float64)
    node_types = [NodeType(node_meta[nid]["type"]) for nid in node_order]
    sigma_overrides = {nid: float(node_meta[nid]["sigma"]) for nid in node_order if "sigma" in node_meta[nid]}
    icr_overrides = {nid: float(node_meta[nid]["icr_base"]) for nid in node_order if "icr_base" in node_meta[nid]}

    return build_operators_from_io_flows(
        node_ids=node_order,
        intermediate_flows_z=z,
        gross_output_y=y,
        node_types=node_types,
        sigma_overrides=sigma_overrides,
        delays=delays,
        icr_overrides=icr_overrides,
    )


def load_pack_graph(pack_id: str, packs_dir: Path = PACKS_DIR) -> EconomicGraph:
    """Build a full EconomicGraph from a declarative I-O pack for canvas rendering & scenario tracing."""
    pack_dir = packs_dir / pack_id
    manifest_path = pack_dir / "pack.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Pack '{pack_id}' not found at {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    io_path = pack_dir / manifest.get("io_flows_file", "io_flows.json")
    if not io_path.exists():
        raise FileNotFoundError(f"Pack '{pack_id}' is missing I-O flow file {io_path}")

    io_data = json.loads(io_path.read_text(encoding="utf-8"))
    node_order: list[str] = io_data["node_order"]
    node_meta = {n["id"]: n for n in manifest["nodes"]}
    y_by_id = {nid: float(val) for nid, val in zip(node_order, io_data["gross_output_y"])}

    prov_raw = manifest.get("provenance", {})
    source_type_raw = prov_raw.get("source_type", "sample")
    source_type = "official" if source_type_raw == "official" else "sample"
    provenance = [
        SourceProvenance(
            id=f"pack-{pack_id}",
            title=manifest.get("name", pack_id),
            source_type=source_type,
            publisher=prov_raw.get("reference_framework", "Economic Mycelium"),
            reliability=0.85 if source_type == "official" else 0.70,
            notes=prov_raw.get("notes"),
        )
    ]

    nodes: list[EconomicNode] = []
    for nid in node_order:
        meta = node_meta[nid]
        ntype = NodeType(meta["type"])
        sigma = float(meta.get("sigma", 0.55))
        nodes.append(
            EconomicNode(
                id=nid,
                label=meta.get("label", nid),
                type=ntype,
                cluster=meta.get("cluster", "global"),
                stress=0.22,
                liquidity=0.58,
                inflation_heat=0.25,
                credit_stress=0.22,
                volatility=0.24,
                growth_pressure=0.22,
                resilience=0.16,
                description=f"{meta.get('label', nid)} ({manifest.get('name', pack_id)}, CES sigma={sigma:.2f}).",
                evidence=[
                    f"Pack: {pack_id} ({prov_raw.get('reference_framework', 'I-O table')})",
                    f"Short-run CES elasticity sigma={sigma:.2f}, baseline ICR={meta.get('icr_base', 4.0)}x.",
                ],
            )
        )

    edges: list[EconomicEdge] = []
    for item in io_data["flows"]:
        src = item["source"]
        tgt = item["target"]
        flow = float(item["flow"])
        tgt_y = max(y_by_id.get(tgt, 1.0), 1e-3)
        # Scale empirical technical coefficient into [0.15, 0.95] transmission weight
        norm_w = round(min(0.95, max(0.15, (flow / tgt_y) * 2.2)), 3)
        edges.append(
            EconomicEdge(
                source=src,
                target=tgt,
                relationship_type="input_output_flow",
                weight=norm_w,
                delay=int(item.get("delay", 0)),
                confidence=0.85,
                direction=EdgeDirection.PRESSURE,
                explanation=f"I-O flow ({flow:.2f}) transmitting supply/cost and demand coupling from {src} to {tgt}.",
            )
        )

    return EconomicGraph(nodes=nodes, edges=edges, provenance=provenance)

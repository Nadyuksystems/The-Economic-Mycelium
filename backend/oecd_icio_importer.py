"""Official OECD ICIO (Inter-Country Input-Output) CSV-to-Pack importer.

Ingests standard OECD ICIO flat/square CSV tables (rows = supplying country_industry
codes such as USA_C26, DEU_D35; columns = using country_industry codes plus optional
TOTAL / OUTPUT gross-output column) into Economic Mycelium's declarative `pack.json`
+ `io_flows.json` format with SHA-256 source-file provenance.

Zero network calls: operates strictly on local OECD ICIO CSV files downloaded by the
user, or offline test fixtures.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import NodeType
from .dynamics.operators import NetworkOperators, build_operators_from_io_flows


# Map OECD ICIO ISIC Rev.4 sector prefixes to Economic Mycelium NodeTypes & short-run CES sigma
OECD_SECTOR_CLASSIFICATION: dict[str, tuple[NodeType, float]] = {
    "B": (NodeType.COMMODITY, 0.30),     # Mining & quarrying (energy/metals)
    "C19": (NodeType.COMMODITY, 0.28),   # Coke & refined petroleum
    "C20": (NodeType.COMMODITY, 0.35),   # Chemicals
    "C26": (NodeType.SECTOR, 0.20),      # Computer, electronic & optical (semiconductors)
    "C29": (NodeType.SECTOR, 0.38),      # Motor vehicles
    "D": (NodeType.COMMODITY, 0.25),     # Electricity, gas, steam & air conditioning
    "H49": (NodeType.CORRIDOR, 0.25),    # Land transport & pipelines
    "H50": (NodeType.CORRIDOR, 0.20),    # Water / maritime transport
    "H51": (NodeType.CORRIDOR, 0.28),    # Air transport
    "K": (NodeType.FINANCIAL, 0.65),     # Financial & insurance activities
}


def classify_oecd_code(code: str) -> tuple[NodeType, float]:
    """Infer NodeType and short-run CES elasticity sigma from an OECD ICIO code (e.g. 'USA_C26')."""
    parts = code.split("_", 1)
    sector = parts[1] if len(parts) == 2 else code
    for prefix in sorted(OECD_SECTOR_CLASSIFICATION.keys(), key=len, reverse=True):
        if sector.startswith(prefix):
            return OECD_SECTOR_CLASSIFICATION[prefix]
    return (NodeType.SECTOR, 0.55)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_oecd_icio_csv(
    csv_path: Path,
    *,
    min_flow_threshold: float = 1e-6,
    max_nodes: int | None = None,
) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Parse a square OECD ICIO CSV matrix into (node_ids, Z, Y).

    Supports standard OECD ICIO layout:
    - First column: supplying country_industry code (e.g. USA_C26, DEU_D35)
    - Matching square header columns for using country_industry codes
    - Optional 'TOTAL' or 'OUT' column for gross output Y; if absent, computes
      Y_i = max(row_sum_i, col_sum_i) * 1.25 as a safe positive output lower bound.
    """
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or len(reader.fieldnames) < 2:
            raise ValueError(f"OECD ICIO CSV {csv_path} must have at least 2 columns.")
        row_key = reader.fieldnames[0]
        raw_cols = [c.strip() for c in reader.fieldnames[1:] if c and c.strip()]
        rows = list(reader)

    output_col = next((c for c in raw_cols if c.upper() in ("OUT", "OUTPUT", "TOTAL", "GO")), None)
    row_codes = [str(r[row_key]).strip() for r in rows if r.get(row_key)]
    col_set = set(raw_cols)
    # Intersect row & column codes preserving order to form the square intermediate block Z
    node_ids = [code for code in row_codes if code in col_set and code != output_col]
    if max_nodes is not None and max_nodes > 0:
        node_ids = node_ids[:max_nodes]
    if not node_ids:
        raise ValueError(f"No matching square country_industry codes found in {csv_path}.")

    n = len(node_ids)
    row_by_code = {str(r[row_key]).strip(): r for r in rows if r.get(row_key)}
    z = np.zeros((n, n), dtype=np.float64)
    y = np.zeros(n, dtype=np.float64)

    for k, src in enumerate(node_ids):
        row = row_by_code[src]
        for i, tgt in enumerate(node_ids):
            raw_val = str(row.get(tgt, "0") or "0").strip()
            val = float(raw_val) if raw_val else 0.0
            z[k, i] = val if val >= min_flow_threshold else 0.0
        if output_col is not None:
            raw_out = str(row.get(output_col, "0") or "0").strip()
            y[k] = float(raw_out) if raw_out else 0.0

    # Ensure strictly positive gross output Y[i] >= sum_k Z[k, i]
    for idx in range(n):
        min_y = max(float(z[idx, :].sum()), float(z[:, idx].sum()), 1e-3)
        if y[idx] <= min_y:
            y[idx] = round(min_y * 1.25, 6)

    return node_ids, z, y


def import_oecd_icio_csv_to_pack(
    csv_path: Path,
    pack_id: str,
    pack_name: str,
    output_dir: Path,
    *,
    min_flow_threshold: float = 1e-6,
    max_nodes: int | None = None,
) -> dict[str, Any]:
    """Convert a local OECD ICIO CSV into a declarative pack folder (`pack.json` + `io_flows.json`)."""
    node_ids, z, y = parse_oecd_icio_csv(
        csv_path,
        min_flow_threshold=min_flow_threshold,
        max_nodes=max_nodes,
    )
    digest = sha256_file(csv_path)

    nodes_meta = []
    for nid in node_ids:
        ntype, sigma = classify_oecd_code(nid)
        country = nid.split("_", 1)[0] if "_" in nid else "global"
        nodes_meta.append(
            {
                "id": nid,
                "label": nid.replace("_", " "),
                "type": ntype.value,
                "cluster": country.lower(),
                "sigma": sigma,
                "icr_base": 4.0,
            }
        )

    flows = []
    n = len(node_ids)
    for k in range(n):
        for i in range(n):
            if z[k, i] > 0.0 and k != i:
                flows.append(
                    {
                        "source": node_ids[k],
                        "target": node_ids[i],
                        "flow": round(float(z[k, i]), 6),
                        "delay": 0,
                    }
                )

    pack_dir = output_dir / pack_id
    pack_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "pack_id": pack_id,
        "name": pack_name,
        "version": "1.0.0",
        "license": "MIT",
        "provenance": {
            "source_type": "official",
            "reference_framework": "OECD Inter-Country Input-Output (ICIO) Tables",
            "source_filename": csv_path.name,
            "source_sha256": digest,
        },
        "io_flows_file": "io_flows.json",
        "nodes": nodes_meta,
    }
    io_payload = {
        "unit": "oecd_icio_usd_millions",
        "node_order": node_ids,
        "gross_output_y": [round(float(val), 6) for val in y],
        "flows": flows,
    }

    (pack_dir / "pack.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (pack_dir / "io_flows.json").write_text(json.dumps(io_payload, indent=2) + "\n", encoding="utf-8")
    return manifest


def load_oecd_icio_csv_operators(csv_path: Path, *, max_nodes: int | None = None) -> NetworkOperators:
    """Directly load an OECD ICIO CSV into V2 NetworkOperators without writing to disk."""
    node_ids, z, y = parse_oecd_icio_csv(csv_path, max_nodes=max_nodes)
    types = [classify_oecd_code(nid)[0] for nid in node_ids]
    sigmas = {nid: classify_oecd_code(nid)[1] for nid in node_ids}
    return build_operators_from_io_flows(
        node_ids=node_ids,
        intermediate_flows_z=z,
        gross_output_y=y,
        node_types=types,
        sigma_overrides=sigmas,
    )

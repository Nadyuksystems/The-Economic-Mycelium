"""Empirical production-network & financial-exposure operators.

Separates forward supply/cost-push transmission (CES bottleneck over normalized
input coefficients A_tilde) from backward demand-pull transmission (Ghosh customer
allocation matrix G), transit delays, inventory buffers, and balance-sheet ICR profiles.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from ..contracts import EconomicGraph, EdgeDirection, NodeType
from ..fragility_model import SECTOR_DEBT_PROFILES


# Short-run CES elasticity of substitution (sigma < 1 => complementary chokepoint)
DEFAULT_SIGMA_BY_NODE_TYPE: dict[NodeType, float] = {
    NodeType.CORRIDOR: 0.25,
    NodeType.SUPPLY_CHAIN: 0.25,
    NodeType.COMMODITY: 0.35,
    NodeType.SECTOR: 0.45,
    NodeType.REAL_ASSET: 0.55,
    NodeType.FINANCIAL: 0.65,
    NodeType.FUNDING: 0.65,
    NodeType.POLICY: 0.75,
    NodeType.MACRO: 0.75,
    NodeType.HOUSEHOLD: 0.85,
    NodeType.SENTIMENT: 0.90,
}

# Node types that act as monetary/credit-rate transmitters into corporate refinancing spreads
FINANCIAL_HUB_TYPES: frozenset[NodeType] = frozenset(
    {NodeType.POLICY, NodeType.FUNDING, NodeType.FINANCIAL}
)


@dataclass(frozen=True)
class NetworkOperators:
    """Matrix operators and per-node structural parameters for the V2 dynamical solver."""

    node_ids: list[str]
    node_index: dict[str, int]
    node_types: list[NodeType]
    # A_raw[k, i]: raw directed supply/transmission weight from supplier k -> buyer i (signed by direction)
    a_raw: np.ndarray
    # a_tilde[k, i]: column-normalized input weights sum_k a_tilde[k, i] <= 1 for CES bottleneck aggregation
    a_tilde: np.ndarray
    # g_alloc[i, k]: Ghosh allocation share (fraction of i's downstream demand coming from customer k)
    g_alloc: np.ndarray
    # delay_matrix[k, i]: integer wave transit delay along edge k -> i
    delay_matrix: np.ndarray
    # confidence_matrix[k, i]: edge confidence in [0, 1]
    confidence_matrix: np.ndarray
    # sign_matrix[k, i]: +1 for pressure, -1 for relief
    sign_matrix: np.ndarray
    # Per-node structural vectors (shape: [N])
    sigma: np.ndarray          # Short-run CES elasticity of substitution (> 0)
    buffer_init: np.ndarray    # Initial inventory / liquidity buffer b_i(0) in [0, 1]
    buffer_regen: np.ndarray   # Buffer regeneration rate rho_i in (0, 1)
    buffer_deplete: np.ndarray # Buffer depletion sensitivity eta_i > 0
    decay_sup: np.ndarray      # Supply pressure dissipation mu_sup in (0, 1)
    decay_dem: np.ndarray      # Demand contraction dissipation mu_dem in (0, 1)
    decay_fin: np.ndarray      # Financial fragility dissipation mu_fin in (0, 1)
    icr_base: np.ndarray       # Baseline Interest Coverage Ratio
    rollover_1y: np.ndarray    # 1-year maturing debt share delta_1y in [0, 1]
    avg_coupon: np.ndarray     # Baseline average coupon rate (decimal, e.g. 0.05)
    leverage: np.ndarray       # Debt-to-EBITDA leverage proxy
    credit_weight: np.ndarray  # Weight of node's distress feeding back into credit intermediaries
    is_financial_hub: np.ndarray  # Boolean mask of policy/credit/funding nodes
    baseline_stress: np.ndarray   # Initial node stress in [0, 1]


def build_operators_from_graph(graph: EconomicGraph) -> NetworkOperators:
    """Derive coupled dynamical operators from an EconomicGraph."""
    n = len(graph.nodes)
    node_ids = [node.id for node in graph.nodes]
    node_index = {nid: idx for idx, nid in enumerate(node_ids)}
    node_types = [node.type for node in graph.nodes]

    a_raw = np.zeros((n, n), dtype=np.float64)
    delay_matrix = np.zeros((n, n), dtype=np.int32)
    confidence_matrix = np.zeros((n, n), dtype=np.float64)
    sign_matrix = np.ones((n, n), dtype=np.float64)

    for edge in graph.edges:
        k = node_index[edge.source]
        i = node_index[edge.target]
        sign = -1.0 if edge.direction == EdgeDirection.RELIEF else 1.0
        eff_weight = float(edge.weight) * float(edge.confidence)
        # If throughput capacity is degraded (< 1), amplify bottleneck weight
        if edge.throughput_capacity_pct is not None and edge.throughput_capacity_pct < 1.0:
            cap = max(0.15, float(edge.throughput_capacity_pct))
            eff_weight = min(1.0, eff_weight / cap)
        a_raw[k, i] = eff_weight
        delay_matrix[k, i] = int(edge.delay)
        confidence_matrix[k, i] = float(edge.confidence)
        sign_matrix[k, i] = sign

    # Column-normalized input shares for downstream CES aggregation
    col_sums = a_raw.sum(axis=0, keepdims=True)
    a_tilde = np.where(col_sums > 1e-12, a_raw / np.maximum(col_sums, 1.0), 0.0)

    # Row-normalized customer allocation shares G[i, k] for upstream demand-pull
    # (if i supplies k, then k's demand contraction pulls backward onto i)
    row_sums = a_raw.sum(axis=1, keepdims=True)
    g_alloc = np.where(row_sums > 1e-12, a_raw / np.maximum(row_sums, 1.0), 0.0)

    sigma = np.zeros(n, dtype=np.float64)
    buffer_init = np.zeros(n, dtype=np.float64)
    buffer_regen = np.zeros(n, dtype=np.float64)
    buffer_deplete = np.zeros(n, dtype=np.float64)
    decay_sup = np.zeros(n, dtype=np.float64)
    decay_dem = np.zeros(n, dtype=np.float64)
    decay_fin = np.zeros(n, dtype=np.float64)
    icr_base = np.zeros(n, dtype=np.float64)
    rollover_1y = np.zeros(n, dtype=np.float64)
    avg_coupon = np.zeros(n, dtype=np.float64)
    leverage = np.zeros(n, dtype=np.float64)
    credit_weight = np.zeros(n, dtype=np.float64)
    is_financial_hub = np.zeros(n, dtype=bool)
    baseline_stress = np.zeros(n, dtype=np.float64)

    for idx, node in enumerate(graph.nodes):
        sigma[idx] = DEFAULT_SIGMA_BY_NODE_TYPE.get(node.type, 0.70)
        res = float(node.resilience)
        liq = float(node.liquidity)

        # Higher liquidity + resilience => stronger initial inventory/funding buffer
        buffer_init[idx] = float(np.clip(0.25 + 0.45 * liq + 0.25 * res, 0.10, 0.95))
        buffer_regen[idx] = float(np.clip(0.08 + 0.18 * res, 0.05, 0.35))
        buffer_deplete[idx] = 0.55 if node.type in (NodeType.CORRIDOR, NodeType.SUPPLY_CHAIN, NodeType.COMMODITY) else 0.35

        # Dissipation rates (higher resilience dissipates pressure faster)
        decay_sup[idx] = float(np.clip(0.10 + 0.22 * res, 0.08, 0.45))
        decay_dem[idx] = float(np.clip(0.12 + 0.20 * res, 0.08, 0.45))
        decay_fin[idx] = float(np.clip(0.08 + 0.18 * res, 0.06, 0.40))

        # Unified balance-sheet parameters from SECTOR_DEBT_PROFILES or node attributes
        debt_prof = SECTOR_DEBT_PROFILES.get(node.id)
        if debt_prof is not None:
            icr_base[idx] = float(debt_prof["icr_base"])
            rollover_1y[idx] = float(debt_prof["1y"])
            avg_coupon[idx] = float(debt_prof["coupon"]) / 100.0
        else:
            icr_base[idx] = 4.2 if node.type not in FINANCIAL_HUB_TYPES else 3.4
            rollover_1y[idx] = 0.25 if node.type not in FINANCIAL_HUB_TYPES else 0.38
            avg_coupon[idx] = 0.048

        leverage[idx] = float(node.leverage_ratio) if node.leverage_ratio is not None else 2.2
        credit_weight[idx] = float(node.market_cap_weight) if node.market_cap_weight is not None else (1.0 / max(n, 1))
        is_financial_hub[idx] = node.type in FINANCIAL_HUB_TYPES or node.id in {"rates", "credit", "regional_banks", "liquidity"}
        baseline_stress[idx] = float(node.stress)

    cw_sum = credit_weight.sum()
    if cw_sum > 1e-12:
        credit_weight = credit_weight / cw_sum

    return NetworkOperators(
        node_ids=node_ids,
        node_index=node_index,
        node_types=node_types,
        a_raw=a_raw,
        a_tilde=a_tilde,
        g_alloc=g_alloc,
        delay_matrix=delay_matrix,
        confidence_matrix=confidence_matrix,
        sign_matrix=sign_matrix,
        sigma=sigma,
        buffer_init=buffer_init,
        buffer_regen=buffer_regen,
        buffer_deplete=buffer_deplete,
        decay_sup=decay_sup,
        decay_dem=decay_dem,
        decay_fin=decay_fin,
        icr_base=icr_base,
        rollover_1y=rollover_1y,
        avg_coupon=avg_coupon,
        leverage=leverage,
        credit_weight=credit_weight,
        is_financial_hub=is_financial_hub,
        baseline_stress=baseline_stress,
    )


def build_operators_from_io_flows(
    node_ids: list[str],
    intermediate_flows_z: np.ndarray,
    gross_output_y: np.ndarray,
    *,
    node_types: list[NodeType] | None = None,
    sigma_overrides: dict[str, float] | None = None,
    delays: np.ndarray | None = None,
    icr_overrides: dict[str, float] | None = None,
) -> NetworkOperators:
    """Build exact Leontief (A) and Ghosh (G) operators directly from an empirical I-O flow table (Z, Y).

    Parameters
    ----------
    intermediate_flows_z : ndarray of shape (N, N)
        Z[k, i] = intermediate flow supplied by industry/bloc k to user i (non-negative).
    gross_output_y : ndarray of shape (N,)
        Y[i] = total gross output of node i (strictly positive).
    """
    z = np.asarray(intermediate_flows_z, dtype=np.float64)
    y = np.asarray(gross_output_y, dtype=np.float64)
    n = len(node_ids)
    if z.shape != (n, n) or y.shape != (n,):
        raise ValueError(f"Expected Z shape ({n}, {n}) and Y shape ({n},); got {z.shape}, {y.shape}")
    if np.any(z < 0) or np.any(y <= 0):
        raise ValueError("Intermediate flows Z must be non-negative and gross output Y must be strictly positive.")

    # Classical Leontief technical coefficients: A[k, i] = Z[k, i] / Y[i]
    a_leontief = z / y[None, :]
    # Classical Ghosh allocation coefficients: G[i, k] = Z[i, k] / Y[i]
    g_ghosh = z / y[:, None]

    # Normalized input share weights for CES bottleneck aggregation
    col_sums = a_leontief.sum(axis=0, keepdims=True)
    a_tilde = np.where(col_sums > 1e-12, a_leontief / np.maximum(col_sums, 1.0), 0.0)

    resolved_types = node_types or [NodeType.SECTOR] * n
    sigma = np.array(
        [
            (sigma_overrides or {}).get(nid, DEFAULT_SIGMA_BY_NODE_TYPE.get(resolved_types[idx], 0.55))
            for idx, nid in enumerate(node_ids)
        ],
        dtype=np.float64,
    )
    icr = np.array(
        [(icr_overrides or {}).get(nid, 4.0) for nid in node_ids],
        dtype=np.float64,
    )
    delay_mat = np.zeros((n, n), dtype=np.int32) if delays is None else np.asarray(delays, dtype=np.int32)
    conf_mat = np.where(z > 0, 0.90, 0.0)
    sign_mat = np.ones((n, n), dtype=np.float64)
    cw = y / y.sum()

    return NetworkOperators(
        node_ids=list(node_ids),
        node_index={nid: idx for idx, nid in enumerate(node_ids)},
        node_types=resolved_types,
        a_raw=a_leontief,
        a_tilde=a_tilde,
        g_alloc=g_ghosh,
        delay_matrix=delay_mat,
        confidence_matrix=conf_mat,
        sign_matrix=sign_mat,
        sigma=sigma,
        buffer_init=np.full(n, 0.55, dtype=np.float64),
        buffer_regen=np.full(n, 0.14, dtype=np.float64),
        buffer_deplete=np.full(n, 0.45, dtype=np.float64),
        decay_sup=np.full(n, 0.18, dtype=np.float64),
        decay_dem=np.full(n, 0.20, dtype=np.float64),
        decay_fin=np.full(n, 0.15, dtype=np.float64),
        icr_base=icr,
        rollover_1y=np.full(n, 0.25, dtype=np.float64),
        avg_coupon=np.full(n, 0.048, dtype=np.float64),
        leverage=np.full(n, 2.2, dtype=np.float64),
        credit_weight=cw,
        is_financial_hub=np.array([t in FINANCIAL_HUB_TYPES for t in resolved_types], dtype=bool),
        baseline_stress=np.full(n, 0.20, dtype=np.float64),
    )

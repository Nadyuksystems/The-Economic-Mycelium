"""Spectral stability, Ihara non-backtracking cycle analysis, and exact Jacobian sensitivities.

Provides two complementary spectral diagnostics for economic contagion networks:
1. Instantaneous Dynamical Jacobian J(x_t) -> spectral radius rho(J), regime
   classification (absorptive vs. fragile_critical vs. supercritical_cascade),
   and Neumann amplification multiplier ||(I - J)^{-1}||_1.
2. Weighted Ihara / Hashimoto Non-Backtracking Matrix B -> dominant eigenvalue rho(B)
   (reciprocal of the leading real pole of the graph's Ihara zeta function),
   contagion percolation threshold 1/rho(B), and true multi-node feedback cycle edges
   without artificial 2-node edge ping-ponging.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from .operators import NetworkOperators
from .solver import (
    CoupledDynamicsConfig,
    _initial_latent_state,
    _sigmoid,
    project_observable_stress,
    step_coupled_batch,
)


@dataclass(frozen=True)
class SpectralRegimeReport:
    jacobian_spectral_radius: float
    regime: Literal["absorptive", "fragile_critical", "supercritical_cascade"]
    neumann_amplification: float | None
    top_amplifying_nodes: list[tuple[str, float]]
    ihara_nonbacktracking_radius: float
    percolation_threshold: float | None
    has_feedback_cycles: bool
    top_cycle_edges: list[tuple[str, str, float]]


def compute_ihara_nonbacktracking_metrics(
    ops: NetworkOperators,
    edge_threshold: float = 1e-6,
) -> tuple[float, float | None, bool, list[tuple[str, str, float]]]:
    """Build weighted directed Hashimoto non-backtracking matrix B and extract its dominant spectrum.

    For directed edges e1 = (u -> v) and e2 = (v -> w):
        B[e1, e2] = sqrt(w_{e1} * w_{e2})   if v == start(e2) and w != u
                  = 0                      otherwise (eliminates trivial u <-> v backtracking)

    The leading eigenvalue rho(B) gives the reciprocal of the dominant pole of the
    graph's weighted Ihara zeta function det(I - u B)^{-1}.
    """
    n = len(ops.node_ids)
    edges: list[tuple[int, int, float]] = []
    for k in range(n):
        for i in range(n):
            w = float(abs(ops.a_raw[k, i]))
            if w > edge_threshold and k != i:
                edges.append((k, i, w))

    m = len(edges)
    if m == 0:
        return 0.0, None, False, []

    b_mat = np.zeros((m, m), dtype=np.float64)
    for idx1, (u, v, w1) in enumerate(edges):
        for idx2, (v2, w_node, w2) in enumerate(edges):
            if v == v2 and w_node != u:
                b_mat[idx1, idx2] = float(np.sqrt(w1 * w2))

    eigvals, eigvecs = np.linalg.eig(b_mat)
    mags = np.abs(eigvals)
    dom_idx = int(np.argmax(mags))
    rho_b = float(mags[dom_idx])

    has_cycles = rho_b > 1e-6
    threshold = round(1.0 / rho_b, 4) if has_cycles else None

    top_edges: list[tuple[str, str, float]] = []
    if has_cycles:
        dom_vec = np.abs(eigvecs[:, dom_idx])
        norm = float(np.linalg.norm(dom_vec))
        if norm > 1e-12:
            dom_vec = dom_vec / norm
        ranked = np.argsort(dom_vec)[::-1][:6]
        for e_idx in ranked:
            score = float(dom_vec[e_idx])
            if score > 1e-4:
                u, v, _ = edges[int(e_idx)]
                top_edges.append((ops.node_ids[u], ops.node_ids[v], round(score, 4)))

    return round(rho_b, 4), threshold, has_cycles, top_edges


def compute_step_jacobian(
    ops: NetworkOperators,
    state_x: np.ndarray,
    cfg: CoupledDynamicsConfig,
    eps: float = 1e-5,
) -> np.ndarray:
    """Compute instantaneous 3N x 3N linearized Jacobian J = dF_pressure / dx_pressure at state_x.

    Evaluated on the smooth C^inf latent pressure subspace [s_sup, s_dem, s_fin] with
    buffers held at state_x[:, 3], using central differences accurate to O(eps^2).
    """
    n = len(ops.node_ids)
    dim = 3 * n
    j_mat = np.zeros((dim, dim), dtype=np.float64)
    zero_shock = np.zeros((1, n, 3), dtype=np.float64)
    base_haz = _sigmoid(-cfg.icr_hazard_steepness * (ops.icr_base[None, :] - cfg.icr_threshold))

    def eval_next_flat(x_mat: np.ndarray) -> np.ndarray:
        # Repeat state_x across history window so heterogeneous delays see local fixed state
        max_d = int(ops.delay_matrix.max()) if n > 0 else 0
        hist = np.broadcast_to(x_mat[None, None, :, :], (max_d + 1, 1, n, 4)).copy()
        nxt, _, _ = step_coupled_batch(
            history=hist,
            t=max_d,
            shock_t=zero_shock,
            ops=ops,
            cfg=cfg,
            baseline_hazard=base_haz,
        )
        return nxt[0, :, :3].reshape(dim)

    for col in range(dim):
        node_idx = col // 3
        chan_idx = col % 3
        x_plus = state_x.copy()
        x_minus = state_x.copy()
        x_plus[node_idx, chan_idx] += eps
        x_minus[node_idx, chan_idx] = max(0.0, x_minus[node_idx, chan_idx] - eps)
        actual_span = x_plus[node_idx, chan_idx] - x_minus[node_idx, chan_idx]
        if actual_span > 1e-12:
            j_mat[:, col] = (eval_next_flat(x_plus) - eval_next_flat(x_minus)) / actual_span

    return j_mat


def analyze_spectral_regime(
    ops: NetworkOperators,
    state_x: np.ndarray | None = None,
    config: CoupledDynamicsConfig | None = None,
) -> SpectralRegimeReport:
    """Compute full Jacobian spectral stability + Ihara non-backtracking cycle diagnostics."""
    cfg = config or CoupledDynamicsConfig()
    x_eval = _initial_latent_state(ops, cfg) if state_x is None else state_x
    n = len(ops.node_ids)

    j_mat = compute_step_jacobian(ops, x_eval, cfg)
    eigvals, eigvecs = np.linalg.eig(j_mat)
    mags = np.abs(eigvals)
    dom_idx = int(np.argmax(mags)) if mags.size else 0
    rho_j = float(mags[dom_idx]) if mags.size else 0.0

    if rho_j < 0.80:
        regime: Literal["absorptive", "fragile_critical", "supercritical_cascade"] = "absorptive"
    elif rho_j < 1.0:
        regime = "fragile_critical"
    else:
        regime = "supercritical_cascade"

    neumann_amp: float | None = None
    if rho_j < 0.99 and j_mat.size > 0:
        try:
            inv_mat = np.linalg.inv(np.eye(3 * n) - j_mat)
            neumann_amp = round(float(np.linalg.norm(inv_mat, ord=1)), 4)
        except np.linalg.LinAlgError:
            neumann_amp = None

    # Aggregate dominant eigenvector magnitude per node
    top_nodes: list[tuple[str, float]] = []
    if eigvecs.size > 0:
        dom_vec = np.abs(eigvecs[:, dom_idx]).reshape(n, 3)
        node_scores = np.linalg.norm(dom_vec, axis=1)
        total_norm = float(np.linalg.norm(node_scores))
        if total_norm > 1e-12:
            node_scores = node_scores / total_norm
        for idx in np.argsort(node_scores)[::-1][:5]:
            top_nodes.append((ops.node_ids[int(idx)], round(float(node_scores[idx]), 4)))

    rho_b, perc_thresh, has_cycles, top_cycle_edges = compute_ihara_nonbacktracking_metrics(ops)

    return SpectralRegimeReport(
        jacobian_spectral_radius=round(rho_j, 4),
        regime=regime,
        neumann_amplification=neumann_amp,
        top_amplifying_nodes=top_nodes,
        ihara_nonbacktracking_radius=rho_b,
        percolation_threshold=perc_thresh,
        has_feedback_cycles=has_cycles,
        top_cycle_edges=top_cycle_edges,
    )


def compute_exact_shock_sensitivity(
    ops: NetworkOperators,
    source_node_id: str,
    shock_magnitude: float = 0.5,
    config: CoupledDynamicsConfig | None = None,
    eps: float = 1e-4,
) -> dict[str, float]:
    """Compute exact marginal sensitivity dS_j(T) / du_source(0) via central differentiation on the smooth V2 solver."""
    cfg = config or CoupledDynamicsConfig()
    src_idx = ops.node_index.get(source_node_id)
    if src_idx is None:
        return {}

    n = len(ops.node_ids)
    from .solver import run_coupled_dynamics_batch, shock_channel_weights

    cs, cd, cf = shock_channel_weights(ops.node_types[src_idx])
    batch = np.zeros((2, n, 3), dtype=np.float64)
    mag_plus = (shock_magnitude + eps) * 1.15
    mag_minus = max(0.0, shock_magnitude - eps) * 1.15
    span = (mag_plus - mag_minus) / 1.15

    batch[0, src_idx] = [mag_plus * cs, mag_plus * cd, mag_plus * cf]
    batch[1, src_idx] = [mag_minus * cs, mag_minus * cd, mag_minus * cf]

    final_obs = run_coupled_dynamics_batch(ops, batch, cfg)  # (2, N)
    deriv = (final_obs[0] - final_obs[1]) / max(span, 1e-12)
    return {ops.node_ids[i]: round(float(deriv[i]), 4) for i in range(n)}

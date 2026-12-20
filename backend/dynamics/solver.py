"""Coupled 4-state nonlinear production-financial dynamical solver (Economic Mycelium V2).

State vector per node i at discrete wave t:
    x_i(t) = [s_sup(t), s_dem(t), s_fin(t), b(t)]

Key mathematical properties:
1. Smooth C^inf operators everywhere (softplus, CES power-mean bottleneck, logistic ICR
   financial hazard, tanh observable projection) -> no hard [0, 1] clamping kinks.
2. Bi-directional causality: supply bottlenecks propagate forward along input coefficients
   A_tilde with short-run CES complementarity (sigma < 1), while demand contractions
   propagate backward along Ghosh customer allocation shares G.
3. Endogenous closed-loop financial accelerator: real-economy revenue/supply pressure +
   refinancing spread shifts erode stressed ICR, triggering nonlinear financial distress
   that feeds back into working-capital supply capacity and credit intermediaries.
4. Supports both single-run trajectory tracing and vectorized (B, N, 4) NumPy batches
   for fast correlated heavy-tail Monte Carlo ensembles.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from ..contracts import EconomicEvent, NodeType
from .operators import NetworkOperators


@dataclass(frozen=True)
class CoupledDynamicsConfig:
    """Hyperparameters governing the coupled dynamical recurrence."""

    steps: int = 4
    supply_gain: float = 0.85
    demand_gain: float = 0.65
    financial_to_supply_coupling: float = 0.22
    supply_to_demand_spillover: float = 0.25
    financial_feedback_gain: float = 0.35
    buffer_shield_weight: float = 0.30
    softplus_beta: float = 12.0
    ebitda_erosion_beta: float = 0.55
    ebitda_supply_weight: float = 0.65
    icr_threshold: float = 1.50
    icr_hazard_steepness: float = 2.40
    icr_hazard_weight: float = 0.45
    rate_to_spread_scale: float = 0.035  # 350 bps at unit financial-hub stress
    # Observable composite weights mapping latent [s_sup, s_dem, s_fin] -> tanh -> [0, 1)
    w_sup: float = 0.55
    w_dem: float = 0.45
    w_fin: float = 0.55


@dataclass(frozen=True)
class CoupledTrajectory:
    """Full dynamical trajectory over steps t = 0..T."""

    node_ids: list[str]
    # states[t, i, c] where c in {0: s_sup, 1: s_dem, 2: s_fin, 3: buffer}
    states: np.ndarray
    # observable_stress[t, i] in [0, 1)
    observable_stress: np.ndarray
    # icr_series[t, i] stressed interest coverage ratio at each step
    icr_series: np.ndarray
    # edge_flows[t, k, i] active net transmission along directed edge k -> i at step t
    edge_flows: np.ndarray


def _softplus(z: np.ndarray, beta: float) -> np.ndarray:
    """Numerically stable softplus_beta(z) = (1/beta) * log(1 + exp(beta * z))."""
    bz = beta * z
    return np.where(bz > 30.0, z, np.log1p(np.exp(np.clip(bz, -60.0, 30.0))) / beta)


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -40.0, 40.0)))


def shock_channel_weights(node_type: NodeType) -> tuple[float, float, float]:
    """Map an EconomicEvent shock onto (supply, demand, financial) latent channels."""
    if node_type in (NodeType.CORRIDOR, NodeType.SUPPLY_CHAIN, NodeType.COMMODITY):
        return (0.85, 0.10, 0.05)
    if node_type in (NodeType.POLICY, NodeType.FUNDING, NodeType.FINANCIAL, NodeType.SENTIMENT):
        return (0.10, 0.15, 0.75)
    if node_type in (NodeType.HOUSEHOLD, NodeType.REAL_ASSET):
        return (0.15, 0.65, 0.20)
    return (0.40, 0.35, 0.25)


def _initial_latent_state(ops: NetworkOperators, cfg: CoupledDynamicsConfig) -> np.ndarray:
    """Invert baseline observable stress into calm latent starting state [N, 4]."""
    n = len(ops.node_ids)
    x0 = np.zeros((n, 4), dtype=np.float64)
    # Invert S_0 = tanh(sum w_c * s_c) proportionally across node's natural channels
    s0_clamped = np.clip(ops.baseline_stress, 0.0, 0.98)
    total_latent = np.arctanh(s0_clamped)
    w_norm = cfg.w_sup + cfg.w_dem + cfg.w_fin
    for idx, ntype in enumerate(ops.node_types):
        cs, cd, cf = shock_channel_weights(ntype)
        denom = max(1e-6, cfg.w_sup * cs + cfg.w_dem * cd + cfg.w_fin * cf)
        scale = total_latent[idx] / denom
        x0[idx, 0] = scale * cs
        x0[idx, 1] = scale * cd
        x0[idx, 2] = scale * cf
        x0[idx, 3] = ops.buffer_init[idx]
    return x0


def _build_shock_tensor(
    ops: NetworkOperators,
    event: EconomicEvent,
    steps: int,
) -> np.ndarray:
    """Build exogenous shock tensor U of shape (steps + 1, N, 3) for (sup, dem, fin)."""
    n = len(ops.node_ids)
    u = np.zeros((steps + 1, n, 3), dtype=np.float64)
    for shock in event.shocks:
        idx = ops.node_index.get(shock.nodeId)
        if idx is None:
            continue
        cs, cd, cf = shock_channel_weights(ops.node_types[idx])
        first_step = shock.delay + 1
        last_step = min(steps, first_step + shock.duration - 1)
        for t in range(first_step, last_step + 1):
            if 1 <= t <= steps:
                # Scale exogenous shock so unit shock maps cleanly into latent pressure space
                mag = float(shock.shock) * 1.15
                u[t, idx, 0] += mag * cs
                u[t, idx, 1] += mag * cd
                u[t, idx, 2] += mag * cf
    return u


def _ces_bottleneck_batch(
    upstream_pressure: np.ndarray,
    a_tilde: np.ndarray,
    sigma: np.ndarray,
    sign_matrix: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute CES downstream bottleneck Phi_CES for batch shape (B, N, N).

    upstream_pressure[b, k, i] >= 0 is the buffer-penetrating pressure from supplier k to buyer i.
    Returns:
      phi_ces: shape (B, N)
      edge_contrib: shape (B, N, N) individual edge contribution proxy for causal tracing
    """
    # Separate pressure (+1) and relief (-1) edges cleanly
    pos_mask = sign_matrix > 0
    neg_mask = sign_matrix < 0

    a_pos = np.where(pos_mask, a_tilde, 0.0)[None, :, :]  # (1, N, N)
    a_neg = np.where(neg_mask, a_tilde, 0.0)[None, :, :]  # (1, N, N)

    # Exponent q_i = (1 - sigma_i) / sigma_i; clamp sigma away from 1.0 to avoid 0/0
    q = (1.0 - sigma) / np.maximum(sigma, 0.08)  # (N,)
    near_linear = np.abs(sigma - 1.0) < 0.05
    q_safe = np.where(near_linear, 1.0, q)[None, None, :]  # (1, 1, N)

    # Term = 1 + upstream_pressure (for pressure edges)
    base = 1.0 + np.maximum(0.0, upstream_pressure)  # (B, N, N)

    # Numerically stable power mean via log-space rescaling along axis=1 (suppliers k)
    col_weight_sum = a_pos.sum(axis=1, keepdims=True)  # (1, 1, N)
    has_inputs = col_weight_sum > 1e-12

    # Weighted average of base^q over active positive suppliers, with residual weight on 1.0
    # so sparse nodes don't artificially inflate a single tiny edge to 100% weight
    residual_weight = np.maximum(0.0, 1.0 - col_weight_sum)  # (1, 1, N)

    log_base = np.log(base)  # >= 0
    scaled_log = np.clip(q_safe * log_base, -40.0, 40.0)  # (B, N, N)
    max_log = np.maximum(0.0, np.max(np.where(a_pos > 0, scaled_log, -np.inf), axis=1, keepdims=True))
    max_log = np.where(np.isfinite(max_log), max_log, 0.0)

    weighted_exp = np.sum(a_pos * np.exp(scaled_log - max_log), axis=1, keepdims=True)
    total_exp = weighted_exp + residual_weight * np.exp(-max_log)
    log_mean = max_log + np.log(np.maximum(total_exp, 1e-30))
    phi_power = np.exp(log_mean / q_safe) - 1.0  # (B, 1, N)

    # Linear limit when sigma ~ 1
    phi_linear = np.sum(a_pos * upstream_pressure, axis=1, keepdims=True)
    phi_pos = np.where(near_linear[None, None, :], phi_linear, phi_power)[:, 0, :]
    phi_pos = np.where(has_inputs[0, 0, :][None, :], phi_pos, 0.0)

    # Relief edges act additively to reduce pressure
    phi_relief = np.sum(a_neg * upstream_pressure, axis=1)
    phi_net = phi_pos - 0.5 * phi_relief

    # Proportional edge attribution matching phi_pos + relief
    raw_edge_share = a_pos * np.exp(scaled_log - max_log)
    raw_edge_sum = np.maximum(np.sum(raw_edge_share, axis=1, keepdims=True), 1e-12)
    edge_contrib_pos = (raw_edge_share / raw_edge_sum) * phi_pos[:, None, :]
    edge_contrib = np.where(pos_mask[None, :, :], edge_contrib_pos, -0.5 * a_neg * upstream_pressure)
    return phi_net, edge_contrib


def step_coupled_batch(
    history: np.ndarray,
    t: int,
    shock_t: np.ndarray,
    ops: NetworkOperators,
    cfg: CoupledDynamicsConfig,
    *,
    sigma_batch: np.ndarray | None = None,
    baseline_hazard: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Advance batch state by one discrete wave t -> t+1.

    Parameters
    ----------
    history : ndarray of shape (T+1, B, N, 4)
        Full history up to step t (needed for heterogeneous edge delays Delta[k, i]).
    t : int
        Current step index (producing t+1).
    shock_t : ndarray of shape (B, N, 3)
        Exogenous shock arriving at step t+1.
    """
    prev = history[t]  # (B, N, 4)
    b_size, n, _ = prev.shape
    s_sup = prev[:, :, 0]
    s_dem = prev[:, :, 1]
    s_fin = prev[:, :, 2]
    buf = prev[:, :, 3]

    # Build delayed supplier-state tensor delayed_sup[b, k, i] = s_sup[t - delay[k, i], b, k]
    # and delayed customer-demand tensor delayed_dem[b, i, k] = s_dem[t - delay[i, k], b, k]
    max_delay = int(ops.delay_matrix.max()) if n > 0 else 0
    if max_delay == 0:
        delayed_sup = np.broadcast_to(s_sup[:, :, None], (b_size, n, n))
        delayed_dem = np.broadcast_to(s_dem[:, None, :], (b_size, n, n))
        delayed_sup_for_dem = np.broadcast_to(s_sup[:, None, :], (b_size, n, n))
    else:
        delayed_sup = np.zeros((b_size, n, n), dtype=np.float64)
        delayed_dem = np.zeros((b_size, n, n), dtype=np.float64)
        delayed_sup_for_dem = np.zeros((b_size, n, n), dtype=np.float64)
        for d in range(max_delay + 1):
            mask = ops.delay_matrix == d
            if not np.any(mask):
                continue
            src_t = max(0, t - d)
            sup_slice = history[src_t, :, :, 0]  # (B, N)
            dem_slice = history[src_t, :, :, 1]  # (B, N)
            delayed_sup = np.where(mask[None, :, :], sup_slice[:, :, None], delayed_sup)
            delayed_dem = np.where(mask[None, :, :], dem_slice[:, None, :], delayed_dem)
            delayed_sup_for_dem = np.where(mask[None, :, :], sup_slice[:, None, :], delayed_sup_for_dem)

    # 1. Buffer-shielded upstream pressure & CES bottleneck cascade
    # Subtract baseline softplus(0 - shield*b) so zero shock produces zero phantom cascade
    shield = cfg.buffer_shield_weight * buf[:, None, :]  # (B, 1, N)
    p_ki = np.maximum(
        0.0,
        _softplus(delayed_sup - shield, cfg.softplus_beta) - _softplus(-shield, cfg.softplus_beta),
    )
    sigma_eff = ops.sigma if sigma_batch is None else sigma_batch
    if sigma_eff.ndim == 1:
        phi_ces, edge_flows = _ces_bottleneck_batch(p_ki, ops.a_tilde, sigma_eff, ops.sign_matrix)
    else:
        # Per-batch sigma uncertainty: average over batch slice cleanly
        phi_ces = np.zeros((b_size, n), dtype=np.float64)
        edge_flows = np.zeros((b_size, n, n), dtype=np.float64)
        for bi in range(b_size):
            p_b, e_b = _ces_bottleneck_batch(p_ki[bi : bi + 1], ops.a_tilde, sigma_eff[bi], ops.sign_matrix)
            phi_ces[bi] = p_b[0]
            edge_flows[bi] = e_b[0]

    # 2. Upstream Leontief demand-pull contraction along Ghosh allocation G[i, k]
    g_signed = ops.g_alloc * ops.sign_matrix  # (N, N)
    psi_dem = np.sum(
        g_signed[None, :, :] * (delayed_dem + cfg.supply_to_demand_spillover * delayed_sup_for_dem),
        axis=2,
    )

    # 3. Endogenous Financial Accelerator (ICR erosion + refinancing spread + credit-hub feedback)
    hub_mask = ops.is_financial_hub
    if np.any(hub_mask):
        hub_fin_stress = np.mean(s_fin[:, hub_mask], axis=1, keepdims=True)  # (B, 1)
    else:
        hub_fin_stress = np.zeros((b_size, 1), dtype=np.float64)

    # Refinancing spread widens with financial-hub stress & leverage
    delta_r_eff = cfg.rate_to_spread_scale * hub_fin_stress * (0.7 + 0.3 * (ops.leverage[None, :] / 2.5))
    ebitda_factor = np.exp(-cfg.ebitda_erosion_beta * (s_dem + cfg.ebitda_supply_weight * s_sup))
    interest_mult = 1.0 + ops.rollover_1y[None, :] * (delta_r_eff / np.maximum(ops.avg_coupon[None, :], 0.01))
    icr_t = np.maximum(0.10, (ops.icr_base[None, :] * ebitda_factor) / interest_mult)

    raw_hazard = _sigmoid(-cfg.icr_hazard_steepness * (icr_t - cfg.icr_threshold))
    base_haz = (
        _sigmoid(-cfg.icr_hazard_steepness * (ops.icr_base[None, :] - cfg.icr_threshold))
        if baseline_hazard is None
        else baseline_hazard
    )
    excess_hazard = np.maximum(0.0, raw_hazard - base_haz)

    # Credit-intermediary feedback from aggregate borrower distress
    agg_borrower_distress = np.sum(ops.credit_weight[None, :] * s_fin, axis=1, keepdims=True)
    hub_feedback = np.where(hub_mask[None, :], cfg.financial_feedback_gain * agg_borrower_distress, 0.0)

    # 4. State updates (contractive dissipation + nonlinear coupling + exogenous shocks)
    next_sup = np.maximum(
        0.0,
        (1.0 - ops.decay_sup[None, :]) * s_sup
        + cfg.supply_gain * phi_ces
        + cfg.financial_to_supply_coupling * s_fin
        + shock_t[:, :, 0],
    )
    next_dem = np.maximum(
        0.0,
        (1.0 - ops.decay_dem[None, :]) * s_dem
        + cfg.demand_gain * psi_dem
        + shock_t[:, :, 1],
    )
    next_fin = np.maximum(
        0.0,
        (1.0 - ops.decay_fin[None, :]) * s_fin
        + cfg.icr_hazard_weight * excess_hazard
        + hub_feedback
        + shock_t[:, :, 2],
    )

    # 5. Inventory / buffer depletion & regeneration
    incoming_load = np.sum(ops.a_tilde[None, :, :] * np.maximum(0.0, delayed_sup), axis=1)
    next_buf = np.clip(
        buf + ops.buffer_regen[None, :] * (1.0 - buf) - ops.buffer_deplete[None, :] * incoming_load,
        0.0,
        1.0,
    )

    next_state = np.stack([next_sup, next_dem, next_fin, next_buf], axis=-1)
    return next_state, icr_t, edge_flows


def project_observable_stress(states: np.ndarray, cfg: CoupledDynamicsConfig) -> np.ndarray:
    """Smooth C^inf tanh projection from latent [s_sup, s_dem, s_fin] into [0, 1)."""
    latent_score = (
        cfg.w_sup * states[..., 0]
        + cfg.w_dem * states[..., 1]
        + cfg.w_fin * states[..., 2]
    )
    return np.tanh(np.maximum(0.0, latent_score))


def run_coupled_dynamics(
    ops: NetworkOperators,
    event: EconomicEvent,
    config: CoupledDynamicsConfig | None = None,
) -> CoupledTrajectory:
    """Run deterministic coupled 4-state dynamics for a single EconomicEvent."""
    cfg = config or CoupledDynamicsConfig()
    steps = max(0, int(cfg.steps))
    n = len(ops.node_ids)

    x0 = _initial_latent_state(ops, cfg)
    u = _build_shock_tensor(ops, event, steps)  # (T+1, N, 3)

    history = np.zeros((steps + 1, 1, n, 4), dtype=np.float64)
    history[0, 0] = x0
    icr_series = np.zeros((steps + 1, n), dtype=np.float64)
    icr_series[0] = ops.icr_base
    edge_flows = np.zeros((steps + 1, n, n), dtype=np.float64)

    base_haz = _sigmoid(-cfg.icr_hazard_steepness * (ops.icr_base[None, :] - cfg.icr_threshold))

    for t in range(steps):
        next_state, icr_t, e_flows = step_coupled_batch(
            history=history,
            t=t,
            shock_t=u[t + 1 : t + 2],
            ops=ops,
            cfg=cfg,
            baseline_hazard=base_haz,
        )
        history[t + 1] = next_state
        icr_series[t + 1] = icr_t[0]
        edge_flows[t + 1] = e_flows[0]

    states_single = history[:, 0, :, :]  # (T+1, N, 4)
    obs = project_observable_stress(states_single, cfg)
    return CoupledTrajectory(
        node_ids=ops.node_ids,
        states=states_single,
        observable_stress=obs,
        icr_series=icr_series,
        edge_flows=edge_flows,
    )


def _try_import_rust_core():
    try:
        import _mycelium_core  # type: ignore[import-not-found]
        return _mycelium_core
    except ImportError:
        return None


def get_dynamics_backend_name() -> str:
    rust_mod = _try_import_rust_core()
    if rust_mod is not None:
        return str(rust_mod.backend_info())
    return "numpy (vectorized Python fallback)"


def run_coupled_dynamics_batch(
    ops: NetworkOperators,
    shock_batch: np.ndarray,
    config: CoupledDynamicsConfig | None = None,
    *,
    sigma_batch: np.ndarray | None = None,
    use_rust: bool | None = None,
) -> np.ndarray:
    """Vectorized batch solver returning final observable stress of shape (B, N).

    Automatically dispatches to the compiled Rust + rayon `_mycelium_core` extension
    when installed (and `sigma_batch is None`), falling back seamlessly to NumPy.

    Parameters
    ----------
    shock_batch : ndarray of shape (B, N, 3)
        Initial wave-1 exogenous shocks across B Monte Carlo trajectories.
    """
    cfg = config or CoupledDynamicsConfig()
    steps = max(1, int(cfg.steps))
    b_size, n, _ = shock_batch.shape

    x0 = _initial_latent_state(ops, cfg)

    rust_mod = _try_import_rust_core() if (use_rust is not False and sigma_batch is None) else None
    if rust_mod is not None:
        flat = rust_mod.run_coupled_batch_rs(
            n,
            b_size,
            steps,
            np.ascontiguousarray(ops.a_tilde, dtype=np.float64).ravel().tolist(),
            np.ascontiguousarray(ops.g_alloc, dtype=np.float64).ravel().tolist(),
            np.ascontiguousarray(ops.sign_matrix, dtype=np.float64).ravel().tolist(),
            np.ascontiguousarray(ops.delay_matrix, dtype=np.int32).ravel().tolist(),
            np.ascontiguousarray(ops.sigma, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.buffer_regen, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.buffer_deplete, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.decay_sup, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.decay_dem, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.decay_fin, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.icr_base, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.rollover_1y, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.avg_coupon, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.leverage, dtype=np.float64).tolist(),
            np.ascontiguousarray(ops.credit_weight, dtype=np.float64).tolist(),
            [1 if flag else 0 for flag in ops.is_financial_hub],
            np.ascontiguousarray(x0, dtype=np.float64).ravel().tolist(),
            np.ascontiguousarray(shock_batch, dtype=np.float64).ravel().tolist(),
            float(cfg.supply_gain),
            float(cfg.demand_gain),
            float(cfg.financial_to_supply_coupling),
            float(cfg.supply_to_demand_spillover),
            float(cfg.financial_feedback_gain),
            float(cfg.buffer_shield_weight),
            float(cfg.softplus_beta),
            float(cfg.ebitda_erosion_beta),
            float(cfg.ebitda_supply_weight),
            float(cfg.icr_threshold),
            float(cfg.icr_hazard_steepness),
            float(cfg.icr_hazard_weight),
            float(cfg.rate_to_spread_scale),
            float(cfg.w_sup),
            float(cfg.w_dem),
            float(cfg.w_fin),
        )
        return np.asarray(flat, dtype=np.float64).reshape(b_size, n)

    history = np.zeros((steps + 1, b_size, n, 4), dtype=np.float64)
    history[0] = x0[None, :, :]
    zero_shock = np.zeros_like(shock_batch)
    base_haz = _sigmoid(-cfg.icr_hazard_steepness * (ops.icr_base[None, :] - cfg.icr_threshold))

    for t in range(steps):
        u_step = shock_batch if t == 0 else zero_shock
        next_state, _, _ = step_coupled_batch(
            history=history,
            t=t,
            shock_t=u_step,
            ops=ops,
            cfg=cfg,
            sigma_batch=sigma_batch,
            baseline_hazard=base_haz,
        )
        history[t + 1] = next_state

    return project_observable_stress(history[steps], cfg)

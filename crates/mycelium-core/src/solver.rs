//! Pure-Rust coupled 4-state production-financial dynamical solver.
//!
//! Zero Python dependencies in this module so the exact same numerical kernel
//! compiles to both native Python extensions (PyO3 + rayon) and WebAssembly.

#[cfg(feature = "parallel")]
use rayon::prelude::*;

#[derive(Clone, Debug)]
pub struct SolverConfig {
    pub steps: usize,
    pub supply_gain: f64,
    pub demand_gain: f64,
    pub financial_to_supply_coupling: f64,
    pub supply_to_demand_spillover: f64,
    pub financial_feedback_gain: f64,
    pub buffer_shield_weight: f64,
    pub softplus_beta: f64,
    pub ebitda_erosion_beta: f64,
    pub ebitda_supply_weight: f64,
    pub icr_threshold: f64,
    pub icr_hazard_steepness: f64,
    pub icr_hazard_weight: f64,
    pub rate_to_spread_scale: f64,
    pub w_sup: f64,
    pub w_dem: f64,
    pub w_fin: f64,
}

#[derive(Clone, Debug)]
pub struct NetworkParams {
    pub n: usize,
    pub a_tilde: Vec<f64>,      // length N*N, row-major [k * N + i]
    pub g_alloc: Vec<f64>,      // length N*N, row-major [i * N + k]
    pub sign_matrix: Vec<f64>,  // length N*N, +1 or -1
    pub delay_matrix: Vec<i32>, // length N*N
    pub sigma: Vec<f64>,        // length N
    pub buffer_regen: Vec<f64>,
    pub buffer_deplete: Vec<f64>,
    pub decay_sup: Vec<f64>,
    pub decay_dem: Vec<f64>,
    pub decay_fin: Vec<f64>,
    pub icr_base: Vec<f64>,
    pub rollover_1y: Vec<f64>,
    pub avg_coupon: Vec<f64>,
    pub leverage: Vec<f64>,
    pub credit_weight: Vec<f64>,
    pub is_financial_hub: Vec<u8>, // 0 or 1
    pub x0: Vec<f64>,              // length N*4, [s_sup, s_dem, s_fin, buf]
}

#[inline]
fn softplus(z: f64, beta: f64) -> f64 {
    let bz = beta * z;
    if bz > 30.0 {
        z
    } else if bz < -60.0 {
        0.0
    } else {
        bz.exp().ln_1p() / beta
    }
}

#[inline]
fn sigmoid(z: f64) -> f64 {
    let c = z.clamp(-40.0, 40.0);
    1.0 / (1.0 + (-c).exp())
}

/// Run a single deterministic trajectory given wave-1 initial shock [N * 3] (or full schedule)
/// and return final observable stress vector of length N.
pub fn run_single_trajectory(
    params: &NetworkParams,
    cfg: &SolverConfig,
    shock_wave1: &[f64],
    base_hazards: &[f64],
) -> Vec<f64> {
    let n = params.n;
    let steps = cfg.steps.max(1);
    let stride_t = n * 4;

    let mut history = vec![0.0_f64; (steps + 1) * stride_t];
    history[..stride_t].copy_from_slice(&params.x0);

    let hub_count: usize = params.is_financial_hub.iter().filter(|&&h| h != 0).count();
    let mut scaled_logs = vec![0.0_f64; n];
    let mut pos_weights = vec![0.0_f64; n];

    for t in 0..steps {
        let prev_offset = t * stride_t;
        let next_offset = (t + 1) * stride_t;

        // Aggregate financial-hub stress & weighted borrower distress from step t
        let mut hub_fin_sum = 0.0_f64;
        let mut agg_borrower_distress = 0.0_f64;
        for i in 0..n {
            let s_fin_i = history[prev_offset + i * 4 + 2];
            agg_borrower_distress += params.credit_weight[i] * s_fin_i;
            if params.is_financial_hub[i] != 0 {
                hub_fin_sum += s_fin_i;
            }
        }
        let hub_fin_stress = if hub_count > 0 {
            hub_fin_sum / (hub_count as f64)
        } else {
            0.0
        };

        for i in 0..n {
            let s_sup = history[prev_offset + i * 4];
            let s_dem = history[prev_offset + i * 4 + 1];
            let s_fin = history[prev_offset + i * 4 + 2];
            let buf = history[prev_offset + i * 4 + 3];

            // 1. Downstream CES bottleneck aggregation over suppliers k -> i
            let sigma_i = params.sigma[i];
            let near_linear = (sigma_i - 1.0).abs() < 0.05;
            let q = if near_linear {
                1.0
            } else {
                (1.0 - sigma_i) / sigma_i.max(0.08)
            };
            let shield = cfg.buffer_shield_weight * buf;
            let base_soft = softplus(-shield, cfg.softplus_beta);

            let mut pos_w_sum = 0.0_f64;
            let mut phi_linear = 0.0_f64;
            let mut phi_relief = 0.0_f64;
            let mut incoming_load = 0.0_f64;
            let mut max_log = 0.0_f64;
            let mut pos_len = 0usize;

            for k in 0..n {
                let idx_ki = k * n + i;
                let w = params.a_tilde[idx_ki];
                if w <= 1e-12 {
                    continue;
                }
                let d = params.delay_matrix[idx_ki].max(0) as usize;
                let src_t = t.saturating_sub(d);
                let sup_k = history[src_t * stride_t + k * 4];
                incoming_load += w * sup_k.max(0.0);

                let p_ki = (softplus(sup_k - shield, cfg.softplus_beta) - base_soft).max(0.0);
                if params.sign_matrix[idx_ki] > 0.0 {
                    pos_w_sum += w;
                    phi_linear += w * p_ki;
                    let sl = (q * (1.0 + p_ki).ln()).clamp(-40.0, 40.0);
                    if sl > max_log {
                        max_log = sl;
                    }
                    scaled_logs[pos_len] = sl;
                    pos_weights[pos_len] = w;
                    pos_len += 1;
                } else {
                    phi_relief += w * p_ki;
                }
            }

            let phi_pos = if pos_w_sum > 1e-12 {
                if near_linear {
                    phi_linear
                } else {
                    let residual = (1.0 - pos_w_sum).max(0.0);
                    let mut acc = residual * (-max_log).exp();
                    for m in 0..pos_len {
                        acc += pos_weights[m] * (scaled_logs[m] - max_log).exp();
                    }
                    let log_mean = max_log + acc.max(1e-30).ln();
                    (log_mean / q).exp() - 1.0
                }
            } else {
                0.0
            };
            let phi_net = phi_pos - 0.5 * phi_relief;

            // 2. Upstream Leontief demand pull along Ghosh allocation G[i, k]
            let mut psi_dem = 0.0_f64;
            for k in 0..n {
                let idx_ik = i * n + k;
                let g = params.g_alloc[idx_ik] * params.sign_matrix[idx_ik];
                if g.abs() <= 1e-12 {
                    continue;
                }
                let d = params.delay_matrix[idx_ik].max(0) as usize;
                let src_t = t.saturating_sub(d);
                let dem_k = history[src_t * stride_t + k * 4 + 1];
                let sup_k = history[src_t * stride_t + k * 4];
                psi_dem += g * (dem_k + cfg.supply_to_demand_spillover * sup_k);
            }

            // 3. Endogenous Financial Accelerator (ICR erosion + refinancing spread)
            let delta_r_eff = cfg.rate_to_spread_scale
                * hub_fin_stress
                * (0.7 + 0.3 * (params.leverage[i] / 2.5));
            let ebitda_factor =
                (-cfg.ebitda_erosion_beta * (s_dem + cfg.ebitda_supply_weight * s_sup)).exp();
            let int_mult = 1.0 + params.rollover_1y[i] * (delta_r_eff / params.avg_coupon[i].max(0.01));
            let icr_t = ((params.icr_base[i] * ebitda_factor) / int_mult).max(0.10);
            let raw_haz = sigmoid(-cfg.icr_hazard_steepness * (icr_t - cfg.icr_threshold));
            let excess_haz = (raw_haz - base_hazards[i]).max(0.0);

            let hub_fb = if params.is_financial_hub[i] != 0 {
                cfg.financial_feedback_gain * agg_borrower_distress
            } else {
                0.0
            };

            let (u_sup, u_dem, u_fin) = if t == 0 {
                (
                    shock_wave1[i * 3],
                    shock_wave1[i * 3 + 1],
                    shock_wave1[i * 3 + 2],
                )
            } else {
                (0.0, 0.0, 0.0)
            };

            let next_sup = ((1.0 - params.decay_sup[i]) * s_sup
                + cfg.supply_gain * phi_net
                + cfg.financial_to_supply_coupling * s_fin
                + u_sup)
                .max(0.0);
            let next_dem =
                ((1.0 - params.decay_dem[i]) * s_dem + cfg.demand_gain * psi_dem + u_dem).max(0.0);
            let next_fin = ((1.0 - params.decay_fin[i]) * s_fin
                + cfg.icr_hazard_weight * excess_haz
                + hub_fb
                + u_fin)
                .max(0.0);
            let next_buf = (buf
                + params.buffer_regen[i] * (1.0 - buf)
                - params.buffer_deplete[i] * incoming_load)
                .clamp(0.0, 1.0);

            history[next_offset + i * 4] = next_sup;
            history[next_offset + i * 4 + 1] = next_dem;
            history[next_offset + i * 4 + 2] = next_fin;
            history[next_offset + i * 4 + 3] = next_buf;
        }
    }

    let final_offset = steps * stride_t;
    let mut obs = vec![0.0_f64; n];
    for i in 0..n {
        let s_sup = history[final_offset + i * 4];
        let s_dem = history[final_offset + i * 4 + 1];
        let s_fin = history[final_offset + i * 4 + 2];
        let latent = (cfg.w_sup * s_sup + cfg.w_dem * s_dem + cfg.w_fin * s_fin).max(0.0);
        obs[i] = latent.tanh();
    }
    obs
}

/// Multi-threaded (rayon) batch solver across B Monte Carlo trajectories.
/// `shock_batch` has length B * N * 3; returns flat Vec<f64> of length B * N.
pub fn run_batch_parallel(
    params: &NetworkParams,
    cfg: &SolverConfig,
    shock_batch: &[f64],
    batch_size: usize,
) -> Vec<f64> {
    let n = params.n;
    let base_hazards: Vec<f64> = params
        .icr_base
        .iter()
        .map(|&icr0| sigmoid(-cfg.icr_hazard_steepness * (icr0 - cfg.icr_threshold)))
        .collect();

    let shock_stride = n * 3;
    #[cfg(feature = "parallel")]
    let results: Vec<Vec<f64>> = (0..batch_size)
        .into_par_iter()
        .map(|b| {
            let slice = &shock_batch[b * shock_stride..(b + 1) * shock_stride];
            run_single_trajectory(params, cfg, slice, &base_hazards)
        })
        .collect();

    #[cfg(not(feature = "parallel"))]
    let results: Vec<Vec<f64>> = (0..batch_size)
        .map(|b| {
            let slice = &shock_batch[b * shock_stride..(b + 1) * shock_stride];
            run_single_trajectory(params, cfg, slice, &base_hazards)
        })
        .collect();

    let mut flat = Vec::with_capacity(batch_size * n);
    for row in results {
        flat.extend_from_slice(&row);
    }
    flat
}

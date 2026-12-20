#[cfg(feature = "wasm")]
use wasm_bindgen::prelude::*;

#[cfg(feature = "wasm")]
use crate::solver::{run_batch_parallel, NetworkParams, SolverConfig};

#[cfg(feature = "wasm")]
#[wasm_bindgen]
pub fn wasm_backend_info() -> String {
    "mycelium-core (Rust -> WebAssembly)".to_string()
}

#[cfg(feature = "wasm")]
#[wasm_bindgen]
#[allow(clippy::too_many_arguments)]
pub fn run_coupled_batch_wasm(
    n: usize,
    batch_size: usize,
    steps: usize,
    a_tilde: Vec<f64>,
    g_alloc: Vec<f64>,
    sign_matrix: Vec<f64>,
    delay_matrix: Vec<i32>,
    sigma: Vec<f64>,
    buffer_regen: Vec<f64>,
    buffer_deplete: Vec<f64>,
    decay_sup: Vec<f64>,
    decay_dem: Vec<f64>,
    decay_fin: Vec<f64>,
    icr_base: Vec<f64>,
    rollover_1y: Vec<f64>,
    avg_coupon: Vec<f64>,
    leverage: Vec<f64>,
    credit_weight: Vec<f64>,
    is_financial_hub: Vec<u8>,
    x0: Vec<f64>,
    shock_batch: Vec<f64>,
    supply_gain: f64,
    demand_gain: f64,
    financial_to_supply_coupling: f64,
    supply_to_demand_spillover: f64,
    financial_feedback_gain: f64,
    buffer_shield_weight: f64,
    softplus_beta: f64,
    ebitda_erosion_beta: f64,
    ebitda_supply_weight: f64,
    icr_threshold: f64,
    icr_hazard_steepness: f64,
    icr_hazard_weight: f64,
    rate_to_spread_scale: f64,
    w_sup: f64,
    w_dem: f64,
    w_fin: f64,
) -> Vec<f64> {
    let params = NetworkParams {
        n,
        a_tilde,
        g_alloc,
        sign_matrix,
        delay_matrix,
        sigma,
        buffer_regen,
        buffer_deplete,
        decay_sup,
        decay_dem,
        decay_fin,
        icr_base,
        rollover_1y,
        avg_coupon,
        leverage,
        credit_weight,
        is_financial_hub,
        x0,
    };
    let cfg = SolverConfig {
        steps,
        supply_gain,
        demand_gain,
        financial_to_supply_coupling,
        supply_to_demand_spillover,
        financial_feedback_gain,
        buffer_shield_weight,
        softplus_beta,
        ebitda_erosion_beta,
        ebitda_supply_weight,
        icr_threshold,
        icr_hazard_steepness,
        icr_hazard_weight,
        rate_to_spread_scale,
        w_sup,
        w_dem,
        w_fin,
    };
    run_batch_parallel(&params, &cfg, &shock_batch, batch_size)
}

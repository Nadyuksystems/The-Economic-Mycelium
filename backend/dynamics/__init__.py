"""Coupled production-financial dynamical network math core (Economic Mycelium V2).

Implements:
- Empirical Input-Output operators (Leontief input shares A, Ghosh allocation shares G)
- 4-state nonlinear coupled dynamics (supply CES bottleneck, demand pull, ICR financial accelerator, inventory buffer)
- Spectral criticality: linearized Jacobian spectral radius rho(J) + Ihara non-backtracking Hashimoto matrix rho(B)
- Exact chain-rule sensitivity attribution & vectorized Multivariate Student-t Monte Carlo
"""

from .copula_mc import (
    StudentTMonteCarloResult,
    StudentTNodeStats,
    run_student_t_monte_carlo,
)
from .operators import NetworkOperators, build_operators_from_graph, build_operators_from_io_flows
from .solver import (
    CoupledDynamicsConfig,
    CoupledTrajectory,
    run_coupled_dynamics,
    run_coupled_dynamics_batch,
    shock_channel_weights,
)
from .spectral import (
    SpectralRegimeReport,
    analyze_spectral_regime,
    compute_exact_shock_sensitivity,
    compute_ihara_nonbacktracking_metrics,
    compute_step_jacobian,
)

__all__ = [
    "CoupledDynamicsConfig",
    "CoupledTrajectory",
    "NetworkOperators",
    "SpectralRegimeReport",
    "StudentTMonteCarloResult",
    "StudentTNodeStats",
    "analyze_spectral_regime",
    "build_operators_from_graph",
    "build_operators_from_io_flows",
    "compute_exact_shock_sensitivity",
    "compute_ihara_nonbacktracking_metrics",
    "compute_step_jacobian",
    "run_coupled_dynamics",
    "run_coupled_dynamics_batch",
    "run_student_t_monte_carlo",
    "shock_channel_weights",
]

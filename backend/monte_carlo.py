from __future__ import annotations

import math
import random
from typing import Any

from .contracts import (
    ManualScenarioInputs,
    MonteCarloNodeDistribution,
    MonteCarloRequest,
    MonteCarloReport,
)
from .scenario import run_scenario
from .sample_data import load_events, load_graph


def _calculate_percentile(sorted_data: list[float], percentile: float) -> float:
    if not sorted_data:
        return 0.0
    n = len(sorted_data)
    if n == 1:
        return sorted_data[0]
    
    k = (n - 1) * percentile
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_data[int(k)]
    
    d0 = sorted_data[int(f)] * (c - k)
    d1 = sorted_data[int(c)] * (k - f)
    return d0 + d1


def _round_4(val: float) -> float:
    return math.floor(val * 10000 + 0.5) / 10000


def run_monte_carlo_simulation(request: MonteCarloRequest) -> MonteCarloReport:
    graph = load_graph()
    event = load_events()[0]
    nodes_dict = {n.id: n for n in graph.nodes}

    base_inputs = request.manual_inputs or ManualScenarioInputs()
    base_dict = base_inputs.model_dump()

    if request.engine_version == "v2_coupled":
        from .dynamics.copula_mc import run_student_t_monte_carlo
        from .dynamics.operators import build_operators_from_graph

        ops = build_operators_from_graph(graph)
        mc_res = run_student_t_monte_carlo(
            ops,
            base_dict,
            iterations=request.iterations,
            shock_variance=request.shock_variance,
            df=request.degrees_of_freedom,
        )
        node_distributions: dict[str, MonteCarloNodeDistribution] = {}
        for node_id, st in mc_res.node_stats.items():
            node_obj = nodes_dict.get(node_id)
            node_name = node_obj.label if node_obj else node_id
            node_distributions[node_id] = MonteCarloNodeDistribution(
                node_id=node_id,
                node_name=node_name,
                mean_stress=st.mean_stress,
                median_stress=st.median_stress,
                p05_stress=st.p05_stress,
                p95_stress=st.p95_stress,
                std_dev=st.std_dev,
                var_95=st.var_95,
                cvar_95=st.cvar_95,
            )
        return MonteCarloReport(
            scenario_id=f"mc-v2-student-t-{request.iterations}-iter",
            iterations_run=request.iterations,
            confidence_level=request.confidence_level,
            node_distributions=node_distributions,
            top_tail_risk_nodes=mc_res.top_tail_risk_nodes,
        )

    variance = request.shock_variance

    iterations = request.iterations
    trial_results: dict[str, list[float]] = {node_id: [] for node_id in nodes_dict}

    for _ in range(iterations):
        # Apply Gaussian perturbation to manual inputs
        perturbed_inputs: dict[str, float] = {}
        for k, v in base_dict.items():
            if isinstance(v, (int, float)):
                noise = random.gauss(0, variance * max(0.1, float(v)))
                perturbed_val = max(0.0, min(1.0, float(v) + noise))
                perturbed_inputs[k] = perturbed_val
            else:
                perturbed_inputs[k] = v

        manual_req = ManualScenarioInputs(**perturbed_inputs)  # type: ignore[arg-type]
        scenario_res = run_scenario(graph, event, manual_inputs=manual_req)
        
        # Take final wave step nodes from propagation timeline
        final_nodes = scenario_res.propagation.timeline[-1].nodes
        for node in final_nodes:
            if node.id in trial_results:
                trial_results[node.id].append(float(node.stress))

    node_distributions: dict[str, MonteCarloNodeDistribution] = {}

    for node_id, raw_scores in trial_results.items():
        if not raw_scores:
            continue
        scores = sorted(raw_scores)
        n = len(scores)
        mean_val = sum(scores) / n
        median_val = _calculate_percentile(scores, 0.50)
        p05_val = _calculate_percentile(scores, 0.05)
        p95_val = _calculate_percentile(scores, 0.95)
        
        variance_val = sum((x - mean_val) ** 2 for x in scores) / max(1, n - 1)
        std_dev = math.sqrt(variance_val)
        var_95 = max(0.0, p95_val - median_val)

        node_obj = nodes_dict.get(node_id)
        node_name = node_obj.label if node_obj else node_id

        node_distributions[node_id] = MonteCarloNodeDistribution(
            node_id=node_id,
            node_name=node_name,
            mean_stress=_round_4(mean_val),
            median_stress=_round_4(median_val),
            p05_stress=_round_4(p05_val),
            p95_stress=_round_4(p95_val),
            std_dev=_round_4(std_dev),
            var_95=_round_4(var_95),
        )

    # Sort nodes by p95_stress descending
    sorted_nodes = sorted(
        node_distributions.keys(),
        key=lambda nid: node_distributions[nid].p95_stress,
        reverse=True,
    )
    top_tail_risk = sorted_nodes[:5]

    return MonteCarloReport(
        scenario_id=f"mc-sim-{iterations}-iter",
        iterations_run=iterations,
        confidence_level=request.confidence_level,
        node_distributions=node_distributions,
        top_tail_risk_nodes=top_tail_risk,
    )

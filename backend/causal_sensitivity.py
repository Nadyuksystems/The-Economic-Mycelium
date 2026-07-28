from __future__ import annotations

from .contracts import (
    EconomicGraph,
    EconomicNode,
    EdgeDirection,
    EventShock,
    EconomicEvent,
    PropagationOptions,
    PathSensitivityDetail,
    PathSensitivityReport,
)
from .scenario import run_stress_propagation, BOUNDARY_NOTICE


def find_all_paths(
    graph: EconomicGraph,
    source_id: str,
    target_id: str,
    max_depth: int = 4,
) -> list[list[str]]:
    """Finds all simple graph paths from source_id to target_id up to max_depth."""
    if source_id == target_id:
        return [[source_id]]

    adj: dict[str, list[str]] = {}
    for edge in graph.edges:
        adj.setdefault(edge.source, []).append(edge.target)

    results: list[list[str]] = []

    def dfs(current_id: str, path: list[str]) -> None:
        if len(path) > max_depth + 1:
            return
        if current_id == target_id:
            results.append(list(path))
            return
        for neighbor in adj.get(current_id, []):
            if neighbor not in path:
                path.append(neighbor)
                dfs(neighbor, path)
                path.pop()

    dfs(source_id, [source_id])
    return results


def _edge_key(src: str, tgt: str) -> str:
    return f"{src}->{tgt}"


def calculate_path_detail(
    graph: EconomicGraph,
    path_nodes: list[str],
    shock_magnitude: float = 0.5,
    options: PropagationOptions | None = None,
) -> PathSensitivityDetail:
    opts = options or PropagationOptions()
    node_map = {n.id: n for n in graph.nodes}
    edge_map = {_edge_key(e.source, e.target): e for e in graph.edges}

    path_edges: list[str] = []
    total_latency = 0
    transmission_multipliers: list[tuple[str, float]] = []

    attenuation_factor = 1.0

    for i in range(len(path_nodes) - 1):
        src, tgt = path_nodes[i], path_nodes[i + 1]
        key = _edge_key(src, tgt)
        path_edges.append(key)

        edge = edge_map.get(key)
        if edge is not None:
            direction_mult = -1.0 if edge.direction == EdgeDirection.RELIEF else 1.0
            e_mult = edge.weight * edge.confidence * opts.sensitivity * direction_mult
            attenuation_factor *= e_mult
            total_latency += edge.delay
            transmission_multipliers.append((key, e_mult))
        else:
            transmission_multipliers.append((key, 0.0))

    # Identify primary bottleneck & primary amplifier
    if transmission_multipliers:
        sorted_by_mult = sorted(transmission_multipliers, key=lambda x: abs(x[1]))
        primary_bottleneck = sorted_by_mult[0][0]
        primary_amplifier = sorted_by_mult[-1][0]
    else:
        primary_bottleneck = path_nodes[0] if path_nodes else "none"
        primary_amplifier = path_nodes[0] if path_nodes else "none"

    # Calculate marginal sensitivity d(target_stress) / d(source_shock) via baseline vs +0.10 delta simulation
    base_event = EconomicEvent(
        id="sensitivity-base",
        label="Sensitivity Base",
        origin="simulation",
        summary="Base simulation for path sensitivity",
        description="Base simulation description for path sensitivity",
        shocks=[EventShock(nodeId=path_nodes[0], shock=shock_magnitude, delay=0, duration=opts.steps, note="Sensitivity base simulation")],
        confidence=1.0,
    )
    delta_event = EconomicEvent(
        id="sensitivity-delta",
        label="Sensitivity Delta",
        origin="simulation",
        summary="Delta simulation for path sensitivity",
        description="Delta simulation description for path sensitivity",
        shocks=[EventShock(nodeId=path_nodes[0], shock=min(1.0, shock_magnitude + 0.10), delay=0, duration=opts.steps, note="Sensitivity delta simulation")],
        confidence=1.0,
    )

    res_base = run_stress_propagation(graph, base_event, opts)
    res_delta = run_stress_propagation(graph, delta_event, opts)

    target_id = path_nodes[-1]
    target_base_stress = next((n.stress for n in res_base.finalGraph.nodes if n.id == target_id), 0.0)
    target_delta_stress = next((n.stress for n in res_delta.finalGraph.nodes if n.id == target_id), 0.0)

    marginal_sensitivity = round((target_delta_stress - target_base_stress) / 0.10, 4)

    path_label = " -> ".join([node_map[nid].label if nid in node_map else nid for nid in path_nodes])

    return PathSensitivityDetail(
        path_nodes=path_nodes,
        path_edges=path_edges,
        attenuation_factor=round(attenuation_factor, 4),
        marginal_sensitivity=marginal_sensitivity,
        wave_latency=total_latency,
        primary_bottleneck=primary_bottleneck,
        primary_amplifier=primary_amplifier,
        path_label=path_label,
    )


def inspect_path_sensitivity(
    graph: EconomicGraph,
    source_node_id: str,
    target_node_id: str,
    shock_magnitude: float = 0.5,
) -> PathSensitivityReport:
    raw_paths = find_all_paths(graph, source_node_id, target_node_id, max_depth=4)

    details: list[PathSensitivityDetail] = [
        calculate_path_detail(graph, path, shock_magnitude) for path in raw_paths
    ]

    # Sort paths by absolute marginal sensitivity descending
    details.sort(key=lambda d: abs(d.marginal_sensitivity), reverse=True)
    dominant_path = details[0] if details else None

    if dominant_path:
        summary_explanation = (
            f"Transmitting stress from {source_node_id} to {target_node_id} via {dominant_path.path_label}. "
            f"Marginal sensitivity is {dominant_path.marginal_sensitivity:+.2f} per +0.10 shock delta, "
            f"with a path latency of {dominant_path.wave_latency} wave(s) and primary bottleneck at {dominant_path.primary_bottleneck}."
        )
    else:
        summary_explanation = f"No active directed graph path found connecting {source_node_id} to {target_node_id}."

    return PathSensitivityReport(
        source_node_id=source_node_id,
        target_node_id=target_node_id,
        shock_magnitude=shock_magnitude,
        paths=details,
        dominant_path=dominant_path,
        summary_explanation=summary_explanation,
        boundary_notice=BOUNDARY_NOTICE,
    )

from __future__ import annotations

import math

from .contracts import (
    BaselineChange,
    CausalRootShock,
    CausalTrace,
    CausalTraceCluster,
    CausalTraceEdge,
    CausalTraceNode,
    CausalTracePath,
    CausalPathItem,
    ClusterStressSummary,
    EconomicEvent,
    EconomicGraph,
    EconomicNode,
    EdgeDirection,
    EdgeImpact,
    EventShock,
    EventFeedEntry,
    ManualScenarioInputs,
    MatrixShockInput,
    PropagationOptions,
    ScenarioResult,
    ScenarioViewModel,
    StressSummary,
    StressPropagationResult,
    TimelineStep,
    TopStressNode,
)


BOUNDARY_NOTICE = (
    "Research stress view only. Uses local sample data and does not provide "
    "market-action guidance, account-position guidance, or outcome promises."
)

TRACE_MATERIAL_THRESHOLD = 0.01

MANUAL_INPUT_SHOCKS = {
    "rates_up": ("rates", "Rates receive deterministic upward pressure from the manual rates_up input."),
    "oil_price_up": ("energy", "Energy receives deterministic input-cost pressure from the manual oil_price_up input."),
    "shipping_delay": ("commodities", "Commodities receive deterministic supply-friction pressure from the manual shipping_delay input."),
    "consumer_demand_down": ("consumer", "Consumer receives deterministic demand pressure from the manual consumer_demand_down input."),
    "labor_pressure_up": ("labor", "Labor receives deterministic pressure from the manual labor_pressure_up input."),
}


def has_nonzero_manual_inputs(inputs: ManualScenarioInputs) -> bool:
    return any(getattr(inputs, input_name) > 0 for input_name in MANUAL_INPUT_SHOCKS)


def _manual_scenario_event(inputs: ManualScenarioInputs) -> EconomicEvent:
    shocks = [
        EventShock(
            nodeId=node_id,
            shock=value,
            delay=0,
            duration=1,
            note=note,
        )
        for input_name, (node_id, note) in MANUAL_INPUT_SHOCKS.items()
        if (value := getattr(inputs, input_name)) > 0
    ]
    active_names = [
        input_name for input_name in MANUAL_INPUT_SHOCKS if getattr(inputs, input_name) > 0
    ]
    label = "Manual controlled scenario"
    summary = (
        "No manual scenario inputs were supplied."
        if not active_names
        else "Manual deterministic inputs: " + ", ".join(active_names) + "."
    )
    return EconomicEvent(
        id="manual-scenario-v0",
        label=label,
        origin="manual_inputs",
        summary=summary,
        description=(
            "A local, deterministic scenario assembled from explicit manual inputs. "
            "It is not calibrated to live data and does not imply market-action guidance."
        ),
        shocks=shocks,
        confidence=1,
    )


def _matrix_scenario_event(shock_matrix: list[MatrixShockInput]) -> EconomicEvent:
    shocks = [
        EventShock(
            nodeId=item.node_id,
            shock=item.magnitude,
            delay=item.wave_delay,
            duration=item.duration,
            note=(
                f"Matrix shock applied to {item.node_id} (magnitude {item.magnitude:.2f}, "
                f"delay wave {item.wave_delay + 1}, duration {item.duration})."
            ),
        )
        for item in shock_matrix
        if item.magnitude > 0
    ]
    node_ids = [item.node_id for item in shock_matrix if item.magnitude > 0]
    label = "Compound shock matrix scenario"
    summary = (
        "Empty shock matrix."
        if not node_ids
        else "Compound shocks across: " + ", ".join(node_ids) + "."
    )
    return EconomicEvent(
        id="matrix-scenario-v0",
        label=label,
        origin="shock_matrix",
        summary=summary,
        description=(
            "A local, deterministic multi-shock scenario assembled from the "
            "Interactive Shock Matrix Builder."
        ),
        shocks=shocks,
        confidence=1,
    )


def _event_without_shocks(event: EconomicEvent) -> EconomicEvent:
    return event.model_copy(update={"shocks": []})


def run_scenario(
    graph: EconomicGraph,
    event: EconomicEvent,
    options: PropagationOptions | None = None,
    manual_inputs: ManualScenarioInputs | None = None,
    shock_matrix: list[MatrixShockInput] | None = None,
) -> ScenarioResult:
    resolved_options = options or PropagationOptions()
    if shock_matrix is not None and len(shock_matrix) > 0:
        resolved_event = _matrix_scenario_event(shock_matrix)
    elif manual_inputs is not None:
        resolved_event = _manual_scenario_event(manual_inputs)
    else:
        resolved_event = event

    propagation = run_stress_propagation(graph, resolved_event, resolved_options)
    counterfactual = run_stress_propagation(
        graph,
        _event_without_shocks(resolved_event),
        resolved_options,
    )
    view = build_scenario_view(
        graph=graph,
        event=resolved_event,
        propagation=propagation,
        state="scenario_applied",
        counterfactual_nodes=counterfactual.finalGraph.nodes,
    )

    return ScenarioResult(
        scenario_id=resolved_event.id,
        state="scenario_applied",
        graph=graph,
        event=resolved_event,
        propagation=propagation,
        view=view,
        boundary_notice=BOUNDARY_NOTICE,
    )


def reset_scenario(graph: EconomicGraph, event: EconomicEvent) -> ScenarioResult:
    propagation = run_stress_propagation(
        graph,
        event,
        PropagationOptions(steps=0),
    )
    view = build_scenario_view(
        graph=graph,
        event=event,
        propagation=propagation,
        state="baseline",
    )

    return ScenarioResult(
        scenario_id=event.id,
        state="baseline",
        graph=graph,
        event=event,
        propagation=propagation,
        view=view,
        boundary_notice=BOUNDARY_NOTICE,
    )


def run_stress_propagation(
    graph: EconomicGraph,
    event: EconomicEvent,
    options: PropagationOptions,
) -> StressPropagationResult:
    if options.engine_version == "v2_coupled":
        return _run_v2_coupled_propagation(graph, event, options)

    timeline = [
        TimelineStep(
            step=0,
            label="Baseline",
            nodes=graph.nodes,
            edgeImpacts=[],
        )
    ]
    prior_nodes = graph.nodes

    for step in range(1, options.steps + 1):
        prior_by_id = {node.id: node for node in prior_nodes}
        edge_impacts = _get_edge_impacts(graph, prior_by_id, step, options.sensitivity)
        next_nodes = []

        for node in prior_nodes:
            weighted_neighbor_stress = sum(
                impact.weightedNeighborStress
                for impact in edge_impacts
                if impact.active and impact.target == node.id
            )
            direct_shock = _get_direct_shock_for_step(event, node.id, step)
            next_stress = (
                node.stress * options.decay
                + direct_shock
                + weighted_neighbor_stress * options.sensitivity
                - node.resilience
            )
            next_nodes.append(
                node.model_copy(update={"stress": _round_score(_clamp_score(next_stress))})
            )

        timeline.append(
            TimelineStep(
                step=step,
                label=f"Propagation wave {step}",
                nodes=next_nodes,
                edgeImpacts=edge_impacts,
            )
        )
        prior_nodes = next_nodes

    return StressPropagationResult(
        finalGraph=EconomicGraph(
            nodes=prior_nodes,
            edges=graph.edges,
            provenance=graph.provenance,
        ),
        timeline=timeline,
        options=options,
    )


def build_scenario_view(
    graph: EconomicGraph,
    event: EconomicEvent,
    propagation: StressPropagationResult,
    state: str,
    counterfactual_nodes: list[EconomicNode] | None = None,
) -> ScenarioViewModel:
    baseline_step = propagation.timeline[0]
    current_step = propagation.timeline[-1]
    stress_summary = _summarize_stress(current_step.nodes)
    top_stressed_nodes = _top_stressed_nodes(current_step.nodes, limit=4)
    cluster_summary = _cluster_stress_summary(current_step.nodes)
    baseline_changes = _baseline_changes(baseline_step.nodes, current_step.nodes)
    causal_paths = _causal_paths(
        state=state,
        event=event,
        baseline_nodes=baseline_step.nodes,
        current_nodes=current_step.nodes,
        edge_impacts=current_step.edgeImpacts,
    )
    event_feed_entries = _event_feed_entries(
        state=state,
        event=event,
        current_nodes=current_step.nodes,
        edge_impacts=current_step.edgeImpacts,
    )
    causal_trace = _build_causal_trace(
        state=state,
        event=event,
        baseline_nodes=baseline_step.nodes,
        current_nodes=current_step.nodes,
        edge_impacts=current_step.edgeImpacts,
        counterfactual_nodes=counterfactual_nodes,
    )

    return ScenarioViewModel(
        state=state,
        current_nodes=current_step.nodes,
        edges=graph.edges,
        edge_impacts=current_step.edgeImpacts,
        stress_summary=stress_summary,
        top_stressed_nodes=top_stressed_nodes,
        cluster_stress_summary=cluster_summary,
        baseline_changes=baseline_changes,
        causal_paths=causal_paths,
        event_feed_entries=event_feed_entries,
        causal_trace=causal_trace,
    )


def _summarize_stress(nodes: list[EconomicNode]) -> StressSummary:
    sorted_nodes = sorted(nodes, key=lambda node: node.stress, reverse=True)
    distribution: dict[str, int] = {}

    for node in sorted_nodes:
        band = _stress_band(node.stress)
        distribution[band] = distribution.get(band, 0) + 1

    return StressSummary(
        average_stress=_round_score(
            sum(node.stress for node in nodes) / len(nodes)
        ),
        highest_stress_node=_top_stress_node(sorted_nodes[0]),
        distribution=distribution,
    )


def _top_stressed_nodes(
    nodes: list[EconomicNode],
    limit: int,
) -> list[TopStressNode]:
    return [
        _top_stress_node(node)
        for node in sorted(nodes, key=lambda node: node.stress, reverse=True)[:limit]
    ]


def _top_stress_node(node: EconomicNode) -> TopStressNode:
    return TopStressNode(
        id=node.id,
        label=node.label,
        cluster=node.cluster,
        stress=node.stress,
        band=_stress_band(node.stress),
    )


def _cluster_stress_summary(nodes: list[EconomicNode]) -> list[ClusterStressSummary]:
    clusters: dict[str, list[EconomicNode]] = {}

    for node in nodes:
        clusters.setdefault(node.cluster, []).append(node)

    summaries = [
        ClusterStressSummary(
            cluster=cluster,
            count=len(cluster_nodes),
            average_stress=_round_score(
                sum(node.stress for node in cluster_nodes) / len(cluster_nodes)
            ),
        )
        for cluster, cluster_nodes in clusters.items()
    ]

    return sorted(summaries, key=lambda cluster: cluster.average_stress, reverse=True)


def _baseline_changes(
    baseline_nodes: list[EconomicNode],
    current_nodes: list[EconomicNode],
) -> list[BaselineChange]:
    baseline_by_id = {node.id: node for node in baseline_nodes}

    return [
        BaselineChange(
            node_id=node.id,
            label=node.label,
            baseline_stress=baseline_by_id[node.id].stress,
            current_stress=node.stress,
            change=_round_score(node.stress - baseline_by_id[node.id].stress),
        )
        for node in current_nodes
        if node.id in baseline_by_id
    ]


def _causal_paths(
    state: str,
    event: EconomicEvent,
    baseline_nodes: list[EconomicNode],
    current_nodes: list[EconomicNode],
    edge_impacts: list[EdgeImpact],
) -> list[CausalPathItem]:
    node_by_id = {node.id: node for node in current_nodes}

    if state == "baseline":
        return [
            CausalPathItem(
                node_id=node.id,
                node_label=node.label,
                path_type="baseline",
                title="Baseline state",
                explanation="Baseline state before scenario propagation.",
                contribution=0,
                confidence=1,
            )
            for node in baseline_nodes
        ]

    paths: list[CausalPathItem] = []

    for shock in event.shocks:
        node = node_by_id.get(shock.nodeId)
        if not node:
            continue

        paths.append(
            CausalPathItem(
                node_id=node.id,
                node_label=node.label,
                path_type="direct_shock",
                title="Direct scenario shock",
                explanation=shock.note,
                contribution=shock.shock,
                confidence=event.confidence,
            )
        )

    for impact in sorted(
        edge_impacts,
        key=lambda candidate: abs(candidate.contribution),
        reverse=True,
    ):
        if not impact.active or abs(impact.contribution) < 0.01:
            continue

        source = node_by_id.get(impact.source)
        target = node_by_id.get(impact.target)
        if not source or not target:
            continue

        paths.append(
            CausalPathItem(
                node_id=target.id,
                node_label=target.label,
                path_type="branch",
                title=f"{source.label} to {target.label}",
                explanation=impact.explanation,
                contribution=impact.contribution,
                confidence=impact.confidence,
                source_id=source.id,
                source_label=source.label,
            )
        )

    return paths


def _event_feed_entries(
    state: str,
    event: EconomicEvent,
    current_nodes: list[EconomicNode],
    edge_impacts: list[EdgeImpact],
) -> list[EventFeedEntry]:
    node_by_id = {node.id: node for node in current_nodes}
    entries: list[EventFeedEntry] = []

    if state == "baseline":
        entries.append(
            EventFeedEntry(
                kind="baseline",
                wave_label="Baseline",
                title="No scenario wave applied",
                body="Node values show the local sample graph before event propagation.",
                stress_delta=0,
                confidence=1,
            )
        )

    for shock in event.shocks:
        node = node_by_id.get(shock.nodeId)
        entries.append(
            EventFeedEntry(
                kind="shock",
                wave_label=f"Wave {shock.delay + 1}",
                title=node.label if node else shock.nodeId,
                body=shock.note,
                stress_delta=shock.shock,
                confidence=event.confidence,
            )
        )

    if state != "scenario_applied":
        return entries

    active_paths = [
        impact
        for impact in edge_impacts
        if impact.active and impact.contribution >= 0.06
    ]

    for impact in sorted(active_paths, key=lambda item: item.contribution, reverse=True)[:4]:
        source = node_by_id.get(impact.source)
        target = node_by_id.get(impact.target)
        entries.append(
            EventFeedEntry(
                kind="causal_path",
                wave_label="Causal path",
                title=(
                    f"{source.label if source else impact.source} to "
                    f"{target.label if target else impact.target}"
                ),
                body=impact.explanation,
                stress_delta=impact.contribution,
                confidence=impact.confidence,
            )
        )

    return entries


def _build_causal_trace(
    state: str,
    event: EconomicEvent,
    baseline_nodes: list[EconomicNode],
    current_nodes: list[EconomicNode],
    edge_impacts: list[EdgeImpact],
    counterfactual_nodes: list[EconomicNode] | None = None,
) -> CausalTrace:
    """Build a stable explanation graph from the deterministic propagation state."""

    baseline_by_id = {node.id: node for node in baseline_nodes}
    current_by_id = {node.id: node for node in current_nodes}

    if state == "baseline":
        return CausalTrace(
            state="baseline",
            root_shocks=[],
            direct_node_ids=[],
            downstream_node_ids=[],
            node_changes=[
                CausalTraceNode(
                    node_id=node.id,
                    node_label=node.label,
                    classification="baseline",
                    effect_order=0,
                    baseline_stress=node.stress,
                    current_stress=node.stress,
                    change=0,
                    confidence=1,
                    reason="Baseline state: no scenario shock or transmission wave was applied.",
                )
                for node in baseline_nodes
            ],
            edge_impacts=[],
            clusters=_baseline_trace_clusters(baseline_nodes),
            paths=[],
            material_downstream_propagation=False,
            propagation_notice=None,
        )

    roots = [
        CausalRootShock(
            id=f"{event.id}:{shock.nodeId}:{index}",
            node_id=shock.nodeId,
            node_label=current_by_id[shock.nodeId].label,
            wave=shock.delay + 1,
            magnitude=shock.shock,
            confidence=event.confidence,
            reason=(
                f"Root shock applied to {current_by_id[shock.nodeId].label} at "
                f"wave {shock.delay + 1}: {shock.note}"
            ),
        )
        for index, shock in enumerate(event.shocks)
        if shock.nodeId in current_by_id
    ]
    root_by_id = {root.id: root for root in roots}
    root_by_node = {root.node_id: root for root in roots}
    counterfactual_by_id = {
        node.id: node for node in (counterfactual_nodes or baseline_nodes)
    }
    attributable_changes = {
        node.id: _round_score(
            node.stress - counterfactual_by_id.get(node.id, node).stress
        )
        for node in current_nodes
    }
    active_impacts = [
        impact
        for impact in edge_impacts
        if (
            impact.active
            and abs(impact.contribution) >= TRACE_MATERIAL_THRESHOLD
            and abs(attributable_changes.get(impact.source, 0))
            >= TRACE_MATERIAL_THRESHOLD
            and abs(attributable_changes.get(impact.target, 0))
            >= TRACE_MATERIAL_THRESHOLD
        )
    ]
    outgoing: dict[str, list[EdgeImpact]] = {}
    for impact in active_impacts:
        outgoing.setdefault(impact.source, []).append(impact)

    # Every node keeps the shortest deterministic path from one root shock.
    # Ties use higher propagated confidence then lexical root id.
    candidates: dict[str, CausalTracePath] = {}
    queue: list[CausalTracePath] = []
    for root in roots:
        if root.magnitude < TRACE_MATERIAL_THRESHOLD:
            continue
        path = CausalTracePath(
            root_shock_id=root.id,
            node_ids=[root.node_id],
            edge_keys=[],
            effect_order=0,
            confidence=root.confidence,
            reason=root.reason,
        )
        candidates[root.node_id] = path
        queue.append(path)

    while queue:
        path = queue.pop(0)
        source_id = path.node_ids[-1]
        for impact in outgoing.get(source_id, []):
            if impact.target in path.node_ids:
                continue

            candidate = CausalTracePath(
                root_shock_id=path.root_shock_id,
                node_ids=[*path.node_ids, impact.target],
                edge_keys=[*path.edge_keys, f"{impact.source}->{impact.target}"],
                effect_order=path.effect_order + 1,
                confidence=_round_score(path.confidence * impact.confidence),
                reason=(
                    f"{root_by_id[path.root_shock_id].node_label} root shock reached "
                    f"{current_by_id[impact.target].label} through "
                    f"{current_by_id[impact.source].label} to "
                    f"{current_by_id[impact.target].label}: {impact.explanation}"
                ),
            )
            existing = candidates.get(impact.target)
            is_better = existing is None or (
                candidate.effect_order,
                -candidate.confidence,
                candidate.root_shock_id,
            ) < (
                existing.effect_order,
                -existing.confidence,
                existing.root_shock_id,
            )
            if is_better and impact.target not in root_by_node:
                candidates[impact.target] = candidate
                queue.append(candidate)

    node_changes: list[CausalTraceNode] = []
    for node in current_nodes:
        baseline = baseline_by_id[node.id]
        direct_root = root_by_node.get(node.id)
        path = candidates.get(node.id)
        change = _round_score(node.stress - baseline.stress)

        if direct_root:
            classification = "direct"
            effect_order = 0
            root_ids = [direct_root.id]
            confidence = direct_root.confidence
            reason = direct_root.reason
        elif path:
            classification = "downstream"
            effect_order = path.effect_order
            root_ids = [path.root_shock_id]
            confidence = path.confidence
            reason = path.reason
        else:
            classification = "baseline_dynamics"
            effect_order = 0
            root_ids = []
            confidence = 0
            reason = (
                "No eligible root-shock transmission path reached this node in the "
                "final deterministic wave; the change reflects baseline decay, "
                "resilience, and non-root incoming conditions."
            )

        node_changes.append(
            CausalTraceNode(
                node_id=node.id,
                node_label=node.label,
                classification=classification,
                effect_order=effect_order,
                baseline_stress=baseline.stress,
                current_stress=node.stress,
                change=change,
                root_shock_ids=root_ids,
                confidence=confidence,
                reason=reason,
            )
        )

    trace_edges = []
    for impact in edge_impacts:
        source_path = candidates.get(impact.source)
        root_ids = [source_path.root_shock_id] if source_path and impact.active else []
        if not impact.active:
            reason = (
                f"Inactive at the final wave because its configured delay is "
                f"{impact.delay}. {impact.explanation}"
            )
        elif source_path:
            reason = (
                f"Transmitted {impact.contribution:+.2f} stress from "
                f"{current_by_id[impact.source].label} to "
                f"{current_by_id[impact.target].label} under root shock "
                f"{source_path.root_shock_id}. {impact.explanation}"
            )
        else:
            reason = (
                "Active deterministic relationship did not carry a material "
                f"root-shock-attributable signal in the final wave. {impact.explanation}"
            )
        trace_edges.append(
            CausalTraceEdge(
                source=impact.source,
                target=impact.target,
                active=impact.active,
                contribution=impact.contribution,
                confidence=impact.confidence,
                root_shock_ids=root_ids,
                reason=reason,
            )
        )

    material_downstream_propagation = any(
        path.effect_order > 0 for path in candidates.values()
    )
    propagation_notice = (
        None
        if material_downstream_propagation
        else "No material downstream propagation detected from this input."
    )

    return CausalTrace(
        state="scenario_applied",
        root_shocks=roots,
        direct_node_ids=[root.node_id for root in roots],
        downstream_node_ids=[
            node.node_id
            for node in node_changes
            if node.classification == "downstream"
        ],
        node_changes=node_changes,
        edge_impacts=trace_edges,
        clusters=_trace_clusters(baseline_nodes, node_changes),
        paths=sorted(
            candidates.values(),
            key=lambda path: (path.effect_order, path.node_ids[-1], path.root_shock_id),
        ),
        material_downstream_propagation=material_downstream_propagation,
        propagation_notice=propagation_notice,
    )


def _baseline_trace_clusters(nodes: list[EconomicNode]) -> list[CausalTraceCluster]:
    grouped: dict[str, list[EconomicNode]] = {}
    for node in nodes:
        grouped.setdefault(node.cluster, []).append(node)

    return [
        CausalTraceCluster(
            cluster=cluster,
            baseline_average_stress=_round_score(
                sum(node.stress for node in cluster_nodes) / len(cluster_nodes)
            ),
            current_average_stress=_round_score(
                sum(node.stress for node in cluster_nodes) / len(cluster_nodes)
            ),
            change=0,
            response="baseline",
            confidence=1,
            reason="Baseline cluster state: no scenario shock or transmission wave was applied.",
        )
        for cluster, cluster_nodes in sorted(grouped.items())
    ]


def _trace_clusters(
    baseline_nodes: list[EconomicNode],
    node_changes: list[CausalTraceNode],
) -> list[CausalTraceCluster]:
    baseline_by_id = {node.id: node for node in baseline_nodes}
    grouped: dict[str, list[CausalTraceNode]] = {}
    for node in node_changes:
        grouped.setdefault(baseline_by_id[node.node_id].cluster, []).append(node)

    traces = []
    for cluster, nodes in sorted(grouped.items()):
        baseline_average = _round_score(
            sum(node.baseline_stress for node in nodes) / len(nodes)
        )
        current_average = _round_score(
            sum(node.current_stress for node in nodes) / len(nodes)
        )
        change = _round_score(current_average - baseline_average)
        if change >= 0.05:
            response = "amplified"
        elif change > 0:
            response = "absorbed"
        elif change < 0:
            response = "dampened"
        else:
            response = "stable"

        root_ids = sorted({root_id for node in nodes for root_id in node.root_shock_ids})
        confidence = max((node.confidence for node in nodes), default=0)
        traces.append(
            CausalTraceCluster(
                cluster=cluster,
                baseline_average_stress=baseline_average,
                current_average_stress=current_average,
                change=change,
                response=response,
                root_shock_ids=root_ids,
                confidence=confidence,
                reason=(
                    f"{cluster.replace('_', ' ').title()} {response} the scenario "
                    f"with average stress moving from {baseline_average:.2f} to "
                    f"{current_average:.2f} ({change:+.2f})."
                ),
            )
        )
    return traces


def _stress_band(stress: float) -> str:
    if stress < 0.25:
        return "stable"

    if stress < 0.4:
        return "neutral"

    if stress < 0.6:
        return "elevated"

    if stress < 0.8:
        return "high"

    return "extreme"


def _get_edge_impacts(
    graph: EconomicGraph,
    prior_by_id: dict[str, object],
    step: int,
    sensitivity: float,
) -> list[EdgeImpact]:
    impacts = []

    for edge in graph.edges:
        source_node = prior_by_id.get(edge.source)
        active = source_node is not None and step >= edge.delay
        multiplier = -1 if edge.direction == EdgeDirection.RELIEF else 1
        weighted_neighbor_stress = (
            getattr(source_node, "stress", 0)
            * edge.weight
            * edge.confidence
            * multiplier
            if active
            else 0
        )

        impacts.append(
            EdgeImpact(
                source=edge.source,
                target=edge.target,
                active=active,
                weightedNeighborStress=weighted_neighbor_stress,
                contribution=weighted_neighbor_stress * sensitivity,
                delay=edge.delay,
                relationship_type=edge.relationship_type,
                confidence=edge.confidence,
                explanation=edge.explanation,
            )
        )

    return impacts


def _get_direct_shock_for_step(
    event: EconomicEvent,
    node_id: str,
    step: int,
) -> float:
    total = 0.0

    for shock in event.shocks:
        first_active_step = shock.delay + 1
        if (
            shock.nodeId == node_id
            and step >= first_active_step
            and step < first_active_step + shock.duration
        ):
            total += shock.shock

    return total


def _run_v2_coupled_propagation(
    graph: EconomicGraph,
    event: EconomicEvent,
    options: PropagationOptions,
) -> StressPropagationResult:
    """Execute the V2 coupled 4-state production-financial dynamical solver and project
    the trajectory onto the existing StressPropagationResult / CausalTrace contracts."""
    from .dynamics.operators import build_operators_from_graph
    from .dynamics.solver import CoupledDynamicsConfig, run_coupled_dynamics

    ops = build_operators_from_graph(graph)
    cfg = CoupledDynamicsConfig(steps=options.steps)
    traj = run_coupled_dynamics(ops, event, cfg)

    timeline: list[TimelineStep] = [
        TimelineStep(
            step=0,
            label="Baseline",
            nodes=graph.nodes,
            edgeImpacts=[],
        )
    ]

    for step in range(1, options.steps + 1):
        step_nodes: list[EconomicNode] = []
        for idx, base_node in enumerate(graph.nodes):
            obs_s = float(traj.observable_stress[step, idx])
            s_sup = float(traj.states[step, idx, 0])
            s_dem = float(traj.states[step, idx, 1])
            s_fin = float(traj.states[step, idx, 2])
            buf = float(traj.states[step, idx, 3])
            step_nodes.append(
                base_node.model_copy(
                    update={
                        "stress": _round_score(_clamp_score(obs_s)),
                        "liquidity": _round_score(_clamp_score(buf)),
                        "credit_stress": _round_score(_clamp_score(math.tanh(s_fin))),
                        "growth_pressure": _round_score(_clamp_score(math.tanh(s_dem))),
                        "inflation_heat": _round_score(_clamp_score(math.tanh(s_sup))),
                    }
                )
            )

        step_edge_impacts: list[EdgeImpact] = []
        for edge in graph.edges:
            k = ops.node_index[edge.source]
            i = ops.node_index[edge.target]
            active = step >= edge.delay
            flow = float(traj.edge_flows[step, k, i]) if active else 0.0
            step_edge_impacts.append(
                EdgeImpact(
                    source=edge.source,
                    target=edge.target,
                    active=active,
                    weightedNeighborStress=round(flow, 4),
                    contribution=round(flow * cfg.supply_gain, 4),
                    delay=edge.delay,
                    relationship_type=edge.relationship_type,
                    confidence=edge.confidence,
                    explanation=edge.explanation,
                )
            )

        timeline.append(
            TimelineStep(
                step=step,
                label=f"Coupled dynamics wave {step}",
                nodes=step_nodes,
                edgeImpacts=step_edge_impacts,
            )
        )

    final_nodes = timeline[-1].nodes
    return StressPropagationResult(
        finalGraph=EconomicGraph(
            nodes=final_nodes,
            edges=graph.edges,
            provenance=graph.provenance,
        ),
        timeline=timeline,
        options=options,
    )


def _clamp_score(value: float) -> float:
    return max(0, min(1, value))


def _round_score(value: float) -> float:
    return math.floor(value * 100 + 0.5) / 100

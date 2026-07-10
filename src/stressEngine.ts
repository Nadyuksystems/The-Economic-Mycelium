import type {
  EconomicEdge,
  EconomicGraph,
  EconomicNode,
  EdgeDirection,
  EdgeImpact,
  PropagationOptions,
  PropagationResult,
  StressEvent,
  TimelineStep
} from "./types.ts";

export type {
  EconomicEdge,
  EconomicGraph,
  EconomicNode,
  EdgeImpact,
  PropagationOptions,
  PropagationResult,
  StressEvent,
  TimelineStep
} from "./types.ts";

export const DEFAULT_PROPAGATION_OPTIONS: PropagationOptions = {
  decay: 0.92,
  sensitivity: 0.4,
  steps: 2
};

const STRESS_MIN = 0;
const STRESS_MAX = 1;
const LEGACY_PERCENT_SCALE = 100;
const NORMALIZED_SCALE = 1;

export function runStressPropagation(
  graph: EconomicGraph,
  event: StressEvent,
  options: Partial<PropagationOptions> = {}
): PropagationResult {
  const resolvedOptions = { ...DEFAULT_PROPAGATION_OPTIONS, ...options };
  const normalizedGraph = normalizeGraph(graph);
  const normalizedEvent = normalizeEvent(event);
  validateScenarioInput(normalizedGraph, normalizedEvent);
  const timeline: TimelineStep[] = [
    {
      step: 0,
      label: "Baseline",
      nodes: cloneNodes(normalizedGraph.nodes),
      edgeImpacts: []
    }
  ];

  let priorNodes = cloneNodes(normalizedGraph.nodes);

  for (let step = 1; step <= resolvedOptions.steps; step += 1) {
    const priorById = new Map(priorNodes.map((node) => [node.id, node]));
    const edgeImpacts = getEdgeImpacts(
      normalizedGraph.edges,
      priorById,
      step,
      resolvedOptions.sensitivity
    );

    const nextNodes = priorNodes.map((node) => {
      const weightedNeighborStress = edgeImpacts
        .filter((edgeImpact) => edgeImpact.active && edgeImpact.target === node.id)
        .reduce((total, edgeImpact) => total + edgeImpact.weightedNeighborStress, 0);
      const normalizedDirectShock = getDirectShockForStep(
        normalizedEvent,
        node.id,
        step
      );
      const nextStress =
        node.stress * resolvedOptions.decay +
        normalizedDirectShock +
        weightedNeighborStress * resolvedOptions.sensitivity -
        node.resilience;

      return {
        ...node,
        stress: roundStress(clampStress(nextStress))
      };
    });

    timeline.push({
      step,
      label: `Propagation wave ${step}`,
      nodes: nextNodes,
      edgeImpacts
    });

    priorNodes = nextNodes;
  }

  return {
    finalGraph: {
      nodes: cloneNodes(priorNodes),
      edges: normalizedGraph.edges.map((edge) => ({ ...edge }))
    },
    timeline,
    options: resolvedOptions
  };
}

export function getDirectShockForStep(
  event: StressEvent,
  nodeId: string,
  step: number
): number {
  const scale = getEventScale(event);

  return event.shocks
    .filter((shock) => shock.nodeId === nodeId)
    .filter((shock) => {
      const firstActiveStep = shock.delay + 1;
      return step >= firstActiveStep && step < firstActiveStep + shock.duration;
    })
    .reduce((total, shock) => total + normalizeScore(shock.shock, scale), 0);
}

export function getStressBand(stress: number):
  | "stable"
  | "neutral"
  | "elevated"
  | "high"
  | "extreme" {
  if (stress < 0.25) {
    return "stable";
  }

  if (stress < 0.4) {
    return "neutral";
  }

  if (stress < 0.6) {
    return "elevated";
  }

  if (stress < 0.8) {
    return "high";
  }

  return "extreme";
}

export function summarizeStress(nodes: EconomicNode[]) {
  const averageStress =
    nodes.reduce((total, node) => total + node.stress, 0) / nodes.length;
  const sorted = [...nodes].sort((a, b) => b.stress - a.stress);
  const distribution = sorted.reduce<Record<string, number>>((counts, node) => {
    const band = getStressBand(node.stress);
    counts[band] = (counts[band] ?? 0) + 1;
    return counts;
  }, {});

  return {
    averageStress: roundStress(averageStress),
    highestStressNode: sorted[0],
    distribution
  };
}

function getEdgeImpacts(
  edges: EconomicEdge[],
  priorById: Map<string, EconomicNode>,
  step: number,
  sensitivity: number
): EdgeImpact[] {
  return edges.map((edge) => {
    const sourceNode = priorById.get(edge.source);
    const active = Boolean(sourceNode) && step >= edge.delay;
    const multiplier = getDirectionMultiplier(edge.direction);
    const weightedNeighborStress = active
      ? (sourceNode?.stress ?? 0) * edge.weight * edge.confidence * multiplier
      : 0;

    return {
      source: edge.source,
      target: edge.target,
      active,
      weightedNeighborStress,
      contribution: weightedNeighborStress * sensitivity,
      delay: edge.delay,
      relationship_type: edge.relationship_type,
      confidence: edge.confidence,
      explanation: edge.explanation
    };
  });
}

function cloneNodes(nodes: EconomicNode[], scale = getNodeScale(nodes)): EconomicNode[] {
  return nodes.map((node) => ({
    ...node,
    stress: normalizeBoundedScore(node.stress, scale),
    liquidity: normalizeBoundedScore(node.liquidity, scale),
    inflation_heat: normalizeBoundedScore(node.inflation_heat, scale),
    credit_stress: normalizeBoundedScore(node.credit_stress, scale),
    volatility: normalizeBoundedScore(node.volatility, scale),
    growth_pressure: normalizeBoundedScore(node.growth_pressure, scale),
    resilience: normalizeBoundedScore(node.resilience, scale),
    evidence: [...node.evidence]
  }));
}

function normalizeGraph(graph: EconomicGraph): EconomicGraph {
  const scale = getNodeScale(graph.nodes);

  return {
    nodes: cloneNodes(graph.nodes, scale),
    edges: graph.edges.map((edge) => ({ ...edge }))
  };
}

function normalizeEvent(event: StressEvent): StressEvent {
  const scale = getEventScale(event);

  return {
    ...event,
    shocks: event.shocks.map((shock) => ({
      ...shock,
      shock: normalizeBoundedScore(shock.shock, scale)
    }))
  };
}

function validateScenarioInput(graph: EconomicGraph, event: StressEvent): void {
  if (graph.nodes.length === 0) {
    throw new Error("Scenario graph must include at least one node.");
  }

  const nodeIds = new Set(graph.nodes.map((node) => node.id));

  if (nodeIds.size !== graph.nodes.length) {
    throw new Error("Scenario graph contains duplicate node ids.");
  }

  for (const node of graph.nodes) {
    if (!isNormalizedScore(node.stress) || !isNormalizedScore(node.resilience)) {
      throw new Error(`Node ${node.id} has a stress score outside 0..1.`);
    }
  }

  for (const edge of graph.edges) {
    if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) {
      throw new Error(`Edge ${edge.source}->${edge.target} references a missing node.`);
    }
  }

  for (const shock of event.shocks) {
    if (!nodeIds.has(shock.nodeId)) {
      throw new Error(`Event shock references a missing node: ${shock.nodeId}.`);
    }
  }
}

function getDirectionMultiplier(direction: EdgeDirection): number {
  return direction === "relief" ? -1 : 1;
}

function clampStress(stress: number): number {
  return Math.max(STRESS_MIN, Math.min(STRESS_MAX, stress));
}

function roundStress(stress: number): number {
  return Math.round(stress * 100) / 100;
}

function normalizeBoundedScore(value: number, scale: number): number {
  return roundStress(clampStress(normalizeScore(value, scale)));
}

function normalizeScore(value: number, scale: number): number {
  return value / scale;
}

function getNodeScale(nodes: EconomicNode[]): number {
  return nodes.some((node) =>
    [
      node.stress,
      node.liquidity,
      node.inflation_heat,
      node.credit_stress,
      node.volatility,
      node.growth_pressure,
      node.resilience
    ].some((value) => value > STRESS_MAX)
  )
    ? LEGACY_PERCENT_SCALE
    : NORMALIZED_SCALE;
}

function getEventScale(event: StressEvent): number {
  return event.shocks.some((shock) => shock.shock > STRESS_MAX)
    ? LEGACY_PERCENT_SCALE
    : NORMALIZED_SCALE;
}

function isNormalizedScore(value: number): boolean {
  return value >= STRESS_MIN && value <= STRESS_MAX;
}

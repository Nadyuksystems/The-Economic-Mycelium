export enum LODLevel {
  MACRO_ONLY = 0,
  SECTORAL = 1,
  FULL_DETAIL = 2
}

export type NodeType =
  | "policy"
  | "funding"
  | "macro"
  | "financial"
  | "real_asset"
  | "commodity"
  | "household"
  | "sector"
  | "sentiment"
  | "corridor"
  | "supply_chain";

export type EdgeDirection = "pressure" | "relief";

export type SourceType = "sample" | "official" | "news" | "filing" | "market" | "user";

export interface SourceProvenance {
  id: string;
  title: string;
  source_type: SourceType;
  publisher?: string | null;
  url?: string | null;
  retrieved_at?: string | null;
  reliability: number;
  notes?: string | null;
}

export interface EvidenceItem {
  id: string;
  summary: string;
  provenance: SourceProvenance;
  confidence: number;
  as_of?: string | null;
  notes?: string | null;
}

export interface EconomicNode {
  id: string;
  label: string;
  type: NodeType;
  cluster: string;
  stress: number;
  liquidity: number;
  inflation_heat: number;
  credit_stress: number;
  volatility: number;
  growth_pressure: number;
  resilience: number;
  description: string;
  evidence: string[];
  evidence_items?: EvidenceItem[];
  gics_code?: string | null;
  gics_sector?: string | null;
  gics_industry_group?: string | null;
  market_cap_weight?: number | null;
  leverage_ratio?: number | null;
  beta_sensitivity?: number | null;
  parent_cluster?: string | null;
  throughput_capacity_pct?: number | null;
  transit_delay_days?: number | null;
  freight_rate_multiplier?: number | null;
  chokepoint_type?: string | null;
}

export interface SectorNode extends EconomicNode {
  gics_code: string;
  gics_sector: string;
  gics_industry_group?: string | null;
  market_cap_weight: number;
  leverage_ratio: number;
  beta_sensitivity: number;
  parent_cluster: string;
}

export interface EconomicEdge {
  source: string;
  target: string;
  relationship_type: string;
  weight: number;
  delay: number;
  confidence: number;
  direction: EdgeDirection;
  explanation: string;
  evidence_items?: EvidenceItem[];
  throughput_capacity_pct?: number | null;
  transit_delay_days?: number | null;
  freight_rate_multiplier?: number | null;
  chokepoint_type?: string | null;
}

export interface SupplyChainEdge extends EconomicEdge {
  throughput_capacity_pct: number;
  transit_delay_days: number;
  freight_rate_multiplier: number;
  chokepoint_type?: string | null;
}

export interface EconomicGraph {
  nodes: EconomicNode[];
  edges: EconomicEdge[];
  sectors?: SectorNode[];
  corridors?: EconomicNode[];
  supply_chain_edges?: SupplyChainEdge[];
  provenance?: SourceProvenance[];
}

export interface EventShock {
  nodeId: string;
  shock: number;
  delay: number;
  duration: number;
  note: string;
}

export interface EconomicEvent {
  id: string;
  label: string;
  origin: string;
  summary: string;
  description: string;
  shocks: EventShock[];
  confidence?: number;
  source_provenance?: SourceProvenance[];
}

export interface StressEvent extends EconomicEvent {}

export interface PropagationOptions {
  decay: number;
  sensitivity: number;
  steps: number;
}

export interface ManualScenarioInputs {
  rates_up: number;
  oil_price_up: number;
  shipping_delay: number;
  consumer_demand_down: number;
  labor_pressure_up: number;
}

export interface EdgeImpact {
  source: string;
  target: string;
  active: boolean;
  weightedNeighborStress: number;
  contribution: number;
  delay: number;
  relationship_type: string;
  confidence: number;
  explanation: string;
}

export type StressBand = "stable" | "neutral" | "elevated" | "high" | "extreme";

export interface TopStressNode {
  id: string;
  label: string;
  cluster: string;
  stress: number;
  band: StressBand;
}

export interface ClusterStressSummary {
  cluster: string;
  count: number;
  average_stress: number;
}

export interface StressSummary {
  average_stress: number;
  highest_stress_node: TopStressNode;
  distribution: Record<string, number>;
}

export interface BaselineChange {
  node_id: string;
  label: string;
  baseline_stress: number;
  current_stress: number;
  change: number;
}

export interface CausalPathItem {
  node_id: string;
  node_label: string;
  path_type: "baseline" | "direct_shock" | "branch";
  title: string;
  explanation: string;
  contribution: number;
  confidence: number;
  source_id?: string | null;
  source_label?: string | null;
}

export interface EventFeedEntry {
  kind: "baseline" | "shock" | "causal_path";
  wave_label: string;
  title: string;
  body: string;
  stress_delta: number;
  confidence: number;
}

export interface CausalRootShock {
  id: string;
  node_id: string;
  node_label: string;
  wave: number;
  magnitude: number;
  confidence: number;
  reason: string;
}

export interface CausalTraceNode {
  node_id: string;
  node_label: string;
  classification: "direct" | "downstream" | "baseline_dynamics" | "baseline";
  effect_order: number;
  baseline_stress: number;
  current_stress: number;
  change: number;
  root_shock_ids: string[];
  confidence: number;
  reason: string;
}

export interface CausalTraceEdge {
  source: string;
  target: string;
  active: boolean;
  contribution: number;
  confidence: number;
  root_shock_ids: string[];
  reason: string;
}

export interface CausalTraceCluster {
  cluster: string;
  baseline_average_stress: number;
  current_average_stress: number;
  change: number;
  response: "amplified" | "absorbed" | "dampened" | "stable" | "baseline";
  root_shock_ids: string[];
  confidence: number;
  reason: string;
}

export interface CausalTracePath {
  root_shock_id: string;
  node_ids: string[];
  edge_keys: string[];
  effect_order: number;
  confidence: number;
  reason: string;
}

export interface CausalTrace {
  state: "baseline" | "scenario_applied";
  root_shocks: CausalRootShock[];
  direct_node_ids: string[];
  downstream_node_ids: string[];
  node_changes: CausalTraceNode[];
  edge_impacts: CausalTraceEdge[];
  clusters: CausalTraceCluster[];
  paths: CausalTracePath[];
  material_downstream_propagation: boolean;
  propagation_notice?: string | null;
}

export interface TimelineStep {
  step: number;
  label: string;
  nodes: EconomicNode[];
  edgeImpacts: EdgeImpact[];
}

export interface PropagationResult {
  finalGraph: EconomicGraph;
  timeline: TimelineStep[];
  options: PropagationOptions;
}

export type StressPropagationResult = PropagationResult;

export interface ScenarioViewModel {
  state: "baseline" | "scenario_applied";
  current_nodes: EconomicNode[];
  edges: EconomicEdge[];
  edge_impacts: EdgeImpact[];
  stress_summary: StressSummary;
  top_stressed_nodes: TopStressNode[];
  cluster_stress_summary: ClusterStressSummary[];
  baseline_changes: BaselineChange[];
  causal_paths: CausalPathItem[];
  event_feed_entries: EventFeedEntry[];
  causal_trace: CausalTrace;
}

export interface ScenarioResult {
  scenario_id: string;
  state: "baseline" | "scenario_applied";
  graph: EconomicGraph;
  event: EconomicEvent;
  propagation: StressPropagationResult;
  view: ScenarioViewModel;
  boundary_notice: string;
  generated_at: string;
}

export interface ScenarioRunRequest {
  event_id?: string;
  options?: Partial<PropagationOptions>;
  manual_inputs?: Partial<ManualScenarioInputs>;
}

export interface HealthStatus {
  status: "ok";
  mode: "local-sample";
  external_apis: boolean;
  database: boolean;
}

export interface EventMapping {
  matched: boolean;
  interpreted_event: string;
  mapped_inputs: ManualScenarioInputs;
  suggested_preset_id?: string | null;
  mapping_confidence: number;
  mapping_reasons: string[];
  unsupported_terms: string[];
}

export interface EventIngestionRequest {
  event_text: string;
  selected_preset_id?: string | null;
  manual_inputs?: Partial<ManualScenarioInputs> | null;
  options?: Partial<PropagationOptions>;
}

export interface EventIngestionResult {
  mapping: EventMapping;
  scenario: ScenarioResult;
}

export interface ExternalSignal {
  source: string;
  series_id: string;
  value_change: number;
  unit: string;
  as_of_date: string;
}

export interface SignalNormalizationResult {
  matched: boolean;
  interpreted_signal: string;
  event: EconomicEvent;
  normalization_confidence: number;
  unmapped_series_id?: string | null;
}

export interface SignalIngestionRequest {
  signal: ExternalSignal;
}

export interface LiveSignalFetchRequest {
  series_id: string;
}

export interface SignalIngestionResult {
  normalization: SignalNormalizationResult;
  scenario: ScenarioResult;
}

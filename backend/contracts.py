from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum, IntEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class LODLevel(IntEnum):
    MACRO_ONLY = 0
    SECTORAL = 1
    FULL_DETAIL = 2


class NodeType(str, Enum):
    POLICY = "policy"
    FUNDING = "funding"
    MACRO = "macro"
    FINANCIAL = "financial"
    REAL_ASSET = "real_asset"
    COMMODITY = "commodity"
    HOUSEHOLD = "household"
    SECTOR = "sector"
    SENTIMENT = "sentiment"
    CORRIDOR = "corridor"
    SUPPLY_CHAIN = "supply_chain"


class EdgeDirection(str, Enum):
    PRESSURE = "pressure"
    RELIEF = "relief"


class SourceProvenance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    source_type: Literal["sample", "official", "news", "filing", "market", "user"]
    publisher: str | None = None
    url: HttpUrl | None = None
    retrieved_at: datetime | None = None
    reliability: float = Field(default=0.5, ge=0, le=1)
    notes: str | None = None


class EvidenceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    summary: str
    provenance: SourceProvenance
    confidence: float = Field(ge=0, le=1)
    as_of: datetime | None = None
    notes: str | None = None


class EconomicNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    type: NodeType
    cluster: str
    stress: float = Field(ge=0, le=1)
    liquidity: float = Field(ge=0, le=1)
    inflation_heat: float = Field(ge=0, le=1)
    credit_stress: float = Field(ge=0, le=1)
    volatility: float = Field(ge=0, le=1)
    growth_pressure: float = Field(ge=0, le=1)
    resilience: float = Field(ge=0, le=1)
    description: str
    evidence: list[str] = Field(default_factory=list)
    evidence_items: list[EvidenceItem] = Field(default_factory=list)
    # V3.0 Sector & Supply Chain extended optional fields
    gics_code: str | None = None
    gics_sector: str | None = None
    gics_industry_group: str | None = None
    market_cap_weight: float | None = Field(default=None, ge=0, le=1)
    leverage_ratio: float | None = Field(default=None, ge=0)
    beta_sensitivity: float | None = Field(default=None, ge=0)
    parent_cluster: str | None = None
    throughput_capacity_pct: float | None = Field(default=None, ge=0, le=1)
    transit_delay_days: int | None = Field(default=None, ge=0)
    freight_rate_multiplier: float | None = Field(default=None, ge=0)
    chokepoint_type: str | None = None


class SectorNode(EconomicNode):
    model_config = ConfigDict(extra="forbid")

    gics_code: str
    gics_sector: str
    gics_industry_group: str | None = None
    market_cap_weight: float = Field(default=0.0, ge=0, le=1)
    leverage_ratio: float = Field(default=0.0, ge=0)
    beta_sensitivity: float = Field(default=1.0, ge=0)
    parent_cluster: str


class EconomicEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    target: str
    relationship_type: str
    weight: float = Field(ge=0, le=1)
    delay: int = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    direction: EdgeDirection
    explanation: str
    evidence_items: list[EvidenceItem] = Field(default_factory=list)
    # V3.0 Supply Chain edge optional fields
    throughput_capacity_pct: float | None = Field(default=None, ge=0, le=1)
    transit_delay_days: int | None = Field(default=None, ge=0)
    freight_rate_multiplier: float | None = Field(default=None, ge=0)
    chokepoint_type: str | None = None


class SupplyChainEdge(EconomicEdge):
    model_config = ConfigDict(extra="forbid")

    throughput_capacity_pct: float = Field(default=1.0, ge=0, le=1)
    transit_delay_days: int = Field(default=0, ge=0)
    freight_rate_multiplier: float = Field(default=1.0, ge=0)
    chokepoint_type: str | None = None


class EconomicGraph(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nodes: list[EconomicNode]
    edges: list[EconomicEdge]
    sectors: list[SectorNode] = Field(default_factory=list)
    corridors: list[EconomicNode] = Field(default_factory=list)
    supply_chain_edges: list[SupplyChainEdge] = Field(default_factory=list)
    provenance: list[SourceProvenance] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_graph_integrity(self) -> EconomicGraph:
        if not self.nodes:
            raise ValueError("EconomicGraph must include at least one node.")

        node_ids = [node.id for node in self.nodes]
        unique_node_ids = set(node_ids)

        if len(unique_node_ids) != len(node_ids):
            raise ValueError("EconomicGraph contains duplicate node ids.")

        for edge in self.edges:
            if edge.source not in unique_node_ids or edge.target not in unique_node_ids:
                raise ValueError(
                    f"EconomicEdge {edge.source}->{edge.target} references a missing node."
                )

        return self

    def filter_by_lod(self, lod: LODLevel | int) -> EconomicGraph:
        lod_int = int(lod)
        if lod_int >= 2:
            return self

        filtered_nodes = []
        for n in self.nodes:
            if lod_int == 0:
                if n.id.startswith("gics_") or n.type in (NodeType.CORRIDOR, NodeType.SUPPLY_CHAIN):
                    continue
            elif lod_int == 1:
                if n.type in (NodeType.CORRIDOR, NodeType.SUPPLY_CHAIN):
                    continue
            filtered_nodes.append(n)

        node_ids = {n.id for n in filtered_nodes}
        filtered_edges = [
            e for e in self.edges if e.source in node_ids and e.target in node_ids
        ]
        return EconomicGraph(
            nodes=filtered_nodes,
            edges=filtered_edges,
            provenance=self.provenance,
            sectors=[s for s in self.sectors if s.id in node_ids],
            corridors=[c for c in self.corridors if c.id in node_ids],
            supply_chain_edges=[
                e for e in self.supply_chain_edges if e.source in node_ids and e.target in node_ids
            ],
        )


class EventShock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nodeId: str
    shock: float = Field(ge=0, le=1)
    delay: int = Field(ge=0)
    duration: int = Field(ge=1)
    note: str


class EconomicEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    origin: str
    summary: str
    description: str
    shocks: list[EventShock]
    confidence: float = Field(default=0.5, ge=0, le=1)
    source_provenance: list[SourceProvenance] = Field(default_factory=list)


class PropagationOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decay: float = Field(default=0.92, ge=0, le=1)
    sensitivity: float = Field(default=0.4, ge=0)
    steps: int = Field(default=2, ge=0, le=12)
    engine_version: Literal["v1_legacy", "v2_coupled"] = "v1_legacy"


class ManualScenarioInputs(BaseModel):
    """Small, explicit local-only controls for deterministic scenario shocks."""

    model_config = ConfigDict(extra="forbid")

    rates_up: float = Field(default=0, ge=0, le=1)
    oil_price_up: float = Field(default=0, ge=0, le=1)
    shipping_delay: float = Field(default=0, ge=0, le=1)
    consumer_demand_down: float = Field(default=0, ge=0, le=1)
    labor_pressure_up: float = Field(default=0, ge=0, le=1)


class EventMapping(BaseModel):
    """Deterministic event-text-to-shock mapping result. No live data, no
    external calls, no LLM inference — a fixed keyword-rule table only."""

    model_config = ConfigDict(extra="forbid")

    matched: bool
    interpreted_event: str
    mapped_inputs: ManualScenarioInputs
    suggested_preset_id: str | None = None
    mapping_confidence: float = Field(ge=0, le=1)
    mapping_reasons: list[str] = Field(default_factory=list)
    unsupported_terms: list[str] = Field(default_factory=list)


class EdgeImpact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    target: str
    active: bool
    weightedNeighborStress: float
    contribution: float
    delay: int
    relationship_type: str
    confidence: float = Field(ge=0, le=1)
    explanation: str


class TopStressNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    cluster: str
    stress: float = Field(ge=0, le=1)
    band: Literal["stable", "neutral", "elevated", "high", "extreme"]


class ClusterStressSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cluster: str
    count: int = Field(ge=1)
    average_stress: float = Field(ge=0, le=1)


class StressSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    average_stress: float = Field(ge=0, le=1)
    highest_stress_node: TopStressNode
    distribution: dict[str, int]


class BaselineChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str
    label: str
    baseline_stress: float = Field(ge=0, le=1)
    current_stress: float = Field(ge=0, le=1)
    change: float


class CausalPathItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str
    node_label: str
    path_type: Literal["baseline", "direct_shock", "branch"]
    title: str
    explanation: str
    contribution: float
    confidence: float = Field(ge=0, le=1)
    source_id: str | None = None
    source_label: str | None = None


class EventFeedEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["baseline", "shock", "causal_path"]
    wave_label: str
    title: str
    body: str
    stress_delta: float
    confidence: float = Field(ge=0, le=1)


class CausalRootShock(BaseModel):
    """A deterministic starting point for a scenario trace."""

    model_config = ConfigDict(extra="forbid")

    id: str
    node_id: str
    node_label: str
    wave: int = Field(ge=1)
    magnitude: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    reason: str


class CausalTraceNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str
    node_label: str
    classification: Literal["direct", "downstream", "baseline_dynamics", "baseline"]
    effect_order: int = Field(ge=0)
    baseline_stress: float = Field(ge=0, le=1)
    current_stress: float = Field(ge=0, le=1)
    change: float
    root_shock_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    reason: str


class CausalTraceEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    target: str
    active: bool
    contribution: float
    confidence: float = Field(ge=0, le=1)
    root_shock_ids: list[str] = Field(default_factory=list)
    reason: str


class CausalTraceCluster(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cluster: str
    baseline_average_stress: float = Field(ge=0, le=1)
    current_average_stress: float = Field(ge=0, le=1)
    change: float
    response: Literal["amplified", "absorbed", "dampened", "stable", "baseline"]
    root_shock_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    reason: str


class CausalTracePath(BaseModel):
    model_config = ConfigDict(extra="forbid")

    root_shock_id: str
    node_ids: list[str] = Field(min_length=1)
    edge_keys: list[str] = Field(default_factory=list)
    effect_order: int = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    reason: str


class CausalTrace(BaseModel):
    """Scenario explainability contract derived only from deterministic inputs."""

    model_config = ConfigDict(extra="forbid")

    state: Literal["baseline", "scenario_applied"]
    root_shocks: list[CausalRootShock]
    direct_node_ids: list[str]
    downstream_node_ids: list[str]
    node_changes: list[CausalTraceNode]
    edge_impacts: list[CausalTraceEdge]
    clusters: list[CausalTraceCluster]
    paths: list[CausalTracePath]
    material_downstream_propagation: bool
    propagation_notice: str | None = None


class TimelineStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: int = Field(ge=0)
    label: str
    nodes: list[EconomicNode]
    edgeImpacts: list[EdgeImpact]


class StressPropagationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    finalGraph: EconomicGraph
    timeline: list[TimelineStep]
    options: PropagationOptions


class ScenarioViewModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: Literal["baseline", "scenario_applied"]
    current_nodes: list[EconomicNode]
    edges: list[EconomicEdge]
    edge_impacts: list[EdgeImpact]
    stress_summary: StressSummary
    top_stressed_nodes: list[TopStressNode]
    cluster_stress_summary: list[ClusterStressSummary]
    baseline_changes: list[BaselineChange]
    causal_paths: list[CausalPathItem]
    event_feed_entries: list[EventFeedEntry]
    causal_trace: CausalTrace


class MatrixShockInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str
    magnitude: float = Field(ge=0, le=1)
    wave_delay: int = Field(default=0, ge=0, le=10)
    duration: int = Field(default=3, ge=1, le=10)


class ScenarioRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = "fed-rate-hike-v0"
    options: PropagationOptions = Field(default_factory=PropagationOptions)
    manual_inputs: ManualScenarioInputs | None = None
    shock_matrix: list[MatrixShockInput] | None = None
    lod_level: LODLevel = LODLevel.FULL_DETAIL


class ScenarioResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    state: Literal["baseline", "scenario_applied"]
    graph: EconomicGraph
    event: EconomicEvent
    propagation: StressPropagationResult
    view: ScenarioViewModel
    boundary_notice: str
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class EventIngestionRequest(BaseModel):
    """Manual Event Ingestion V0 request. Priority for the resulting
    scenario is: explicit nonzero manual_inputs, then event-mapped inputs,
    then selected_preset_id (or a mapping-suggested preset), then default."""

    model_config = ConfigDict(extra="forbid")

    event_text: str
    selected_preset_id: str | None = None
    manual_inputs: ManualScenarioInputs | None = None
    options: PropagationOptions = Field(default_factory=PropagationOptions)


class EventIngestionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mapping: EventMapping
    scenario: ScenarioResult


class HealthStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]
    mode: Literal["local-sample"]
    external_apis: bool
    database: bool


class PathSensitivityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_node_id: str
    target_node_id: str
    shock_magnitude: float = Field(default=0.5, ge=0.0, le=1.0)


class PathSensitivityDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path_nodes: list[str]
    path_edges: list[str]
    attenuation_factor: float
    marginal_sensitivity: float
    wave_latency: int
    primary_bottleneck: str
    primary_amplifier: str
    path_label: str


class PathSensitivityReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_node_id: str
    target_node_id: str
    shock_magnitude: float = Field(ge=0, le=1)
    paths: list[PathSensitivityDetail]
    dominant_path: PathSensitivityDetail | None = None
    summary_explanation: str
    boundary_notice: str


class ReportBrandingOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institution_title: str = Field(default="Macro Stress Terminal", max_length=120)
    analyst_notes: str | None = Field(default=None, max_length=2000)
    classification_label: Literal[
        "UNCLASSIFIED",
        "INTERNAL USE ONLY",
        "CONFIDENTIAL",
        "RESTRICTED",
    ] = Field(default="UNCLASSIFIED")
    brand_color: str = Field(default="#1e3a8a", max_length=30)


class ReportExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    branding: ReportBrandingOptions = Field(default_factory=ReportBrandingOptions)


class ReportExportResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    filename: str
    html_content: str
    report_model: dict


class DebtMaturityProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    short_term_1y_pct: float = Field(..., ge=0.0, le=1.0, description="Percentage of debt maturing in <= 1 year")
    medium_term_3y_pct: float = Field(..., ge=0.0, le=1.0, description="Percentage of debt maturing in 2-3 years")
    long_term_5y_pct: float = Field(..., ge=0.0, le=1.0, description="Percentage of debt maturing in > 3 years")
    avg_coupon_rate_pct: float = Field(..., description="Historical average weighted coupon rate")


class FinancialFragilityMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sector_id: str
    sector_name: str
    leverage_ratio: float
    icr_base: float
    icr_stressed: float
    refinancing_spread_bps: float
    maturity_profile: DebtMaturityProfile
    fragility_score: float = Field(..., ge=0.0, le=1.0)
    distress_flag: Literal["SAFE", "WATCHLIST", "ELEVATED_RISK", "DEBT_DISTRESS"]


class FragilityAssessmentReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    macro_stress_level: float
    sector_metrics: dict[str, FinancialFragilityMetrics]
    high_fragility_sectors: list[str]
    distressed_debt_volume_est_bn: float
    boundary_notice: str = Field(
        default="Private research tool; balance-sheet fragility metrics are stylized simulation models and do not constitute financial advice."
    )


class NewsSynthesisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=5, max_length=10000, description="Raw unstructured macro text")
    prompt_strategy: Literal["fomc_statement", "earnings_call", "geopolitical_news", "supply_chain_report", "general_macro"] = Field(default="general_macro")
    ollama_model: str = Field(default="llama3", max_length=50)


class ExtractedShockDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str
    node_label: str
    shock_magnitude: float = Field(..., ge=0.0, le=1.0)
    wave_delay: int = Field(default=0, ge=0)
    duration: int = Field(default=2, ge=1)
    reasoning: str


class NewsSynthesisResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    headline: str
    summary: str
    overall_sentiment: Literal["HAWKISH", "DOVISH", "RISK_OFF", "SUPPLY_CRUNCH", "NEUTRAL"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    extracted_shocks: list[ExtractedShockDetail]
    extracted_entities: list[str]
    is_local_llm: bool
    boundary_notice: str = Field(
        default="Private research tool; LLM extractions are stylized interpretations and do not constitute investment advice."
    )


class RegionalNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., description="Region identifier: reg_us, reg_eu, reg_cn, reg_jp, reg_uk, reg_em")
    name: str
    currency_code: str
    base_sovereign_yield_bps: float
    fx_peg_type: Literal["FLOATING", "MANAGED_FLOAT", "PEGGED"]
    trade_openness_pct: float


class RegionalContagionMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    region_id: str
    region_name: str
    sovereign_spread_bps: float
    fx_volatility_pct: float
    trade_contraction_pct: float
    contagion_stress_score: float = Field(..., ge=0.0, le=1.0)
    risk_level: Literal["CALM", "MODERATE_SPILLOVER", "HIGH_CONTAGION", "SOVEREIGN_CRISIS"]


class RegionalContagionSimRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    us_rate_shock_bps: float = Field(default=0.0, ge=-500.0, le=1000.0)
    global_trade_shock_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    risk_off_sentiment: float = Field(default=0.0, ge=0.0, le=1.0)


class RegionalContagionReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    contagion_spillover_index: float = Field(..., ge=0.0, le=1.0)
    regional_metrics: dict[str, RegionalContagionMetrics]
    top_vulnerable_regions: list[str]
    trade_spillover_matrix: dict[str, dict[str, float]]
    boundary_notice: str = Field(
        default="Private research view; cross-border simulations are stylized models for macro research and do not constitute investment or financial advice."
    )


class DesktopStatusReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    app_version: str = Field(default="0.0.1")
    environment: Literal["desktop_native", "web_browser", "local_fallback"] = Field(default="desktop_native")
    backend_pid: int | None = Field(default=None)
    is_backend_alive: bool = Field(default=True)
    window_dimensions: dict[str, int] = Field(default_factory=lambda: {"width": 1440, "height": 900})
    boundary_notice: str = Field(
        default="Private desktop terminal; local-first processing with zero external telemetry leakage."
    )


class MacroAnomalyAlert(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alert_id: str
    series_id: str
    node_id: str
    anomaly_type: Literal["VOLATILITY_SPIKE", "REGIME_SHIFT", "THRESHOLD_BREACH"]
    severity: Literal["INFO", "WARNING", "CRITICAL"]
    z_score: float
    value_change: float
    unit: str
    detected_at: str
    summary: str


class AnomalyRadarReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: str
    contagion_risk_flag: bool
    monitored_series_count: int
    highest_severity: Literal["CALM", "INFO", "WARNING", "CRITICAL"]
    active_alerts: list[MacroAnomalyAlert]
    boundary_notice: str = Field(
        default="Private research view; background anomaly detection relies on local statistical models and does not constitute financial advice."
    )


class MonteCarloNodeDistribution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str
    node_name: str
    mean_stress: float
    median_stress: float
    p05_stress: float
    p95_stress: float
    std_dev: float
    var_95: float
    cvar_95: float | None = None


class MonteCarloRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    iterations: int = Field(default=500, ge=10, le=10000)
    manual_inputs: ManualScenarioInputs | None = Field(default=None)
    shock_variance: float = Field(default=0.15, ge=0.01, le=0.50)
    confidence_level: float = Field(default=0.95, ge=0.80, le=0.99)
    engine_version: Literal["v1_legacy", "v2_coupled"] = "v2_coupled"
    degrees_of_freedom: float = Field(default=4.0, ge=2.1, le=30.0)


class SpectralNodeWeight(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str
    weight: float


class FeedbackCycleEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    target: str
    centrality: float


class SpectralRegimeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jacobian_spectral_radius: float
    regime: Literal["absorptive", "fragile_critical", "supercritical_cascade"]
    neumann_amplification: float | None = None
    top_amplifying_nodes: list[SpectralNodeWeight] = Field(default_factory=list)
    ihara_nonbacktracking_radius: float
    percolation_threshold: float | None = None
    has_feedback_cycles: bool
    top_cycle_edges: list[FeedbackCycleEdge] = Field(default_factory=list)
    backend_engine: str | None = None
    boundary_notice: str = Field(
        default="Research stress view only. Spectral diagnostics measure network stability and feedback structure, not market forecasts or financial advice."
    )


class PackSimulationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    shock_node_id: str = "corridor_hormuz"
    shock_magnitude: float = Field(default=0.80, ge=0.0, le=1.0)
    steps: int = Field(default=4, ge=1, le=12)


class MonteCarloReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    iterations_run: int
    confidence_level: float
    node_distributions: dict[str, MonteCarloNodeDistribution]
    top_tail_risk_nodes: list[str]
    boundary_notice: str = Field(
        default="Private research view; Monte Carlo distributions are stochastic model approximations and do not constitute financial advice."
    )


class PluginManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plugin_id: str
    plugin_name: str
    version: str
    author: str
    description: str
    is_active: bool
    custom_nodes_count: int
    custom_edges_count: int


class PluginRegistryReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    active_plugins: list[PluginManifest]
    total_custom_nodes: int
    total_custom_edges: int
    boundary_notice: str = Field(
        default="Private research view; plugins run 100% locally with zero external network transmission."
    )










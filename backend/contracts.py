from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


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


class EconomicGraph(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nodes: list[EconomicNode]
    edges: list[EconomicEdge]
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



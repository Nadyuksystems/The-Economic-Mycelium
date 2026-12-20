from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .causal_sensitivity import inspect_path_sensitivity
from .contracts import (
    EconomicEvent,
    EconomicGraph,
    EconomicNode,
    EventIngestionRequest,
    EventIngestionResult,
    FinancialFragilityMetrics,
    FragilityAssessmentReport,
    AnomalyRadarReport,
    DesktopStatusReport,
    HealthStatus,
    LODLevel,
    MacroAnomalyAlert,
    ManualScenarioInputs,
    MonteCarloNodeDistribution,
    MonteCarloReport,
    MonteCarloRequest,
    NewsSynthesisRequest,
    NewsSynthesisResponse,
    PathSensitivityRequest,
    PathSensitivityReport,
    PluginManifest,
    PluginRegistryReport,
    RegionalContagionReport,
    RegionalContagionSimRequest,
    ReportBrandingOptions,
    ReportExportRequest,
    ReportExportResponse,
    ScenarioResult,
    ScenarioRunRequest,
    SectorNode,
)
from .anomaly_radar import scan_anomaly_radar
from .monte_carlo import run_monte_carlo_simulation
from .plugin_system import get_plugin_registry_report, reload_plugins
from .event_mapper import map_event_text
from .external_adapter import (
    LiveSignalFetchRequest,
    SignalIngestionRequest,
    SignalIngestionResult,
    normalize_signal,
)
from .fragility_model import assess_financial_fragility, calculate_sector_fragility
from .freshness_monitor import (
    RegistryFreshnessReport,
    evaluate_registry_freshness,
    observation_dates_from_vintages,
)
from .llm_synthesizer import synthesize_macro_news
from .regional_contagion import get_trade_spillover_matrix, simulate_regional_contagion
from .fred_client import FredClientError, get_fred_api_key
from .fred_replay import FredReplayError, FredSnapshotValidationError
from .live_ingestion import UnregisteredLiveSeriesError, ingest_live_fred
from .pack_refresh import LkgRunResult, PackRefreshReport, refresh_registered_pack, run_from_latest_known_good
from .sample_data import find_event, load_events, load_graph
from .scenario import has_nonzero_manual_inputs, reset_scenario, run_scenario
from .snapshot_store import SnapshotStoreError
from .source_registry import SourceRegistryError

from .vintage_store import VintageStore

app = FastAPI(
    title="Economic Mycelium Local Backend",
    version="0.1.0",
    description="Local sample-data boundary for macro stress research. No live APIs.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "null",
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthStatus)
def health() -> HealthStatus:
    return HealthStatus(
        status="ok",
        mode="local-sample",
        external_apis=False,
        database=False,
    )


@app.get("/graph", response_model=EconomicGraph)
def get_graph(lod: int = 2) -> EconomicGraph:
    """V3.0 Sector & Supply Chain: return EconomicGraph filtered by LOD level (0=Macro, 1=Sectoral, 2=Full)."""
    return load_graph().filter_by_lod(lod)


@app.get("/sectors", response_model=list[SectorNode])
def get_sectors() -> list[SectorNode]:
    """V3.0 Sector & Supply Chain: return all 24 GICS industry sector nodes."""
    return load_graph().sectors


@app.get("/corridors", response_model=list[EconomicNode])
def get_corridors() -> list[EconomicNode]:
    """V3.0 Sector & Supply Chain: return all supply chain corridor and bottleneck nodes."""
    return load_graph().corridors


@app.get("/events", response_model=list[EconomicEvent])
def get_events() -> list[EconomicEvent]:
    return load_events()


@app.get("/data/freshness", response_model=RegistryFreshnessReport)
def get_freshness() -> RegistryFreshnessReport:
    """V1.3 Automated Source Freshness Monitor: return freshness evaluation
    report for all enabled series in the source registry.

    Ages come only from local vintage observations. Missing series stay
    UNOBSERVED — the route never fabricates Fresh from fixture defaults.
    """
    from datetime import datetime, timezone

    return evaluate_registry_freshness(
        eval_date=datetime.now(timezone.utc),
        custom_dates=observation_dates_from_vintages(),
    )


@app.get("/data/vintages/summary")
def get_vintages_summary() -> dict:
    """V2.0 Vintage Store: return summary of series observation records and vintages."""
    store = VintageStore()
    store.seed_from_registry()
    return store.get_all_vintages_summary()


@app.get("/data/series/{series_id}/vintages")
def get_series_vintages(series_id: str, as_of_date: str | None = None) -> dict:
    """V2.0 Vintage Store: return observations for a series, optionally filtered as of a specific vintage date."""
    store = VintageStore()
    store.seed_from_registry()
    observations = store.get_series_observations(series_id, as_of_date=as_of_date)
    return {
        "series_id": series_id,
        "as_of_date": as_of_date,
        "count": len(observations),
        "observations": observations,
    }


@app.post("/scenario/run", response_model=ScenarioResult)
def post_scenario_run(
    request: ScenarioRunRequest | None = None,
) -> ScenarioResult:
    resolved_request = request or ScenarioRunRequest()
    graph = load_graph()

    try:
        event = find_event(resolved_request.event_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Scenario event not found.") from exc

    return run_scenario(
        graph,
        event,
        resolved_request.options,
        resolved_request.manual_inputs,
        resolved_request.shock_matrix,
    )


@app.post("/scenario/reset", response_model=ScenarioResult)
def post_scenario_reset() -> ScenarioResult:
    graph = load_graph()
    event = find_event("fed-rate-hike-v0")
    return reset_scenario(graph, event)


@app.post("/event/ingest", response_model=EventIngestionResult)
def post_event_ingest(request: EventIngestionRequest) -> EventIngestionResult:
    mapping = map_event_text(request.event_text)
    graph = load_graph()
    default_preset_id = "fed-rate-hike-v0"

    if request.manual_inputs is not None and has_nonzero_manual_inputs(request.manual_inputs):
        base_event = find_event(default_preset_id)
        resolved_manual_inputs = request.manual_inputs
    elif has_nonzero_manual_inputs(mapping.mapped_inputs):
        base_event = find_event(default_preset_id)
        resolved_manual_inputs = mapping.mapped_inputs
    elif mapping.suggested_preset_id:
        try:
            base_event = find_event(mapping.suggested_preset_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Suggested preset not found.") from exc
        resolved_manual_inputs = None
    elif request.selected_preset_id and request.selected_preset_id != default_preset_id:
        try:
            base_event = find_event(request.selected_preset_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Selected preset not found.") from exc
        resolved_manual_inputs = None
    else:
        base_event = find_event(default_preset_id)
        resolved_manual_inputs = ManualScenarioInputs()

    scenario = run_scenario(graph, base_event, request.options, resolved_manual_inputs)

    return EventIngestionResult(mapping=mapping, scenario=scenario)


@app.post("/signal/ingest", response_model=SignalIngestionResult)
def post_signal_ingest(request: SignalIngestionRequest) -> SignalIngestionResult:
    normalization = normalize_signal(request.signal)
    graph = load_graph()
    scenario = run_scenario(graph, normalization.event)

    return SignalIngestionResult(normalization=normalization, scenario=scenario)


@app.post("/signal/fetch-live", response_model=SignalIngestionResult)
def post_signal_fetch_live(request: LiveSignalFetchRequest) -> SignalIngestionResult:
    if get_fred_api_key() is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "FRED_API_KEY is not configured on this backend. Set the "
                "environment variable to enable live fetch, or use the "
                "static fixture panel instead."
            ),
        )

    try:
        ingestion = ingest_live_fred(request.series_id)
    except UnregisteredLiveSeriesError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except FredClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except FredSnapshotValidationError as exc:
        issue_codes = ", ".join(issue.code for issue in exc.issues)
        raise HTTPException(
            status_code=502,
            detail=(
                f"FRED response for series '{request.series_id}' failed "
                f"validation ({issue_codes}); latest-known-good was not updated."
            ),
        ) from None
    except (FredReplayError, SnapshotStoreError, SourceRegistryError, OSError):
        raise HTTPException(
            status_code=500,
            detail=(
                "Local ingestion persistence failed; latest-known-good was "
                "not updated."
            ),
        ) from None

    return SignalIngestionResult(
        normalization=ingestion.replay.normalization,
        scenario=ingestion.replay.scenario,
    )


@app.post("/signal/refresh-pack", response_model=PackRefreshReport)
def post_signal_refresh_pack() -> PackRefreshReport:
    """Refresh registered FRED, BEA, and BLS series through the V1 LKG ingest path.

    Missing provider API keys mark those rows as key_missing (never fake success).
    """
    return refresh_registered_pack()


@app.post("/signal/run-from-lkg", response_model=LkgRunResult)
def post_signal_run_from_lkg() -> LkgRunResult:
    """Compound scenario from latest-known-good FRED/BEA/BLS snapshots."""
    try:
        return run_from_latest_known_good()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None


@app.post("/causal/sensitivity", response_model=PathSensitivityReport)
def post_causal_sensitivity(request: PathSensitivityRequest) -> PathSensitivityReport:
    """V2.2 Causal Path Sensitivity Inspector: inspect multi-hop path sensitivity,
    wave latency, marginal sensitivity, and transmission bottlenecks between source and target nodes."""
    graph = load_graph()
    node_ids = {n.id for n in graph.nodes}
    if request.source_node_id not in node_ids:
        raise HTTPException(status_code=404, detail=f"Source node '{request.source_node_id}' not found.")
    if request.target_node_id not in node_ids:
        raise HTTPException(status_code=404, detail=f"Target node '{request.target_node_id}' not found.")

    return inspect_path_sensitivity(
        graph=graph,
        source_node_id=request.source_node_id,
        target_node_id=request.target_node_id,
        shock_magnitude=request.shock_magnitude,
    )


@app.post("/report/export", response_model=ReportExportResponse)
def post_report_export(request: ReportExportRequest) -> ReportExportResponse:
    """V2.3 Custom Report Branding & PDF Exporter: accepts run_id and branding options,
    returning structured report export model and metadata."""
    filename = f"economic-mycelium-report-{request.run_id}.html"
    return ReportExportResponse(
        run_id=request.run_id,
        filename=filename,
        html_content=f"<!-- Branded report for {request.run_id} ({request.branding.institution_title}) -->",
        report_model={
            "run_id": request.run_id,
            "branding": request.branding.model_dump(),
        },
    )


@app.post("/fragility/assess", response_model=FragilityAssessmentReport)
def post_fragility_assess(
    scenario_result: dict, rate_shock_bps: float = 150.0
) -> FragilityAssessmentReport:
    """V3.1 Corporate Debt & Financial Fragility Map: evaluates sector refinancing maturity walls,
    stressed ICR, and financial fragility scores for an active scenario."""
    return assess_financial_fragility(scenario_result, rate_shock_bps=rate_shock_bps)


@app.get("/fragility/sector/{sector_id}", response_model=FinancialFragilityMetrics)
def get_sector_fragility(
    sector_id: str, stress_level: float = 0.0, rate_shock_bps: float = 150.0
) -> FinancialFragilityMetrics:
    """V3.1 Corporate Debt & Financial Fragility Map: returns balance sheet fragility metrics
    and debt maturity profile for a specific GICS sector."""
    graph = load_graph()
    sector = next((s for s in graph.sectors if s.id == sector_id), None)
    if not sector:
        raise HTTPException(
            status_code=404, detail=f"GICS sector node '{sector_id}' not found."
        )

    return calculate_sector_fragility(
        sector_id=sector.id,
        sector_name=sector.label,
        leverage_ratio=sector.leverage_ratio,
        stress_level=stress_level,
        rate_shock_bps=rate_shock_bps,
    )


@app.post("/synthesis/synthesize", response_model=NewsSynthesisResponse)
def post_news_synthesize(request: NewsSynthesisRequest) -> NewsSynthesisResponse:
    """V3.2 Local LLM Macro News Synthesizer: translates raw unstructured macro news,
    FOMC statements, and earnings transcripts into structured economic shock vectors."""
    return synthesize_macro_news(request)


@app.post("/contagion/simulate", response_model=RegionalContagionReport)
def post_contagion_simulate(request: RegionalContagionSimRequest | None = None) -> RegionalContagionReport:
    """V3.3 Regional Contagion Simulator: models geographic stress spillover across
    sovereign debt spreads, foreign exchange volatility, and bilateral trade balances."""
    return simulate_regional_contagion(request)


@app.get("/contagion/matrix")
def get_contagion_matrix() -> dict[str, dict[str, float]]:
    """V3.3 Regional Contagion Simulator: returns static bilateral export dependency matrix."""
    return get_trade_spillover_matrix()


@app.get("/desktop/status", response_model=DesktopStatusReport)
def get_desktop_status() -> DesktopStatusReport:
    """V4.0 Native Desktop Packaging: returns desktop environment status, backend PID, and window metadata."""
    import os
    return DesktopStatusReport(
        app_version="0.0.1",
        environment="desktop_native",
        backend_pid=os.getpid(),
        is_backend_alive=True,
        window_dimensions={"width": 1440, "height": 900},
    )


@app.get("/telemetry/radar", response_model=AnomalyRadarReport)
def get_telemetry_radar() -> AnomalyRadarReport:
    """V4.1 Autonomous Background Telemetry & Anomaly Radar: scans registered macro data feeds
    for statistical Z-score outliers, velocity shifts, and regime anomalies."""
    return scan_anomaly_radar()


@app.post("/telemetry/scan", response_model=AnomalyRadarReport)
def post_telemetry_scan(custom_signals: list[dict] | None = None) -> AnomalyRadarReport:
    """V4.1 Autonomous Background Telemetry & Anomaly Radar: triggers explicit anomaly radar scan."""
    return scan_anomaly_radar(custom_signals)


@app.post("/simulation/monte-carlo", response_model=MonteCarloReport)
def post_monte_carlo_simulation(request: MonteCarloRequest) -> MonteCarloReport:
    """V4.2 Monte Carlo Causal Simulation Suite: executes N stochastic scenario trials to calculate
    node stress distribution percentiles (P5, P50, P95) and tail risk."""
    return run_monte_carlo_simulation(request)


@app.get("/plugins/list", response_model=PluginRegistryReport)
def get_plugins_list() -> PluginRegistryReport:
    """V4.3 Plug-and-Play Private API & Plugin System: returns report of discovered and active local plugins."""
    return get_plugin_registry_report()


@app.post("/plugins/reload", response_model=PluginRegistryReport)
def post_plugins_reload() -> PluginRegistryReport:
    """V4.3 Plug-and-Play Private API & Plugin System: triggers immediate hot-reload scan of plugins directory."""
    return reload_plugins()


@app.get("/packs/list")
def get_packs_list() -> dict:
    """List declarative global and regional I-O packs discovered under packs/."""
    from .pack_loader import list_available_packs

    return {"packs": list_available_packs()}


@app.post("/packs/{pack_id}/simulate")
def post_pack_simulate(pack_id: str, request: dict | None = None) -> dict:
    """Run V2 coupled production-financial dynamics and spectral analysis on any I-O pack."""
    from .contracts import EconomicEvent, EventShock, PackSimulationRequest, PropagationOptions
    from .dynamics.solver import CoupledDynamicsConfig, get_dynamics_backend_name, run_coupled_dynamics
    from .dynamics.spectral import analyze_spectral_regime
    from .pack_loader import load_pack_graph, load_pack_operators

    req = PackSimulationRequest(**(request or {}))
    try:
        ops = load_pack_operators(pack_id)
        pack_graph = load_pack_graph(pack_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if req.shock_node_id not in ops.node_index:
        raise HTTPException(status_code=400, detail=f"Node '{req.shock_node_id}' not found in pack '{pack_id}'.")

    event = EconomicEvent(
        id=f"pack-{pack_id}-{req.shock_node_id}",
        label=f"{pack_id}: {req.shock_node_id} shock",
        origin=req.shock_node_id,
        summary=f"V2 coupled shock ({req.shock_magnitude:.2f}) applied to {req.shock_node_id} in {pack_id}.",
        description="Deterministic V2 coupled production-financial shock over declarative I-O pack.",
        shocks=[EventShock(nodeId=req.shock_node_id, shock=req.shock_magnitude, delay=0, duration=2, note="Pack shock")],
        confidence=0.9,
    )
    cfg = CoupledDynamicsConfig(steps=req.steps)
    traj = run_coupled_dynamics(ops, event, cfg)
    calm = run_coupled_dynamics(ops, event.model_copy(update={"shocks": []}), cfg)
    spec = analyze_spectral_regime(ops, state_x=traj.states[-1], config=cfg)
    scenario_res = run_scenario(
        pack_graph,
        event,
        options=PropagationOptions(steps=req.steps, engine_version="v2_coupled"),
    )

    nodes_out = []
    for idx, nid in enumerate(ops.node_ids):
        obs = round(float(traj.observable_stress[-1, idx]), 4)
        base_obs = round(float(calm.observable_stress[-1, idx]), 4)
        nodes_out.append(
            {
                "node_id": nid,
                "stress": obs,
                "delta": round(obs - base_obs, 4),
                "supply_pressure": round(float(traj.states[-1, idx, 0]), 4),
                "demand_pressure": round(float(traj.states[-1, idx, 1]), 4),
                "financial_stress": round(float(traj.states[-1, idx, 2]), 4),
                "buffer_health": round(float(traj.states[-1, idx, 3]), 4),
                "stressed_icr": round(float(traj.icr_series[-1, idx]), 2),
            }
        )
    nodes_out.sort(key=lambda item: item["delta"], reverse=True)

    return {
        "pack_id": pack_id,
        "shock_node_id": req.shock_node_id,
        "shock_magnitude": req.shock_magnitude,
        "steps": req.steps,
        "backend_engine": get_dynamics_backend_name(),
        "spectral": {
            "jacobian_spectral_radius": spec.jacobian_spectral_radius,
            "regime": spec.regime,
            "neumann_amplification": spec.neumann_amplification,
            "ihara_nonbacktracking_radius": spec.ihara_nonbacktracking_radius,
            "percolation_threshold": spec.percolation_threshold,
            "has_feedback_cycles": spec.has_feedback_cycles,
            "top_cycle_edges": [
                {"source": s, "target": t, "centrality": c} for s, t, c in spec.top_cycle_edges
            ],
        },
        "nodes": nodes_out,
        "scenario_result": scenario_res.model_dump(mode="json"),
    }


@app.get("/dynamics/spectral")
def get_dynamics_spectral(lod: int = 0) -> dict:
    """V2 Coupled Dynamics: compute Jacobian spectral radius rho(J), regime classification,
    Neumann amplification, and Ihara non-backtracking Hashimoto cycle radius rho(B)."""
    from .contracts import FeedbackCycleEdge, SpectralNodeWeight, SpectralRegimeResponse
    from .dynamics.operators import build_operators_from_graph
    from .dynamics.solver import get_dynamics_backend_name
    from .dynamics.spectral import analyze_spectral_regime

    graph = load_graph().filter_by_lod(lod)
    ops = build_operators_from_graph(graph)
    report = analyze_spectral_regime(ops)
    return SpectralRegimeResponse(
        jacobian_spectral_radius=report.jacobian_spectral_radius,
        regime=report.regime,
        neumann_amplification=report.neumann_amplification,
        top_amplifying_nodes=[
            SpectralNodeWeight(node_id=nid, weight=w) for nid, w in report.top_amplifying_nodes
        ],
        ihara_nonbacktracking_radius=report.ihara_nonbacktracking_radius,
        percolation_threshold=report.percolation_threshold,
        has_feedback_cycles=report.has_feedback_cycles,
        top_cycle_edges=[
            FeedbackCycleEdge(source=s, target=t, centrality=c) for s, t, c in report.top_cycle_edges
        ],
        backend_engine=get_dynamics_backend_name(),
    ).model_dump()

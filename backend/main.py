from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .causal_sensitivity import inspect_path_sensitivity
from .contracts import (
    EconomicEvent,
    EconomicGraph,
    EventIngestionRequest,
    EventIngestionResult,
    HealthStatus,
    ManualScenarioInputs,
    PathSensitivityRequest,
    PathSensitivityReport,
    ReportBrandingOptions,
    ReportExportRequest,
    ReportExportResponse,
    ScenarioResult,
    ScenarioRunRequest,
)
from .event_mapper import map_event_text
from .external_adapter import (
    LiveSignalFetchRequest,
    SignalIngestionRequest,
    SignalIngestionResult,
    normalize_signal,
)
from .freshness_monitor import RegistryFreshnessReport, evaluate_registry_freshness
from .fred_client import FredClientError, get_fred_api_key
from .fred_replay import FredReplayError, FredSnapshotValidationError
from .live_ingestion import UnregisteredLiveSeriesError, ingest_live_fred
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
def get_graph() -> EconomicGraph:
    return load_graph()


@app.get("/events", response_model=list[EconomicEvent])
def get_events() -> list[EconomicEvent]:
    return load_events()


@app.get("/data/freshness", response_model=RegistryFreshnessReport)
def get_freshness() -> RegistryFreshnessReport:
    """V1.3 Automated Source Freshness Monitor: return freshness evaluation
    report for all enabled series in the source registry."""

    return evaluate_registry_freshness()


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




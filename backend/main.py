from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .contracts import (
    EconomicEvent,
    EconomicGraph,
    EventIngestionRequest,
    EventIngestionResult,
    HealthStatus,
    ManualScenarioInputs,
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
from .fred_client import FredClientError, get_fred_api_key
from .fred_replay import FredReplayError, FredSnapshotValidationError
from .live_ingestion import UnregisteredLiveSeriesError, ingest_live_fred
from .sample_data import find_event, load_events, load_graph
from .scenario import has_nonzero_manual_inputs, reset_scenario, run_scenario
from .snapshot_store import SnapshotStoreError
from .source_registry import SourceRegistryError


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
    )


@app.post("/scenario/reset", response_model=ScenarioResult)
def post_scenario_reset() -> ScenarioResult:
    graph = load_graph()
    event = find_event("fed-rate-hike-v0")
    return reset_scenario(graph, event)


@app.post("/event/ingest", response_model=EventIngestionResult)
def post_event_ingest(request: EventIngestionRequest) -> EventIngestionResult:
    """Manual Event Ingestion V0: deterministically map plain-language event
    text to existing manual shock inputs and/or a scenario preset, then run
    the existing scenario engine using those mapped inputs.

    Priority for the resulting scenario:
    1. Explicit nonzero manual_inputs on this request.
    2. Nonzero event-mapped inputs from the deterministic parser.
    3. A mapping-suggested preset, else a selected_preset_id that names a
       non-default preset (only a deliberate, non-default selection counts
       as an explicit fallback choice; the default preset id alone is
       indistinguishable from an untouched UI control).
    4. An unmapped event with no explicit fallback runs with zero shocks so
       no causality is fabricated from text the parser could not interpret.
    """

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
    """External Data Adapter Live V0: normalize an explicitly supplied
    ExternalSignal (a static fixture reading or a manually entered value)
    and run the existing scenario engine on the result. No network I/O —
    see POST /signal/fetch-live for the live-fetch counterpart."""

    normalization = normalize_signal(request.signal)
    graph = load_graph()
    scenario = run_scenario(graph, normalization.event)

    return SignalIngestionResult(normalization=normalization, scenario=scenario)


@app.post("/signal/fetch-live", response_model=SignalIngestionResult)
def post_signal_fetch_live(request: LiveSignalFetchRequest) -> SignalIngestionResult:
    """V1 live FRED boundary: fetch a registered series, save the raw response,
    validate and replay it through the existing deterministic engine, persist
    the ingestion manifest, then atomically promote it as latest-known-good.
    The response shape remains the V0 SignalIngestionResult contract."""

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

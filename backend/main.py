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
from .sample_data import find_event, load_events, load_graph
from .scenario import has_nonzero_manual_inputs, reset_scenario, run_scenario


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

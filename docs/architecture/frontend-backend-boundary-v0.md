# Frontend Backend Boundary V0

Economic Mycelium remains a local-first macro stress research prototype. The existing `index.html` entry point is preserved.

Session 4 decision: when FastAPI is available, the backend is authoritative for scenario execution. The browser calculates scenarios only when the backend is unavailable or the app is opened directly from `index.html`.

## Current Runtime Shape

- `index.html` still loads `src/styles.css`, `src/sampleData.js`, and `src/app.js`.
- Directly opening `index.html` uses `window.economicMyceliumData` from `src/sampleData.js`.
- When served over HTTP, `src/app.js` makes a short optional attempt to read `http://localhost:8000/scenario/reset`.
- If that backend reset succeeds, the app enters `Backend mode`.
- In `Backend mode`, `Run Scenario` calls `POST /scenario/run` and `Reset Baseline` calls `POST /scenario/reset`.
- The sidebar includes five explicit Manual inputs (`rates_up`, `oil_price_up`, `shipping_delay`, `consumer_demand_down`, and `labor_pressure_up`) on a 0.00 to 1.00 scale. They are sent only when at least one value is above zero.
- If the backend is unavailable, slow, or returns a non-OK response, the frontend enters `Local fallback mode` and uses the existing local sample data plus browser stress engine.
- Direct-open `index.html` always uses `Local fallback mode` because file URLs cannot call the local backend reliably.

## Backend Role

The backend is now the authoritative scenario boundary when available. It still uses only local sample JSON in this session.

No live APIs, API keys, database, OpenBB, graph database, or external data feeds are connected.

## Contract Names

Shared contract names are represented in both `backend/contracts.py` and `src/types.ts`:

- `EconomicNode`
- `EconomicEdge`
- `EconomicEvent`
- `ScenarioResult`
- `StressPropagationResult`
- `EvidenceItem`
- `SourceProvenance`

The backend normalizes the existing local sample JSON into 0..1 score fields before returning it. This keeps the API boundary strict while preserving the legacy direct-browser sample-data path.

## Routes

`GET /health`

Returns local backend status:

```json
{
  "status": "ok",
  "mode": "local-sample",
  "external_apis": false,
  "database": false
}
```

`GET /graph`

Returns the normalized local `EconomicGraph`.

`GET /events`

Returns the local sample `EconomicEvent` list.

`POST /scenario/run`

Runs the local sample event through the backend scenario engine and returns a `ScenarioResult` envelope. Without `manual_inputs`, the original local sample event remains the default. With `manual_inputs`, the backend creates a controlled deterministic event with only the supplied nonzero shocks:

- `rates_up` -> Rates
- `oil_price_up` -> Energy
- `shipping_delay` -> Commodities
- `consumer_demand_down` -> Consumer
- `labor_pressure_up` -> Labor

The frontend consumes this result in `Backend mode`. The local fallback applies the same mapping and propagation options in-browser, while its trace display remains a compact derivation rather than the full backend contract.

The response includes:

- updated nodes in `view.current_nodes`
- baseline and final timeline data in `propagation.timeline`
- graph edges in `view.edges`
- edge stress state in `view.edge_impacts`
- event feed entries in `view.event_feed_entries`
- top stressed nodes in `view.top_stressed_nodes`
- cluster summaries in `view.cluster_stress_summary`
- causal paths in `view.causal_paths`
- confidence values on causal paths and feed entries
- baseline-vs-scenario changes in `view.baseline_changes`
- a deterministic causal trace in `view.causal_trace`
- research-safe boundary text in `boundary_notice`

## Causal Trace V0

`view.causal_trace` is the explainability contract for a completed scenario response. It is calculated entirely from the local event packet, baseline graph, propagation timeline, and configured edge confidence. It has no live-data, external API, or model-analysis dependency.

The trace includes:

- `root_shocks`: deterministic event-shock identifiers, source nodes, waves, magnitudes, confidence, and reason text.
- `node_changes`: direct, downstream, baseline-dynamics, or baseline classification; baseline/current stress; effect order; root shock identifiers; confidence; and a reason.
- `edge_impacts`: every final-wave edge state, its stress contribution, linked root shock where available, confidence, and a reason.
- `clusters`: baseline/current cluster averages, change, response (`amplified`, `absorbed`, `dampened`, `stable`, or `baseline`), confidence, root links, and a reason.
- `paths`: one deterministic shortest eligible path per reached node, including root identifier, ordered node IDs, edge keys, effect order, confidence, and a reason.
- `material_downstream_propagation` and `propagation_notice`: an explicit integrity state. A path is eligible only when the input-attributable signal is at least `0.01` at both sides of its final-wave edge. If no path qualifies, the notice is `No material downstream propagation detected from this input.`

In Backend mode, `src/app.js` renders `view.causal_trace` plus a Trace comparison of baseline state, scenario state, delta, causal path, confidence, and reason. In Local fallback mode, the same panel derives a compact deterministic explanation and comparison from the local browser propagation state, preserving direct-open behavior. The backend remains authoritative whenever it is available.

## Organic Stress Map V0

Organic Stress Map V0 is a presentation layer over the existing scenario result and causal-trace contract. It does not introduce a new model, source, API call, or frontend-owned causal rule.

- Backend mode reads roles, reason text, confidence, material-propagation state, cluster response, and traced edges from `view.causal_trace`.
- Local fallback uses only the already-local event packet, stress propagation output, final-wave edge impacts, and the existing `0.01` materiality threshold to label display roles. It never shows a downstream role or traced tendril when that threshold is not met.
- The SVG/CSS map renders clusters as quiet organic regions, nodes as stress bodies, and material trace edges as tendrils. Hover detail and node/edge selection expose deterministic values and reason text; selection keeps the existing inspector and Trace comparison useful.

It is a deterministic causal-trace visualization, not a prediction engine, investment advice, or an AI-generated analysis layer. No 3D engine, live data, external API, persistence, auth, or database work is part of this layer.

## Manual Event Ingestion V0

`POST /event/ingest` accepts `{ event_text, selected_preset_id, manual_inputs, options }` and returns `{ mapping, scenario }`, where `scenario` is a full `ScenarioResult` envelope identical in shape to `POST /scenario/run`'s response.

`mapping` (`EventMapping`) is produced by `backend/event_mapper.py`, a small, fixed keyword-rule table — no live data, no external calls, no LLM inference. It reports:

- `matched`: whether any rule fired.
- `interpreted_event`: a deterministic summary sentence, or the fixed notice `No supported event-to-shock mapping detected.` when nothing matched.
- `mapped_inputs`: a `ManualScenarioInputs` object with a fixed `0.5` magnitude set on each matched category (`rates_up`, `oil_price_up`, `shipping_delay`, `consumer_demand_down`, `labor_pressure_up`).
- `suggested_preset_id`: set only for risk-off/volatility/bank-stress/credit-fear language, pointing at `risk-off-sentiment-v0`.
- `mapping_confidence`: a deterministic 0..1 score derived from the count of matched keywords.
- `mapping_reasons`: one sentence per matched rule, naming the exact matched terms.
- `unsupported_terms`: present only when nothing matched — the input's non-stopword tokens, for transparency.

Priority for which shocks actually drive the returned `scenario`:

1. Explicit nonzero `manual_inputs` on the request.
2. Nonzero `mapping.mapped_inputs` from the deterministic parser.
3. `mapping.suggested_preset_id`, else a `selected_preset_id` that names a **non-default** preset — a deliberate, non-default dropdown selection counts as an explicit fallback choice; the default preset id alone is indistinguishable from an untouched UI control and is never used to drive causality on its own.
4. An unmapped event with no explicit fallback runs with zero shocks (the same calm path as an empty `manual_inputs` request to `/scenario/run`) so no causality is fabricated from text the parser could not interpret.

`src/app.js` implements a parity JS port of the same keyword-rule table (`mapEventTextLocal`) for `Local fallback mode`, applying the identical priority order client-side and calling the existing local propagation engine instead of the backend. The sidebar "Describe an event" textarea and "Map & Run Event" button drive both paths; user-entered text is HTML-escaped before being rendered back into the page.

This is not live news ingestion, not macro-data ingestion, not AI analysis, not prediction, and not investment advice — it is a deterministic dictionary lookup that reuses the existing manual-input and preset scenario machinery.

## Scenario Run History + Comparison V0

Scenario Run History + Comparison V0 is **in-session analytical memory only**. It is not database persistence, not user accounts, not live data, not AI analysis, not prediction, and not investment advice. History lives entirely in `src/app.js` closure state (a plain array, `runHistory`), is capped at 20 entries, and is discarded on reload. There is no localStorage/sessionStorage write, no server-side storage, and no new backend route — this is a pure frontend feature layered on top of the existing `renderShell` render path, which already fires exactly once per real scenario run (initial load, Run Scenario, Reset Baseline, or Map & Run Event).

Every call to `renderShell` builds a run-history entry from data the app already computed for that render — `getRenderableSummary`, `buildOrganicStressMapModel`, and (in Backend mode) `scenarioView.causal_trace` / `cluster_stress_summary` / `baseline_changes`. No new causal computation is introduced; the history entry is a snapshot of the existing deterministic contract fields:

- `runId`, `timestamp`
- `runSource`: `default` (baseline/reset), `preset`, `manual`, or `event-mapped`, classified from existing module state (`manualInputs`, `lastEventMapping`, `selectedEventId`) using the same override priority as Manual Event Ingestion V0
- `eventText` / `selectedPresetId` / `manualInputs` / `mappedEventInputs` (whichever apply to that run's source)
- `topStressedNodes`, `causalTraceSummary` (root shocks, direct/downstream node ids, `materialDownstreamPropagation`, `propagationNotice`), `clusterResponses`, `tracedEdges`, `baselineDeltas`, `confidence`
- `lowImpactFlag`: `true` when `materialDownstreamPropagation` is `false` — used to render an honest "Calm / no propagation" state instead of fabricating a top-affected node
- `nodeStress`: a full node-id-to-stress snapshot, used only to compute the optional "changed since selected run" map markers

**Baseline reference**: the first `default`-source run recorded (initial load, or the most recent Reset Baseline) is kept in a separate `baselineRunSnapshot` variable outside the capped `runHistory` list, so it survives list trimming and always remains available for "current vs baseline" comparison.

**Comparison V0**: when `renderShell` runs, it always computes `current vs baseline` and `current vs previous run` (the chronologically prior entry) if both exist. Clicking a non-current row in the Run History panel toggles it as the `selectedHistoryRunId`, which additionally computes `current vs selected` and `selected vs baseline`. Comparisons are pairwise diffs (`diffByKey`) over root shocks, mapped inputs, top stressed nodes, traced edges, and cluster responses, plus a numeric confidence delta — all derived only from the two runs' already-stored fields, never invented. When one run is calm (no material downstream propagation) and the other is not, the comparison surfaces an explicit sentence stating that plainly rather than presenting a fabricated numeric difference as the whole story.

**Map behavior**: the Organic Stress Map's current run remains primary and unchanged. When a previous run is selected for comparison, node stress bodies whose value differs from that run's snapshot by at least `0.02` get a subtle outline and a small "Δ" badge (`.changed-since-selected` / `.changed-since-marker` in `src/styles.css`) — no new animation layer, no map-state duplication.

**Reset behavior**: Reset Baseline restores baseline scenario state and **clears the active comparison selection** (`selectedHistoryRunId = null`), but **preserves run history** — the reset itself is recorded as a new `default`-source run and becomes the new baseline reference. This is the simpler of the two documented options in the task brief; history is treated as a session-long research log that a baseline reset should not destroy.

A known local-fallback data gap surfaced by this feature: the local sample event JSON files (`src/data/*.json`) never set an event-level `confidence` field (the backend model defaults it to `0.5`, but the raw local fixtures omit it). Rather than defaulting a missing confidence to `0.00` in the Run History / Comparison UI — which would misrepresent "no data" as "zero confidence" — the UI renders `n/a` for any run whose event carries no numeric confidence value.

## Layer Separation

- The deterministic scenario engine calculates local stress propagation from the graph and local shock packet.
- The causal trace is an explainability contract that links material results to roots, reachable edges, clusters, confidence, and deterministic reasons.
- Manual scenario inputs are controlled local shock packets, not live observations.
- Future live-data or AI layers would be separate, intentionally introduced evidence layers. They are not part of V0 and cannot replace deterministic local math or the research-safe boundary.

`POST /scenario/reset`

Returns a baseline `ScenarioResult` envelope with a one-step baseline timeline and baseline view state.

## Run Commands

Frontend:

```powershell
npm.cmd start
```

Open:

```text
http://localhost:5173
```

Backend:

```powershell
python -m uvicorn backend.main:app --port 8000
```

Backend docs:

```text
http://localhost:8000/docs
```

Tests:

```powershell
npm.cmd test
```

## Session 5 Outcome

The scenario boundary now returns traceable causal output without changing the entry point or removing the browser fallback. Future work can reduce duplicated engine logic, add a local scenario library, or extend the trace only after preserving this contract and its deterministic tests.

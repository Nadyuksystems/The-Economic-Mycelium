# Economic Mycelium V0

A local-first macro stress visualization prototype.

This is not a market-action app. It uses sample JSON data and a simplified stress propagation model to visualize how pressure may move through an economic graph.

## Run

The simplest path is to open `index.html` directly in a browser.

For the local server:

```powershell
npm.cmd test
npm.cmd start
```

Open the local URL printed by the server, usually:

```text
http://localhost:5173
```

## Backend Boundary

The local FastAPI backend is authoritative for scenario execution when it is running. It uses the same local sample JSON only.

Install the pinned Python dependencies from `requirements.txt` (a fresh `pip install fastapi uvicorn` alone will pull whatever is newest and can break the backend test suite, which imports FastAPI's `TestClient`; that class now requires the separate `httpx2` package):

```powershell
pip install -r requirements.txt
python -m uvicorn backend.main:app --port 8000
```

Routes:

- `GET /health`
- `GET /graph`
- `GET /events`
- `POST /scenario/run`
- `POST /scenario/reset`
- `POST /event/ingest`

The frontend still preserves the existing `index.html` path and falls back to `src/sampleData.js` whenever the local backend is unavailable. The UI shows `Backend mode` or `Local fallback mode` in the map header.

See [docs/architecture/frontend-backend-boundary-v0.md](docs/architecture/frontend-backend-boundary-v0.md).

No external APIs, API keys, database, OpenBB, or live market data are used.

## Manual Scenario Inputs And Explainability

`POST /scenario/run` accepts an optional `manual_inputs` object. It is a small, explicit 0.00 to 1.00 local-only schema:

```json
{
  "manual_inputs": {
    "rates_up": 0.4,
    "oil_price_up": 0.3,
    "shipping_delay": 0,
    "consumer_demand_down": 0,
    "labor_pressure_up": 0
  }
}
```

The controls map deterministically to Rates, Energy, Commodities, Consumer, and Labor. Supplying no `manual_inputs` runs whichever scenario preset is selected (see below). Sending an explicitly empty manual object produces an empty manual scenario, which is useful for integrity checks.

## Scenario Presets

The sidebar includes a Scenario preset selector with three local, deterministic sample events:

- **Fed rate hike** (`fed-rate-hike-v0`) — the original scenario. Roots in Rates, cascades through Housing, Credit, Regional Banks, Homebuilders, Consumer, and Labor.
- **Port strike and shipping shock** (`port-strike-v0`) — roots in Commodities and Energy, flows into Inflation. A genuinely different root set and downstream path than the Fed rate hike scenario.
- **Risk-off sentiment shock** (`risk-off-sentiment-v0`) — a single root in Market Sentiment, flowing into Credit. The shallowest, single-root case in the library.

`POST /scenario/run` accepts an optional `event_id` selecting one of these (`ScenarioRunRequest.event_id`, defaulting to `fed-rate-hike-v0`). Manual inputs, when any are nonzero, always take priority over the selected preset — this matches the existing "manual inputs override the default scenario" behavior, just extended to cover every preset rather than only the Fed-rate-hike default. Resetting the baseline also resets the preset selector back to Fed rate hike.

Every run includes a deterministic `view.causal_trace` object. It identifies local root shocks, directly impacted nodes, material downstream nodes, transmission edges, cluster response, path confidence, baseline-versus-scenario values, and reason text. A downstream path is only shown when the input-attributable signal is material; otherwise the UI reports: `No material downstream propagation detected from this input.` The sidebar has compact Manual inputs and Trace comparison sections in Backend mode and Local fallback mode.

The deterministic scenario engine applies local math to the graph. The causal trace explains the resulting input-linked paths and confidence values. Manual scenario inputs are controlled local shock packets. Future live-data or AI layers, if added deliberately, would be separate evidence inputs and must not change this local V0 boundary or introduce market-action guidance.

## Manual Event Ingestion V0

The sidebar includes a "Describe an event" textarea and a "Map & Run Event" button. Typing a plain-language event such as "Port strike hits West Coast shipping." or "Fed signals another rate hike." and clicking the button maps it deterministically to the existing manual scenario inputs or scenario presets, then runs the existing scenario engine.

The mapper (`backend/event_mapper.py`, mirrored client-side for Local fallback mode) is a small, fixed keyword-rule table:

- port, dock, strike, shipping, freight, container → `shipping_delay`
- oil, crude, refinery, gasoline, energy → `oil_price_up`
- Fed, rate, interest, hike, tightening → `rates_up`
- consumer, spending, demand, retail, weakness → `consumer_demand_down`
- labor, wages, shortage, hiring, union → `labor_pressure_up`
- risk-off, volatility, bank stress, credit fear → the `risk-off-sentiment-v0` preset

`POST /event/ingest` returns an `interpreted_event` summary, the `mapped_inputs`, an optional `suggested_preset_id`, a deterministic `mapping_confidence`, `mapping_reasons`, and `unsupported_terms` when nothing matched — alongside the resulting `scenario` (the same `ScenarioResult` shape `POST /scenario/run` returns).

Priority for what actually drives the run: explicit nonzero manual inputs, then nonzero event-mapped inputs, then a mapping-suggested preset or an explicitly chosen non-default preset, then — if none of those apply — a calm run with zero shocks. Unmapped or unsupported event text never fabricates a causal trace; the UI shows "No supported event-to-shock mapping detected." instead.

This is **not** live news ingestion, **not** macro-data ingestion, **not** AI analysis, **not** prediction, and **not** investment advice. It is a deterministic dictionary lookup that reuses the existing manual-input and preset scenario machinery — no live data, no external APIs, no LLM calls, and no persistence are involved.

## Scenario Run History + Comparison V0

The sidebar includes a "Run History" panel that lists recent scenario runs from the current browser session — no database, no accounts, no live data, no AI analysis, no prediction, and no investment advice. History lives only in the page's memory and is cleared on reload.

Every real scenario render (initial load, Run Scenario, Reset Baseline, or Map & Run Event) is recorded with:

- a run source: `default` (baseline/reset), `preset`, `manual`, or `event-mapped`
- the event text, selected preset id, or manual inputs behind that run, plus any event-mapped inputs
- top stressed nodes, a causal-trace summary, cluster responses, traced edges, baseline deltas, and confidence
- a `lowImpactFlag` so calm/no-propagation runs show "Calm / no propagation" honestly instead of a fabricated top node

Clicking a previous run in the Run History panel selects it and opens a "Comparison" panel showing:

- current run vs baseline
- current run vs the previous run
- current run vs the selected run
- the selected run vs baseline

Each comparison is a deterministic diff of changed root shocks, mapped inputs, top stressed nodes, traced edges, cluster responses, and a confidence delta — computed only from data the app already produced for those runs, never invented. When one compared run is calm and the other shows material propagation, the panel states that explicitly rather than reducing it to a bare number. Selecting a run also lightly marks Organic Stress Map nodes that changed since that run.

Reset Baseline preserves run history (it does not clear it) but does clear the active comparison selection, since a fresh baseline makes the old selection's context stale.

## Organic Stress Map V0

Organic Stress Map V0 is a lightweight SVG-and-CSS rendering of the existing deterministic `causal_trace` data. It is not a prediction engine, investment advice, or an AI-generated analysis layer.

- Cluster averages appear as subtle organic regions.
- Root shocks, direct nodes, downstream nodes, traced transmission edges, and calm/unaffected nodes use distinct markers and weights.
- Hovering a stress body or tendril shows stress, baseline delta, causal role, deterministic reason, and confidence. Selecting a node keeps the existing inspector active; selecting a tendril opens the same inspector with transmission detail and highlights the matching row in the Edge Contributions table (node selection highlights the matching Trace comparison row instead — the two selections key off different ids and do not cross-highlight each other).
- An Edge Contributions table lists the largest active, material transmission branches (source, target, contribution, confidence) beneath the Trace comparison, in both Backend mode and Local fallback mode.
- A trace with no material downstream propagation uses a calm map state and does not create downstream bodies or traced tendrils.

The map consumes the backend trace in `Backend mode`. In `Local fallback mode`, it derives the same display roles from the existing local event, propagation result, and materiality threshold, preserving direct-open use. It adds no scenario or causal math beyond that existing deterministic data.

Demo flow:

1. Start the backend with `python -m uvicorn backend.main:app --port 8000`.
2. Start the frontend with `npm.cmd start`, then open `http://localhost:5173`.
3. Confirm `Backend mode`. Either pick a Scenario preset (Fed rate hike, Port strike, or Risk-off sentiment) or enter a manual value such as `rates_up = 0.40` and `oil_price_up = 0.30` — manual inputs always take priority when nonzero — then click `Run Scenario`.
4. Inspect Explainability for roots, reachable edges, cluster response, the Trace comparison baseline/scenario/delta rows, and the Edge Contributions table.
5. Reset Baseline; it clears the manual controls and restores the original baseline view.
6. Stop FastAPI, reload the frontend, confirm `Local fallback mode`, and repeat the scenario. The direct-open `index.html` path remains local fallback only.
7. Type an event such as `Port strike hits West Coast shipping.` into "Describe an event" and click "Map & Run Event" — in both Backend and Local fallback mode, this maps to the `shipping_delay` input, runs the scenario, and shows the mapping's interpreted event, confidence, and reasons. Typing unrelated text (e.g. `A cat sat on a mat.`) shows "No supported event-to-shock mapping detected." and keeps the map calm, with no fabricated causal trace.
8. Check the Run History panel — each run above is listed with its source and time. Click a previous row to select it; a Comparison panel appears showing what changed against baseline, the previous run, and the selected run. Click Reset Baseline and confirm history is preserved (a new Baseline row is added) while the comparison selection clears.

## Exportable Scenario Report V0

Every row in Run History has an "Export report" button. Clicking it generates a standalone `.html` file for that exact stored run — not the currently active state — and downloads it immediately, in both `Backend mode` and `Local fallback mode`. See [docs/architecture/exportable-scenario-report-v0.md](docs/architecture/exportable-scenario-report-v0.md) for the full architecture, determinism guarantees, and security notes.

- The report is generated entirely in the browser from data already stored on that run-history entry. Exporting never reruns the scenario, re-maps an event, recalculates the causal trace, or mutates Run History, the active scenario, or baseline state.
- The file is self-contained: embedded CSS only, no external scripts, fonts, stylesheets, or network requests. It opens offline and prints cleanly. To get a PDF, use the browser's native Print → Save as PDF — no PDF-generation dependency was added.
- Given the same stored run, the report's substantive content (all sections, ordering, and formatting) is identical every time it is exported; only the "report generated at" metadata timestamp changes.
- Dynamic content (scenario/event text, node and cluster names, causal-path text, the JSON appendix) is HTML-escaped, so a hostile string like `<script>alert("x")</script>` in the manual event text renders as inert text in the report, never as executable markup.
- The report is not a new analytical engine — it renders the existing Backend `ScenarioViewModel` when the run came from Backend mode, or the equivalent locally derived data when the run came from Local fallback mode. It remains descriptive and analytical, never prescriptive: no buy/sell/hold language, no investment advice.

Demo flow: run at least two different scenarios (a preset and a manual/event-mapped one), open Run History, click "Export report" on an older row and on the current row, open both downloaded `.html` files in a browser, and confirm their content matches the run each was exported from and that neither export changed the running app's state.

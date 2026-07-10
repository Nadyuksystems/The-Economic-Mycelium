# Current State

Last updated: 2026-07-10 America/Phoenix

## Handoff Status

Status: COMPLETE

Session 17 (External Data Adapter Live V0) is complete and merged to `main` as commit `6194a8c` (PR #7: `https://github.com/marknadyuk-tech/The-Economic-Mycelium/pull/7`, squash-merged; CI `test` check passed before merge). It adds opt-in live FRED ingestion and a frontend "External Signal" panel on top of Session 16's static-fixture-only adapter — the first session with a real outbound network dependency and the first to read a secret from the environment. `backend/fred_client.py` is a pure network module (`fetch_latest_observation`, injectable `httpx.Client`) whose only job is reading `FRED_API_KEY` from the environment and converting a live FRED response into the existing `ExternalSignal` shape; all failures raise a redacted `FredClientError` that never embeds the key or full request URL. Two new routes: `POST /signal/ingest` (explicit `ExternalSignal`, no network) and `POST /signal/fetch-live` (`{series_id}`, the only route that imports `fred_client`; missing key → `503`, upstream failure → `502`, both key-free). `backend/external_adapter.py`'s `normalize_signal` is unchanged in behavior and still owns all shock mapping; `backend/scenario.py` and the propagation engine were not touched. A new `tests/__init__.py` blocks any real non-loopback network connection for the whole backend test run (loopback is allowed, since `TestClient` and asyncio's own event-loop internals use it even for in-process traffic), on top of `httpx.MockTransport`-based tests for `fred_client.py`. The frontend panel (`renderExternalSignalControl`/`renderExternalSignalResultPanel` in `src/app.js`) offers a static-fixture dropdown (always available) and a live-fetch control (Backend-mode-only, disabled with an explanatory note in local-fallback mode) — the browser never holds or transmits a key, and a `502`/`503` renders a calm inline message rather than the app's full-page error path. See `docs/architecture/external-data-adapter-live-v0.md` and the Session 17 entry in `WORKLOG.md` for the full contract and manual verification results (no-key path, and a key-present path verified against the real FRED API with an intentionally invalid placeholder key, confirming no leak in responses or logs).

Session 16 (External Data Adapter V0) is complete and merged to `main` as commit `60bb3e4` (PR #6: `https://github.com/marknadyuk-tech/The-Economic-Mycelium/pull/6`, squash-merged; CI `test` check passed before merge). It builds the translation layer External Data -> Signal Normalizer -> Economic Event -> Mycelium Engine, entirely against **static local fixture data** — no live network call, no API key/credential, no connection to FRED or any external service anywhere in the diff. `backend/external_adapter.py` adds `ExternalSignal` ({source, series_id, value_change, unit, as_of_date}) and `normalize_signal(signal) -> SignalNormalizationResult`, a deterministic `series_id` -> shock rule table (`FEDFUNDS` -> `rates`, `DCOILWTICO` -> `energy`) in the same style as `event_mapper.py`'s `SHOCK_RULES`. Every mapped result populates the previously-unused `EconomicEvent.source_provenance` field; an unknown `series_id` never fabricates a shock and instead returns an explicit `matched=False` result, mirroring Session 10's "unmapped text never fabricates a causal trace" rule. The normalized `EconomicEvent` feeds the existing, completely unmodified `run_scenario` — no adapter-aware branching was added to `backend/scenario.py` or the engine. See `docs/architecture/external-data-adapter-v0.md` and the Session 16 entry in `WORKLOG.md` for the full contract and verification results, including a manual parity check confirming a normalized `FEDFUNDS` signal and an equivalent manual `rates_up` input produce the identical root shock and downstream propagation.

Session 15 (Historical Calibration Framework V0) is complete on branch `claude/historical-calibration-v0`, not yet merged to `main`. It adds a backend/test-suite-only framework that validates the existing engine's causal routing against documented, human-written historical expectations: `backend/historical_scenarios.py` (a static registry of two historical scenarios — "2008 Housing Crisis" and "1973 Oil Shock" — each an ordinary `EconomicEvent` paired with a `HistoricalExpectation` of stressed nodes, clusters, and an ordered causal pathway), `backend/calibration.py` (a pure `calibrate(scenario_view, expected) -> CalibrationResult` comparator using only set overlap and ordered-subsequence checks, no new scoring math or ML), and `tests/historical_calibration_test.py` (runs both scenarios through the real, unmodified engine and asserts `match` verdicts, plus negative-path tests proving the comparator can report `partial`/`mismatch`). No engine, contract, or frontend code was touched. Both historical scenarios calibrated to `match` on every dimension against the current engine on the first attempt — no mismatch was found and no "expected" block was adjusted to force a pass. See `docs/architecture/historical-calibration-framework-v0.md` and the Session 15 entry in `WORKLOG.md` for full calibration results.

Session 14 (Multi-Scenario Comparison V0) is complete on branch `claude/multi-scenario-comparison-v0`, not yet merged to `main`. It adds a "Compare" checkbox to every Run History row and a "Build Comparison Matrix" button that builds a scenario × node stress matrix entirely from already-stored Run History data (2–6 runs, no rerun, no recomputation, no new backend route). Rows are the union of each selected run's existing top-4 `topStressedNodes`; a row is highlighted as a "universal pressure point" when its node appears in every selected run's top 4. See `docs/architecture/multi-scenario-comparison-v0.md` and the Session 14 entry in `WORKLOG.md`. Full test suite (42 JS + 32 backend) and browser verification in Local fallback mode both passed; see Session 14 Verification below.

Session 13 (Scenario Laboratory V0) is complete and merged to `main` as commit `767a0b0` (PR #3: `https://github.com/marknadyuk-tech/The-Economic-Mycelium/pull/3`). It adds a static five-scenario registry, a restrained Scenario Laboratory selector/load panel, immutable library metadata in history, and report provenance for library-originated runs. The unchanged deterministic engine still owns execution in Backend mode and Local fallback mode; no live data, APIs, databases, predictions, or advice features were added. See `docs/architecture/scenario-laboratory-v0.md` and the Session 13 entry in `WORKLOG.md`. Senior review caught one real mislabeling defect before merge: the `federal-rate-cut-v0` library entry reused the Federal Rate Hike tightening shock but was described as a "zero-stress control" promising "Rates relief" / "Liquidity support" output it could never produce. Fixed by correcting the description and `expected_channels` to state plainly that V0 has no easing-direction event yet and this scenario intentionally reuses the hike shock as a labeled control (commit `34033f7`, included in the merge). Automated verification passed with 40 JS and 32 backend tests both before and after the fix; CI is green on `main` at `767a0b0`. Browser verification (both pre-fix Chrome pass on Federal Rate Hike/Oil Supply Shock, and post-fix targeted verification on the corrected Federal Rate Cut scenario, Reset Baseline, Run History, and report export) confirmed correct behavior.

Session 12B (PR #2 targeted review follow-up) is complete: capped the sanitized run-id filename segment to the existing 60-character limit after reproducing an overlong-filename edge case with an adversarial/legacy run record. A regression assertion covers a 500-character run id. Full JS/backend tests and syntax/compile checks pass; no runtime behavior or backend contract changed.

Session 12 (Exportable Scenario Report V0) is complete: added a deterministic, standalone-HTML export capability for any run in Scenario Run History, generated entirely from the exact stored run snapshot (read-only, no rerun, no re-mapping, no recalculation, no mutation of history/active scenario/baseline). See Session 12 Verification below and `docs/architecture/exportable-scenario-report-v0.md` for the full contract.

Session 11B (Fresh Clone Verification + Repo Hygiene) is complete: cloned the pushed GitHub repo (`marknadyuk-tech/The-Economic-Mycelium`) into a fresh temporary folder outside the working project, followed the README setup path exactly, and verified it reproduces cleanly. Fixed one real reproducibility gap found in the process: `requirements.txt` listed unpinned `fastapi`/`uvicorn`, and a fresh `pip install` now pulls a `fastapi`/`starlette` release whose `TestClient` hard-requires a separate `httpx2` package, breaking 2 of 6 backend test files on import. Pinned `fastapi==0.139.0`, `uvicorn==0.51.0`, and added `httpx2==2.5.0` to `requirements.txt`, and documented the `pip install -r requirements.txt` step in the README Backend Boundary section. See Session 11B Verification below.

Session 8 closed the interactive browser verification that Sessions 6, 7, and 7B could not complete. Using Claude Code's browser preview tool (which can reach workspace localhost, unlike the prior in-app browser), the full outstanding checklist was run against a real browser in both Backend mode and Local fallback mode: initial load, manual scenario inputs, Reset Baseline, Organic Stress Map rendering, node/edge selection detail, low-impact calm state, and console-error capture. No environment blocker remains.

Session 9 (V1 polish) is also complete: removed dead code, added an Edge Contributions table, and added two new scenario presets with a picker UI.

Session 10 (Manual Event Ingestion V0) is also complete: added a deterministic keyword-rule mapper that translates plain-language event text into the existing manual scenario inputs and/or scenario presets, a new `POST /event/ingest` backend route, a parity JS mapper for Local fallback mode, and a sidebar "Describe an event" / "Map & Run Event" UI with an Event Mapping panel. Browser verification caught and fixed a real bug where unmapped event text could fabricate a Fed-rate-hike trace via a default (not explicitly chosen) preset id — see Session 10 Verification below.

Session 11 (Scenario Run History + Comparison V0) is also complete: added in-session (browser-memory-only, not persisted) run history and a comparison view, entirely in `src/app.js` — no backend routes, no database, no auth. Every real scenario render (initial load, Run Scenario, Reset Baseline, Map & Run Event) is recorded as a history entry classified by source (`default`, `preset`, `manual`, `event-mapped`); a sidebar Run History panel lists recent runs and lets the user select one for comparison; a Comparison panel shows current-vs-baseline, current-vs-previous, current-vs-selected, and selected-vs-baseline diffs of root shocks, mapped inputs, top stressed nodes, traced edges, cluster responses, and confidence, with an explicit calm/material notice when comparing a low-impact run against a material one. Reset Baseline preserves history and clears only the active comparison selection. Browser verification surfaced and fixed a real honesty gap: local-fallback sample events have no `confidence` field, so the UI now renders `n/a` instead of a misleading `0.00`. See Session 11 Verification below and `docs/architecture/frontend-backend-boundary-v0.md` for the full contract.

See Session 8 Verification, Session 9, Session 10, Session 11, and Session 11B in WORKLOG.md for exact observed values.

## Read Before Work

Before making changes, agents should read:

- `PROJECT_DOCTRINE.md`
- `AGENTS.md`
- `CODEX.md` or `CLAUDE.md`, depending on the agent
- `docs/architecture/blended-research-synthesis-v0.md`
- `WORKLOG.md`
- `CURRENT_STATE.md`

## Current Build State

- V0 local stress-engine prototype is audited and stabilized.
- `index.html` is the actual browser entry point.
- `index.html` loads `src/styles.css`, `src/sampleData.js`, `src/reportExport.js`, and `src/app.js`.
- App can be opened directly through `index.html`.
- App can also run through `npm.cmd start`.
- Minimal local FastAPI backend scaffold exists under `backend/`.
- Backend uses only existing local sample JSON from `src/data/`.
- Backend data contracts are defined in `backend/contracts.py`.
- Shared frontend contract names are mirrored in `src/types.ts`.
- Backend routes exist for `GET /health`, `GET /graph`, `GET /events`, `POST /scenario/run`, and `POST /scenario/reset`.
- Backend is authoritative for scenario execution when available.
- Backend `ScenarioViewModel` returns a deterministic `causal_trace` with root shocks, direct and downstream node classification, input-attributable edge transmission, cluster response, path confidence, deterministic reasons, and an explicit low-impact propagation notice.
- `src/app.js` tries `POST /scenario/reset` on HTTP load, then calls backend run/reset routes in `Backend mode`.
- `src/app.js` falls back to the existing local browser stress engine in `Local fallback mode`.
- The UI has a subtle runtime indicator showing `Backend mode` or `Local fallback mode`.
- The sidebar Explainability panel renders the backend causal trace when available and a compact deterministic local explanation in fallback mode.
- Runtime stress signals are normalized and clamped to 0..1.
- UI includes deterministic `Run Scenario` and `Reset Baseline` controls plus five 0.00 to 1.00 Manual Scenario Inputs: `rates_up`, `oil_price_up`, `shipping_delay`, `consumer_demand_down`, and `labor_pressure_up`.
- With no manual values, Run Scenario preserves the original Fed-rate-hike sample. With nonzero manual values, the backend and local fallback create a controlled deterministic event from only those inputs.
- The Explainability panel includes a compact Trace comparison with baseline state, scenario state, delta, causal path, confidence, and reason text.
- UI shows current scenario/event, top stressed nodes, clusters, node stress values, and selected-node causal paths with confidence.
- Organic Stress Map V0 renders existing deterministic trace data with SVG/CSS only: organic cluster regions, stress bodies, traced tendrils, root/direct/downstream/unaffected role markers, hover detail, edge selection, and a calm low-propagation state.
- The map consumes the backend `causal_trace` when available and derives its fallback display role from the existing local event, propagation output, final-wave impacts, and `0.01` materiality threshold. It does not add frontend causal logic.
- An Edge Contributions table in the Explainability panel lists the largest active, material transmission branches (source, target, contribution, confidence) in both Backend and Local fallback modes; edge selection in the map highlights the matching row.
- Three scenario presets are available via a sidebar `<select>`: `fed-rate-hike-v0` (default), `port-strike-v0` (roots: Commodities, Energy), and `risk-off-sentiment-v0` (root: Market Sentiment). Selectable via `event_id` in Backend mode requests and via a local `events` array in `src/sampleData.js` for Local fallback mode. Nonzero manual inputs still override whichever preset is selected. Reset Baseline resets the preset selector to Fed rate hike.
- `src/app.ts` (an early, fully-superseded duplicate of the propagation runtime, unreferenced by `index.html` or any test) was removed in Session 9.
- Manual Event Ingestion V0 (Session 10): a deterministic keyword-rule mapper (`backend/event_mapper.py`, parity-ported to `src/app.js` as `mapEventTextLocal`) maps plain-language event text to the existing manual scenario inputs and/or the `risk-off-sentiment-v0` preset. `POST /event/ingest` accepts `{event_text, selected_preset_id, manual_inputs, options}` and returns `{mapping, scenario}`. Priority for what drives the run: explicit nonzero manual inputs, then nonzero event-mapped inputs, then a mapping-suggested preset or an explicitly chosen non-default `selected_preset_id`, then a calm zero-shock run. Unmapped text never fabricates a causal trace. The sidebar has a "Describe an event" textarea, "Map & Run Event" button, and an Event Mapping panel (interpreted event, confidence, mapped shocks, reasons, unsupported-terms notice), rendered identically in Backend and Local fallback mode. See `docs/architecture/frontend-backend-boundary-v0.md` for the full contract.
- Scenario Run History + Comparison V0 (Session 11): entirely frontend, in-session-only memory (a capped array in `src/app.js`, cleared on reload — no database, no accounts, no localStorage). Every real scenario render is recorded with its source (`default`/`preset`/`manual`/`event-mapped`), inputs, top stressed nodes, causal-trace summary, cluster responses, traced edges, baseline deltas, confidence, and a `lowImpactFlag`. A sidebar Run History panel lists recent runs; selecting one drives a Comparison panel (current vs baseline, current vs previous, current vs selected, selected vs baseline) built by deterministic pairwise diffs of the stored fields — no new causal computation. Calm-vs-material comparisons are stated explicitly rather than reduced to a misleading number. Reset Baseline preserves history and clears only the comparison selection. See `docs/architecture/frontend-backend-boundary-v0.md` for the full contract.
- Exportable Scenario Report V0 (Session 12): every Run History row has an "Export report" button that generates a standalone, self-contained HTML report for that exact stored run and downloads it, with no rerun, re-mapping, or recalculation, and no mutation of history, active scenario, or baseline state. `src/reportExport.js` is a new, dependency-free module (`buildScenarioReportModel`, `renderScenarioReportHtml`, `buildReportFileName`, `downloadScenarioReport`) loaded before `src/app.js`; `buildRunHistoryEntry` in `src/app.js` now also attaches the raw run ingredients (event, baseline/current nodes, edges, edge impacts, backend `scenarioView` or `null`, the organic-stress-map role/reason/confidence data, execution mode, and propagation options) needed to build the report later without recomputation. The report has 11 fixed sections (header through a machine-readable JSON appendix), is deterministic except for its labeled generation timestamp, escapes all dynamic strings and the JSON appendix, and works identically in Backend mode and Local fallback mode (including a direct-opened `file://` `index.html` with no server running). See `docs/architecture/exportable-scenario-report-v0.md` for the full contract and Session 12 Verification below.
- Multi-Scenario Comparison V0 (Session 14): a "Compare" checkbox on each Run History row and a "Build Comparison Matrix" button build a scenario × node stress matrix (`buildScenarioMatrix` / `renderScenarioMatrix` in `src/app.js`) from 2–6 selected runs' already-stored `topStressedNodes` and `nodeStress`, with no scenario rerun and no new backend route. Rows are the union of each selected run's own top-4 stressed nodes; a row is flagged and highlighted as a "universal pressure point" when its node appears in every selected run's top 4, reusing the existing top-4 definition from Session 11 rather than a new threshold. See `docs/architecture/multi-scenario-comparison-v0.md`.
- Historical Calibration Framework V0 (Session 15): `backend/calibration.py` deterministically diffs an already-computed `ScenarioViewModel` against a human-written `HistoricalExpectation` (`backend/historical_scenarios.py`) using set overlap and ordered-subsequence checks only — no new scoring math, no ML, no engine changes. See `docs/architecture/historical-calibration-framework-v0.md`.
- External Data Adapter V0 (Session 16): `backend/external_adapter.py` deterministically normalizes a structured `ExternalSignal` ({source, series_id, value_change, unit, as_of_date}), read only from `backend/fixtures/sample_external_signals.json`, into the existing `EconomicEvent`/`EventShock` shape via a fixed `series_id` rule table (`FEDFUNDS` -> `rates`, `DCOILWTICO` -> `energy`). Populates the previously-unused `EconomicEvent.source_provenance` field; an unknown `series_id` returns an explicit unmatched result rather than fabricating a shock. No live network call, API key, credential, scheduler, or cache anywhere in this session's diff. The normalized event feeds the unmodified `run_scenario` exactly like any other event. See `docs/architecture/external-data-adapter-v0.md`.
- External Data Adapter Live V0 (Session 17): `backend/fred_client.py` adds an opt-in live FRED fetch (`get_fred_api_key`/`fetch_latest_observation`), isolated to a single new route (`POST /signal/fetch-live`) that is the only place in the app importing it; `POST /signal/ingest` is the network-free counterpart for explicit/fixture signals. `FRED_API_KEY` is read from the environment only, never logged/returned/hardcoded; missing key -> `503`, upstream failure -> `502`, both redacted. `backend/external_adapter.py`'s `normalize_signal` is unchanged and still owns all shock mapping; the engine is untouched. A frontend "External Signal" panel (`src/app.js`) offers a static-fixture dropdown always, and a live-fetch control only in Backend mode — the browser never holds or transmits a key. `tests/__init__.py` blocks real non-loopback network connections for the whole backend test run, on top of `httpx.MockTransport` tests for the new client. See `docs/architecture/external-data-adapter-live-v0.md`.
- Tests pass with `npm.cmd test` (49 JS + 60 backend tests).
- The project folder is not currently a Git repo (see Next Recommended Work — the user has a private, empty GitHub repo ready and asked whether it's ripe to push).

## Session 14 Verification

- `npm.cmd test` passed with 42 JavaScript tests (40 prior + 2 new `tests/runHistory.test.ts` tests) and 32 backend tests, unchanged — this session touched no backend files.
- `node --check src/app.js` passed.
- Browser verification (Claude Code's browser preview tool, Local fallback mode — no backend server running, since another session's backend/frontend servers already held ports 8000/5173): ran three different Scenario Laboratory scenarios (Federal Rate Hike, Oil Supply Shock, Housing Downturn), each preceded by Reset Baseline, producing 6 Run History rows with working "Compare" checkboxes. Checking the 3 library-run rows and clicking "Build Comparison Matrix" rendered a 7-row × 3-column table; "Homebuilders" was correctly flagged with the "Universal pressure point" badge and a highlighted row (values `0.71` / `0.41` / `0.71` for Housing Downturn / Oil Supply Shock / Federal Rate Hike), matching the current run's (Housing Downturn) own Top Stressed Nodes panel exactly (`Homebuilders 0.71`). Non-universal rows (Rates, Housing, Credit, Energy, Commodities, Inflation) rendered without the badge. Unchecking down to 1 selected run and clicking "Build Comparison Matrix" correctly refused with "Select at least 2 runs to compare." and rendered no table. No console errors were captured. Existing Run History rows, Export report buttons, and the Comparison panel continued to render normally alongside the new controls.

## Session 12 Verification

- `npm run test:js` passed with 36 JavaScript tests (21 prior + 15 new `tests/reportExport.test.ts` tests covering deterministic model/HTML generation, required-section inclusion, HTML/JSON escaping, stable ordering, sanitized filenames, graceful handling of an incomplete history record, missing-field safety, no-mutation, Backend-mode and Local-fallback-mode export, and the end-to-end export click flow). `tests/runHistory.test.ts` was updated only to also load the new `src/reportExport.js` in its DOM harness (matching `index.html`'s script order); its assertions are unchanged and all 9 of its tests still pass.
- `npm run test:backend` passed with 32 backend tests, unchanged — this session touched no backend files.
- `node --check src/app.js`, `node --check src/reportExport.js`, and `python -m py_compile backend/*.py` passed.
- Browser verification (Playwright against the pre-installed Chromium, driving the real `index.html`/`src/app.js`/`src/reportExport.js`):
  - **Backend mode**: started `uvicorn backend.main:app --port 8000` and `node server.mjs`; confirmed `Backend mode` in the mode chip; ran the Fed-rate-hike preset, reset, ran the Port-strike preset, then mapped the hostile event text `<script>alert("x")</script> port strike` (which correctly matched the shipping-delay mapping and produced 5 Run History rows and 5 export buttons). Exported both the oldest row (`run-1`, Baseline) and the newest row (`run-5`, the hostile-text run) — both downloaded real files containing all 11 lettered sections in order, and the hostile row's file contained `&lt;script&gt;alert(...)` as escaped text with no raw `<script>alert(` anywhere in the file.
  - **Local fallback mode**: stopped FastAPI, opened `index.html` directly via a `file://` URL (no server running at all); confirmed `Local fallback mode` in the mode chip; ran the Risk-off-sentiment preset after a reset; exported the baseline row. Captured zero non-`file://` network requests during the whole session. The downloaded file contained no `<script src=`, no `<link>`, and no `http(s)://` references.
  - **Offline open + print preview**: reopened one of the downloaded reports in a fresh Playwright browser context with `offline: true` (no network at all); the page loaded with the correct `<title>`, zero console/page errors, and rendered a non-zero body height under emulated `print` media (page-break and repeated-header CSS present).
- Local test/verification servers were stopped after verification; no servers were left running.

## Session 8 Verification

- Verified with Claude Code's browser preview tool (`mcp__Claude_Browser__*`), which reached the actual workspace `localhost:5173` and `localhost:8000` — resolving the loopback/`file:` blocker that stopped Sessions 6, 7, and 7B.
- Backend mode: initial load showed `Backend mode`, 12 nodes, Rates baseline `0.28`, no console output. Manual inputs `rates_up=0.40`, `oil_price_up=0.30` plus Run Scenario produced Rates `0.59`, Energy `0.50`, Homebuilders `0.50`, Housing `0.47`, 2 direct roots, 5 downstream nodes, deterministic reasons and confidence values, and Trace comparison rows — matching Session 6's recorded values exactly.
- Organic Stress Map rendered cluster regions, stress bodies, and traced tendrils only on material paths. Clicking the `housing` node opened the Selected Node inspector with baseline `0.32`, scenario `0.47`, delta `+0.15`, causal path, and confidence `0.92`. Selecting the `rates->housing` edge (via a dispatched click event, since the browser tool's click-by-selector does not reliably hit the thin SVG stroke) correctly switched the inspector to "Selected Tendril: Rates to Housing" and highlighted the matching row in Session 9's new Edge Contributions table. Note: an earlier draft of this entry claimed edge selection also highlighted the Trace Comparison row — that was a false positive from a prior node click's residual highlight state, not the edge click itself; Trace Comparison rows are keyed by node id and are not touched by edge selection. Corrected in Session 9.
- Confirmed the low-impact calm path directly against the backend contract (`POST /scenario/run` with `manual_inputs: {rates_up: 0.005}`): `material_downstream_propagation: false` and `propagation_notice: "No material downstream propagation detected from this input."` (Note: the UI's number input rounds to a step of 0.01, so 0.005 typed into the browser field itself becomes 0.01 and sits right at the material threshold — that's correct step-rounding behavior, not a bug; the API-level check confirms the calm-state logic directly.)
- Clicked Reset Baseline → Rates returned to `0.28`, manual inputs cleared, `View state` returned to `Baseline`.
- Stopped FastAPI, reloaded → UI correctly showed `Local fallback mode`. Repeating the same manual inputs (`rates_up=0.40`, `oil_price_up=0.30`) reproduced identical values (Rates `0.59`, Energy `0.50`, Homebuilders `0.50`, Housing `0.47`, 2 direct/5 downstream) with no drift from Backend mode. Reset Baseline in fallback mode also restored Rates to `0.28` and cleared inputs.
- No console errors or warnings were captured at any point in either mode.
- `npm.cmd test` passed with 8 JavaScript tests and 12 backend tests; `python -m unittest discover -s tests -p "*_test.py"` passed with 12 tests. No regressions since Session 7.

## Session 11 Verification

- `npm.cmd test` passed with 21 JavaScript tests (12 prior + 9 new `tests/runHistory.test.ts` tests) and 32 backend tests (unchanged — this session touched no backend files). `python -m unittest discover -s tests -p "*_test.py"` passed with 32 tests. `node --check src/app.js` and `python -m compileall -q backend` passed. Restricted-language scan (`buy|sell|invest|trade|portfolio|allocat|short|long position|recommend`) over changed files returned no matches.
- Backend mode (Claude Code's browser preview tool): initial load recorded a `Baseline` run in the Run History panel. Clicking Run Scenario (default Fed rate hike preset) added a `Preset: Fed rate hike` row and a Comparison panel showing "Current vs Baseline" with a calm-vs-material notice ("Baseline is calm... while Preset: Fed rate hike shows material propagation across 1 node(s)"), 7 changed top nodes, 16 changed traced edges, and 9 changed clusters. Mapping `Port strike hits West Coast shipping.` added an `Event: Port strike hits West Coast shipping.` row classified `Event-Mapped`. Clicking a non-current history row selected it (visible highlight), added two more comparison blocks ("Current vs Selected" and "Selected Run vs Baseline"), and flagged 7 nodes on the Organic Stress Map with a "changed since selected run" outline/badge. Reset Baseline grew history from 3 to 4 rows (preserved, not cleared) and reduced the Comparison panel back to a single "Current vs Previous Run" block (selection cleared, current run is the new baseline so "vs baseline" is skipped).
- Local fallback mode (FastAPI stopped, reloaded, `Local fallback mode` confirmed): repeated Run Scenario, `Fed hikes interest rates again.`, then `A cat sat on a mat.` — the unmapped run showed `Calm / no propagation` in its history row and the comparison against the prior material run stated "Both runs are calm..." / the explicit calm-vs-material sentence correctly, with root-shock, node, and cluster diffs all present and no fabricated causality. Confidence surfaced `n/a` rather than a fabricated `0.00` for local sample events, which do not carry an explicit `confidence` field (this was caught during this verification pass and fixed by rendering `n/a` for any run whose event has no numeric confidence, in both the Run History row and the Comparison confidence-delta line).
- No browser console errors or warnings were captured in either mode, across the full run/map/select/reset sequence.

## Session 10 Verification

- `npm.cmd test` passed with 12 JavaScript tests and 32 backend tests. `python -m unittest discover -s tests -p "*_test.py"` passed with 32 tests. `node --check src/app.js` and `python -m compileall -q backend` passed. Restricted-language scan over all Session 10 files returned only expected negation/disclaimer matches.
- Backend mode (Claude Code's browser preview tool): typing `Port strike hits West Coast shipping.` and clicking Map & Run Event mapped to `shipping_delay = 0.50`, ran a `commodities`-rooted material causal trace, and updated the Organic Stress Map to "MATERIAL CAUSAL PATHS". `Oil prices spike after refinery disruption.` mapped to `oil_price_up`. `Fed signals another rate hike.` mapped to `rates_up`. `Markets turn risk-off after bank stress.` selected the `risk-off-sentiment-v0` preset and ran its existing `market_sentiment`-rooted trace. A manually typed `rates_up = 0.4` took priority over a simultaneously entered shipping event, correctly producing the `rates`-rooted trace instead. Reset Baseline cleared the event textarea, the Event Mapping panel, and restored the baseline view.
- `A cat sat on a mat.` initially — before a fix described below — incorrectly fabricated a Fed-rate-hike material trace. Root cause: the frontend always sends the scenario-preset dropdown's current value (defaulting to `fed-rate-hike-v0`) as `selected_preset_id`, and the first backend implementation treated any nonempty `selected_preset_id` as an explicit user fallback choice, so unmapped text silently ran the default preset. Fixed by only honoring `selected_preset_id` as an explicit fallback when it names a **non-default** preset (mirrored in the JS fallback mapper for parity); a bare default value is indistinguishable from an untouched control and is no longer trusted. Re-verified after the fix: `A cat sat on a mat.` now shows "No supported event-to-shock mapping detected." and the map stays "CALM / LOW PROPAGATION" with `Current event: Manual controlled scenario` (zero shocks), in both Backend mode and after restarting the backend to pick up the fix.
- Local fallback mode (FastAPI stopped, frontend reloaded, `Local fallback mode` confirmed in the mode chip): repeated `Port strike hits West Coast shipping.` (mapped to `shipping_delay`, material trace, identical to Backend mode) and `A cat sat on a mat.` (calm state, no fabricated trace) directly against the client-side `mapEventTextLocal` parity port, confirming matching behavior without the backend.
- No browser console errors or warnings were captured at any point across Backend mode, the bug-reproduction step, the post-fix re-verification, or Local fallback mode.
- Note: as in prior sessions, the browser preview tool's `preview_click`-by-selector did not reliably land on the dynamically re-rendered `#map-run-event` button after each re-render; dispatching `.click()` directly via `preview_eval` was used instead, consistent with the existing workaround documented for edge selection in Session 8/9.

## Session 6 Verification

- `npm.cmd test` passed with 4 JavaScript stress-engine tests and 12 backend contract/route tests.
- `python -m unittest discover -s tests -p "*_test.py"` passed with 12 tests.
- `node --check src/app.js` and `python -m compileall -q backend` passed.
- Browser with FastAPI running showed `Backend mode`; `rates_up = 0.40` and `oil_price_up = 0.30` produced a Manual controlled scenario with Rates `0.59`, Energy `0.50`, 2 direct roots, 5 downstream nodes, reasons, confidence, and Trace comparison rows. Reset restored Rates `0.28` and cleared the manual controls.
- Browser after stopping FastAPI showed `Local fallback mode`; the same manual values produced Rates `0.59`, Energy `0.50`, roots, paths, and local Trace comparison rows. Reset restored Rates `0.28` and cleared the manual controls.
- No browser console warnings or errors were captured.
- Empty and sub-threshold manual inputs produce no downstream trace paths and return `No material downstream propagation detected from this input.`

## Session 7 Verification

- `npm.cmd test` passed with 8 JavaScript tests and 12 backend tests; the new direct-open fallback test renders the real browser script in a file-protocol DOM harness and confirms `Local fallback mode`, Organic Stress Map markup, calm state, baseline bodies, the role legend, and no captured console errors.
- `python -m unittest discover -s tests -p "*_test.py"` passed with 12 tests. Existing backend tests retain coverage for manual inputs, material causal trace fields, low-impact integrity, reset, and route envelopes.
- `node --check src/app.js` and `python -m compileall -q backend` passed.
- The local frontend returned HTTP 200 and FastAPI `/health` returned local-sample status while both were running.
- Interactive browser verification remains required: repeat backend and fallback mode checks, manual input map changes, low-impact calm behavior, reset, and console capture in a browser that can access the local server. The attempted in-app, headless, and desktop browser routes were blocked by environment/runtime restrictions rather than an app failure.

## Session 7B Verification

- FastAPI and the local frontend server both started and listened on ports 8000 and 5173, respectively.
- The only available supported browser, Codex In-app Browser, could not reach `http://127.0.0.1:5173` and returned `ERR_CONNECTION_REFUSED` because its network is isolated from workspace loopback.
- The same browser blocked `file:///C:/The%20Economic%20Mycelium%20Project/index.html` by policy. No Chrome browser surface was available for an alternate real-browser check.
- FastAPI and the frontend server were stopped. Backend mode, Local fallback mode, UI interactions, map changes, reset, and console checks therefore remain unverified in a real browser.

## Next Recommended Work

Done in Session 9: dead-code removal (`src/app.ts`), Edge Contributions table, and a 3-preset scenario library (Fed rate hike, Port strike, Risk-off sentiment).

Done in Session 10: Manual Event Ingestion V0 — a deterministic keyword-rule event-text-to-shock mapper, `POST /event/ingest`, a parity JS fallback mapper, and the sidebar event-input UI.

Done in Session 11: Scenario Run History + Comparison V0 — in-session (not persisted) run history, a Run History sidebar panel, and a Comparison panel (current vs baseline/previous/selected, selected vs baseline) with calm-vs-material handling and optional "changed since selected run" map markers.

Done in Session 14: Multi-Scenario Comparison V0 — a scenario × node stress matrix built entirely from already-stored Run History data (2–6 selected runs, no rerun, no recomputation), with universal-pressure-point highlighting reusing the existing top-4 "stressed" definition.

The remaining engine/runtime duplication (`src/stressEngine.ts` typed engine vs. `src/app.js` browser runtime) is judged not worth de-duplicating further in V0: the browser runtime must stay a classic, module-less script to preserve direct-open `file://` fallback, and Chrome blocks ES module fetches over `file://`, so consolidating would require either breaking that fallback or adding a build step neither doctrine phase calls for yet.

Future product work:

- Add editable local JSON controls for node and edge assumptions (per `docs/stress-engine/v0-rules.md`).
- Add import validation for local sample graph files.
- Decide on V1 direction with the user: further V0 engine polish vs. beginning doctrine Phase 1 (official macro/market proxy data ingestion).
- The user has a private, empty GitHub repo (`marknadyuk-tech/The-Economic-Mycelium`) ready and asked whether it's ripe to push now versus waiting for V1. No `git init` or git operations have been performed in this project per every session's hard constraints; this remains a decision for the user to make explicitly with an agent authorized to run git commands.

Side-by-side baseline versus scenario comparison depth (previously listed here) was delivered in Session 11 as Scenario Run History + Comparison V0.

## Latest Verification

- `npm.cmd test` passed with 4 JavaScript stress-engine tests and 12 backend contract/route tests.
- `python -m unittest discover -s tests -p "*_test.py"` passed with 12 tests.
- `node --check src/app.js` and `python -m compileall -q backend` passed.
- Browser with FastAPI running showed `Backend mode`; manual `rates_up = 0.40` and `oil_price_up = 0.30` produced two roots, five downstream nodes, deterministic reasons, confidence values, and Trace comparison rows. Reset restored Rates `0.28` and cleared manual inputs.
- Browser after FastAPI stopped showed `Local fallback mode`; the same manual values produced Rates `0.59`, Energy `0.50`, and the local comparison display. Reset restored Rates `0.28` and cleared manual inputs.
- No browser console warnings or errors were captured.
- Restricted-language scan over changed implementation and documentation files returned no matches.

## Handoff Status Rules

Use these values at the top of this file:

- `OPEN`: active work is underway. The next agent should finish or explicitly hand off this work before starting something else.
- `BLOCKED`: work cannot continue without a named decision, missing input, approval, or external state change.
- `COMPLETE`: no active work is blocking the next task.

When setting `OPEN`, include:

- current objective
- files being touched
- what has been completed
- what remains
- exact verification still needed

When setting `BLOCKED`, include:

- blocking condition
- attempted fixes
- what input or external change is needed

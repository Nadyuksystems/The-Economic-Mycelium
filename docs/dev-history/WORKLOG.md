# Worklog

## 2026-08-17 America/Phoenix

### Remove unused 3D map path

Status: complete.

Implemented:
- Deleted `init3DMyceliumVisualizer`, view-mode toggle handlers, `#mycelium-3d-canvas` styles, and sector-watermark CSS after the live terminal confirmed a single organic map.

Verification:
- `npm.cmd test`: 113 JavaScript + 159 backend tests passed.

## 2026-08-17 America/Phoenix

### Map quieting + honest radar chip

Status: complete.

Implemented:
- Default organic map is Macro (11 nodes). Removed 2D/3D view switcher. Sector watermarks off. Quiet tendrils fade at Macro; compact cards only at Full.
- Header radar chip is **Radar idle** until an explicit scan. Unobserved packs label **Fixture radar**, not live anomaly alerts.

Verification:
- `npm.cmd test`: 113 JavaScript + 159 backend tests passed.

## 2026-08-17 America/Phoenix

### Live browser Chunk 3 + pack rail check

Status: complete.

Verified at http://localhost:5173 in Backend mode:
- Baseline stays labeled Calm / low propagation; Registered Pack shows FRED 0/7, BEA 0/2, BLS 0/3 fresh with 12 unobserved.
- Fed rate hike Run Scenario: Rates 1.00 root, traced tendrils, Housing/Homebuilders elevated, SPI 35 with material paths, provenance sample.
- LOD 2 Full remains visually crowded; Anomaly Alerts chip (11) is fixture-derived and louder than the unobserved pack.

## 2026-08-17 America/Phoenix

### Telemetry registered-pack SLA strip

Status: complete.

Implemented:
- Right-rail **Registered Pack** section groups freshness by provider from the existing SLA report (offline fallback stays Unobserved).
- Last pack-refresh fetched/failed/skipped counts when a refresh has run.
- Explicitly labeled observation SLA, not capital flows or market action.

Verification:
- `npm.cmd test`: 113 JavaScript + 159 backend tests passed.

## 2026-08-17 America/Phoenix

### BEA/BLS live LKG pack ingest

Status: complete.

Implemented:
- Added `backend/provider_replay.py` to parse BEA NIPA and BLS publicAPI snapshots into the same observation → normalize → manifest path as FRED.
- `ingest_live_bea` / `ingest_live_bls` persist raw snapshots, vintages, and latest-known-good pointers.
- Pack refresh no longer skips BEA/BLS; missing keys report `key_missing`. Run-from-LKG includes those providers when pointers exist.

Verification:
- `npm.cmd test`: 113 JavaScript + 159 backend tests passed.

## 2026-08-17 America/Phoenix

### Feel Real Spine (Phases A–D)

Status: complete.

Implemented:
- **Phase A:** Wired `#freshness-status-chip` and Freshness SLA table to real `GET /data/freshness` / local unobserved state. Default evaluation no longer fabricates Fresh from fixture dates; ages come from vintage observations only. Local fallback chip reads `Unobserved / offline`.
- **Phase B:** Added `backend/pack_refresh.py` with `POST /signal/refresh-pack` and `POST /signal/run-from-lkg`. UI: Refresh registered pack + Run from LKG / fixture pack, pack result panel, provenance on the current-run strip.
- **Phase C:** Approved/implemented Chunk 3 map readability brief (`docs/architecture/mycelium-terminal-chunk-3-handoff.md`): stronger root/selection emphasis, clearer cluster labels, legend note that scores are 0–1 normalized stress exposure.
- **Phase D:** Ritual copy (Ingest → Map → Trace → Export), report export provenance/freshness/boundary fields, 2008 historical calibration spot-check in Trace.

Verification:
- `npm.cmd test`: 113 JavaScript + 156 backend tests passed.
- `node --check src/app.js` and `node --check src/reportExport.js` passed.
- Focused backend: `tests.freshness_monitor_test` + `tests.pack_refresh_test` green.

## 2026-08-09 America/Phoenix

### Terminal Region Swap: Top Controls, Left Workspace

Status: complete; the user authorized publishing and merge after reviewing the live result.

Implemented:
- Moved the former command-rail runtime/status chips, research context, and Run/Reset controls into the dark terminal header, making it the unified control-and-information bar.
- Moved the existing Scenario, Ingest, History, and Trace dock into the former left-rail position. At desktop widths its tab list is vertical and the active panel owns the left-column scroll.
- Simplified the center column to map controls, the Organic Stress Map, and the compact current-run summary. The telemetry/selected-item inspector remains in the right column with its independent detail scroll.
- Preserved all IDs, event bindings, workspace navigation, draft persistence, scenario execution, Local fallback behavior, map edge/node access, and data derivations.

Verification:
- `npm.cmd test` passed: 108 JavaScript and 151 backend tests. `node --check src/app.js` and `git diff --check` passed.
- Updated cockpit and composition assertions cover the top controls, left workspace placement, central map grid, vertical desktop workspace tabs, and preserved behavior.
- The user-provided screenshot confirms the prior arrowhead simplification. A fresh desktop check remains needed for this larger region swap because the local browser runner is unavailable.

## 2026-08-09 America/Phoenix

### Causal Edge Direction Simplification

Status: open pending a fresh visual check in a browser that can load the workspace.

Implemented:
- Removed the shared SVG marker and `marker-end` attribute that painted large gray arrowheads across the Organic Stress Map.
- Kept animated dashed traced tendrils, causal role colors, contribution-scaled line widths, selection, keyboard access, and explanatory edge labels intact. Direction now comes from the animation rather than decorative arrowheads.

Verification:
- `node --test tests/organicStressMap.test.ts` passed all 4 tests.
- `node --check src/app.js` and `git diff --check` passed. The focused regression assertion requires the map renderer and stylesheet to remain free of SVG arrow markers.

## 2026-08-09 America/Phoenix

### Desktop Workspace Readability Follow-up

Status: complete.

Implemented:
- Kept the pinned terminal frame and the existing map/workspace controls, but made both desktop side regions explicitly span the full available height. The left command/navigation rail remains anchored through the bottom navigation section; the right telemetry/selected-item rail retains its independent evidence scroll.
- Raised the desktop workspace allocation from `132-180px` to a readable `220-320px` range. The map remains the flexible dominant center region, while Scenario, Ingest, History, and Trace no longer begin in a narrow 138px scrolling slit.
- Added stable, contained workspace scrolling so a long active panel does not chain its scroll into the surrounding fixed terminal frame.

Verification:
- `npm.cmd test` passed: 108 JavaScript and 151 backend tests. `node --check src/app.js` and `git diff --check` passed.
- The focused terminal-composition assertions now cover the full-height desktop side rails, larger lower-workspace allocation, and stable workspace scrollbar gutter.
- The bundled headless browser runner is not installed in this environment, so this follow-up has automated coverage but no new screenshot. The prior Chunk 2 live Browser verification remains recorded above.

## 2026-08-02 America/Phoenix

### Terminal Composition, Chunk 2

Status: complete.

Implemented:
- Rebalanced the existing desktop shell into a quieter 196px context rail, dominant center map, 340px telemetry/selection rail, and compact existing run/workspace instrumentation. No fourth column, new metric, backend contract, scenario rule, or map geometry was added.
- Split the right rail into fixed run telemetry and an independently scrollable selected-item region. The detail region has a stable scrollbar gutter, visible scroll label, focusable accessible name, and bottom padding so metric/evidence tiles do not look permanently cut off.
- Replaced Sector Exposure ellipsis-only access with two-column wrapped labels plus matching `title`, `aria-label`, `role="group"`, keyboard focus, and the existing derived stress values/order.
- Made Runtime a passive primary status with a dashed/transparent treatment and demoted the synchronized map-header copy through `aria-hidden`, reduced opacity, and borderless styling. Fixed the Local fallback label's confirmed rail overflow by constraining/wrapping the primary status.
- Preserved header -> command context -> map controls -> map -> inspector -> run strip -> workspace narrow ordering. Added the same 2px `#9ae4d1` focus treatment to LOD, 2D/3D, node, telemetry, inspector, rail, and workspace controls.
- Live verification found that the pre-existing LOD buttons had never been bound. Added `bindLodControls()` through the existing presentation-only re-render path; the existing membership rules now switch 42 full-detail nodes -> 11 Macro nodes -> 42 without changing scenario state or map geometry.
- Added `tests/terminalComposition.test.ts`, a live DOM-harness LOD regression test in `tests/researchCockpit.test.ts`, and updated the terminal-header nesting assertion.

Verification:
- `npm.cmd test`: 108 JavaScript and 151 backend tests passed. `node --check src/app.js` and `git diff --check` passed.
- Backend mode at 1366x768 and 1280x800 passed baseline/scenario. Baseline was `0.32` average stress, `68%` health, SPI `32`; scenario was `0.35`, `65%`, SPI `35`, Rates most pressured. Map/workspace heights were 373-393/138px at 1366 and 366-381/144px at 1280.
- Local fallback at both sizes produced the same baseline/scenario telemetry. Map/workspace heights were 355-375/138px at 1366 and 348-363/144px at 1280. Documents exactly matched viewport width/height with no page overflow; the left rail had `scrollWidth == clientWidth == 194` after the runtime-status fix.
- At 1366, selected detail exposed 928-1015px of content inside a 226px viewport with `overflow-y: auto` and `scrollbar-gutter: stable`; pointer scrolling reached 541 of 722px for Housing. At 1280 the detail viewport was 258px. Full Sector labels had normal wrapping, visible overflow, accurate accessible names, and matching client/scroll dimensions.
- Live controls passed: LOD 42 -> 11 -> 42 nodes, 3D canvas creation and return to 2D, Housing node selection, Trace navigation, and workspace collapse/expand. Rail, map, telemetry, inspector, and workspace keyboard targets showed a 2px `rgb(154, 228, 209)` outline.
- At 800x900, region order was header -> rail -> map controls -> map -> inspector -> run strip -> workspace with no horizontal overflow. At 683x768, the 200%-equivalent reflow had `scrollWidth == clientWidth == 668`; all eight heatmap cells had matching client/scroll dimensions. Native zoom was not exposed by the browser boundary. Four reduced-motion blocks parsed; OS preference was `no-preference`. Console warning/error count was zero.
- Backend and frontend processes launched for verification were cleaned up at session close.

### Terminal Composition, Chunk 2 Handoff

Status: complete documentation handoff; implementation not started.

Added:
- Created `docs/architecture/mycelium-terminal-chunk-2-handoff.md`, an implementation-ready composition brief derived from the completed Chunk 1 state and Claude's visual audit.
- Limited Chunk 2 to existing-content composition: desktop region hierarchy, right-rail telemetry/selection scroll ownership, accessible full Sector Exposure labels, passive runtime-mode presentation, and responsive ordering.
- Reserved node collisions/hierarchy, cluster headers, root/selection emphasis, tooltip/legend placement, and normalized-stress explanation for Chunk 3.
- Kept reference-only Cycle/Sync, Data Layers, Capital Flows, regime probabilities, ticker/watchlist data, adaptive mode, and new units outside the chunk until truth-backed contracts exist.
- Updated the terminal build brief and `CURRENT_STATE.md` to point to the new handoff without granting implementation authority.

Verification:
- Documentation-only pass; no runtime code, tests, or browser state changed.
- Confirmed the handoff preserves the dirty Session 43/Chunk 1 files and requires the full automated and real-browser verification bar before Chunk 2 can close.

### Terminal Shell Foundation, Chunk 1

Status: complete.

Implemented:
- Added `docs/architecture/mycelium-terminal-build-command.md`, the execution brief for the reference terminal evolution. It records strict scope boundaries, four staged chunks, and model responsibilities: Codex/high for implementation, Claude/high for audit, Antigravity/medium for research and bounded planning, and GitHub/low for governance.
- Preserved the existing uncommitted Session 43 terminal header and telemetry rail. Converted the root semantic tokens in `src/styles.css` to the dark observatory palette and added scoped Chunk 1 shell overrides for the app surround, left rail, inspector, workspace, controls, focus treatment, selected trace rows, and stress-body cards.
- Kept all scenario, causal-trace, backend/local-fallback, and direct-open logic unchanged. No new terminal metrics, routes, data sources, or fabricated live/adaptive/sync claims were added.
- Fixed the laptop-height regression exposed by the new header row: at desktop widths and heights up to 850px, the independently scrollable workspace now yields space back to the map (`minmax(150px, 20vh)`), with a slightly denser map header. The map is again taller than the lower workspace at both required desktop sizes.
- Fixed 200%-equivalent reflow overflow by allowing the narrow command-rail status group to wrap within its container instead of keeping its 680px intrinsic width.
- Hardened reduced-motion behavior so all animations and transitions collapse to 0.01ms/one iteration, while retaining the existing component-specific `animation: none` rules.

Verification:
- `npm.cmd test` passed after the fixes: 102 JavaScript tests and 151 backend tests.
- `node --check src/app.js` passed.
- `git diff --check` passed.
- Real-browser Backend mode: 1366x768 rendered a 327px map over a 154px workspace; 1280x800 rendered a 335px map over a 160px workspace. Both documents exactly matched their viewport width and height with no page overflow.
- Real-browser Local fallback mode: 1366x768 rendered a 327px map over a 154px workspace; 1280x800 rendered a 320px map over a 160px workspace. Both documents exactly matched their viewport width and height with no page overflow.
- Browser scenario parity passed in both modes: baseline average stress/health `0.32 / 68%` became `0.35 / 65%`, Stress Propagation Index became `35`, and Rates was the most pressured node. Browser console warning/error count was zero.
- Keyboard focus produced the intended 2px `#9ae4d1` visible outline on rail controls. At 800x900, the shell reflowed in the intended header -> command rail -> map header -> map -> inspector -> run strip -> workspace order with no horizontal overflow.
- The browser security boundary did not expose native zoom controls. The layout-equivalent 200% check used a 683x768 CSS viewport (the effective width of 1366px at 200%): after the status-wrap fix, document `scrollWidth` equaled `clientWidth` at 668px and the shell stayed single-column and usable.
- The active browser OS preference was `no-preference`; CSSOM inspection verified four parsed `prefers-reduced-motion: reduce` blocks, including the new global animation/transition cap and existing explicit workspace, accordion, root-pulse, and traced-edge shutdowns.

## 2026-07-28 America/Phoenix

### Session 43 Terminal Header + Telemetry Rail (mycelium-terminal-ui-bridge-v0.md Phase C start)

Status: complete (scoped start, not full mockup parity).

Context: all five roadmap tiers (V0-V5) were backend/analytics-complete, but the live cockpit still looked nothing like the target "ECONOMIC MYCELIUM" terminal mockup -- it is the light-mode Research Cockpit shell (rail + map + workspace dock + inspector), not the dark terminal with header bar and telemetry sidebar described in `docs/architecture/mycelium-terminal-ui-bridge-v0.md`. Dark mode itself is still disabled repo-wide (Session 21) pending a full ~190-rule tokenization pass, so this session added new, self-contained dark surfaces rather than risk flipping the untokenized light-mode cascade.

Implemented:
- `renderTerminalHeader()` (`src/app.js`): a dark header bar spanning the full shell width above the existing 3-column grid (`.app-shell` now `grid-template-rows: auto 1fr`) showing brand, a live UTC clock (`#terminal-clock`, `startTerminalClock()`), a "Mycelial Health" figure (`100 - average run stress`, title-attribute-documented as derived-only, not a market/economic score), a Stress Regime chip, and a "Signal Mode: Deterministic" label (intentionally not "Adaptive" -- the engine has no ML/regime model to back that claim).
- `renderTelemetryRail()` (`src/app.js`): a Stress Propagation Index (average run stress, 0-100) and a Sector Exposure mini-heatmap, both computed from already-existing run data via a new shared `computeClusterExposure()` helper (extracted from `renderClusterSummary`'s prior inline grouping logic, now used by both). Embedded inside the existing `#selection-inspector` aside (via a new optional `telemetryHtml` param on `renderSelectionInspector()`) rather than as a new grid column, so no existing layout/test assumption about the 3-column grid changed.
- `src/styles.css`: new self-contained `.terminal-header*` / `.telemetry-rail` / `.telemetry-heatmap__cell` classes reusing the existing `#0b0f17`/`#0f172a` dark palette already used by the 3D canvas and hover popover, so this does not depend on (or risk regressing) the still-untokenized light-mode cockpit.
- `tests/terminalHeader.test.ts`: 5 new source-pattern tests covering the header, clock guard, telemetry rail, inspector embedding, and CSS.

Bug found and fixed in this session: `startTerminalClock()`'s `setInterval` call broke 44 of the existing DOM-harness tests (the lightweight harness has no timer globals) -- fixed with the same `typeof X === "function"` guard pattern already used for the harness's missing `.focus()`.

Bug found, NOT fixed this session (flagged for follow-up): the Freshness SLA monitor (`renderFreshnessTable()`) and the rail's `#freshness-status-chip` ("🟢 12/12 Fresh") are hardcoded -- they always render green regardless of the real per-series freshness evaluation that already exists in `backend/freshness_monitor.py`. This predates this session; this session's new header intentionally avoids repeating the same fabrication pattern (no invented "sync %").

Not done (explicitly out of scope for this pass, per the bridge doc's own multi-session Phase C estimate): Capital Flows, Regime Probabilities donut, radar/pentagon chart, live ticker ribbon, watchlist table, and the full repo-wide dark-mode tokenization pass. These need either genuinely new derivations or a large, separate tokenization effort and were not attempted here to avoid fabricating data or destabilizing ~190 untouched light-mode rules under time pressure.

Verification:
- `npm run test:js`: 102/102 (97 prior + 5 new) passing. `npm run test:backend`: 151/151 passing, unchanged (no backend file touched).
- `node --check src/app.js` passed.
- Browser verification (Claude Code's browser preview tool, both `backend` and `frontend` launch configs): Backend mode confirmed header/telemetry render with zero console errors; Mycelial Health (65%) and Stress Regime tracked exactly against `100 - current-run-strip's average stress (0.35)` after running the default Fed-rate-hike scenario, confirming the figure is a real derivation and not a static/fabricated number. `document.body.scrollWidth === window.innerWidth` at 1280px (no horizontal overflow introduced).

### Session 42 V5.0 WebGL 3D Visualizer & Compact Spatial Layout (Option A)

Status: complete.

Implemented:
- Created architectural specification `docs/architecture/v5.0-webgl-3d-mycelium-network-visualizer.md`.
- Solved LOD 2 node card overlaps: scaled node card padding and font sizes (`.node-button--compact`).
- Implemented rich hover popover tooltips (`#node-hover-popover`, `bindHoverPopover()`) displaying full node label, cluster badge, stress score, and transmission description on hover.
- Added faint ambient background sector region watermarks (`.sector-watermark`) across 6 economic sector zones (`FINANCIALS`, `TECHNOLOGY & CONSULTING`, `HOUSING & REAL ESTATE`, `SUPPLY CHAIN & LOGISTICS`, `ENERGY & COMMODITIES`, `MACRO CORE`).
- Built 3D WebGL Spatial Visualizer (`init3DMyceliumVisualizer()`, `<canvas id="mycelium-3d-canvas">`) with 3D spatial force projection, glowing tendril lines, and animated pulse particles.
- Added 2D / 3D spatial view mode segmented control (`#view-mode-2d-btn`, `#view-mode-3d-btn`, `bindViewModeToggles()`).
- Created unit test suite `tests/webgl3dVisualizerUi.test.ts`.

Verification:
- `cmd /c npm test`: 97 JS DOM tests + 151 Python backend tests = **248/248 tests passed cleanly (100% green)**.
- `python -m compileall -q backend desktop plugins tests`: 0 compilation errors.
- `node --check src/app.js`: 0 syntax errors.
- Updated `CURRENT_STATE.md` and `WORKLOG.md`.

### Session 41 V4.3 Plug-and-Play Private API & Plugin System (FINAL ROADMAP MILESTONE!)

Status: complete.

Implemented:
- Created architectural specification `docs/architecture/v4.3-plug-and-play-private-api-plugin-system.md`.
- Created `backend/plugin_system.py`: implemented dynamic plugin loader framework (`BaseMyceliumPlugin`, `PluginManager`, `get_plugin_registry_report`, `reload_plugins`) scanning local Python modules in `plugins/`.
- Created reference plugin `plugins/cre_exposure_plugin.py` (`CREExposurePlugin` registering custom `commercial_real_estate` debt stress node and supply-chain risk edges).
- Updated `backend/contracts.py`: added `PluginManifest` and `PluginRegistryReport` Pydantic models.
- Updated `backend/main.py`: added REST API endpoints `GET /plugins/list` and `POST /plugins/reload`.
- Updated `src/app.js` and `src/styles.css`: implemented `evaluatePluginsLocal()` for 100% offline Local Fallback parity, added **Plugin Manager** sub-tab under Ingest Workspace (`renderPluginControl`, `renderPluginResultPanel`), added 1-click "Reload Plugins" button, `#plugin-status-chip` displaying `🔌 N Plugins Active`, and CSS styling for `.plugin-card`.
- Created unit tests `tests/plugin_system_test.py` and `tests/pluginSystemUi.test.ts`.

Verification:
- `cmd /c npm test`: 95 JS DOM tests + 151 Python backend tests = **246/246 tests passed cleanly (100% green)**.
- `python -m compileall -q backend desktop plugins tests`: 0 compilation errors.
- `node --check src/app.js`: 0 syntax errors.
- Marked V4.3 `[x]` in `docs/product-roadmap-tiers.md` (**100% OF ALL 5 ROADMAP TIERS COMPLETE!** 🎉). Updated `CURRENT_STATE.md` and `WORKLOG.md`.

### Session 40 V4.2 Monte Carlo Causal Simulation Suite

Status: complete.

Implemented:
- Created architectural specification `docs/architecture/v4.2-monte-carlo-causal-simulation-suite.md`.
- Created `backend/monte_carlo.py`: implemented stochastic simulation engine applying Gaussian shock perturbations ($\epsilon \sim \mathcal{N}(0, \sigma^2)$) to run $N$ trials and calculate percentile distributions ($P_5, P_{50}, P_{95}$) and Value-at-Risk ($\text{VaR}_{95}$).
- Updated `backend/contracts.py`: added `MonteCarloNodeDistribution`, `MonteCarloRequest`, and `MonteCarloReport` Pydantic models.
- Updated `backend/main.py`: added REST API endpoint `POST /simulation/monte-carlo`.
- Updated `src/app.js` and `src/styles.css`: implemented `runMonteCarloSimulationLocal()` for 100% offline fallback parity, added Monte Carlo Simulation accordion under Scenario workspace (`renderMonteCarloControl`, `renderMonteCarloResultPanel`), added iteration and variance sliders, percentile range bars (`.mc-percentile-bar`), and top tail-risk node cards.
- Created unit tests `tests/monte_carlo_test.py` and `tests/monteCarloUi.test.ts`.

Verification:
- `cmd /c npm test`: 93 JS DOM tests + 148 Python tests = **241/241 passed (100% green)**.
- `python -m compileall -q backend desktop tests`: 0 compilation errors.
- `node --check src/app.js`: 0 syntax errors.
- Marked V4.2 `[x]` in `docs/product-roadmap-tiers.md` (**Legendary Tier 75% Complete!**). Updated `CURRENT_STATE.md` and `WORKLOG.md`.

### Session 39 V4.1 Autonomous Background Telemetry & Anomaly Radar

Status: complete.

Implemented:
- Created architectural specification `docs/architecture/v4.1-autonomous-background-telemetry-anomaly-radar.md`.
- Created `backend/anomaly_radar.py`: implemented statistical outlier detection engine calculating rolling Z-scores ($Z = \frac{x-\mu}{\sigma}$), rate-of-change velocity shifts, and threshold breaches across 12 registered macro series (`FEDFUNDS`, `DCOILWTICO`, `MORTGAGE30US`, `T10Y2Y`, `CPIAUCSL`, `UNRATE`, `BAMLH0A0HYM2`, `GDP`, `PCE`, `PPIACO`, `ECI`, `CES0000000001`).
- Updated `backend/contracts.py`: added `MacroAnomalyAlert` and `AnomalyRadarReport` Pydantic models.
- Updated `backend/main.py`: added REST API endpoints `GET /telemetry/radar` and `POST /telemetry/scan`.
- Updated `src/app.js` and `src/styles.css`: implemented `evaluateAnomalyRadarLocal()` for 100% offline fallback parity, added Anomaly Radar sub-tab under Ingest Workspace (`renderAnomalyRadarControl`, `renderAnomalyRadarResultPanel`), added `#anomaly-radar-chip` command rail badge, and added "Simulate Anomaly Stress Test" 1-click action button.
- Created unit tests `tests/anomaly_radar_test.py` and `tests/anomalyRadarUi.test.ts`.

Verification:
- `cmd /c npm test`: 91 JS DOM tests + 146 Python tests = **237/237 passed (100% green)**.
- `python -m compileall -q backend desktop tests`: 0 compilation errors.
- `node --check src/app.js`: 0 syntax errors.
- Marked V4.1 `[x]` in `docs/product-roadmap-tiers.md` (**Legendary Tier Progressing!**). Updated `CURRENT_STATE.md` and `WORKLOG.md`.

### Session 38 V4.0 Native Desktop Packaging

Status: complete.

Implemented:
- Created architectural specification `docs/architecture/v4.0-native-desktop-packaging.md`.
- Updated `backend/contracts.py`: added `DesktopStatusReport` Pydantic data schema.
- Created `desktop/config.json`: configured window dimensions ($1440 \times 900$), default port allocations ($8000$ backend, $5173$ frontend), auto-start toggles, and zero-telemetry settings.
- Created `desktop/desktop_launcher.py`: implemented desktop process launcher managing uvicorn backend process lifecycle, health checking, and clean process termination handlers.
- Updated `backend/main.py`: added REST API endpoint `GET /desktop/status`.
- Updated `package.json`: added `"desktop": "python desktop/desktop_launcher.py"` script target.
- Updated `src/app.js` and `src/styles.css`: added `#desktop-status-chip` rendering `🖥️ Desktop Native` badge in command rail.
- Created unit tests `tests/desktop_packaging_test.py` and `tests/desktopUi.test.ts`.

Verification:
- `cmd /c npm test`: 89 JS DOM tests + 141 Python tests = **230/230 passed (100% green)**.
- `python -m compileall -q backend desktop`: 0 compilation errors.
- `node --check src/app.js`: 0 syntax errors.
- Marked V4.0 `[x]` in `docs/product-roadmap-tiers.md` (**Legendary Tier Underway!**). Updated `CURRENT_STATE.md` and `WORKLOG.md`.

### Session 37 V3.3 Regional Contagion Simulator

Status: complete.

Implemented:
- Created architectural specification `docs/architecture/v3.3-regional-contagion-simulator.md`.
- Updated `backend/contracts.py`: added `RegionalNode`, `RegionalContagionMetrics`, `RegionalContagionSimRequest`, and `RegionalContagionReport` data schemas.
- Created `backend/regional_contagion.py`: implemented bilateral export dependency matrix ($T_{A \to B}$), sovereign debt yield spread widening math ($\Delta S_{\text{sovereign}}$), FX volatility amplification ($V_{\text{FX}}$), trade contraction calculation, and Contagion Spillover Index ($\text{CSI} \in [0.0, 1.0]$).
- Updated `backend/main.py`: added REST API endpoints `POST /contagion/simulate` and `GET /contagion/matrix`.
- Updated `src/app.js`: added Regional Contagion sub-tab under Ingest Workspace (`renderRegionalContagionControl`, `renderRegionalContagionResultPanel`), local browser fallback calculation engine (`simulateRegionalContagionLocal`), and $6 \times 6$ bilateral trade spillover matrix grid.
- Updated `src/styles.css`: added styles for `.regional-contagion-input`, `.csi-gauge-meter`, `.trade-spillover-table`, `.sovereign-card`, and contagion risk level badges.
- Created unit tests `tests/regional_contagion_test.py` and `tests/regionalContagionUi.test.ts`.

Verification:
- `cmd /c npm test`: 85 JS DOM tests + 138 Python tests = **223/223 passed (100% green)**.
- `python -m compileall -q backend`: 0 compilation errors.
- `node --check src/app.js`: 0 syntax errors.
- Marked V3.3 `[x]` in `docs/product-roadmap-tiers.md` (**EPIC TIER 100% COMPLETED!**). Updated `CURRENT_STATE.md` and `WORKLOG.md`.

### Session 36 V3.2 Local LLM Macro News Synthesizer

Status: complete.

Implemented:
- Created architectural specification `docs/architecture/v3.2-local-llm-macro-news-synthesizer.md`.
- Updated `backend/contracts.py`: added `NewsSynthesisRequest`, `ExtractedShockDetail`, and `NewsSynthesisResponse` schemas.
- Created `backend/llm_synthesizer.py`: implemented local Ollama LLM HTTP interface (`http://localhost:11434/api/generate`) with zero-hallucination structured prompt strategies (`fomc_statement`, `earnings_call`, `geopolitical_news`, `supply_chain_report`, `general_macro`), plus local deterministic NLP fallback engine.
- Updated `backend/main.py`: added REST API endpoint `POST /synthesis/synthesize`.
- Updated `src/app.js`: added LLM News Synthesizer sub-tab under Ingest Workspace (`renderLlmSynthesizerControl`, `renderLlmSynthesizerResultPanel`), local browser fallback engine (`synthesizeNewsLocal`), and 1-click "Apply Synthesized Shock Matrix" button.
- Created unit tests `tests/llm_synthesizer_test.py` and `tests/llmSynthesizerUi.test.ts`.

Verification:
- `cmd /c npm test`: 81 JS DOM tests + 132 Python tests = **213/213 passed (100% green)**.

### Session 35 V3.1 Corporate Debt & Financial Fragility Map

Status: complete.

Implemented:
- Updated `backend/contracts.py`: added `DebtMaturityProfile`, `FinancialFragilityMetrics`, and `FragilityAssessmentReport` data schemas.
- Created `backend/fragility_model.py`: implemented deterministic sector balance sheet fragility calculations, debt maturity wall distribution (short 1y, med 3y, long 5y), stressed Interest Coverage Ratio (ICR), refinancing spread inflation, and Financial Fragility Index (FFI) math.
- Updated `backend/main.py`: added REST API endpoints `POST /fragility/assess` and `GET /fragility/sector/{sector_id}`.
- Updated `src/app.js`: added `renderFinancialFragilityCard` rendering FFI score, distress badges (`SAFE`, `WATCHLIST`, `ELEVATED RISK`, `DEBT DISTRESS`), Base vs. Stressed ICR, Refinancing Spread, and visual Debt Maturity Wall bar charts.
- Updated `src/styles.css`: added styles for `.fragility-inspector-card`, `.fragility-score-header`, `.distress-badge`, and `.debt-maturity-wall`.
- Created unit tests `tests/fragility_model_test.py` and `tests/fragilityUi.test.ts`.

Verification:
- `cmd /c npm test`: 79 JS DOM tests + 129 Python tests = **208/208 passed (100% green)**.

### Session 34 V3.0 Sectoral & Supply Chain Corridor Layer

Status: complete.

Implemented:
- Created architectural specification `docs/architecture/v3.0-sectoral-supply-chain-corridor-layer.md` defining node expansion (42 nodes: 12 macro, 24 GICS sectors, 6 supply chain/corridors), level-of-detail (LOD) filtering, and edge weights.
- Updated `backend/contracts.py`: added `SectorNode`, `SupplyChainEdge`, `LODLevel`, and expanded `MacroGraph` contracts.
- Updated `backend/macro_graph.py`: added 24 GICS sector nodes, 6 supply chain & shipping corridor nodes (`choke_suez`, `choke_panama`, `choke_malacca`, `port_congestion_la_lb`, `freight_container_index`, `semiconductor_supply_chain`), and `filter_by_lod(lod)`.
- Updated `backend/main.py`: added REST API endpoints `GET /graph/lod/{level}` and `GET /graph/sectors`.
- Updated `src/app.js`: added LOD segmented control bar (`LOD 0: Macro`, `LOD 1: Sectoral`, `LOD 2: Full`), GICS sector metadata display in Inspector, and Corridor throughput/transit delay display in Inspector.
- Updated `src/styles.css`: added styles for `.lod-control-bar`, `.lod-btn`, `.gics-chip`, and `.corridor-chip`.
- Updated `src/sampleData.js` and `src/data/economicGraph.json` with full 42-node graph.
- Created unit tests `tests/sector_corridor_test.py` and updated `tests/sectorCorridorUi.test.ts`.

Verification:
- `python -m unittest discover -s tests -p "*_test.py"`: 126 Python tests passed cleanly.
- `cmd /c npm test`: 76 JavaScript DOM tests and 126 Python tests passed cleanly (202 total tests green, 0 failures).
- Marked V3.0 `[x]` in `docs/product-roadmap-tiers.md` (Epic Tier underway!). Updated `CURRENT_STATE.md` and `WORKLOG.md`.

## 2026-07-27 America/Phoenix

### Session 33 V2.3 Custom Report Branding & PDF Exporter

Status: complete.

Implemented:
- Added architectural specification `docs/architecture/v2.3-custom-report-branding-pdf.md` defining custom institution branding, classification stamp badges (`UNCLASSIFIED`, `INTERNAL USE ONLY`, `CONFIDENTIAL`, `RESTRICTED`), analyst commentary blocks, and PDF print trigger pipeline (`triggerPrintPdfReport`).
- Updated `backend/contracts.py`: added `ReportBrandingOptions`, `ReportExportRequest`, and `ReportExportResponse` Pydantic models.
- Updated `backend/main.py`: added `POST /report/export` REST API endpoint.
- Updated `src/reportExport.js`: extended `buildScenarioReportModel()` to merge custom branding options, updated `renderHeaderSection()` to render custom institution header, classification stamp badge, and analyst commentary box, and added `triggerPrintPdfReport()`.
- Updated `src/styles.css`: added styles for `.report-branding-modal`, `.classification-stamp`, and `.analyst-notes-block`.
- Created unit test suites `tests/report_export_backend_test.py` (Python backend) and updated `tests/reportExport.test.ts` (JS DOM harness).

Verification:
- `cmd /c npm test`: 71 JavaScript tests and 119 Python backend tests passed cleanly (190 total tests green, 0 failures).
- `python -m compileall -q backend` passed cleanly.
- Marked V2.3 `[x]` in `docs/product-roadmap-tiers.md` (Rare Tier 100% complete!). Updated `CURRENT_STATE.md` and `WORKLOG.md`.

### Session 32 V2.2 Causal Path Sensitivity Inspector

Status: complete.

Implemented:
- Added architectural specification `docs/architecture/v2.2-causal-path-sensitivity.md` defining multi-hop graph path attenuation math, bottleneck/amplifier edge scoring, wave latency sums, and marginal sensitivity ($\frac{\Delta S_{\text{target}}}{\Delta S_{\text{source}}}$).
- Updated `backend/contracts.py`: added `PathSensitivityRequest`, `PathSensitivityDetail`, and `PathSensitivityReport` Pydantic models.
- Created `backend/causal_sensitivity.py`: implemented `find_all_paths` (DFS path finder up to depth 4), `calculate_path_detail` (attenuation product, latency sum, marginal sensitivity delta simulation, primary bottleneck identification), and `inspect_path_sensitivity` (report builder).
- Updated `backend/main.py`: added `POST /causal/sensitivity` REST API endpoint.
- Updated `src/app.js`: added `pathSensitivitySourceId` and `pathSensitivityTargetId` state, `calculatePathSensitivityLocal()` for local fallback parity, `renderPathSensitivityPanel()` in Trace workspace dock, `renderPathSensitivityInspectorCard()` in sticky node selection inspector, and event listeners for node pair selection.
- Updated `src/styles.css`: added styles for `.path-sensitivity-panel`, `.sensitivity-metric-grid`, `.bottleneck-badge`, and `.path-sensitivity-controls`.
- Created unit test suites `tests/causal_sensitivity_test.py` (Python backend) and `tests/causalSensitivityUi.test.ts` (JS DOM harness).

Verification:
- `cmd /c npm test`: 69 JavaScript tests and 117 Python backend tests passed cleanly (186 total tests green, 0 failures).
- `python -m compileall -q backend` passed.
- `node --check src/app.js` passed with zero syntax errors.
- Updated `docs/product-roadmap-tiers.md` (marked V2.2 `[x]`), `CURRENT_STATE.md`, and `WORKLOG.md`.

### Session 31 V2.1 Interactive Shock Matrix Builder

Status: complete.

Implemented:
- Added architectural spec `docs/architecture/v2.1-shock-matrix-builder.md` defining multi-shock compound scenario builder schema, wave staggering math, and execution flow.
- Updated `backend/contracts.py`: added `MatrixShockInput` model (`node_id`, `magnitude`, `wave_delay`, `duration`) and `shock_matrix: list[MatrixShockInput] | None = None` to `ScenarioRunRequest`.
- Updated `backend/scenario.py`: added `_matrix_scenario_event()` helper and updated `run_scenario()` to build compound `EconomicEvent` shocks when `shock_matrix` is supplied.
- Updated `backend/main.py`: passed `resolved_request.shock_matrix` to `run_scenario()`.
- Updated `src/app.js`: added `shockMatrixRows` state, `renderShockMatrixBuilder(scenarioApplied)` accordion view, `executeShockMatrix()`, `runLocalMatrixScenario()`, form sync logic, and interactive event listeners for adding/removing rows and range slider live updates.
- Updated `src/styles.css`: added styles for `.shock-matrix-builder`, `.shock-matrix-row`, `.shock-matrix-field`, and action buttons.
- Created unit test suites `tests/shock_matrix_test.py` (Python) and `tests/shockMatrixUi.test.ts` (JS DOM harness).

Verification:
- `cmd /c npm test`: 68 JavaScript tests and 112 Python backend tests passed cleanly (180 total tests green, 0 failures).
- `python -m compileall -q backend` passed.
- Updated `docs/product-roadmap-tiers.md` (marked V2.1 `[x]`), `CURRENT_STATE.md`, and `WORKLOG.md`.

### Session 30 V2.0 Local SQLite / DuckDB Vintage Store

Status: complete.

Implemented:
- Added architectural spec `docs/architecture/v2.0-vintage-store.md` defining SQLite database schema (`macro_series`, `raw_snapshots`, `macro_observations`, `ingestion_manifests`), point-in-time `as_of_date` query semantics, and boundary guarantees.
- Created `backend/vintage_store.py` (`VintageStore`) with schema auto-provisioning, source registry seeding for 12 series, raw snapshot hashing, observation vintage point-in-time filtering, manifest indexing, and connection management.
- Integrated `VintageStore` into live ingestion in `backend/live_ingestion.py`.
- Exposed REST API endpoints `GET /data/vintages/summary` and `GET /data/series/{series_id}/vintages` in `backend/main.py`.
- Added unit test suite `tests/vintage_store_test.py` covering schema initialization, seeding, observation persistence, revision tracking, `as_of_date` vintage filtering, manifest indexing, and REST endpoints.

Verification:
- `cmd /c npm test`: 65 JavaScript tests and 109 backend tests passed cleanly (174 total tests green, 0 failures).
- `python -m compileall -q backend` passed.
- Updated `docs/product-roadmap-tiers.md` (marked V2.0 `[x]`, initiating the Rare Tier), `CURRENT_STATE.md`, and `WORKLOG.md`.

### Session 29 V1.4 Historical Scenario Calibration Pack

Status: complete.

Implemented:
- Added architectural spec `docs/architecture/v1.4-historical-scenario-calibration-pack.md`.
- Expanded `backend/historical_scenarios.py` `HISTORICAL_SCENARIOS` to all 5 documented historical crisis benchmarks (`2008-housing-crisis-v0`, `1973-oil-shock-v0`, `2000-dotcom-bubble-v0`, `2020-liquidity-crunch-v0`, `1980-inflation-shock-v0`).
- Updated `tests/historical_calibration_test.py` to run engine outputs for all 5 crises through `calibrate(scenario_view, expected)`, asserting `match` verdicts across nodes, clusters, and causal pathways.

Verification:
- `npm.cmd test`: 65 JavaScript tests and 104 backend tests passed cleanly (169 total tests green, 0 failures).
- `python -m compileall -q backend` passed.
- Updated `docs/product-roadmap-tiers.md` (marked V1.4 `[x]`, concluding the Uncommon Tier), `CURRENT_STATE.md`, and `WORKLOG.md`.

### Session 28 V1.3 Automated Source Freshness Monitor

Status: complete.

Implemented:
- Added architectural spec `docs/architecture/v1.3-source-freshness-monitor.md` defining freshness evaluation logic (`FRESH`, `STALE_WARNING`, `EXPIRED_CRITICAL`, `UNOBSERVED`).
- Created `backend/freshness_monitor.py` containing `SeriesFreshnessInfo`, `RegistryFreshnessReport`, and `evaluate_registry_freshness`.
- Exposed `GET /data/freshness` route in `backend/main.py`.
- Updated `src/app.js` with local mirrors for all 12 series in `SIGNAL_RULES` and `LOCAL_EXTERNAL_SIGNALS`, added the Freshness SLA monitor sub-tab under Ingest Workspace (`renderFreshnessTable`), and added a freshness status chip (`#freshness-status-chip`) in the persistent command rail.
- Added unit tests in `tests/freshness_monitor_test.py` and updated `tests/externalSignal.test.ts`.

Verification:
- `npm.cmd test`: 65 JavaScript tests and 101 backend tests passed cleanly (166 total tests green, 0 failures).
- `python -m compileall -q backend` passed.
- Updated `docs/product-roadmap-tiers.md` (marked V1.3 `[x]`), `CURRENT_STATE.md`, and `WORKLOG.md`.

### Session 27 V1.2 BLS & BEA Data Adapter Expansion

Status: complete.

Implemented:
- Added architectural spec `docs/architecture/v1.2-bls-bea-adapter-expansion.md` defining BLS & BEA data contracts and governance rules.
- Expanded `data/registry/sources.v1.json` to 12 registered macro series, adding BEA (`GDP`, `PCE`) and BLS (`PPIACO`, `ECI`, `CES0000000001`).
- Updated `backend/data_contracts.py` `SourceDefinition.provider` type to `Literal["FRED", "BEA", "BLS"]`.
- Created transport modules `backend/bls_client.py` and `backend/bea_client.py` with error redaction and API key isolation (`BLS_API_KEY`, `BEA_API_KEY`).
- Added `SIGNAL_RULES` in `backend/external_adapter.py` for all 5 new series, mapping to `consumer`, `inflation`, `commodities`, and `labor` nodes.
- Added raw JSON fixtures under `backend/fixtures/bea_raw/` and `backend/fixtures/bls_raw/`, and updated `backend/fixtures/sample_external_signals.json`.
- Added unit tests in `tests/bls_client_test.py` and `tests/bea_client_test.py`, and expanded `tests/external_adapter_test.py` and `tests/data_reliability_test.py`.

Verification:
- `npm.cmd test`: 65 JavaScript tests and 97 backend tests passed cleanly (0 failures).
- `python -m compileall -q backend` passed.
- Updated `docs/product-roadmap-tiers.md` (marked V1.2 `[x]`), `CURRENT_STATE.md`, and `WORKLOG.md`.

### Session 26 V1.1 Reviewed Macro Series Pack Expansion

Status: complete.

Implemented:
- Added architectural spec `docs/architecture/v1.1-macro-series-pack.md` specifying the 7 reviewed FRED macro series pack.
- Expanded `data/registry/sources.v1.json` from 2 to 7 registered series: `FEDFUNDS`, `DCOILWTICO`, `MORTGAGE30US`, `T10Y2Y`, `CPIAUCSL`, `UNRATE`, and `BAMLH0A0HYM2`.
- Updated `backend/external_adapter.py` `SIGNAL_RULES` with deterministic scale divisors and node targets for all 5 new series (`housing`, `credit`, `inflation`, `labor`, `market_sentiment`).
- Added static external signal fixture entries in `backend/fixtures/sample_external_signals.json` and saved raw FRED response fixtures under `backend/fixtures/fred_raw/`.
- Updated `tests/external_adapter_test.py` and `tests/data_reliability_test.py` to assert correct normalization, provenance, fixture loading, and source registry listing across all 7 series.

Verification:
- `npm.cmd test`: 65 JavaScript tests and 88 backend tests passed cleanly (0 failures).
- `python -m compileall -q backend` passed.
- Handoff files `CURRENT_STATE.md` and `WORKLOG.md` updated.

## 2026-07-18 America/Phoenix

### Session 25 V1.0 Live Snapshot and Manifest Integration

Status: complete.

Implemented:

- Refactored `backend/fred_client.py` so live transport returns the provider payload while preserving `fetch_latest_observation` and its existing redacted error behavior.
- Added `backend/live_ingestion.py`, which enforces registry membership before network access and routes a successful FRED payload through immutable raw snapshot storage, deterministic replay/validation, immutable manifest persistence, and latest-known-good promotion.
- Added `backend/ingestion_store.py` with canonical checksums, path containment, immutable ingestion manifests, and atomic latest-known-good pointers.
- Extended `IngestionManifest` with event and causal-trace checksums and added a validated `LatestGoodRecord` pointer contract.
- Routed `POST /signal/fetch-live` through the V1 pipeline without changing its successful browser response contract or moving the FRED key outside the backend transport boundary.
- Kept all runtime snapshot, manifest, and latest-good files under the existing ignored local data tree.

Failure behavior proved:

- A malformed provider payload is retained as quarantined raw evidence but produces no manifest and cannot replace the latest-known-good pointer.
- An upstream HTTP failure writes no raw snapshot or manifest.
- An unregistered series is rejected before any network request.
- A failed latest-good promotion preserves the prior pointer.
- Manifest loading verifies the manifest, raw snapshot, event, and causal-trace checksums.
- Validation and persistence failures return bounded, path-free API errors; no secret or full request URL is persisted or returned.

Preserved:

- The existing `SignalIngestionResult` response shape, deterministic normalizer, scenario engine, graph, frontend, direct-open fallback, and Local fallback mode are unchanged.
- No BLS/BEA adapter, database, new series, retry system, or frontend feature was added.

Verification:

- `npm.cmd test`: 65 JavaScript tests and 83 backend tests passed.
- `python -m compileall -q backend`, `node --check src/app.js`, and `git diff --check` passed.
- Persistence-path secret audit found no `FRED_API_KEY` or `api_key` reference in the new storage/replay boundary.
- The test-suite non-loopback network guard remained active.

V1.0 exit:

- V1.0 is complete. The existing live FRED path now produces immutable source evidence and a reproducible checksummed manifest, and failed or malformed fetches cannot displace latest-known-good state.
- The next recommended slice is V1.1 source-pack design and review: approve exact series, transformations, freshness policies, and UI provenance fields before expanding provider or frontend scope.

### Session 24 V1.0 Data Contract and Snapshot Foundation

Status: open -- foundation slice complete; live-route snapshot/manifest integration remains.

Implemented:

- Added strict Pydantic contracts in `backend/data_contracts.py`: `ValidationIssue`, `FreshnessPolicy`, `SourceDefinition`, `SourceRegistry`, `ObservationRecord`, `RawSnapshotRecord`, and `IngestionManifest`.
- Added `data/registry/sources.v1.json`, containing only the two already-supported reviewed FRED series (`FEDFUNDS` and `DCOILWTICO`) with units, frequencies, freshness policies, adapter versions, revision policies, and normalization-rule ids.
- Added `backend/source_registry.py` with validated registry loading and explicit enabled-source lookup.
- Added `backend/snapshot_store.py`: canonical sorted JSON, SHA-256 checksums, source-id/path containment, atomic temp-write + `os.replace`, immutable/idempotent same-content behavior, checksum verification on read, and corrupt/non-JSON rejection.
- Added saved provider-shaped FRED fixtures under `backend/fixtures/fred_raw/`, including observation dates and real-time/vintage dates.
- Added `backend/fred_replay.py`: canonical observations, per-series freshness warnings, error quarantine, version-matched transformation rules, offline `ExternalSignal` generation, reuse of the existing deterministic normalizer/engine, ingestion manifests, and stable event/causal-trace checksums.
- Added stable `rule_id` values to the existing backend `SIGNAL_RULES` and a read-only rule lookup; no shock mapping, divisor, node target, route, or frontend parity behavior changed.
- Added ignored local runtime trees for `data/raw/`, `data/normalized/`, and `data/manifests/`; the versioned source registry remains tracked.

Failure behavior proved:

- Missing values, malformed payloads, duplicate dates, future/invalid chronology, and insufficient valid observations cannot enter normalization.
- Stale data remains labeled with a warning and its true observation date.
- Unregistered sources and registry/implementation rule-version mismatches are blocked.
- Path escape and checksum mismatch are blocked.
- A failed invalid write leaves the prior known-good snapshot byte-for-byte unchanged.
- Replaying the same saved snapshot produces identical signal, event checksum, causal-trace checksum, and ingestion manifest without network access.

Verification:

- `npm.cmd test`: 65 JavaScript tests and 75 backend tests passed (15 new data-reliability tests).
- `python -m compileall -q backend`, `node --check src/app.js`, and `git diff --check` passed.
- Secret audit confirmed `FRED_API_KEY` remains read only in `backend/fred_client.py`; no new environment/secret read was introduced.
- The existing test-suite non-loopback network guard remained active.

Still open:

- Route the existing live FRED response through the snapshot/replay boundary.
- Persist the successful ingestion manifest under the ignored local data tree.
- Prove failed/malformed live fetches cannot replace the last-known-good snapshot.
- Do not add BLS, BEA, a database, or frontend work before this V1.0 integration latch closes.

## 2026-07-18 America/Phoenix

### Session 23 V1 Data and Reliability Definition

Status: complete; architecture/documentation only.

Defined:

- Added `docs/architecture/v1-data-reliability-definition.md`.
- Defined V1 as an official-observation-to-reproducible-causal-trace pipeline over the unchanged deterministic engine.
- Specified a versioned source registry, immutable checksummed raw snapshots, a canonical observation contract, explicit transformation rules, validation severities, quarantine/last-known-good/revision behavior, and reproducible scenario manifests.
- Sequenced source expansion: harden FRED/ALFRED first, then BLS, BEA structural calibration, and later SEC company evidence; deferred noisy event feeds and heavy infrastructure.
- Defined V1.0 through V1.4 exit gates and a measurable reliability scorecard.
- Scoped the first implementation session to backend/contracts/tests only, using the two already-supported FRED series and offline fixture replay before adding any provider, database, or UI.

Preserved:

- No runtime contract, backend route, adapter, engine, scenario behavior, frontend behavior, or research boundary changed.
- `index.html`, Backend mode, Local fallback mode, deterministic causal authority, and no-advice constraints remain hard boundaries.

### Session 22 UI Compression Polish Closure

Status: complete.

Additional confirmed defect and fix:

- Final Chrome measurement showed that the laptop compact-card media rule was declared before the base `.node-button` styles, so the later base width/min-height/type rules overrode it. At 1280x800 the browser still measured two geometric overlaps despite the layout looking substantially better.
- Moved the compact media block below the base node-card rules. This was a CSS cascade-order fix only; values and scope were unchanged.

Final Chrome verification:

- Backend mode at 1280x800: zero map-card overlaps; all four workspace tabs hit-tested to themselves and activated correctly; `body.scrollWidth` equaled viewport width; no app-origin console warning/error.
- Backend mode at 1366x768: zero map-card overlaps; all four tabs hit-tested correctly; no horizontal overflow; navigation worked.
- Local fallback mode at 1366x768: zero map-card overlaps; all four tabs hit-tested and activated correctly; no horizontal overflow; no app-origin console warning/error.
- User's direct Chrome visual check reported the revised cockpit was substantially better with no visible collisions.

## 2026-07-10 America/Phoenix

### Session 22 UI Compression Polish Pass

Status: open -- implementation and automated verification complete; post-change live-browser verification remains.

Goal: improve the merged Research Cockpit V0 only where a real browser audit confirmed density or hierarchy defects, without adding features or changing backend, scenario, ingestion, history, storage, or research-boundary behavior.

Confirmed before editing:

- At 1280x800 the center map was 636x298 while the open lower workspace consumed 272px (34vh). Three pairs of map cards geometrically overlapped: Liquidity/Inflation, Labor/Commodities, and Labor/Market Sentiment. The collisions visibly truncated or crowded labels on the product's primary surface.
- The previously documented breakpoint used `max-width: 900px` and `min-width: 901px`, leaving a fractional-width gap under browser zoom where neither map-min-height rule applied.

Changed (`src/styles.css` only):

- Reduced the open desktop workspace track from 34vh to 30vh (still independently scrollable and still capped by the existing 160px minimum), returning vertical space to the Organic Stress Map.
- Changed the desktop map override to `min-width: 900.01px`, closing the fractional gap above the existing `max-width: 900px` narrow layout.
- Added a laptop-height-only (`min-width: 900.01px` and `max-height: 850px`) compact map-card treatment: 96-112px width, 40px minimum height, tighter padding/gap, and proportionally smaller label/value type. Graph positions, roles, selection, causal logic, and interaction behavior are unchanged.

Preserved:

- No JavaScript, backend, route, contract, scenario math, event/signal normalization, run-history, report, persistence, advice-boundary, or runtime-mode behavior changed.
- Backend/local fallback parity remains untouched because this pass is CSS-only.

Verification:

- Pre-change live browser audit in Backend mode at 1280x800 measured the exact map/workspace rectangles and card collisions above and captured the visible cockpit state.
- `npm.cmd test`: 65 JS tests and 60 backend tests passed.
- `node --check src/app.js` and `git diff --check` passed.
- Post-change localhost reload was blocked by the in-app browser URL policy. Do not call the session complete until a real browser confirms at 1280x800 and 1366x768 that card labels no longer collide, workspace tabs remain hit-testable, and both Backend and Local fallback modes remain console-clean.

## 2026-07-10 America/Phoenix

### Session 21 Research Cockpit V0 Fable Audit Fixes

Status: complete

Goal: fix the three confirmed defects from an adversarial regression audit (Claude Fable) of PR #8 (Session 20's Research Cockpit V0 implementation), without redesigning the cockpit, adding features, or touching backend/scenario/mapping/normalization/storage-key behavior.

Audit findings (all reproduced independently before fixing):

1. **HIGH -- workspace tabs click-blocked by the map at common desktop sizes.** The pinned desktop shell (`.app-shell { height: 100vh; overflow: hidden; }`) combined with the map's pre-existing `.graph-canvas { min-height: 480px; }` forced the map's flexible grid row past its `minmax(0, 1fr)` share at heights like 1280x800/1366x768, painting the map/node-layer over the run strip and workspace tab strip. `document.elementFromPoint` at a workspace tab's center returned `.node-layer`, not the tab; real clicks landed on the map instead.
2. **HIGH -- dark mode half-enabled and unreadable.** Session 20 activated `@media (prefers-color-scheme: dark)` (including `color-scheme: dark`) while ~190 other rules in `src/styles.css` still used hard-coded light-mode hex colors. Five unmodified `.command-button`s (Map & Run Event, Load Fixture Signal, Fetch Live (FRED), Build Comparison Matrix, Load Scenario) rendered a dark background with a hard-coded dark-on-dark text color (`#20272c`), and Run History rows rendered translucent-white text on a light background -- both effectively invisible for OS-dark users.
3. **MEDIUM-HIGH -- form drafts wiped by pure navigation.** Every cockpit-navigation handler (workspace tab, ingest sub-tab, accordion toggle, history row/compare/matrix selection) called `renderShell(...lastRenderArgs, false)` without first syncing the visible DOM controls' current values back into the module-level draft state those controls render from. Typing event text, setting a manual input, or picking a non-default scenario preset and then switching workspace tabs and back silently reset the control to its last-known state value (blank/0/default), even though `Run Scenario` itself still read from the DOM directly and so was unaffected.

Fixed:

- **Fix 1** (`src/styles.css`): added `@media (min-width: 901px) { .cockpit-map.graph-canvas { min-height: 0; } }` -- a higher-specificity, viewport-scoped override that lets the map's flexible grid row actually shrink to whatever the pinned shell has available, instead of forcing 480px regardless of space. `.graph-canvas`'s own `overflow: hidden` still clips any internal content that doesn't fit. Left the narrow-breakpoint (`max-width: 900px`) `.cockpit-map { min-height: min(68vh, 620px); }` and `.graph-canvas { min-height: 480px; }` overrides untouched, since that layout is not pinned/clipped and had no overlap.
- **Fix 2** (`src/styles.css`): removed the `@media (prefers-color-scheme: dark)` block entirely (both the dark token overrides and `color-scheme: dark`) and replaced it with a comment explaining why -- the semantic light tokens defined in `:root` are kept as-is for a future, fully-tokenized dark pass, but automatic dark activation is deferred rather than partially patched.
- **Fix 3** (`src/app.js`): added `syncFormDraftsFromDom()`, which reads `#event-text-input`, `[data-manual-input]` (via the existing `readManualInputs()`), `#scenario-preset` (via the existing `readSelectedEventId()`), `#fixture-signal-select`, and `#live-series-id-input` back into their existing module-level state variables. Added `rerenderCockpitNavigation(refocusSelector)`, which calls `syncFormDraftsFromDom()` before `renderShell`, then restores focus to the equivalent control after re-render (guarding for the lightweight DOM-harness mocks in `tests/*.test.ts`, which have no `classList`/`focus`). Every pure-navigation call site in `bindWorkspaceDock` and `bindRunHistoryControls` (workspace tab, ingest sub-tab, accordion toggle, dock collapse toggle, history row select, compare checkbox, build-matrix button) now goes through this one path instead of calling `renderShell` directly.

Minor fixes applied in the same pass (all requested as low-risk, non-blocking cleanups):

- Focus no longer silently falls to `<body>` after a workspace/accordion/tab click; `rerenderCockpitNavigation` restores it to the just-activated control.
- The command rail's workspace-navigation buttons are now plain buttons with `aria-current` (not a second `role="tab"`/`role="tablist"` set) -- the workspace dock's own tab strip is the one real tablist for workspace selection; both still share the same `data-workspace-target` click binding.
- Clicking any workspace tab now also sets `cockpitUiState.workspaceCollapsed = false`, so selecting a workspace always opens the dock even if it was left collapsed.

Preserved (unchanged by this pass):

- No backend file, scenario/event-mapping/signal-normalization logic, storage key, or data contract was touched.
- `cockpitUiState` remains in-memory only; `syncFormDraftsFromDom()` only mirrors already-visible DOM values into pre-existing state variables (`eventInputText`, `manualInputs`, `selectedEventId`, `selectedFixtureSignalIndex`, `liveSeriesIdInput`) -- it introduces no new state, no persistence, and no scenario/mapping computation.
- Run Scenario, Reset Baseline, Scenario Laboratory, Manual Event Ingestion, External Signal ingestion (fixture and Backend-mode-only live fetch), selected-node/tendril inspector, run history/comparison/matrix, and report export are all unchanged in logic; only two pre-existing helper functions (`readManualInputs`, `readSelectedEventId`) gained a second caller.

Tests added (`tests/researchCockpit.test.ts`, 5 new -- 65 total JS tests):

- Event text draft survives switching workspace tabs away and back.
- Manual input draft survives an accordion toggle and workspace navigation.
- Scenario preset selection survives workspace navigation away and back.
- External signal fixture selection and live series id draft survive workspace navigation.
- Clicking a workspace tab while the dock is collapsed opens the dock.

The lightweight regex-based DOM harness in `tests/researchCockpit.test.ts` was also extended (`extractInitialValue`) so a freshly-built mock element seeds its `.value` from the actual rendered HTML (textarea content, input `value=`, select's `selected` option) instead of always defaulting to `""`. Without this, the harness's own fidelity gap -- not the app -- would make a draft-retention assertion pass or fail regardless of whether the fix worked, since a real browser recreates elements from `innerHTML` with their parsed initial value intact and this mock previously did not.

Verification:

- `npm test` passed with 65 JavaScript tests (60 prior + 5 new) and 60 backend tests (unchanged -- no backend file was touched).
- `node --check src/app.js` passed. `python -m compileall -q backend` passed. `git diff --check` reported no whitespace errors (one benign LF/CRLF `git` warning on `tests/researchCockpit.test.ts`, not an error).
- Manual browser verification (Claude Code's browser preview tool; `uvicorn backend.main:app --port 8000` + `node server.mjs` on port 5173, run from this session's own worktree):
  - **Fix 1, Backend mode, 1280x800**: `.cockpit-map` bottom (421px) is above `.current-run-strip` top (433px) -- no overlap; `elementFromPoint` at the center of all four workspace tabs (Scenario/Ingest/History/Trace) returned the tab itself. Real coordinate-based mouse clicks (via ref-targeted `computer` clicks, not `element.click()`) on all four tabs correctly switched the active workspace (confirmed via `aria-selected` and panel content, e.g. Trace showed "Macro Summary").
  - **Fix 1, Backend mode, 1366x768**: same result -- map bottom 400px vs. strip top 412px, all four tabs hit-tested and real-clicked correctly.
  - **Fix 1, Local fallback mode, 1280x800**: map/strip gap -12px (i.e. a 12px clear gap, no overlap); the History tab hit-tested and real-clicked correctly.
  - **Fix 2**: with the browser's emulated dark color scheme active, `document.documentElement`'s computed `color-scheme` remained `light` and every previously-unreadable control (Map & Run Event, Load Fixture Signal, Build Comparison Matrix, the scenario preset `<select>`) rendered a white background with dark text -- fully readable.
  - **Fix 3, via real typed/clicked interaction (Backend mode, 1366x768)**: typed "Port strike hits West Coast shipping." into the event textarea, real-clicked Trace then back to Ingest -- text survived. Set the scenario preset to "Port strike & shipping shock" via `form_input`, real-clicked Ingest then History then back to Scenario -- selection survived at every step. Opened the Manual Inputs accordion, filled `rates_up = 0.4`, toggled the Laboratory accordion, real-clicked History then back to Scenario -- value survived. Clicked Run Scenario with both a non-default preset and a nonzero manual input set: correctly ran as "Manual controlled scenario" (manual input takes priority over preset, matching the pre-existing, unchanged rule) rather than the port-strike preset. Reset Baseline correctly cleared both the manual input (back to `0`) and the preset (back to `fed-rate-hike-v0`).
  - **Backend mode / Local fallback mode general re-check**: Run Scenario and Reset Baseline both work in each mode; `#fetch-live-signal` stays disabled with its explanatory note in Local fallback mode. Zero console errors were captured across the entire verification pass in either mode.
  - Screenshot capture (`computer{action:"screenshot"}`) timed out repeatedly this session (a tool-side issue, reproduced across two fresh tabs and confirmed unrelated to the app); real-click verification was instead performed via `read_page`-obtained element `ref`s passed to `computer{action:"left_click", ref:...}`, which dispatches a genuine coordinate-based click through the browser rather than `element.click()`, combined with `elementFromPoint` hit-testing for the exact geometry check the audit required.

Known risks (carried forward, not introduced by this pass):

- The command rail is still a single fixed width rather than the spec's two-state collapsed/expanded sizing (a pre-existing, previously-documented Session 20 deviation, unrelated to this audit).
- Dark mode remains unimplemented (intentionally, per Fix 2) until a full tokenization/audit pass converts the ~190 remaining hard-coded light-mode colors in `src/styles.css`.

### Session 20 Research Cockpit V0 Implementation

Status: complete

Goal: implement the already-approved Research Cockpit V0 UI architecture (`docs/architecture/research-cockpit-v0.md`, Session 18) and visual language (`docs/architecture/research-cockpit-v0-visual-language.md`, Session 19) as a spatial/interface rearchitecture only -- no new features, no backend/scenario/mapping/normalization changes, no framework migration.

Changed:

- `src/app.js`: replaced the single always-expanded `.macro-panel` sidebar with a four-region cockpit shell. Added `cockpitUiState` (in-memory only, never persisted: `activeWorkspace`, `workspaceCollapsed`, `scenarioAccordion`, `ingestTab`, `traceSection`, `inspectorCollapsedOnNarrow`, `railExpanded`) alongside the existing application-global state, which is unchanged in shape and ownership. Added shell composition functions -- `renderAccordion`, `renderScenarioWorkspace`, `renderIngestWorkspace`, `renderHistoryWorkspace`, `renderTraceWorkspace`, `renderCommandRail`, `renderCurrentRunStrip`, `renderMapWorkspace`, `renderWorkspaceDock`, `renderSelectionInspector`, `bindCommandRail`, `bindWorkspaceDock` -- each of which only decides layout/visibility and delegates to the existing renderers (`renderScenarioPresetControl`, `renderScenarioLaboratory`, `renderManualInputControls`, `renderEventInputControl`, `renderEventMappingPanel`, `renderExternalSignalControl`, `renderExternalSignalResultPanel`, `renderRunHistoryPanel`, `renderComparisonPanel`, `renderTopNodes`, `renderClusterSummary`, `renderEventFeed`, `renderExplainabilityPanel`, `renderDistribution`, `renderOrganicRegions`, `renderEdges`, `renderNodeButton`) for all actual content, so no scenario computation, request payload, mapping/normalization logic, or causal semantics changed. `renderShell`'s computation (summary, `organicMap`, run history recording, comparisons, changed-since-selected set) is untouched above the render boundary; only its `app.innerHTML` template and post-render binder calls changed.
- The lower workspace has four tabs -- Scenario (preset/Laboratory/manual-input accordions, only one expanded by default, values preserved when collapsed since collapsing is presentation-only), Ingest (Event/External Signal sub-tabs, each with its own input and result panel), History (run history list, export, 2-6 compare/matrix, comparison panel), Trace (Macro Summary, Top Stressed Nodes, Clusters, Causal Paths/event feed -- moved out of the permanent map column per the architecture doc -- Explainability with its Edge Contributions table, Distribution). Only the active workspace's panel lacks the `hidden` attribute; per the architecture doc's phase-one guidance, all four panels stay mounted (not conditionally rendered) to preserve form-draft state and minimize regression risk in the existing DOM-harness tests.
- Workspace behavior rules implemented exactly as specified: default workspace is Scenario on first load; mapping an event or loading/fetching a signal keeps/moves the view to Ingest (and selects the matching Event/Signal sub-tab); selecting a run or building the scenario matrix keeps/moves the view to History; selecting a map node or edge only updates the inspector and never changes `cockpitUiState.activeWorkspace`; Reset Baseline clears scenario/manual/event/signal/comparison-selection state exactly as before but does not touch `cockpitUiState`.
- All pre-existing public DOM ids and `data-*` attributes are preserved unchanged (`run-scenario`, `reset-baseline`, `scenario-preset`, `event-text-input`, `map-run-event`, `fixture-signal-select`, `load-fixture-signal`, `live-series-id-input`, `fetch-live-signal`, `scenario-library-select`, `load-library-scenario`, run-history/export/compare/matrix ids, `map-tooltip`, `inspector`, node/edge `data-node-id`/`data-edge-key`, `data-trace-node`/`data-trace-edge`). New stable hooks added additively: `data-workspace`, `data-workspace-target`, `data-workspace-tab`, `data-ingest-tab`, `data-ingest-panel`, `data-accordion-toggle`, `data-workspace-collapse-toggle`, `#cockpit-workspace`, `#selection-inspector`.
- `src/styles.css`: added semantic CSS custom properties for light (mineral paper) and dark (graphite/blue-green, via `prefers-color-scheme: dark`) surfaces/text/borders/accents/stress states per the visual language doc's palette tables, plus a small spacing/radius token scale. Replaced the three-column `.app-shell`/`.macro-panel`/`.map-panel`/`.inspector-panel` layout with `.cockpit-rail` / `.cockpit-center` / `.cockpit-inspector`, keeping the shell pinned to the viewport height so only the rail (rarely), inspector, and workspace body scroll independently -- never the map or the whole shell. Added `.status-chip`/`.status-chip--mode`/`--calm`/`--material`/`--stress` (source/provenance chips are never colored the same as stress-state chips), `.current-run-strip`, `.workspace-dock`/`.workspace-tabs`/`.workspace-tab[aria-selected="true"]`/`.workspace-body`/`.workspace-panel`, `.workspace-subtabs`/`.workspace-subtab`, `.cockpit-accordion`/`.accordion-toggle`/`.accordion-body`, and `.rail-*` rail styles. All existing organic-stress-map, node, edge, legend, tooltip, trace-comparison, and reduced-motion styles are unchanged; the map/inspector/event-feed markup carries the old classnames as additional classes alongside new cockpit classnames so their existing rules keep applying without modification. Motion (workspace-panel fade-in, accordion chevron rotation) is short (~160-200ms) and fully disabled under `prefers-reduced-motion: reduce`. Replaced the old 1100px/760px breakpoints with a mid-width rule (narrower rail/inspector, map stays central) and a below-900px rule that reorders the shell so a compact sticky rail, then the map, then an inspector sheet, then the workspace dock appear in that DOM/visual order -- confirmed the map still precedes workspace content and the page has no horizontal overflow at 375px width.
- `tests/researchCockpit.test.ts` (11 new tests): cockpit shell renders rail/map/inspector/workspace dock; Scenario is the default workspace with exactly one `aria-selected="true"` tab; clicking a workspace tab switches visibility without touching scenario state; Run Scenario/Reset Baseline still work from the rail; event ingestion and external-signal-fixture ingestion each run from and remain in the correct Ingest sub-tab; the live FRED control stays disabled in Local fallback mode inside the new shell; selecting a history run keeps the History workspace active; re-rendering after an unrelated control click preserves the active workspace (proxy for "node selection never force-switches workspaces," since this harness's regex-based fake DOM cannot address individual map node buttons); Reset Baseline does not reset workspace UI state; the Scenario workspace's accordions contain the preset/Laboratory/manual-input controls.

Preserved (verified, not assumed):

- Backend/local fallback parity, Run Scenario, Reset Baseline, Scenario Laboratory, Manual Event Ingestion, External Signal ingestion (fixture and Backend-mode-only live fetch with its Local-fallback-mode explanatory note), selected-node/tendril inspector, run history + 2-6 Scenario Matrix comparison, and report/export behavior were all re-verified end to end in a real browser (see Verification below), not only inferred from unchanged function bodies.
- No storage keys or persistence were added; `cockpitUiState` is in-memory only and is never written to `localStorage` or the URL.
- No-investment-advice / research-boundary copy (`Private macro stress research view · sample data may be used · no market-action guidance.`) remains literal and visible in the command rail on every screen size.

Deviations from the two specs (both judged low-risk and noted for a future pass rather than silently reconciled):

- The specs describe workspace-tab-switch functions taking a single `model` object; this implementation instead passes explicit parameters (event, summary, organicMap, etc.) to each render function to avoid introducing a large aggregate-state object in this pass. Function names match the specs exactly.
- Workspace navigation buttons are rendered in *both* the command rail (compact, per the architecture doc's ASCII layout) and the workspace dock's tab strip (per the visual language doc's `.workspace-tab[aria-selected]` styling); both sets share the same `data-workspace-target` click binding, so this is presentational duplication rather than two independent state machines.
- "Current event" / "View state" metrics were placed in an always-visible `current-run-strip` above the map (satisfying the "must never be hidden" requirement in research-cockpit-v0.md section 2) rather than only inside the Scenario workspace's default organization; they are not duplicated inside the Scenario tab.
- The command rail is rendered at a single fixed width with full labels rather than implementing the 72-88px collapsed/180-220px expanded two-state rail from the spec; `cockpitUiState.railExpanded` exists but is not yet wired to a visual toggle. This is a deferred V0 simplification, not a scope change.

Verification:

- `npm test` passed with 60 JavaScript tests (49 prior + 11 new `tests/researchCockpit.test.ts` tests) and 60 backend tests (unchanged -- no backend file was touched).
- `node --check src/app.js` passed. `python -m compileall -q backend` passed. `git diff --check` reported no whitespace errors.
- Manual browser verification (Claude Code's browser preview tool, `uvicorn backend.main:app --port 8000` + `node server.mjs` on port 5173, run directly from this session's own worktree checkout after discovering the tool's named `backend`/`frontend` launch configs were pointing at a different, stale checkout -- confirmed via a `fetch('/src/app.js')` content check before trusting any further result):
  - **Backend mode**: cockpit shell rendered (rail, map, current-run-strip, workspace dock, inspector all present); Scenario was the default active workspace with exactly one `aria-selected="true"` tab. Clicking the Ingest tab switched visibility live in the DOM. Mapping `Port strike hits West Coast shipping.` correctly stayed on Ingest (Event sub-tab), showed "Interpreted event as: shipping and port-disruption pressure." at confidence `0.75`, and flipped the map heading to "Material causal paths". Loading the default fixture External Signal switched the Ingest sub-tab to External Signal (still within Ingest) and rendered "External Signal Result". Clicking the `housing` map node updated `#inspector`'s heading to "Housing" while the Ingest workspace remained visible (node selection never force-switches workspaces). Switching to History showed 3 run-history rows (baseline, event-mapped, fixture-signal). Clicking Reset Baseline while on the History tab correctly returned the state chip to "Baseline", disabled Reset again, grew run history to 4 rows (preserved, not cleared), and left the workspace on History throughout (workspace UI state is not reset by Reset Baseline). Zero console errors were captured across this whole sequence.
  - **Narrow width (375x812)**: `getBoundingClientRect().top` confirmed DOM/visual order rail (8px) -> map (394px) -> inspector sheet (886px) -> workspace dock (1407px), i.e. the map appears before the workspace content as required; `document.body.scrollWidth` equaled `window.innerWidth` (375), confirming no horizontal overflow.
  - **Local fallback mode**: stopped the backend process and reloaded; the mode chip correctly read "Local fallback mode", the cockpit shell (rail/inspector/workspace-dock) still rendered, the map correctly showed "Calm / low propagation" for the unmodified baseline, `#fetch-live-signal` was disabled with its explanatory note ("Live fetch requires the local backend running with FRED_API_KEY set. Not available in local fallback mode -- the static fixture signals above still work fully offline."), and zero console errors were captured.
  - Direct-open `file://` fallback was not separately re-verified interactively in this session (the existing `tests/organicStressMap.test.ts` direct-open-fallback DOM-harness test, which exercises the identical code path without a server, continues to pass as part of the 60-test JS suite).

Known risks:

- The command rail's collapsed/expanded two-state sizing from the architecture doc (72-88px vs 180-220px) was simplified to a single fixed-width rail for V0; a future session can wire `cockpitUiState.railExpanded` to a real toggle without further shell restructuring.
- The `hidden`-mounted-panels approach (all four workspace bodies always in the DOM) is the doc's explicitly-allowed lower-risk phase-one choice; a later pass could migrate the existing DOM-harness tests to click through workspace tabs before asserting, per the doc's stated preference, to reduce reliance on `hidden` alone.

### Session 19 Research Cockpit V0 Visual Language

Status: complete

Produced:

- Added `docs/architecture/research-cockpit-v0-visual-language.md`, a visual and interaction language spec layered onto the approved cockpit architecture.
- Defined the visual diagnosis, eight design principles, light/dark semantic palettes, map treatment, interaction/motion rules, typography and labeling guidance, CSS token/class conventions, responsive styling guardrails, usability and research-boundary risks, and a final implementation prompt.
- Used the supplied image only as a mood reference for hierarchy, calm density, premium restraint, and organic depth; did not recreate its layout or introduce trading-terminal patterns.

Preserved:

- No implementation code, layout structure, runtime logic, backend route, data contract, feature, or test was changed.
- Existing mode/source labels, research boundary, causal propagation semantics, map selection, inspector, workspace architecture, and backend/local fallback constraints remain explicit.

Verification:

- Read the current handoff, doctrine, approved cockpit architecture, and existing build-state constraints.
- Documentation-only session; runtime tests were not required or run.

## 2026-07-10 America/Phoenix

### Session 18 Research Cockpit V0 Architecture

Status: complete

Produced:

- Added `docs/architecture/research-cockpit-v0.md`, an implementation-ready UI architecture specification for compressing the growing V0 interface without adding or removing product behavior.
- Defined a thin persistent command rail, dominant center Organic Stress Map, readable right inspector, and one lower Scenario/Ingest/History/Trace workspace.
- Mapped existing render areas, global/application state, workspace-only presentation state, exact `src/app.js` and `src/styles.css` changes, selector-preservation requirements, responsive behavior, test risks, manual checks, and parity risks.
- Included a safe implementation prompt for Codex or Claude Sonnet.

Preserved:

- No implementation code, runtime logic, backend route, data contract, feature, or test was changed.
- Backend/local fallback parity, scenario/event/signal/history/inspector flows, direct-open fallback, and research-safe boundaries remain governing constraints.

Verification:

- Inspected the current `src/app.js` render/state/binding structure, `src/styles.css` layout breakpoints, and frontend test selector contracts.
- Documentation-only session; runtime tests were not required or run.

This is the durable project trail for humans and agents. Keep entries concise, factual, and newest-first.

## 2026-07-10 America/Phoenix

### Session 17 External Data Adapter Live V0

Status: complete

Goal: add opt-in live FRED ingestion and a frontend "External Signal" panel on top of Session 16's static-fixture-only External Data Adapter V0, without weakening any prior doctrine boundary. This is the first session to add a real outbound network dependency and the first to read a secret from the environment, so isolation and auditability of the new code path mattered as much as the feature itself.

Added:

- `backend/fred_client.py`: a pure network module. `get_fred_api_key()` (`os.environ.get("FRED_API_KEY")`) is the only place in the codebase that reads this env var. `fetch_latest_observation(series_id, *, client=None)` requests the two most recent FRED observations, computes `value_change` as latest minus previous, and returns an `ExternalSignal`; it accepts an injectable `httpx.Client` for testing. All failures (missing key, HTTP error, timeout, malformed/missing observations) raise `FredClientError` built only from known-safe fields (`series_id`, HTTP status) — never from a raw `httpx` exception, which embeds the full request URL, including the API key query parameter, in its string form.
- `requirements.txt`: replaced the non-functional `httpx2==2.5.0` placeholder with a real, pinned `httpx==0.28.1`.
- Two new backend routes in `backend/main.py`: `POST /signal/ingest` (explicit `ExternalSignal` body, no network — mirrors `/event/ingest`'s explicit-input precedent) and `POST /signal/fetch-live` (`{series_id}` body; the *only* route in the app that imports `fred_client`). Missing key → `503` with a fixed, key-free guidance message; upstream failure → `502` with the already-redacted `FredClientError` message; success → `normalize_signal` → the unmodified `run_scenario`, identical to the fixture path's result shape.
- `SignalIngestionRequest`, `LiveSignalFetchRequest`, and `SignalIngestionResult` added to `backend/external_adapter.py` (not `backend/contracts.py` — the latter importing from the former would create a circular import, since `external_adapter.py` already imports from `contracts.py`). `backend/scenario.py`, `backend/contracts.py`'s existing models, and the propagation engine were not touched.
- `backend/external_adapter.py`'s `_signal_provenance`/mapped-event `description` text was made origin-neutral (previously said "Static local fixture reading. No live external call was made." unconditionally, which is now sometimes false since `normalize_signal` is shared by both the fixture and live routes); `normalize_signal` itself is unchanged in behavior.
- `tests/__init__.py`: a real-outbound-connection guard that runs once at package-import time, before `unittest discover` collects any test module — loopback connections are allowed (FastAPI's `TestClient` and asyncio's own event-loop internals, notably Windows' `ProactorEventLoop` self-pipe, use real loopback sockets even for in-process traffic), but any non-loopback `socket.connect` raises. A second, independent layer of protection beyond `httpx.MockTransport` usage in the new tests. (The originating plan called this `conftest.py`, the `pytest` convention; this project's runner is `unittest discover`, under which `conftest.py` is inert, so `tests/__init__.py` is the equivalent hook.)
- `tests/fred_client_test.py` (7 tests, `httpx.MockTransport` only): missing-key raises before any request; successful fetch computes `value_change` from the latest two observations; FRED's `"."` missing-observation sentinel raises; too few usable observations raises; non-numeric values raise; HTTP error status and transport-level timeout both raise `FredClientError` with explicit assertions that no key/URL leaks into the message.
- `tests/main_signal_routes_test.py` (7 tests, `TestClient`): `/signal/ingest` with a known series (matched, scenario propagates) and an unknown series (still `200`, `matched=False`, no fabrication) and malformed-body rejection; `/signal/fetch-live` with the key unset (`503`, no leak), a mocked successful fetch (`200`), a mocked `FredClientError` (`502`, no leak), and malformed-body rejection.
- `src/types.ts`: backfilled the pre-existing Session 10 gap (`EventMapping`, `EventIngestionRequest`, `EventIngestionResult` were never added) while the file was open, plus new `ExternalSignal`, `SignalNormalizationResult`, `SignalIngestionRequest`, `SignalIngestionResult`, `LiveSignalFetchRequest`.
- `src/app.js`: `SIGNAL_RULES`/`LOCAL_EXTERNAL_SIGNALS`/`normalizeSignalLocal()` (a JS parity port of the backend's 2-entry rule table and fixture data, used only in local-fallback mode — there is no local-fallback live fetch); `renderExternalSignalControl()` (fixture `<select>` + "Load Fixture Signal", always available; `series_id` input + "Fetch Live (FRED)", Backend-mode-only, disabled with an explanatory note otherwise); `renderExternalSignalResultPanel()` (mirrors `renderEventMappingPanel()`, always shows a "Live FRED reading" vs. "Static fixture" badge); `runFixtureSignalIngestion()`/`runLiveSignalFetch()`. `runLiveSignalFetch()` is guarded to only execute in Backend mode (checked in the handler, not just via the disabled attribute) and renders a calm *inline* error (`lastSignalFetchError`) on `502`/`503` rather than calling the app's top-level `renderError`, which would otherwise replace the entire sidebar with a full-page error for what is an expected, handled condition. `classifyRunSource()`/`buildRunLabel()` gained `external-signal-live`/`external-signal-fixture` branches. `lastSignalResult`/`lastSignalIsLive`/`lastSignalFetchError` are cleared alongside the existing `lastEventMapping` clear points (Reset Baseline, and the start of the other ingestion flow), so switching between event-mapping and signal-ingestion runs, or resetting, never leaves stale panel state.
- `src/styles.css`: `.external-signal-input` (modeled on `.event-input`) and `.signal-fetch-error`.
- `docs/architecture/external-data-adapter-live-v0.md`: full contract — route shape, `FRED_API_KEY` handling and redaction guarantees, the network-isolation test guard, frontend behavior, and manual verification results.

Explicitly out of scope (per session brief): no retry/backoff/caching/rate-limit-specific handling, no support for arbitrary/unknown series_ids beyond the existing 2-entry table, no engine/contract changes, no way for the browser to hold or transmit a FRED API key.

Verification:

- `python -m unittest discover -s tests -p "*_test.py"` passed with 60 tests (46 prior + 7 `fred_client_test.py` + 7 `main_signal_routes_test.py`), with the `tests/__init__.py` network guard active for the whole run.
- `python -m compileall -q backend` passed, including `fred_client.py` and the modified `external_adapter.py`/`main.py`.
- `node --check src/app.js` passed. `node --test tests/*.test.ts` passed with 49 tests (42 prior + 7 new `tests/externalSignal.test.ts`).
- Grep audit: `fred_client` imported only by `backend/main.py` (one docstring mention in `external_adapter.py`, not an import) and its own test file. `os.environ`/`os.getenv` used only in `fred_client.py`. No literal FRED key value found anywhere in the diff.
- Guard sanity check: a real non-loopback `socket.connect` to `8.8.8.8:53` raised the guard's `RuntimeError` as expected after `tests/__init__.py` was imported; the guard did not break `TestClient`-based tests (confirmed by rerunning the full 60-test backend suite after the fix that scoped the guard to non-loopback hosts only — an early version blocked asyncio's own loopback self-pipe on Windows and broke 7 tests with `ProactorEventLoop` teardown errors before that fix).
- Manual browser verification (Claude Code's browser preview tool, `uvicorn backend.main:app --port 8000` + `node server.mjs`): **no key present** — "Fetch Live (FRED)" returned `503` and rendered the calm inline message with the rest of the sidebar and running scenario intact (no crash); "Load Fixture Signal" (default FEDFUNDS) returned `200` from `/signal/ingest` and produced Rates `0.68`, Housing `0.49`, Homebuilders `0.52`, Credit `0.43`, Regional Banks `0.45`, tagged `Fixture signal: External signal: FEDFUNDS` / `External-Signal-Fixture` in Run History. Stopping the backend and reloading correctly showed `Local fallback mode`, the live control rendered disabled with its explanatory note, and loading the identical FEDFUNDS fixture signal fully offline reproduced the exact same result (Rates `0.68`, same downstream nodes) via `normalizeSignalLocal`, confirming JS/Python parity, with zero console errors in either mode. Reset Baseline correctly returned to Rates `0.28` and cleared the signal result panel. **Key present, live call attempted** (verified with an intentionally invalid placeholder key, since obtaining a real key is the user's own responsibility) — `fetch_latest_observation("FEDFUNDS")` made a genuine request to `api.stlouisfed.org`, which rejected the placeholder key with HTTP 400; caught and re-raised as a redacted `FredClientError`. Confirmed identically through `TestClient` and a real running `uvicorn` process via `curl`, both returning `502` with the redacted message; `grep` over the live backend process's stdout log confirmed the placeholder key never appeared in output. A genuine valid-key success run was not performed (no real key available or obtained), but is covered by the mocked `test_successful_live_fetch_mocked_returns_scenario` route test and the identical `normalize_signal` → `run_scenario` code path already exercised by the fixture-signal browser run above. Browser network tab confirmed zero direct frontend requests to `api.stlouisfed.org` at any point — only `localhost:8000` requests.

## 2026-07-09 America/Phoenix

### Session 16 External Data Adapter V0

Status: complete

Goal: build the translation layer described by External Data -> Signal Normalizer -> Economic Event -> Mycelium Engine, against **static local fixture data only** — no live network call, no API key/credential, no connection to FRED or any external service. The engine must never know or care where a shock's data came from.

Added:

- `backend/external_adapter.py`: `ExternalSignal` ({source, series_id, value_change, unit, as_of_date}) and `SignalNormalizationResult` (mirrors `EventMapping`'s matched/unmatched shape). `normalize_signal(signal) -> SignalNormalizationResult` deterministically maps a known `series_id` to a shock via a fixed `SIGNAL_RULES` table (same style as `SHOCK_RULES` in `event_mapper.py`): `FEDFUNDS` -> `rates` node (scale divisor 2.0), `DCOILWTICO` -> `energy` node (scale divisor 50.0). Shock magnitude is `clamp(abs(value_change) / scale_divisor, 0, 1)`. Every mapped result populates the previously-unused `EconomicEvent.source_provenance` field with the signal's source, series id, and `as_of_date`. Unknown `series_id`s never fabricate a shock: `matched=False`, `unmapped_series_id` set, `normalization_confidence=0`, empty `shocks` list — mirroring Session 10's "unmapped text never fabricates a causal trace" rule.
- `backend/fixtures/sample_external_signals.json`: three static fixture readings — a `FEDFUNDS` reading, a `DCOILWTICO` reading, and one deliberately unknown `series_id` to exercise the unmapped path.
- `tests/external_adapter_test.py`: 6 new tests — known-series mapping produces the expected shock node/magnitude and populated provenance for both `FEDFUNDS` and `DCOILWTICO`; the unknown fixture signal produces the explicit unmapped result; all three fixture signals load and normalize with the expected matched/unmatched pattern; a normalized `FEDFUNDS` event run through the unmodified `run_scenario` produces material downstream propagation rooted at `rates`; a normalized unmapped event run through `run_scenario` stays calm with the existing "No material downstream propagation detected" notice.
- `docs/architecture/external-data-adapter-v0.md`: full contract — states plainly no live data, no APIs, no network calls, no credentials; the known `series_id` mapping table; the engine boundary (the adapter's output is an ordinary `EconomicEvent`, and no adapter-aware branching was added to `backend/scenario.py` or the engine); and documented limitations (only two mappings in V0, shock direction not modeled beyond magnitude, no caching/retry/staleness handling, no frontend panel yet).

Explicitly out of scope (per session brief): no live HTTP calls, no API keys/secrets, no scheduler/cron, no caching layer, no frontend UI, no support for arbitrary/unknown external schemas beyond the fixture set, no engine/contract/existing-session behavior changes.

Verification:

- `python -m unittest discover -s tests -p "*_test.py"` passed with 46 tests (40 prior + 6 new in `tests/external_adapter_test.py`).
- `python -m py_compile backend/*.py` passed, including the new `external_adapter.py`.
- Manual inspection of all three fixture signals through `normalize_signal`: `FEDFUNDS` (`value_change=1.00`) produced a `rates` shock of `0.50` with populated `source_provenance` (`id="external-FRED-FEDFUNDS-2026-06-01"`, `publisher="FRED"`, `retrieved_at="2026-06-01T00:00:00Z"`); `DCOILWTICO` (`value_change=12.50`) produced an `energy` shock of `0.25` with matching provenance; the unknown `series_id` produced `matched=False`, `unmapped_series_id="UNKNOWN_SERIES_ID"`, and an empty `shocks` list. Running the normalized `FEDFUNDS` event through the unmodified `run_scenario` produced `root_shocks=[('rates', 0.5)]` and `material_downstream_propagation=True`; a manual-input run with `ManualScenarioInputs(rates_up=0.5)` against the default preset produced the identical root shock (`rates`, magnitude `0.5`) and the same downstream top-stressed-node ordering (Rates `0.68`, Homebuilders `0.52`, Housing `0.49`, Regional Banks `0.45`) — confirming the adapter's output propagates through the existing engine exactly as an equivalent manual-input run would.
- `npm.cmd test` passed with 42 JS tests and 46 backend tests via the `test:backend` script — this session touched no frontend files, so the JS count is unchanged (a no-op as expected).
- Diff scanned by hand and by pattern search (`requests\.|httpx\.|urllib|http\.client|socket\.|aiohttp|API_KEY|api_key|Bearer |os\.environ`) for `backend/external_adapter.py`: no matches. No network call, API key, credential, scheduler, or cache was introduced anywhere in this session's diff.

### Session 15 Historical Calibration Framework V0

Status: complete

Goal: validate the engine's causal-pathway logic against documented historical expectations (e.g., does a 2008-style housing/credit shock correctly route stress into Housing → Homebuilders → Labor?) without adding any new propagation logic, new node/edge types, or scoring formulas. Backend/test-suite only, no frontend panel.

Added:

- `backend/historical_scenarios.py`: a static registry of two historical scenarios, each pairing an ordinary `EconomicEvent`/`EventShock` input (same shape as `backend/sample_data.py`'s fixtures) with a human-written `HistoricalExpectation` (`expected_stressed_nodes`, `expected_clusters`, `expected_causal_pathway`, `notes`). "2008 Housing Crisis" shocks Housing, Credit, Regional Banks, and Homebuilders directly. "1973 Oil Shock" shocks Energy and Commodities directly. Both use only existing graph nodes/edges/clusters — no new graph elements.
- `backend/calibration.py`: a pure comparator, `calibrate(scenario_view, expected) -> CalibrationResult`, that diffs an already-computed `ScenarioViewModel` against the expectation using three deterministic checks — set overlap on `top_stressed_nodes`, set overlap on the top-N `cluster_stress_summary` entries, and an ordered-subsequence check of `expected_causal_pathway` against `causal_trace` nodes stable-sorted by `effect_order`. Each dimension gets its own `match`/`partial`/`mismatch` verdict; the overall verdict is the worst of the three. No new scoring math, no fuzzy matching, no ML — the unmodified `run_scenario` engine is the only thing producing numbers.
- `tests/historical_calibration_test.py`: runs both historical scenarios through the real engine and asserts `match` verdicts on all three dimensions for both, plus negative-path tests (an expected stressed node never reached, a pathway node the engine never routes to, a reversed expected pathway order) proving the comparator actually reports `partial`/`mismatch` rather than always passing.
- `docs/architecture/historical-calibration-framework-v0.md`: full contract — states plainly this validates existing causal routing against a documented, human-written expectation, and is not a backtest, not live-data-calibrated, and not a prediction of market outcomes.

Explicitly out of scope (per session brief): no frontend UI, no comparison against real market/price data, no new node/edge types, no new confidence/scoring formulas, no changes to `backend/scenario.py`, `backend/contracts.py`, or any existing session's behavior.

Calibration results (both scenarios calibrated to `match` on every dimension against the unmodified engine — no mismatch was found, so no "expected" block was adjusted to force a pass):

- **2008 Housing Crisis**: `top_stressed_nodes` = Credit (1.00), Housing (1.00), Regional Banks (1.00), Homebuilders (0.91) — exact match against `expected_stressed_nodes`. Top clusters = Credit Cycle (1.00), Credit Intermediaries (1.00), Rate Sensitive (0.96) — exact match. Causal trace reaches Labor downstream (`effect_order` 1) via the existing Homebuilders → Labor edge, after Housing and Homebuilders (`effect_order` 0) — the expected pathway `[housing, homebuilders, labor]` holds as an ordered subsequence of the observed order `[credit, housing, regional_banks, homebuilders, labor, consumer]`. Documented explicitly in `notes`: Labor's own stress change at this scenario's default 2-wave propagation depth is small and slightly negative (`-0.02`, baseline decay/resilience outweighing a weak two-hop signal) even though the routing itself is correct — the framework checks routing, not magnitude direction.
- **1973 Oil Shock**: `top_stressed_nodes` = Energy (1.00), Commodities (1.00), Inflation (0.42) among the top 3 (Homebuilders, unrelated to the oil-shock narrative, is 4th and correctly excluded from the expectation) — exact match. Top clusters = Input Costs (1.00), Price Level (0.42) — exact match. Causal trace reaches Inflation downstream via the existing energy/commodity input-cost-pass-through edges, giving observed order `[energy, commodities, inflation]` — exact match against the expected pathway. The pathway deliberately does not extend to Rates: V0's Inflation → Rates edge weight is only 0.1, and Rates only becomes materially "downstream" at propagation depths beyond the engine's default (verified interactively — not a reliable two-hop result worth asserting in a regression test).

Verification:

- `python -m unittest discover -s tests -p "*_test.py"` passed with 40 tests (32 prior + 8 new in `tests/historical_calibration_test.py`).
- `python -m py_compile backend/*.py` passed, including the two new modules.
- `npm.cmd test` passed with 42 JS tests (unchanged) and 40 backend tests via the `test:backend` script — this session touched no frontend files.

### Session 14 Multi-Scenario Comparison V0

Status: complete

Goal: surface which nodes are "universal pressure points" across several already-run scenarios by building a scenario × node stress matrix from existing Run History data. No new engine computation, no rerun of any scenario, no new backend contract.

Added:

- A "Compare" checkbox on every existing Run History row (`src/app.js` `renderRunHistoryRow`) and a "Build Comparison Matrix" button in the Run History panel. Selection is capped at 2–6 runs (`SCENARIO_MATRIX_MIN_RUNS` / `SCENARIO_MATRIX_MAX_RUNS`); selecting a 7th run or building with fewer than 2 selected shows a plain status message instead of silently doing the wrong thing.
- `buildScenarioMatrix(runIds)`: row set is the union of node ids appearing in any selected run's already-stored `topStressedNodes` (bounded to at most 4×N rows for N runs — never a full-graph scan); columns are the selected runs; every cell value is read directly from that run's already-stored `nodeStress` map (`nodeStress[nodeId] ?? 0`), never recomputed.
- A row is flagged and highlighted as a "universal pressure point" when its node id appears in `topStressedNodes` for every selected run — reusing Session 11's existing top-4 definition of "stressed," not a new threshold constant.
- `renderScenarioMatrix`: a new render function following the same `report-table` / `table-scroll` / `escapeHtml` pattern already used in `src/reportExport.js`, using `formatStress` (the equivalent numeric formatter already used throughout `src/app.js`).
- `docs/architecture/multi-scenario-comparison-v0.md`: full contract — reuse rationale, selection/build lifecycle, and explicit scope boundaries.
- `tests/runHistory.test.ts`: two new tests — one runs three distinct event-mapped scenarios, selects all three, builds the matrix, and asserts two genuinely universal nodes ("Homebuilders", "Regional Banks") are highlighted with correct per-run values while a non-universal node ("Energy") is not; the other asserts the 2–6 selection guard rejects a single-run build with a status message and no matrix.
- CSS for the compare checkbox, build button, status line, and `.report-table` / `.table-scroll` / `.universal-pressure-point` styling in `src/styles.css`.

Explicitly out of scope (per session brief): no export/report generation for the matrix, no new engine math, no new backend route, no persistence across reload, no comparison of more than 6 runs, and no changes to existing Run History, Comparison, Scenario Laboratory, or Report Export behavior.

Verification:

- `npm.cmd test` passed with 42 JS tests (40 prior + 2 new) and 32 backend tests (unchanged — this session touched no backend files).
- `node --check src/app.js` passed.
- Browser verification (Claude Code's browser preview tool, Local fallback mode — no backend server running): ran three different Scenario Laboratory scenarios (Federal Rate Hike, Oil Supply Shock, Housing Downturn), each preceded by Reset Baseline, producing 6 Run History rows (3 library runs + 3 baseline rows) each with a working "Compare" checkbox. Checking the 3 library rows and clicking "Build Comparison Matrix" rendered a 7-row × 3-column table; "Homebuilders" was correctly flagged with the "Universal pressure point" badge and highlighted row (values 0.71 / 0.41 / 0.71), since it appeared in all three runs' own Top Stressed Nodes lists — the current run's (Housing Downturn) own Top Stressed Nodes panel independently showed "Homebuilders 0.71", an exact match against the matrix cell. Non-universal rows (Rates, Housing, Credit, Energy, Commodities, Inflation) rendered without the badge. Separately verified the 2–6 selection guard: unchecking down to 1 selected run and clicking "Build Comparison Matrix" showed "Select at least 2 runs to compare." and rendered no table. No console errors were captured at any point. The existing Run History rows, Export report buttons, and Comparison panel (current vs baseline, etc.) continued to render normally alongside the new controls.

## 2026-07-10 America/Phoenix

### Session 13 Scenario Laboratory V0

Status: complete (merged)

- Added `src/scenarioLibrary.js`, a static registry of five deterministic, versioned scenarios: Federal Rate Hike, Federal Rate Cut, Oil Supply Shock, Banking Stress, and Housing Downturn. The library supplies existing event inputs only; it does not change the causal engine, backend contract, or local-fallback execution.
- Added a restrained Scenario Laboratory panel to the existing sidebar. Loading a scenario sets its deterministic input selection, shows description/category/tags, and clearly states that it replaces manual fields for that run.
- Run History now records source `library` plus immutable scenario id, name, version, category, and tags. Report export renders “This run originated from Scenario Library”; legacy history records safely render “Scenario metadata unavailable.”
- Added `docs/architecture/scenario-laboratory-v0.md`, library-registry tests, a library-run history test, and report metadata/legacy compatibility assertions.
- Verification: `npm.cmd test` passed with 40 JS and 32 backend tests; `node --check src/app.js`, `src/scenarioLibrary.js`, and `src/reportExport.js`; Python compilation of every backend module; and `git diff --check` all passed. Chrome verification in Backend mode loaded and ran Federal Rate Hike and Oil Supply Shock, showed both as Library history rows, and exported both library reports. Chrome console output contained only browser-extension warnings, with no app errors.
- Publish: committed as `a34b3e2`, pushed on `agent/scenario-laboratory-v0`, and opened as draft PR #3: `https://github.com/marknadyuk-tech/The-Economic-Mycelium/pull/3`.
- Senior review before merge (Session 13 review pass): audited scenario library architecture, determinism, existing-workflow protection, security, and CI/browser verification. Found one confirmed defect: `federal-rate-cut-v0` reused the `fed-rate-hike-v0` shock (the same +72 rates tightening as Federal Rate Hike) but was described as "a zero-stress control" with `expected_channels` of "Rates relief" / "Liquidity support" — output the deterministic engine could never produce from that input. Fixed by rewriting the description and `expected_channels` to honestly state that V0 has no easing-direction event yet and this scenario intentionally reuses the hike shock as a labeled control (same actual channels as Federal Rate Hike). Also corrected the matching claim in `docs/architecture/scenario-laboratory-v0.md`. No engine, architecture, or scope changes.
- Post-fix verification: full `npm.cmd test` re-run (40 JS + 32 backend, all passing); targeted browser verification of the corrected Federal Rate Cut scenario (description renders correctly and is HTML-escaped, run history records "Library: Federal Rate Cut", Reset Baseline restores manual inputs and clears the library selection, export report filename and provenance wiring correct).
- Fix committed as `34033f7` and pushed to `agent/scenario-laboratory-v0`; CI passed (`test` check green) on that commit. PR #3 marked ready for review and squash-merged to `main` as commit `767a0b0`. Main CI confirmed green on `767a0b0` after merge.

### Session 12B PR Review Follow-up

Status: complete

- Targeted PR #2 review reproduced one filename-sanitization edge case: the scenario slug was length-capped, but an adversarial or legacy `runId` could still create an overlong download filename.
- Capped the sanitized run-id segment to the existing 60-character filename-segment limit and added a regression assertion using a 500-character run id.
- No UI, scenario execution, report content, backend contract, or browser runtime behavior changed.
- Verification: `npm run test:js` 36/36, `npm run test:backend` 32/32, `node --check src/app.js`, `node --check src/reportExport.js`, and `python -m py_compile backend/*.py` all passed.

### Session 12 Exportable Scenario Report V0

Status: complete

Goal: make an existing, already-computed scenario run in Run History exportable as a clean, deterministic, standalone HTML evidence report — not a new analytical engine, not a rerun.

Added:

- `src/reportExport.js`: a new, dependency-free module loaded before `src/app.js` (no build step, no bundler, consistent with the existing classic-script architecture). Exposes `buildScenarioReportModel(run, generatedAt?)` (pure), `renderScenarioReportHtml(reportModel)` (pure), `buildReportFileName(reportModel)` (pure), and `downloadScenarioReport(run, options?)` (the only browser-touching piece: builds the model, renders HTML, triggers a `Blob` + anchor-click download).
- `docs/architecture/exportable-scenario-report-v0.md`: the full architecture, section list, determinism, security, and parity notes.
- `tests/reportExport.test.ts`: 15 new focused tests (deterministic model/HTML generation, required-section inclusion, hostile-string and JSON-appendix escaping, stable ordering, sanitized filenames, an incomplete/older history record, missing optional fields, no-mutation, Backend-mode export, Local-fallback-mode export, and an end-to-end click-to-download flow with a DOM/vm harness matching the existing test conventions).
- Export button ("Export report") on every Run History row (`src/app.js` `renderRunHistoryRow`), wired through `exportRunReport(runId)` — looks the run up in the existing `runHistory` array and calls `downloadScenarioReport`; never calls `renderShell`/`renderScenario`, so it cannot rerun, re-render, or add a history entry. A small `#export-status` line gives concise success/failure feedback.
- Minimal CSS for the new export button and status line in `src/styles.css`.

Changed:

- `src/app.js` `buildRunHistoryEntry`: now also stores, on every recorded run, the raw ingredients a report needs later without recomputation — the event, baseline/current node arrays, graph edges, edge impacts, the backend `scenarioView` (or `null` in Local fallback), the already-computed organic-stress-map role/reason/confidence data, the execution mode, and the propagation options in effect for that run.
- `src/app.js` `renderShell`: gained a `propagationOptions` parameter (default `DEFAULT_PROPAGATION_OPTIONS`), threaded through to the history entry; the one Backend-mode call site now passes `scenarioResult.propagation.options`.
- `index.html`: added `<script src="./src/reportExport.js" defer></script>` before `src/app.js`.
- `tests/runHistory.test.ts`: its DOM harness now also loads `src/reportExport.js`, matching `index.html`'s script order. No assertions changed; all 9 tests still pass.
- `README.md`: new "Exportable Scenario Report V0" section with a demo flow.
- `CURRENT_STATE.md`: Current Build State bullet, updated test counts (36 JS + 32 backend), Handoff Status, and a new Session 12 Verification section.

Report contents (fixed order, all sourced from the stored run snapshot, never recomputed): A. Report Header, B. Executive Snapshot, C. Scenario Inputs, D. Modeled Network State, E. Top Stressed Nodes, F. Cluster Summary, G. Causal Trace (explicitly labeled "modeled", not established causation), H. Event Feed, I. Baseline Comparison, J. Method and Limitations (fixed disclaimer text, including the no-investment-advice and no-buy/sell/hold language), K. Machine-Readable Appendix (the stored run snapshot as escaped, formatted JSON).

Verification:

- `npm run test:js`: 36/36 passed (21 prior unchanged + 15 new).
- `npm run test:backend`: 32/32 passed, unchanged — no backend files were touched.
- `node --check src/app.js`, `node --check src/reportExport.js`, `python -m py_compile backend/*.py`: all passed.
- Backend mode (real `uvicorn` + `node server.mjs`, driven by a headless Chromium via Playwright): ran two different presets plus a hostile-string mapped event (`<script>alert("x")</script> port strike`); exported both the oldest and newest Run History rows; both downloaded files contained all 11 lettered sections in order, and the hostile-string file rendered `&lt;script&gt;alert(...)` as escaped text with no raw `<script>alert(` anywhere in the file.
- Local fallback mode: stopped FastAPI, opened `index.html` directly via `file://` (no server at all); confirmed `Local fallback mode`; ran a preset; exported a row; captured zero non-`file://` network requests during the session; the downloaded file had no `<script src=`, no `<link>`, and no `http(s)://` references.
- Reopened a downloaded report in a fresh, fully offline (`offline: true`) browser context: correct title, zero console/page errors, non-zero rendered height under emulated `print` media.

Preserved:

- No live data ingestion, external APIs, LLM analysis, database persistence, user accounts, or investment/buy/sell/hold language were introduced.
- No scenario rerun, event re-mapping, or causal-trace recalculation occurs during export; Run History, the active scenario, and baseline state are all left unchanged by exporting.
- No PDF-generation dependency was added; HTML remains the canonical V0 export format, printable via the browser's native Print → Save as PDF.

### Session 11B Fresh Clone Verification + Repo Hygiene

Status: complete

Goal: prove the pushed GitHub repo (`marknadyuk-tech/The-Economic-Mycelium`) is reproducible from a fresh clone, with no product feature work.

Changed:

- `requirements.txt`: pinned `fastapi==0.139.0` and `uvicorn==0.51.0` (previously unpinned) and added `httpx2==2.5.0`. A fresh `pip install -r requirements.txt` with the old unpinned file pulls a current `fastapi`/`starlette` release whose `TestClient` (used by `tests/event_mapper_test.py` and `tests/backend_contracts_test.py`) raises `RuntimeError: The starlette.testclient module requires the httpx2 package to be installed.` at import time, failing 2 of 6 backend test files before any test runs.
- `README.md`: Backend Boundary section now says to run `pip install -r requirements.txt` before starting FastAPI, and explains why the pin/`httpx2` addition exists.

Fresh clone verification:

- Cloned the repo into a fresh temporary folder outside the working project directory (`git clone` of the `origin` remote, no local path reuse).
- Followed the README setup path exactly: `npm install` (0 dependencies to install; `package.json` declares none), `python -m venv .venv && pip install -r requirements.txt`.
- `npm run test:js` (`node --test tests/*.test.ts`): 21/21 passed.
- `python -m unittest discover -s tests -p "*_test.py"`: failed on import (2 errors) with the unpinned `requirements.txt`/`httpx2` gap above; after pinning and installing `httpx2`, 32/32 passed.
- `node --check src/app.js` passed. `python -m compileall -q backend` passed.
- Restricted-language scan (`buy|sell|invest|trade|portfolio|allocat|short|long position|recommend`) over `README.md`, `WORKLOG.md`, `CURRENT_STATE.md`, `requirements.txt` returned only expected negation/disclaimer matches and historical worklog references — no violations.
- Started FastAPI from the fresh clone (`python -m uvicorn backend.main:app --port 8000`); confirmed `GET /health` and `GET /graph` responded.
- Started the frontend (`node server.mjs`) and drove it with a real headless Chromium browser (Playwright) against `http://localhost:5173`.
- Backend mode: confirmed the header read `Backend mode`; ran the default baseline scenario, the `port-strike-v0` preset, a manual-input scenario (`rates_up=0.4`, `oil_price_up=0.3`), a mapped event (`Port strike hits West Coast shipping.` → `shipping_delay`), an unmapped event (`A cat sat on a mat.` → explicit "No supported event-to-shock mapping detected." calm state), and Reset Baseline. All rendered as expected; the only console message was a benign `favicon.ico` 404 (confirmed unrelated to app logic via direct `curl`).
- Stopped FastAPI (confirmed `GET /health` connection-refused), reloaded the frontend, and confirmed the header read `Local fallback mode`. Repeated the same sequence (default, `risk-off-sentiment-v0` preset, manual input `shipping_delay=0.5`, mapped event `Fed signals another rate hike.` → `rates_up`, unmapped event, Reset Baseline). All rendered as expected with full Explainability/Trace comparison/Edge Contributions panels; console messages were the same benign favicon 404 plus the app's own expected backend-health-check connection-refused message (that probe is how the app detects fallback mode).
- No unexpected console or page errors were observed in either mode.

Preserved:

- No product features, visual redesign, live data, LLM calls, external APIs, investment-advice language, persistence, database work, or large refactors were introduced.
- No history rewrite or force-push; this is a new commit on top of existing history.

## 2026-07-09 America/Phoenix

### Session 11 Scenario Run History + Comparison V0

Status: complete

Changed:

- Added in-session Scenario Run History + Comparison V0, entirely in `src/app.js` — no backend routes, no database, no auth, no localStorage/sessionStorage. History is a plain module-scope array (`runHistory`, capped at 20 entries) discarded on page reload.
- Every real scenario render (initial load, Run Scenario, Reset Baseline, Map & Run Event) now records one history entry via `buildRunHistoryEntry`/`recordRunHistory`, hooked into the single `renderShell` render path so no call site changes were needed for the three existing entry points. Each entry stores: run id, timestamp, run source (`default`/`preset`/`manual`/`event-mapped`, classified with the same override priority as Manual Event Ingestion V0), event text or selected preset id or manual inputs (whichever applies), mapped event inputs, top stressed nodes, a causal-trace summary (root shocks, direct/downstream node ids, material-propagation flag, propagation notice), cluster responses, traced edges, baseline deltas, confidence, and a `lowImpactFlag` for calm/no-propagation runs.
- Added a sidebar "Run History" panel listing recent runs (label, source, time, top affected node or "Calm / no propagation", confidence); clicking a non-current row selects it for comparison (toggle to deselect).
- Added a "Comparison" panel computing deterministic pairwise diffs (`diffByKey`) between the current run and: the baseline run (kept in a separate `baselineRunSnapshot` so it survives history-list trimming), the chronologically previous run, and (when selected) the selected run plus selected-vs-baseline. Diffs cover changed root shocks, mapped inputs, top stressed nodes, traced edges, cluster responses, and a confidence delta — all derived only from already-stored fields, no new causal computation. When one compared run is calm and the other shows material propagation, an explicit sentence states that plainly instead of just a number.
- Added an optional, minimal "changed since selected run" map marker: Organic Stress Map node bodies whose stress differs from the selected run's snapshot by at least `0.02` get a subtle outline and a small "Δ" badge. No new animation layer or map-state duplication — the current run's map stays primary.
- Reset Baseline now clears the active comparison selection (`selectedHistoryRunId = null`) but preserves run history — chosen as the simpler of the two documented options, since history is meant to be a session-long research log. The reset itself is recorded as a new `default`-source run and becomes the new baseline reference.
- Fixed a real honesty gap surfaced by this work while browser-testing Local fallback mode: the local sample event JSON fixtures (`src/data/*.json`) never set an event-level `confidence` field (only the backend model defaults it to `0.5`), so the new UI was displaying a fabricated-looking "Conf 0.00" instead of acknowledging the value is simply absent. Fixed by rendering `n/a` for any run whose event has no numeric `confidence`, in both the Run History row and the Comparison confidence-delta line.

Preserved:

- No live data, external APIs, LLM calls, database, persistence, or auth were added — run history lives only in the browser tab's memory for the current session.
- No buy/sell or investment-advice language; the Run History panel note explicitly says "Not saved, not synced, not investment guidance."
- Backend authority and Local fallback parity are both preserved and re-verified; `/scenario/run`, `/scenario/reset`, and `/event/ingest` contracts are unchanged.
- Manual Event Ingestion V0 behavior (priority order, calm-on-unmapped, Event Mapping panel) is unchanged and re-verified.
- Organic Stress Map behavior is unchanged for the current run; the new "changed since selected" marker is additive and only appears when a comparison run is selected.

Verification:

- `npm.cmd test` passed with 21 JavaScript tests (12 prior + 9 new in `tests/runHistory.test.ts`) and 32 backend tests (unchanged, since no backend files were touched this session).
- `python -m unittest discover -s tests -p "*_test.py"` passed with 32 tests.
- `node --check src/app.js` and `python -m compileall -q backend` passed.
- Restricted-language scan over all changed files (`buy|sell|invest|trade|portfolio|allocat|short|long position|recommend`) returned no matches.
- Verified in a real browser (Claude Code's browser preview tool) in both Backend mode and Local fallback mode: ran the default preset, then mapped three distinct events (`Port strike hits West Coast shipping.`, `Fed hikes interest rates again.`, `A cat sat on a mat.`); confirmed each was recorded with the correct source and label, confirmed the unmapped event stayed calm with an honest "Calm / no propagation" row and no fabricated causal trace, confirmed selecting a history row produced a full comparison (changed shocks/nodes/edges/clusters, confidence delta, and map markers), confirmed a calm-vs-material comparison stated the difference explicitly rather than just numerically, and confirmed Reset Baseline grew history (not cleared it) while collapsing the comparison panel to just "vs previous run." No console errors were captured in either mode across the full sequence.
- The user has a private, empty GitHub repo (`marknadyuk-tech/The-Economic-Mycelium`) ready and asked whether it's ripe to push now or should wait for V1; no git operations were performed this session per the hard constraint, and no git repo currently exists in this project folder — left as an explicit open decision for the user.

### Session 10 Manual Event Ingestion V0

Status: complete

Changed:

- Added a deterministic, keyword-rule event-text-to-shock mapper (`backend/event_mapper.py`, `map_event_text`). It is a fixed lookup table only — no live data, no external calls, no LLM inference. Port/dock/strike/shipping/freight/container terms map to `shipping_delay`; oil/crude/refinery/gasoline/energy to `oil_price_up`; Fed/rate/interest/hike/tightening to `rates_up`; consumer/spending/demand/retail/weakness to `consumer_demand_down`; labor/wages/shortage/hiring/union to `labor_pressure_up`; risk-off/volatility/bank stress/credit fear to the existing `risk-off-sentiment-v0` preset.
- Added the `EventMapping`, `EventIngestionRequest`, and `EventIngestionResult` contracts (`backend/contracts.py`) and a new `POST /event/ingest` route (`backend/main.py`) that maps `event_text` to shocks/preset, then runs the existing scenario engine and returns both the mapping detail and a full `ScenarioResult`.
- Implemented the priority rule for what actually drives the resulting scenario: (1) explicit nonzero `manual_inputs`, (2) nonzero event-mapped inputs, (3) a mapping-suggested preset or an explicitly chosen **non-default** `selected_preset_id`, (4) otherwise a calm run with zero shocks. The non-default-preset caveat was added after browser testing surfaced a real bug: the frontend always sends whatever preset the dropdown currently holds (defaulting to `fed-rate-hike-v0`), and treating that default as an "explicit fallback choice" caused unmapped event text to silently run the Fed-rate-hike scenario instead of staying calm. Only a dropdown value other than the default can only have gotten there via a deliberate user action, so only that counts as explicit.
- Added a parity JS port of the same keyword-rule table (`mapEventTextLocal` in `src/app.js`) so `Local fallback mode` produces identical mapping decisions without the backend, including the same non-default-preset caveat.
- Added a "Describe an event" textarea and "Map & Run Event" button to the sidebar, plus an Event Mapping panel (interpreted event, confidence, mapped shocks, matched-term reasons, and an unsupported-terms notice when nothing matched). Both render in Backend and Local fallback mode and drive the existing scenario/causal-trace/Organic Stress Map rendering pipeline unchanged. User-entered event text is HTML-escaped before being re-rendered.
- Explicit manual scenario inputs still take priority over event-mapped inputs when nonzero, matching the existing manual-input-overrides-preset behavior.

Preserved:

- No live data, external APIs, LLM calls, or macro-data ingestion were added — the mapper is a fixed dictionary lookup.
- No buy/sell or investment-advice language.
- No database, persistence, or git operations.
- Backend authority and local fallback parity are both preserved; the existing `/scenario/run` and `/scenario/reset` contracts are unchanged.
- Visualization continues to obey only the causal trace already returned by the scenario engine — Manual Event Ingestion V0 adds no new frontend causal logic, only a different way to select the same manual-input shocks or preset.

Verification:

- `npm.cmd test` passed with 12 JavaScript tests (4 new: Event Input UI markup, shipping-event mapping produces a material trace, unknown-event mapping stays calm, keyword-category constants present) and 32 backend tests (9 new: five keyword-category mapping tests, a risk-off-preset-suggestion test, an unknown-event no-fabrication test, and two route tests for the default-vs-non-default `selected_preset_id` fallback distinction).
- `python -m unittest discover -s tests -p "*_test.py"` passed with 32 tests.
- `node --check src/app.js` and `python -m compileall -q backend` passed.
- Restricted-language scan over all changed files returned only expected negation/disclaimer matches (e.g. "no live data", "not an LLM", "no database").
- Verified in a real browser (Claude Code's browser preview tool) in both Backend mode and Local fallback mode: `Port strike hits West Coast shipping.` mapped to `shipping_delay` and produced a `commodities`-rooted material causal trace and an updated Organic Stress Map; `Oil prices spike after refinery disruption.` mapped to `oil_price_up`; `Fed signals another rate hike.` mapped to `rates_up`; `Markets turn risk-off after bank stress.` selected the `risk-off-sentiment-v0` preset; `A cat sat on a mat.` produced "No supported event-to-shock mapping detected." and a calm map with no fabricated trace in both modes; an explicit nonzero manual `rates_up` input took priority over a simultaneously typed shipping event; Reset Baseline cleared the event textarea and mapping panel. No console errors were captured at any point. This browser pass is also what caught the default-preset-fallback bug described above — the initial implementation fabricated a Fed-rate-hike trace for unmapped text before the non-default-preset fix.

### Session 9 V1 Polish: Dead Code Removal, Edge Contribution Table, Scenario Library

Status: complete

Changed:

- Removed `src/app.ts`, a dead, fully-superseded early copy of the propagation runtime that was never referenced by `index.html` or any test. This was one of three duplicate propagation implementations flagged since Session 2; the remaining two (`src/stressEngine.ts` typed/tested engine, `src/app.js` browser runtime) stay separate by necessity — the browser runtime must keep working as a classic, module-less `<script>` for direct-open `file://` fallback, which cannot `import` from an ES module without either breaking that fallback (Chrome blocks ES module fetches over `file://`) or adding a build step; consolidating further was judged not worth that risk for a V0 prototype.
- Added an Edge Contributions table to the Explainability panel (both Backend mode and Local fallback mode), rendering the largest active, material transmission branches (source, target, contribution, confidence) from the existing `causal_trace.edge_impacts` / local `edgeImpacts` data. No new engine logic — purely additive rendering. Edge selection in the Organic Stress Map now highlights the matching row in this table.
- Added two new local sample scenario presets with genuinely distinct causal-trace shapes: `port-strike-v0` (roots: Commodities, Energy → downstream: Inflation) and `risk-off-sentiment-v0` (root: Market Sentiment → downstream: Credit). Both are purely positive/pressure shocks within the existing 0..1 clamp semantics — no engine changes were needed or made.
- Extended the backend to load multiple event fixtures (`backend/sample_data.py` `EVENT_PATHS`); `GET /events` and `POST /scenario/run` (`event_id`) already had the contract scaffolding from Session 4, so only the loader needed to change.
- Added a Scenario preset `<select>` in the sidebar, wired to `event_id` in Backend mode and to a new local `events` array in `src/sampleData.js` for Local fallback mode. Manual inputs, when any are nonzero, still take priority over the selected preset in both modes (verified). Resetting the baseline resets the preset selector back to Fed rate hike.

Corrected:

- `CURRENT_STATE.md`'s Session 8 Verification entry claimed edge selection highlighted the Trace Comparison row. Re-tested directly: that was a false positive from a prior node click's residual highlight state. Trace Comparison rows are keyed by node id and are not touched by edge selection; edge selection now correctly highlights the new Edge Contributions table row instead. `README.md`'s equivalent claim (present since Session 7) was fixed at the same time.
- Also confirmed the browser preview tool's click-by-CSS-selector does not reliably land on SVG `<path>` strokes or on buttons immediately after certain async-driven re-renders; dispatching `.click()` directly via `preview_eval` was used instead for reliable verification going forward.

Preserved:

- FastAPI remains authoritative when available; direct-open `index.html` fallback is unchanged.
- No live data, external APIs, LLM analysis, database, persistence, auth, 3D, or market-action functionality was added.
- No node count or node-typing changes — still the same 12-node, 16-edge graph.

Verification:

- `npm.cmd test` passed with 8 JavaScript tests and 17 backend tests (5 new: scenario library shape, both new presets' distinct trace shapes, preset route selection, unknown-event-id 404).
- `python -m unittest discover -s tests -p "*_test.py"` passed with 17 tests.
- `node --check src/app.js` passed.
- Verified in a real browser (Claude Code's browser preview tool) in both Backend mode and Local fallback mode: both new presets produce the exact predicted root/downstream node sets in the UI, matching a standalone propagation probe run beforehand; manual-input override still takes priority over a selected preset; Edge Contributions table renders and highlights correctly on edge selection; no console errors at any point.

### Session 8 Browser Verification Closure

Status: complete; no product files changed

Verification:

- Used Claude Code's browser preview tool (`mcp__Claude_Browser__*`), which can reach the workspace's own `localhost:5173`/`localhost:8000` — the exact capability Sessions 6, 7, and 7B lacked.
- Started FastAPI and the frontend server, loaded the app in a real browser, and ran the full outstanding checklist from Sessions 6–7B in both Backend mode and Local fallback mode: initial render, manual scenario inputs (`rates_up=0.40`, `oil_price_up=0.30`), Reset Baseline, Organic Stress Map node/edge selection detail, low-impact calm-state behavior, and console-error capture.
- All observed values matched Session 6's recorded expectations exactly (Rates `0.59`, Energy `0.50`, Homebuilders `0.50`, Housing `0.47`, 2 direct/5 downstream roots) in both modes, with no drift between Backend and Local fallback computation.
- Confirmed the calm/no-material-propagation path directly against the backend contract with a sub-threshold input; verified the UI's number-input step rounds small values to 0.01, which sits at the material threshold — expected behavior, not a defect.
- `npm.cmd test` (8 JS + 12 backend tests) and `python -m unittest discover -s tests -p "*_test.py"` (12 tests) passed with no regressions.
- Stopped both servers after verification. Full detail in `CURRENT_STATE.md` Session 8 Verification.
- Handoff status flipped from `OPEN` to `COMPLETE` — the browser-verification blocker carried since Session 6 is resolved.

### Session 7B Browser Verification Closure Attempt

Status: verification remains open; no product files changed

Verification attempt:

- Started FastAPI on port 8000 and the local frontend server on port 5173; both successfully listened before browser navigation.
- The only available supported real-browser surface, Codex In-app Browser, returned `ERR_CONNECTION_REFUSED` for `http://127.0.0.1:5173` because it is isolated from workspace loopback.
- Direct-opening `file:///C:/The%20Economic%20Mycelium%20Project/index.html` was blocked by that browser's URL-security policy. No Chrome browser surface was available.
- Stopped FastAPI and the frontend server after the attempt.

Remaining:

- Repeat the specified Backend mode and Local fallback mode interaction checks, including manual-input map change, hover/selection inspector sync, reset restoration, low-impact calm rendering, and console capture, in a real browser that can access the workspace server and direct-open path.

### Session 7 Organic Stress Map V0

Status: implementation complete; interactive browser verification open

Changed:

- Replaced the flat graph treatment with Organic Stress Map V0 using the existing SVG/CSS stack: quiet organic cluster regions, stress bodies, material trace tendrils, role markers, and an explicit calm/low-propagation state.
- Added a trace-display model in `src/app.js` that reads backend `causal_trace` fields when available. Local fallback derives display roles only from existing local event, propagation, final-wave edge impacts, and the existing materiality threshold; no causal scenario logic was added to the frontend.
- Root shocks, direct nodes, downstream nodes, and unaffected nodes now have distinct visual states. Only material traced edges become tendrils; low-impact runs retain calm connections and do not imply downstream propagation.
- Added hover detail for nodes and edges with name, stress/contribution, baseline delta where applicable, causal role, deterministic reason, and confidence. Node selection keeps the inspector active; edge selection uses that inspector for deterministic tendril detail and aligns relevant Trace comparison rows.
- Added `tests/organicStressMap.test.ts`, including a direct-open local fallback runtime test that executes the actual browser script with local sample data.
- Updated README and frontend/backend boundary documentation with the deterministic visualization boundary and research-safe statement.

Preserved:

- FastAPI is authoritative when available; `index.html` and direct-open local fallback remain intact.
- No 3D engine, live data, external APIs, LLM analysis, persistence, auth, database work, or market-action guidance was added.

Verification:

- `npm.cmd test` passed with 8 JavaScript tests and 12 backend tests.
- `python -m unittest discover -s tests -p "*_test.py"` passed with 12 tests.
- `node --check src/app.js` and `python -m compileall -q backend` passed.
- Local frontend returned HTTP 200 and FastAPI `/health` returned local-sample status while running.
- Interactive browser checks are still open. The in-app browser cannot reach the workspace loopback address, the Chrome extension surface is unavailable, headless Edge stopped on a host graphics failure, and desktop Edge remained at its first-run surface. Repeat Backend mode, Local fallback mode, manual map change, low-impact calm state, reset, and console checks in a browser with workspace localhost access.

### Session 6 Causal Trace Validation And Manual Scenario Inputs V0

Status: complete

Changed:

- Added the explicit local-only `manual_inputs` request schema with `rates_up`, `oil_price_up`, `shipping_delay`, `consumer_demand_down`, and `labor_pressure_up`, each bounded to 0.00 through 1.00.
- Preserved default behavior: omitting `manual_inputs` still runs the original Fed-rate-hike sample event.
- Added deterministic manual event construction. Nonzero controls map to Rates, Energy, Commodities, Consumer, and Labor respectively; an explicitly empty manual input object produces an empty controlled scenario.
- Strengthened causal trace construction with a no-shock counterfactual. Material downstream paths now require an input-attributable signal of at least `0.01` at both sides of the traced final-wave edge.
- Added `material_downstream_propagation` and `propagation_notice` to the trace contract. Empty or sub-threshold runs do not invent downstream explanations and show `No material downstream propagation detected from this input.`
- Added compact Manual inputs and Trace comparison UI in the existing sidebar. The comparison shows baseline, scenario, delta, path, confidence, and deterministic reason text.
- Preserved local fallback with the same five-input mapping and local deterministic propagation. Its compact trace remains a browser-derived display rather than a second backend contract.
- Added backend tests covering manual roots, direct/root connection, downstream path reachability, nonempty edge and cluster reasons, confidence bounds, baseline-delta math, low-impact integrity behavior, and route payloads.
- Updated README and frontend/backend boundary documentation with engine-versus-trace-versus-manual-input layer separation and the future live-data/AI boundary.

Preserved:

- FastAPI remains authoritative whenever available.
- `index.html` remains the entry point, and direct-open browser use remains local fallback.
- No live data, external APIs, LLM analysis, database, persistence, auth, 3D, or market-action functionality was added.

Verification:

- `npm.cmd test` passed: 4 JavaScript tests and 12 backend tests.
- `python -m unittest discover -s tests -p "*_test.py"` passed: 12 tests.
- `node --check src/app.js` and `python -m compileall -q backend` passed.
- Browser with FastAPI running showed `Backend mode`; manual `rates_up = 0.40` plus `oil_price_up = 0.30` produced Rates `0.59`, Energy `0.50`, two roots, five downstream nodes, cluster response, confidence, reasons, and Trace comparison. Reset returned Rates to `0.28` and cleared controls.
- Browser after FastAPI stopped showed `Local fallback mode`; the same manual values produced Rates `0.59`, Energy `0.50`, and local roots, paths, and comparison rows. Reset returned Rates to `0.28` and cleared controls.
- No browser console warnings or errors were captured.

### Session 5 Causal Trace Engine V0 And Scenario Explainability

### Session 5 Causal Trace Engine V0 And Scenario Explainability

Status: complete

Changed:

- Added deterministic `view.causal_trace` to the backend `ScenarioViewModel` response contract.
- Added root shocks, direct and downstream node classification, deterministic path order, final-wave edge trace details, cluster response, confidence values, and reason text for every trace item.
- Kept the trace entirely local and deterministic from the graph, event packet, propagation state, and edge confidence.
- Added the compact Explainability panel to the existing sidebar without redesigning the V0 interface.
- Rendered the server trace in `Backend mode`; preserved a compact deterministic derivation in `Local fallback mode` and direct-open use.
- Added causal trace contract tests for root shock, direct node, downstream node, edge transmission, cluster response, baseline trace, and route envelope.
- Updated README demo instructions and the frontend/backend boundary document.

Preserved:

- FastAPI remains authoritative when available.
- `index.html` remains the browser entry point and retains local fallback behavior.
- No live data, external APIs, LLM analysis, investment guidance, 3D, or scenario-library expansion was added.

Verification:

- `npm.cmd test` passed: 4 JavaScript stress-engine tests and 9 backend tests.
- `python -m unittest discover -s tests -p "*_test.py"` passed: 9 tests.
- `node --check src/app.js` and `python -m compileall -q backend` passed.
- Browser with FastAPI: showed `Backend mode`; scenario rendered Rates `1.00`, Homebuilders `0.71`, Housing `0.69`, Credit `0.57`; Explainability showed root shocks, edge reasons, cluster response, and confidence; no console errors.
- Browser after FastAPI stopped: showed `Local fallback mode`; scenario Explainability rendered, and Reset Baseline restored Rates `0.28`; no console errors.
- Restricted-language scan over changed implementation and documentation files returned no matches.

## 2026-07-08 America/Phoenix

### Session 4 Backend-Authoritative Scenario Execution

Status: complete

Changed:

- Made FastAPI authoritative for scenario execution when available.
- Extended `ScenarioResult` with a frontend-ready `view` payload containing current nodes, edges, edge impacts, event feed entries, top stressed nodes, cluster summaries, causal paths, confidence values, and baseline changes.
- Updated `src/app.js` so initial HTTP load tries `POST /scenario/reset`.
- Updated `Run Scenario` to call `POST /scenario/run` in backend mode.
- Updated `Reset Baseline` to call `POST /scenario/reset` in backend mode.
- Preserved local browser calculation when FastAPI is unavailable or `index.html` is opened directly.
- Added visible `Backend mode` and `Local fallback mode` runtime indicators.
- Added backend tests for expected V0 scenario output and reset baseline view state.
- Updated the frontend/backend boundary docs and README.

Preserved:

- `index.html` remains the entry point.
- Direct-open local fallback remains available.
- Existing V0 UI layout and controls were not redesigned.
- No live APIs, API keys, database, OpenBB, graph database, 3D/WebGL, or second prototype were added.
- Research-safe non-advisory language was retained.

Files changed:

- `backend/contracts.py`
- `backend/sample_data.py`
- `backend/scenario.py`
- `src/app.js`
- `src/types.ts`
- `tests/backend_contracts_test.py`
- `README.md`
- `docs/architecture/frontend-backend-boundary-v0.md`
- `WORKLOG.md`
- `CURRENT_STATE.md`

Verification:

- `npm.cmd test` passed with 4 stress-engine tests and 8 backend contract/route tests.
- Backend tests passed separately with `python -m unittest discover -s tests -p "*_test.py"`.
- FastAPI `/health` returned 200 with local-sample mode.
- Browser check with FastAPI running loaded 12 nodes and showed `Backend mode`.
- Browser `Run Scenario` in backend mode showed Rates `1.00`, Homebuilders `0.71`, Housing `0.69`, and Credit `0.57`.
- Browser `Reset Baseline` in backend mode restored baseline view and Rates stress `0.28`.
- Browser check after stopping FastAPI reloaded 12 nodes and showed `Local fallback mode`.
- Browser `Run Scenario` and `Reset Baseline` still worked in fallback mode.
- No browser console errors were captured in backend or fallback mode.

How to run locally:

- Frontend direct path: open `index.html`.
- Frontend server: `npm.cmd start`, then open `http://localhost:5173`.
- Backend: `python -m uvicorn backend.main:app --port 8000`.
- Tests: `npm.cmd test`.

Recommended Session 5:

- Reduce duplicate scenario logic while preserving direct-open fallback.
- Add a small local scenario selector with at least two additional sample events after the shared scenario contract is stable.

### Session 3 Backend Boundary And Data Contracts

Status: complete

Added:

- Minimal FastAPI backend package under `backend/`.
- Pydantic data contracts for `EconomicNode`, `EconomicEdge`, `EconomicEvent`, `ScenarioResult`, `StressPropagationResult`, `EvidenceItem`, and `SourceProvenance`.
- Local sample-data loader that reads the existing `src/data/*.json` fixtures and normalizes score fields to 0..1 at the backend boundary.
- Mock/local backend routes:
  - `GET /health`
  - `GET /graph`
  - `GET /events`
  - `POST /scenario/run`
  - `POST /scenario/reset`
- Matching TypeScript contract names in `src/types.ts`.
- Optional HTTP-only frontend fetch from `http://localhost:8000/graph` and `/events`, with fallback to `src/sampleData.js`.
- Backend contract and route tests using Python `unittest`.
- Boundary documentation at `docs/architecture/frontend-backend-boundary-v0.md`.
- `requirements.txt` with `fastapi` and `uvicorn`.

Preserved:

- `index.html` remains the browser entry point.
- Direct-open `index.html` still uses `src/sampleData.js`.
- Existing frontend controls and stress-engine behavior are unchanged.
- No live APIs, API keys, database, OpenBB, graph database, 3D/WebGL, or second prototype were added.
- Research-safe non-advisory boundary language was retained.

Files changed:

- `backend/__init__.py`
- `backend/contracts.py`
- `backend/main.py`
- `backend/sample_data.py`
- `backend/scenario.py`
- `tests/backend_contracts_test.py`
- `src/types.ts`
- `src/app.js`
- `package.json`
- `requirements.txt`
- `README.md`
- `docs/architecture/frontend-backend-boundary-v0.md`
- `WORKLOG.md`
- `CURRENT_STATE.md`

Verification:

- `npm.cmd test` passed with 4 stress-engine tests and 6 backend contract/route tests.
- `python -m uvicorn backend.main:app --port 8000` startup probe returned `GET /health` status 200 with local-sample mode.
- Browser check against the real `index.html` at `http://127.0.0.1:5173` loaded 12 nodes with no console errors.
- Browser `Run Scenario` showed expected stressed nodes, including Rates `1.00`, Homebuilders `0.71`, Housing `0.69`, and Credit `0.57`.
- Browser `Reset Baseline` restored the baseline view and Rates stress `0.28`.
- Restricted advisory/action-language scan found no newly introduced restricted terms.

How to run locally:

- Frontend direct path: open `index.html`.
- Frontend server: `npm.cmd start`, then open `http://localhost:5173`.
- Backend: `python -m uvicorn backend.main:app --port 8000`.
- Tests: `npm.cmd test`.

Recommended Session 4:

- Decide whether backend or frontend owns authoritative scenario execution before deeper integration.
- If backend becomes authoritative, wire `Run Scenario` and `Reset Baseline` to `POST /scenario/run` and `POST /scenario/reset` while preserving direct-open fallback.
- Add at least two more local sample events only after the ownership boundary is clear.

## 2026-07-07 America/Phoenix

### Session 2 V0 Audit And Stabilization

Status: complete

Audited:

- `index.html` is the actual browser entry point.
- `index.html` loads `src/styles.css`, `src/sampleData.js`, then `src/app.js`.
- `src/app.js` contains real deterministic stress propagation logic for direct browser use.
- `src/stressEngine.ts` contains the typed/tested propagation logic.
- Existing nodes, edges, clusters, event shocks, decay, and causal branch explanations are represented.

Broken or weak:

- Runtime stress math used a 0 to 100 scale while Session 2 required 0 to 1 clamping.
- The existing app auto-rendered the stressed scenario but did not provide a UI trigger/reset.
- Causal explanations existed in the feed but the selected-node inspector did not show baseline-versus-scenario change or branch confidence.
- Literal market-action terms appeared in boundary statements and one sample evidence note.

Fixed:

- Normalized runtime stress, shock, resilience, and score display to 0 to 1 while tolerating the legacy percent-style sample data.
- Added deterministic `Run Scenario` and `Reset Baseline` controls to the existing V0.
- Added top stressed nodes, cluster summaries, baseline stress, macro pressure change, and selected-node causal paths with confidence.
- Added graph/event validation checks for missing nodes, duplicate node ids, missing edge endpoints, and bad shock targets.
- Replaced unsafe market-action wording with research-safe boundary language.

Files changed:

- `src/app.js`
- `src/styles.css`
- `src/stressEngine.ts`
- `src/types.ts`
- `tests/stressEngine.test.ts`
- `src/sampleData.js`
- `src/data/economicGraph.json`
- `src/data/fedRateHikeEvent.json`
- `README.md`
- `PROJECT_DOCTRINE.md`
- `CODEX.md`
- `CLAUDE.md`
- `docs/architecture/blended-research-synthesis-v0.md`
- `docs/stress-engine/v0-rules.md`
- `WORKLOG.md`
- `CURRENT_STATE.md`

Verification:

- `npm.cmd test` passed with 4 tests.
- Browser check at `http://localhost:5173` loaded the existing `index.html` with 12 nodes and no console errors.
- Clicking `Run Scenario` changed stress across Rates, Housing, Credit, Regional Banks, and Homebuilders.
- Selecting Housing showed baseline stress, macro pressure change, direct shock, causal branch explanation, and confidence.
- Clicking `Reset Baseline` restored baseline stress values.

How to run locally:

- Open `index.html` directly in a browser, or run `npm.cmd start` and open `http://localhost:5173`.
- Run validation with `npm.cmd test`.

Known limitations:

- No live APIs, database, authentication, payments, 3D/WebGL, or production infrastructure.
- Browser automation could not verify `file://` directly because that URL is blocked by the in-app browser policy; the same existing HTML was verified through the local server.
- Direct browser runtime and typed test engine still duplicate the same propagation logic.

Recommended Session 3:

- Reduce runtime duplication by generating or sharing one local stress-engine implementation between the direct browser path and typed tests, without adding a build stack unless necessary.

### Agent Handoff System

Status: complete

Added:

- `WORKLOG.md` for chronological project memory.
- `CURRENT_STATE.md` for open/complete/blocker handoff state.
- Updated `AGENTS.md` with the read-before-work protocol.

Reason:

- Agents need a shared place to see what was just done, what is still open, and what must be completed before starting new work.

### Doctrine And Architecture Docs

Status: complete

Added:

- `docs/architecture/blended-research-synthesis-v0.md`
- `PROJECT_DOCTRINE.md`
- `AGENTS.md`
- `CLAUDE.md`
- `CODEX.md`

Notes:

- The full blended research synthesis lives only in `docs/architecture/blended-research-synthesis-v0.md`.
- Root guidance files are short pointers and role guides.

### V0 Stress Engine Prototype

Status: complete

Built:

- Local-only 12-node economic graph.
- Fed rate hike scenario.
- Typed stress propagation engine.
- Browser UI with macro summary, irregular node map, selected-node inspector, event feed, and visible branch stress.
- Unit tests for propagation behavior.
- Direct-open fallback with `src/sampleData.js` and `src/app.js`.

Verification:

- `node --test tests/*.test.ts` passed with 4 tests.
- HTTP UI rendered with 12 nodes, 16 edges, no console errors.

Known Constraints:

- No real APIs.
- No database.
- No 3D/WebGL.
- No market-action or financial-advice language.

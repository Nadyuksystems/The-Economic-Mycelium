# Economic Mycelium Research Cockpit V0

Status: implementation-ready UI architecture specification; no implementation code in this session.

## 1. Cold diagnosis

The current interface has a hierarchy problem, not a styling problem. `src/app.js` renders almost every capability into one permanently expanded `.macro-panel`: scenario execution, presets, the Scenario Laboratory, manual inputs, event ingestion, external-signal ingestion, run history, comparison, macro summary, ranked nodes, clusters, mapping results, explainability, and distribution. These are different jobs with different rhythms, but the layout treats them as one continuous form.

This creates four structural failures:

1. The map is nominally central but not operationally primary. Its usable width competes with two full side columns, while its context and controls can be far above or below the current viewport.
2. Input, execution, result, and archive concerns are interleaved. A researcher cannot quickly tell what configures the next run, what describes the current run, and what belongs to prior runs.
3. Vertical growth is unbounded. Every new control lengthens the left column, increases scroll distance, and separates related controls from their results.
4. Responsive behavior reorders the problem instead of solving it. Below 760px, the whole left panel appears before the map, so the product's defining object may begin several screens down.

If panels continue to accumulate, the left panel becomes the application, the map becomes a visualization below the fold, controls and result messages lose spatial connection, selection context becomes easy to lose, and narrow-screen use becomes effectively linear document reading. Full-app `innerHTML` rerenders also make increasingly large DOM replacement and rebinding more fragile.

## 2. Proposed information architecture

### Permanently visible

- A compact app identity and hard research boundary.
- Runtime mode: `Backend mode` or `Local fallback mode`.
- Current scenario/event label and view state.
- Primary actions: `Run Scenario` and `Reset Baseline`, with their existing disabled semantics.
- The Organic Stress Map, its role legend, calm/material state, hover/focus detail, and node/tendril selection affordances.
- The selected-node or selected-tendril inspector on desktop.
- A visible workspace switcher: `Scenario`, `Ingest`, `History`, and `Trace`.

The runtime indicator, current state, and research boundary should never be hidden because they determine how to interpret every result. The map legend and selection affordance also must remain available with the map. Run and Reset should remain one click away, not buried inside a drawer.

### Workspace contents

| Workspace | Existing behavior moved here | Default internal organization |
| --- | --- | --- |
| Scenario | Preset, Scenario Laboratory, manual inputs, current-event/view-state metrics | Three compact accordions: Preset, Laboratory, Manual Inputs. Only one expanded by default; preserve all values when collapsed. |
| Ingest | Manual Event Ingestion, Event Mapping result, External Signal ingestion, External Signal Result | Two tabs: Event and External Signal. Result stays directly below its corresponding input. |
| History | Run History, report export, compare selection, comparison summaries, comparison matrix | History list and comparison output in a split workspace on wide screens; stacked on narrow screens. |
| Trace | Causal Paths feed, Explainability, Edge Contributions, Macro Summary, Top Stressed Nodes, Clusters, Distribution | Summary first, then Causal Paths/Explainability tabs or accordions. Keep evidence and deterministic reasons intact. |

Only one primary workspace is open at a time. This is the scalability boundary: future controls must join an existing job-oriented workspace or justify a new workspace; they must not become another permanent left-side block.

### Secondary information

Macro Summary, Top Stressed Nodes, Clusters, Distribution, the full causal feed, and expanded comparison output are important analysis results but do not need permanent simultaneous visibility. A small current-run status strip may surface the average stress, most pressured node, and calm/material state above the map without duplicating the full panels.

Collapsing a workspace must never clear inputs, mapping results, selection, history, comparison choices, errors, or the current scenario. Visibility state is presentation state only.

## 3. Layout proposal

### Desktop (recommended at 1200px and wider)

Use a viewport-oriented shell with four regions:

```text
┌────────┬──────────────────────────────────────────┬──────────────────┐
│ rail   │ top context + command bar                │ inspector        │
│        ├──────────────────────────────────────────┤                  │
│ logo   │                                          │ selected node /  │
│ status │       dominant Organic Stress Map        │ tendril evidence │
│ tabs   │                                          │                  │
│        ├──────────────────────────────────────────┤                  │
│        │ active lower workspace (resizable/capped)│                  │
└────────┴──────────────────────────────────────────┴──────────────────┘
```

- Rail: 72–88px collapsed command/navigation rail; optionally 180–220px when labels are expanded. It owns identity, mode/state indicators, workspace buttons, Run, and Reset. It does not scroll as a long document.
- Center: consumes all remaining width. The map gets at least 60% of usable viewport height when the lower workspace is open and more when it is collapsed.
- Inspector: 300–360px, sticky within the viewport, independently scrollable. It retains the existing node/tendril evidence, metrics, reasons, and causal paths.
- Lower workspace: inside the center column, directly under the map; height capped near 32–38vh, independently scrollable, and collapsible to a labeled handle. V0 should use a fixed CSS size plus open/collapsed state, not implement drag-resizing yet.

### Narrow-screen fallback

Below roughly 900px, use this order: compact top command bar, map, selected-item sheet, workspace tabs, active workspace. The map must appear before lengthy forms and history.

- Convert the left rail into a horizontally scrollable or wrapped top workspace bar.
- Keep Run and Reset visible in that bar.
- Convert the right inspector into an inline/bottom sheet immediately after the map. It may be collapsible, but when a node or tendril is selected its heading, stress/role, and expansion control must remain visible.
- Render the active workspace below the map/inspector; never render all workspace contents in sequence.
- Give the map a practical minimum height (`min(68vh, 620px)` style intent) while allowing node labels and keyboard focus to remain usable.

### Behavior rules

- Default active workspace: `Scenario` on first load; keep the user's current workspace across scenario rerenders in in-memory state.
- After mapping an event or loading/fetching a signal, remain in `Ingest` so the result is visible.
- Selecting a history run or building a matrix remains in `History`.
- Selecting a map node/tendril must not force-switch workspaces; the inspector is the immediate response surface.
- Full causal detail belongs in `Trace`; selecting a matching edge contribution should continue to synchronize with the map.

## 4. Component-level plan

The app can remain dependency-free and render-function-based for V0. “Component” means a focused renderer plus binder, not a React migration.

### Shell and persistent surfaces

- `renderCockpitShell(model)` — owns only structural regions.
- `renderCommandRail(model)` / `bindCommandRail()` — identity, boundary, runtime state, workspace navigation, Run, Reset.
- `renderMapWorkspace(model)` — existing header, organic map, legend, tooltip, nodes, and edges.
- `renderSelectionInspector(model)` — wrapper for the existing node and edge inspector renderers.
- `renderWorkspaceDock(model)` / `bindWorkspaceDock()` — tabs, collapse control, and active workspace body.
- `renderCurrentRunStrip(model)` — current event, state, average stress, most pressured node, calm/material status.

### Workspace renderers

- `renderScenarioWorkspace(model)` — delegates to existing preset, laboratory, and manual-input renderers.
- `renderIngestWorkspace(model)` — delegates to event/signal controls and their existing result renderers.
- `renderHistoryWorkspace(model)` — delegates to run history, comparisons, and scenario matrix.
- `renderTraceWorkspace(model)` — delegates to summary, top nodes, cluster summary, event feed, explainability, edge contributions, and distribution.
- `renderAccordion(id, label, body, expanded)` — presentation-only wrapper with `aria-expanded` and stable content IDs.

Preserve existing IDs (`run-scenario`, `reset-baseline`, `scenario-preset`, `event-text-input`, signal IDs, history data attributes, and matrix IDs) during the first refactor. Existing tests and event binding depend on them.

### State ownership

Keep these application-global because they affect execution, parity, current analysis, or cross-workspace coordination:

- `activeGraph`, `activeEvent`, `activeRuntimeMode`
- `manualInputs`, `selectedEventId`, `loadedLibraryScenarioId`
- `selectedNodeId`, `selectedEdgeKey`
- `runHistory`, `runCounter`, `baselineRunSnapshot`, `selectedHistoryRunId`
- `lastRenderArgs`
- `lastEventMapping`, `lastSignalResult`, `lastSignalIsLive`, `lastSignalFetchError`
- `comparisonMatrixSelection`, `scenarioMatrixRunIds`, `scenarioMatrixMessage`

Keep these as workspace-specific UI state grouped under a new `cockpitUiState` object:

```text
activeWorkspace: scenario | ingest | history | trace
workspaceCollapsed: boolean
scenarioAccordion: preset | laboratory | manual
ingestTab: event | signal
traceSection: summary | paths | explainability
inspectorCollapsedOnNarrow: boolean
railExpanded: boolean
```

`eventInputText`, `selectedFixtureSignalIndex`, and `liveSeriesIdInput` are form draft state owned by the Ingest workspace, but they must remain in durable in-memory state across full rerenders. Do not keep important draft values only in DOM nodes.

## 5. Implementation plan

### Exact recommended changes to `src/app.js`

1. Add immutable workspace constants and initialize `cockpitUiState` near the existing frontend state declarations. Do not persist it to localStorage.
2. Extract the large template inside the main render path into `renderCockpitShell`. Keep scenario computation, history-entry creation, comparison calculation, and organic-map modeling before this render boundary unchanged.
3. Replace `.macro-panel` output with `renderCommandRail`, and move its existing blocks into the four workspace renderers using the mapping above.
4. Move the existing `.event-feed` markup from the permanent map column into `renderTraceWorkspace`; do not change `renderEventFeed` data or causal semantics.
5. Keep `renderInspector`, `renderOrganicEdgeInspector`, `bindNodeSelection`, tooltip behavior, and edge/table synchronization logically unchanged. Only change their mount location and narrow-screen wrapper.
6. Split `bindScenarioControls` into small binders only if useful, but preserve the current execution handlers and request payload construction. Add `bindWorkspaceDock` and `bindCommandRail` after shell insertion.
7. Before any full `app.innerHTML` replacement, retain form draft state using the existing read functions; after replacement, render controls from state. Never reset workspace UI state in scenario Run/Reset handlers unless explicitly part of current behavior.
8. Preserve all current public DOM IDs and `data-*` attributes in phase one. Add new stable hooks such as `data-workspace`, `data-workspace-tab`, `#cockpit-workspace`, and `#selection-inspector`.
9. Keep backend/local selection (`loadScenarioData`, `fetchBackendJson`, backend run/reset/ingest/signal calls) and local parity functions untouched.
10. Keep history snapshots, report export inputs, scenario matrix calculations, thresholds, run-source labels, and the 2–6 selection rule untouched.
11. Consider a later, separate refactor to partial DOM updates. Do not combine it with this spatial rearchitecture; full rerender remains acceptable for Cockpit V0 if focus restoration and draft retention are tested.

### Exact recommended changes to `src/styles.css`

1. Replace the three-column `.app-shell` definition with named grid areas for rail, center, inspector; constrain the shell to the viewport and move scrolling into the inspector/workspace bodies.
2. Retire `.macro-panel` as a long flex column. Add `.cockpit-rail`, `.cockpit-center`, `.cockpit-command-bar`, `.cockpit-map`, `.workspace-dock`, `.workspace-tabs`, `.workspace-body`, and `.selection-inspector` layout classes.
3. Give the center column `min-width: 0`; give the map row `minmax(0, 1fr)` and the lower workspace a capped row. Preserve existing `.organic-stress-map`, node, edge, legend, tooltip, traced-role, and reduced-motion styles.
4. Add explicit independent overflow rules: inspector and workspace body may scroll; the rail and map should not become document-length surfaces.
5. Style workspace tabs as real buttons with visible active, hover, focus-visible, and disabled states. Use `aria-selected`; do not communicate state by color alone.
6. Add accordion disclosure styles without changing the form/control visual language.
7. Replace the current 1100px rule that merely moves the inspector under everything. At the mid breakpoint, use a compact rail plus narrower inspector or an inspector sheet.
8. Replace the current 760px single-column order so the map precedes workspace content. Add a sticky compact command bar only if it does not cover focused content.
9. Preserve minimum pointer targets, visible focus rings, readable inspector type, horizontal scrolling for comparison tables, and `prefers-reduced-motion` behavior.

### Changes not to make yet

- No React/Vite rewrite, module-system migration, design-system dependency, routing, database, persistence, authentication, or new backend route.
- No propagation, mapping, normalization, report, history, comparison, or confidence math changes.
- No new scenario or ingestion capability.
- No draggable/resizable panels in V0; use deterministic open/collapsed sizes.
- No URL/localStorage persistence for workspace state.
- No redesign of the organic map geometry or inspector evidence content during the shell refactor.
- Do not rename existing selectors until tests have been migrated to role/data-hook assertions in a later, isolated pass.

## 6. Testing plan

### Existing tests at risk

The Python backend, adapter, FRED, calibration, and propagation tests should be unaffected if the boundary is respected. The highest-risk tests are DOM-harness tests that inspect the full rendered HTML and query fixed IDs:

- `tests/eventIngestion.test.ts`
- `tests/externalSignal.test.ts`
- `tests/runHistory.test.ts`
- `tests/reportExport.test.ts`
- `tests/organicStressMap.test.ts`
- `tests/scenarioLibrary.test.ts`

Risks include inactive workspace content no longer being in the HTML, fixed selectors not being mounted, synthetic test DOMs not implementing tab interactions, and text assertions moving behind collapsed content. Preserve IDs and either render inactive panels with the `hidden` attribute or update the harnesses to activate a workspace before querying. Prefer the latter long-term; phase one may use hidden mounted panels to minimize regression risk and preserve draft state.

### New automated UI tests

- Default shell renders the map, mode indicator, Run, Reset, inspector, and Scenario workspace.
- Exactly one primary workspace has `aria-selected="true"`; switching changes visibility without changing execution state or draft inputs.
- Event and Signal tabs retain their inputs/results after switching away and back.
- Running and resetting from the persistent command rail produce the same values and disabled states as before.
- History selection, export, 2–6 comparison selection, and matrix construction work after workspace switching.
- Node and tendril selections update the inspector without changing the active workspace.
- Backend-unavailable boot still exposes all local-fallback controls; live FRED remains disabled with its explanation.
- Keyboard tests cover workspace tabs, accordions, map nodes/edges, focus visibility, and focus restoration after rerender.
- A structural assertion verifies the map occurs before the active workspace in narrow-layout DOM order.

Do not replace behavioral assertions with snapshots alone. Add a small DOM contract helper that can click workspace/tab controls so tests validate reachability, not merely string presence.

### Manual browser checks

Run every check in Backend mode and Local fallback mode, plus direct-open `file://` where currently supported:

1. Initial baseline: map is dominant; runtime state and boundary are visible; Scenario is active.
2. Preset run, manual-input run, Scenario Laboratory load/run, and Reset Baseline.
3. Mapped event, unmapped event calm result, static signal, unmapped signal, live FRED disabled in fallback, and calm inline live-fetch failure in backend mode.
4. Switch workspaces before and after each action; confirm drafts, results, selection, history, and comparison choices survive.
5. Select nodes and tendrils; verify inspector content, tooltips, keyboard activation, edge-contribution synchronization, and selected-run change markers.
6. Build history comparisons and matrix, export reports, and confirm no scenario rerun or active-state mutation.
7. Check 1440px, 1200px, ~900px, 760px, and 320–390px widths; map must precede long forms on narrow screens.
8. Check independent scrolling, zoom at 200%, long labels/messages, focus order, reduced motion, and browser console errors.

Verification gate: run `npm.cmd test` and the backend suite separately, then record exact counts and browser results in `WORKLOG.md`/`CURRENT_STATE.md`.

## 7. Risk assessment

### Scenario execution

The largest risk is moving controls while continuing to read values directly from DOM nodes that are hidden, unmounted, stale, or duplicated. That can silently restore default inputs, change preset precedence, or break the library/manual override rule. Preserve one canonical control instance and synchronize drafts into state before rerender.

Reset is also fragile: it intentionally resets preset/manual/library state, clears active comparison selection, and preserves run history. A generic “reset workspace” helper must not broaden those semantics.

### Local fallback

Fallback can break if the refactor assumes backend-shaped `scenarioView`, confidence values, or live-signal availability. Keep null-safe renderers and the existing local mapping/normalization/propagation paths. Never make workspace mounting conditional on backend availability; only the existing live-fetch control is mode-gated.

### Backend mode

Backend mode can break through altered request payloads, renamed selectors used by value readers, double-bound handlers, or a dock rerender that triggers a second request. The shell refactor must not touch route choice, timeouts, payload precedence, response normalization, or error handling.

### Usability regression disguised as polish

- Hiding Run/Reset, runtime mode, research boundary, map legend, or selected-item identity.
- Making every section collapsed so researchers must hunt before every run.
- Auto-switching workspaces on map selection and destroying spatial continuity.
- Using icon-only rail controls without labels/tooltips and accessible names.
- Making the lower dock too tall, leaving the map technically central but practically cramped.
- Applying sticky panels that trap scrolling or obscure focused controls on narrow screens.
- Splitting related input and result states across separate workspaces.

## 8. Final implementation prompt

```text
Implement Economic Mycelium Research Cockpit V0 using docs/architecture/research-cockpit-v0.md as the governing UI specification.

This is a spatial/interface rearchitecture only. Preserve every current behavior and all backend/local-fallback parity. Do not add or remove product features. Do not alter propagation, scenario precedence, event mapping, external-signal normalization, FRED boundaries, history snapshots, comparisons, report export, thresholds, backend routes, or data contracts.

Before editing, read CURRENT_STATE.md, WORKLOG.md, PROJECT_DOCTRINE.md, AGENTS.md, docs/architecture/blended-research-synthesis-v0.md, and the cockpit spec. Map current selectors and tests first.

Build a thin persistent command rail/top bar, a dominant center Organic Stress Map, a readable right inspector (narrow-screen sheet), and one lower workspace with Scenario, Ingest, History, and Trace navigation. Run Scenario, Reset Baseline, runtime mode, current state, research boundary, map legend, and selected-item identity must remain immediately available. Move existing controls and results into the workspaces exactly as specified. Preserve form drafts and workspace state across the app's full rerenders.

Keep existing DOM IDs and data attributes during this implementation. Add accessible workspace/tab hooks, aria-selected/aria-expanded semantics, keyboard operation, visible focus, and deterministic narrow-screen DOM order with the map before long workspace content. Do not migrate frameworks, add dependencies, add persistence, implement draggable panels, or redesign map geometry.

Work in small checkpoints:
1. Add cockpit UI state and shell renderers without changing execution logic.
2. Move existing renderers into Scenario/Ingest/History/Trace workspaces.
3. Add layout/responsive CSS.
4. Update/add behavioral UI tests for workspace reachability and state retention.
5. Run the complete JS and backend suites.
6. Manually verify Backend mode, Local fallback mode, and direct-open fallback at desktop and narrow widths, including every existing run/ingest/history/inspector flow.

Stop and report rather than changing an engine or backend contract to make the layout pass. At completion, add exact verification results to WORKLOG.md and set CURRENT_STATE.md accurately.
```

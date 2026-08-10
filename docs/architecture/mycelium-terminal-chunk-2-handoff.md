# Economic Mycelium Terminal Composition, Chunk 2 Handoff

Status: complete as of 2026-08-02. This document remains the governing scope and closure record; it does not authorize Chunk 3.

Reference image: `C:/Users/Mark/Downloads/Gemini_Generated_Image_a5oszaa5oszaa5os.png`.

Governing files:

- `AGENTS.md`
- `PROJECT_DOCTRINE.md`
- `CURRENT_STATE.md`
- `WORKLOG.md`
- `docs/architecture/blended-research-synthesis-v0.md`
- `docs/architecture/mycelium-terminal-ui-bridge-v0.md`
- `docs/architecture/mycelium-terminal-build-command.md`

## Entry state

Chunk 1 is complete. The uncommitted working tree already contains the Session 43 terminal header and honest telemetry rail plus the Chunk 1 dark-shell, density, focus, responsive, and reduced-motion work. Preserve those changes. Do not rebuild the shell from `HEAD` or discard the dirty tree.

The current browser evidence is recorded in `WORKLOG.md`: Backend and Local fallback modes passed at 1366x768 and 1280x800, the map is taller than the lower workspace, narrow reflow has no horizontal overflow, and scenario telemetry remains identical across runtime modes.

## Objective

Reshape the existing content into a clearer terminal composition without adding product capability:

1. quiet left context/navigation rail;
2. dominant center causal map;
3. readable right telemetry and selected-node stack;
4. compact lower instrumentation using the existing run strip and workspace dock.

This is a composition pass. Reuse current content, current values, current controls, and current data contracts.

## Builder command

```text
Implement only Chunk 2, Terminal Composition.

Read the governing files and inspect the existing uncommitted Chunk 1 diff first.
Treat the reference image as visual direction, not a feature checklist.

Recompose only existing content into a clearer left/context, center-map,
right-telemetry/selection, and compact-bottom hierarchy. Preserve existing IDs,
data attributes, scenario logic, causal trace, backend/local-fallback parity,
direct-open behavior, keyboard behavior, and honest metric derivations.

Do not alter map node layout, map hierarchy, cluster atmosphere, tooltip placement,
root-shock glow, selection styling, or the map legend; those are Chunk 3.
Do not add Cycle, Sync, Data Layers, Capital Flows, regime probabilities,
ticker/watchlist data, adaptive mode, market moves, or new units; those require
separate truth-backed data work in Chunk 4.

Add focused composition/accessibility tests, run the full verification suite,
perform real-browser checks in Backend and Local fallback modes, and update
WORKLOG.md and CURRENT_STATE.md with literal evidence before closing the chunk.
```

## In scope

### 1. Desktop region hierarchy

- Keep `.terminal-header` full-width and visually separate from the working regions.
- Keep `.cockpit-rail` as the left context/navigation surface.
- Keep `.cockpit-map` as the largest and strongest center surface at 1366x768.
- Keep the existing `.current-run-strip` and `.workspace-dock`, but compose them as compact instrumentation below the map rather than peers competing with it.
- Keep `#selection-inspector` as the right region and retain the existing telemetry and selected-node content inside it.
- Reuse the current shell elements. Do not add a fourth desktop column.

### 2. Right-rail readability and scroll ownership

- Make telemetry and selected-node detail read as two intentional sections, not one long clipped panel.
- Give selected-node detail an obvious, usable scroll affordance when its stat tiles exceed the viewport height. A stable scrollbar gutter or equally clear visual cue is acceptable.
- Ensure the same selected node always exposes the same detail structure; viewport height may change what is initially visible, but it must not look like data disappeared.
- Prevent selected-node tiles from appearing cut off at the bottom edge.

### 3. Sector Exposure label access

- Current heatmap labels use ellipsis and pointer-only `title` text. Keep the compact grid, but make every full cluster name available without requiring a mouse.
- Acceptable solutions include readable wrapping or a keyboard-focusable cell with an accurate accessible name and visible focus state.
- Preserve the exact derived cluster stress values and ordering from `computeClusterExposure()`.

### 4. Passive runtime-state clarity

- `Backend mode` and `Local fallback mode` are status, not actions. They must not look like clickable controls.
- Prefer one primary mode indicator. If the duplicate map-header indicator remains, make it subordinate while keeping both labels truthful and synchronized through `getRuntimeModeLabel()`.
- Do not add click handlers, selectors, or mode-switch behavior.

### 5. Responsive composition

- Preserve the narrow order: header and command context first, map before long-form inspector/workspace content.
- Preserve the Chunk 1 status-chip wrapping fix.
- Keep telemetry, inspector, run summary, and workspace reachable without horizontal page scrolling.

## Claude audit triage for this chunk

| Audit observation | Chunk 2 ruling |
| --- | --- |
| Sector Exposure labels truncate | In scope: provide full keyboard-accessible names or readable wrapping. |
| Right-rail tiles appear cut off | In scope: clarify scroll ownership and bottom-edge affordance. |
| Rates appears to show different tile counts | Treat as composition/scroll visibility, not a data-contract change. |
| Local fallback mode looks actionable | In scope: strengthen passive-status styling and hierarchy. |
| Dense node overlap/equal weight | Out of scope: Chunk 3 map hero. |
| Weak cluster headers/root shock/selection | Out of scope: Chunk 3 map hero. |
| Tooltip and legend overlap nodes | Out of scope: Chunk 3 map hero. |
| Missing normalized 0-1 scale explanation | Out of scope: Chunk 3 map communication. |
| Missing Cycle/Sync/Data Layers/instruments | Out of scope and unsupported: Chunk 4 data slices only. |
| Missing keyboard focus in screenshots | Not a confirmed defect; Chunk 1 live checks found the 2px focus ring. Preserve it. |

## No-touch boundaries

Do not change:

- backend routes, contracts, scenario math, propagation math, causal traces, or sample data;
- `computeClusterExposure()` calculations or Stress Propagation Index derivation;
- map node coordinates, LOD membership, tendril geometry, role assignment, tooltip content, legend semantics, root/direct/downstream logic, or WebGL behavior;
- run-history, ingestion, reports, plugins, anomaly, freshness, Monte Carlo, regional contagion, or other workspace workflows;
- existing IDs and `data-*` hooks used by tests and navigation;
- the normalized 0-1 stress model or research-safe language;
- unsupported reference-image metrics or implied live-market functionality.

The pre-existing hardcoded Freshness SLA status defect remains separate follow-up work. Do not fold it into this composition chunk.

## Likely implementation surface

- `src/app.js`
  - `renderShell()` composition only;
  - `renderSelectionInspector()` structure only;
  - `renderTelemetryRail()` accessibility markup only if needed;
  - preserve all data derivation and event-binding behavior.
- `src/styles.css`
  - shell regions, right-rail scroll ownership, compact lower instrumentation, passive mode styling, focus treatment, and responsive ordering.
- focused existing UI test files or a narrowly named new composition test file.
- `WORKLOG.md`, `CURRENT_STATE.md`, and this handoff/build brief at closure.

## Acceptance criteria

### Visual composition

- At 1366x768 and 1280x800, the map is the largest visual region and remains fully clickable.
- The left rail, map, right rail, current-run summary, and workspace controls are all visibly distinct.
- The right rail shows both telemetry and the beginning of selected-node detail without making lower details appear permanently missing.
- Sector Exposure full labels are available to pointer and keyboard users.
- No right-edge or bottom-edge panel clipping and no horizontal page overflow.
- Runtime mode reads as passive state, not a button.

### Behavior preservation

- Backend baseline and scenario execution still use backend results.
- Local fallback baseline and scenario execution still work with the backend stopped.
- Scenario telemetry remains equal across modes for the same input.
- Workspace tabs, collapse/expand, accordions, drafts, node selection, LOD toggles, and 2D/3D toggles still work.
- Direct-open fallback tests remain green.

### Accessibility and responsive behavior

- Visible keyboard focus remains at least the existing 2px `#9ae4d1` treatment.
- Any newly focusable telemetry cell has a meaningful accessible name and visible focus.
- Reduced-motion behavior remains intact.
- Narrow layout remains usable at 800x900.
- Verify native 200% zoom when the selected browser exposes it; otherwise record the browser limitation and test the equivalent 683px CSS reflow width without horizontal overflow.

### Required verification

```powershell
npm.cmd test
node --check src/app.js
git diff --check
```

Real-browser evidence must cover:

1. 1366x768 Backend baseline and scenario;
2. 1280x800 Backend baseline and scenario;
3. 1366x768 Local fallback baseline and scenario;
4. 1280x800 Local fallback baseline and scenario;
5. keyboard traversal through the rail, map controls, telemetry labels, inspector, and workspace tabs;
6. narrow layout, reduced motion, and 200% or equivalent reflow;
7. console warnings/errors and document overflow geometry.

## Completion and next handoff

Chunk 2 closes only after code, tests, browser evidence, `WORKLOG.md`, and `CURRENT_STATE.md` agree. Claude may audit the final diff and screenshots, but audit approval is not implementation, push, or merge authorization.

Closure evidence: the final implementation passed 108 JavaScript and 151 backend tests plus syntax/diff checks. Backend and Local fallback baseline/scenario behavior matched at 1366x768 and 1280x800 (`0.32` baseline average stress, `0.35` scenario average stress, `65%` scenario health, SPI `35`, Rates most pressured), with exact document/viewport dimensions and zero console warnings/errors. The map remained taller than the compact workspace, selected detail had independent stable-gutter scrolling, every Sector Exposure label was visible and keyboard-addressable, passive Local fallback status no longer widened the left rail, narrow and 683px-equivalent reflow had no horizontal overflow, and live LOD/2D/3D/node/workspace interactions passed. `CURRENT_STATE.md` and `WORKLOG.md` contain the measured geometry and accessibility evidence.

Do not begin Chunk 3 from this handoff. Chunk 3 should receive a separate approved brief covering map hierarchy, node collision strategy, cluster labels, tooltip/legend placement, root-shock emphasis, selection emphasis, and normalized-stress explanation.

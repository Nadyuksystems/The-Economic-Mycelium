# Multi-Scenario Comparison V0

Multi-Scenario Comparison V0 answers one question: across several already-run scenarios, which nodes are stressed no matter which scenario ran? It is derived entirely from already-stored Run History data. It does not rerun any scenario, does not recompute stress, and adds no new backend contract.

## What it builds

A sidebar Run History control lets the user check "Compare" on 2 to 6 existing runs, then click "Build Comparison Matrix." The result is a scenario × node stress table:

- **Columns** are the selected runs, in the order they were selected, labeled with each run's existing `label`.
- **Rows** are the union of node ids appearing in any selected run's `topStressedNodes` (each run contributes at most its own top 4, so the row count is bounded to at most 4×N for N selected runs — never a full-graph scan).
- **Cell values** are read directly from each run's already-stored `nodeStress` map (`nodeStress[nodeId] ?? 0`). No cell value is recalculated.
- A row is flagged a **universal pressure point**, highlighted and badged, when its node id appears in `topStressedNodes` for every selected run. This reuses the existing top-4 definition of "stressed" from Scenario Run History + Comparison V0 (Session 11); it does not invent a new stress threshold.

## Why this shape

Session 11 already built pairwise run comparison (`buildRunComparison`) driven by a generic `diffByKey` helper, and every run recorded in `runHistory` already carries `nodeStress` (full per-node stress map), `topStressedNodes` (top 4), and a `label` suitable for a column header. This session is additive to that existing subsystem, not a new one: `buildScenarioMatrix` in `src/app.js` reads those same stored fields; it introduces no new run-history fields, no new engine math, and no new backend route.

The render function (`renderScenarioMatrix`) follows the same `report-table` / `table-scroll` / `escapeHtml` pattern already used in `src/reportExport.js`, so the matrix's markup and escaping conventions match the rest of the app. It uses `formatStress`, the equivalent numeric formatter already used everywhere else in `src/app.js` (the report module's `formatNumber` is local to that module).

## Selection and lifecycle

- Selection is a plain `Set` of run ids (`comparisonMatrixSelection`), capped at `SCENARIO_MATRIX_MAX_RUNS` (6). Checking a 7th run is rejected with a status message rather than silently dropping an earlier selection.
- "Build Comparison Matrix" validates 2–6 selected runs (`SCENARIO_MATRIX_MIN_RUNS` / `SCENARIO_MATRIX_MAX_RUNS`) before building; an invalid count shows a plain status message and no table.
- The matrix reflects a snapshot of the run ids selected at the moment "Build Comparison Matrix" was clicked (`scenarioMatrixRunIds`), not a live view of the checkboxes — checking or unchecking after building does not change the rendered table until the button is clicked again.
- Reset Baseline clears the matrix selection and any built matrix (same as it already clears the pairwise comparison's `selectedHistoryRunId`), but — like the rest of Run History — never clears `runHistory` itself.
- Like all of Run History and Comparison, this is in-session browser memory only: nothing is persisted across reload, and nothing is exported (out of scope for this session).

## Explicitly out of scope

- No export/report generation for the matrix (in-app panel only).
- No new engine math, no new backend route, no persistence across reload.
- No comparison of more than 6 runs.
- No changes to existing Run History, Comparison, Scenario Laboratory, or Report Export behavior.

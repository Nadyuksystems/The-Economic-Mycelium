# Exportable Scenario Report V0

Session 12 makes existing scenario-run output portable, reviewable, and auditable. It adds no new analytical engine: every exported report is a formatted view of a scenario run the app already computed and stored in Run History.

## What It Does

Each row in Run History (Scenario Run History and Comparison V0) now has an **Export report** button. Clicking it generates a standalone HTML file for that exact stored run and triggers a browser download. This works for:

- The currently active run.
- Any historical run in the session's Run History list, without rerunning it.
- Backend-mode runs and Local-fallback-mode runs alike.

Exporting is read-only. It does not touch Run History, the active scenario, baseline state, or storage keys, and it does not call the backend, re-map an event, or recompute a causal trace.

## Why Stored Snapshots, Not Reruns

The report generator only reads data already attached to the run-history entry at the moment the run was recorded (`buildRunHistoryEntry` in `src/app.js`). Re-deriving a historical run from current graph/rules state would silently substitute today's computation for the run the user actually saw, which the session's data-integrity requirements forbid. So each history entry carries:

- The event that produced it (id, label, shocks, confidence).
- Baseline and current node arrays, the graph's edges, and the edge impacts from that propagation.
- The backend `ScenarioViewModel` (`scenarioView`) when the run came from `Backend mode`, or `null` in `Local fallback mode`.
- The organic-stress-map role/reason/confidence data already computed for that render (`organicMap`).
- The execution mode, manual inputs, mapped event inputs, raw event text, selected preset, and propagation options in effect for that run.

## Architecture

- **`src/reportExport.js`** — a standalone, framework-free module loaded before `src/app.js`:
  - `buildScenarioReportModel(run, generatedAt?)` — pure function. Converts a stored run-history entry into a stable, deterministic report view model (all sections, fully normalized). When `run.scenarioView` is present (Backend mode) it uses the backend's own top-stressed-nodes, cluster summary, causal-trace paths, event feed, and baseline changes. When absent (Local fallback) it derives equivalent structures from the same stored nodes/edges/organic-map data the UI already rendered from — no new stress math.
  - `renderScenarioReportHtml(reportModel)` — pure function. Serializes the model into one self-contained HTML document (embedded CSS, no external requests).
  - `buildReportFileName(reportModel)` — pure function. Produces the sanitized download filename.
  - `downloadScenarioReport(run, options?)` — the only browser-dependent piece. Builds the model, renders the HTML, and triggers a `Blob` + anchor-click download. Returns `{ ok, filename }` or `{ ok: false, error }`.
- **`src/app.js`** wiring is minimal: `buildRunHistoryEntry` attaches the raw snapshot fields listed above to each recorded run, `renderRunHistoryRow` adds the per-run **Export report** button, and `exportRunReport(runId)` looks the run up in `runHistory`, calls `downloadScenarioReport`, and writes a one-line status message to `#export-status`. It never calls `renderShell`/`renderScenario`, so exporting cannot re-render the app or add a new history entry.

`buildScenarioReportModel` and `renderScenarioReportHtml` are plain, dependency-free functions — they are unit tested directly in `tests/reportExport.test.ts` without a browser.

## Report Contents

The exported HTML always contains, in this fixed order:

- **A. Report Header** — scenario name, run id, execution mode, run timestamp, report-generation timestamp, version label.
- **B. Executive Snapshot** — node/edge/cluster/path/event counts and the highest-stress node and cluster.
- **C. Scenario Inputs** — raw user text, manual inputs, system-mapped inputs, and the final event/shocks used, kept as distinct fields.
- **D. Modeled Network State** — every node (baseline/current stress, change, band, confidence) and every edge (weight, direction, modeled impact, confidence).
- **E. Top Stressed Nodes** — ranked, with cluster, baseline change, confidence, and driver.
- **F. Cluster Summary** — aggregate stress, node count, baseline change, status.
- **G. Causal Trace** — modeled causal paths, explicitly labeled as modeled, not established causation.
- **H. Event Feed** — the stored event-feed entries in their original order.
- **I. Baseline Comparison** — the selected run against its own baseline (not against another run).
- **J. Method and Limitations** — fixed disclaimer text (see below).
- **K. Machine-Readable Appendix** — the stored run snapshot as formatted, escaped JSON.

## Determinism

Given the same stored run, `buildScenarioReportModel` and `renderScenarioReportHtml` produce byte-identical output except for the `generated_at` timestamp in the header, which is explicitly labeled report metadata. Node, edge, cluster, causal-path, and event-feed ordering is fixed by the stored data (backend ordering when present, otherwise a stable stress-descending / id-tiebreak sort). Numbers use fixed two-decimal formatting; there is no locale-dependent output.

## HTML as the Canonical V0 Export Format

The report is a single `.html` file: embedded CSS only, no external scripts, stylesheets, fonts, or CDN references, and no network calls once downloaded. It can be opened directly from disk, saved, and printed. To get a PDF, use the browser's native **Print → Save as PDF**; the report's CSS includes `@media print` rules (page-break controls around major sections, repeated table headers) for that path. No PDF-generation dependency was added.

## Backend and Local-Fallback Parity

The export path is entirely frontend-local. It never requires a live backend connection, so it works the same way whether the run came from `Backend mode` or `Local fallback mode` (including when `index.html` is opened directly as a `file://` URL with no server running at all).

## Security

- Every dynamic string (scenario/event labels, node/cluster names, event text, causal-path explanations, JSON appendix values) is passed through `escapeHtml` before being placed in the HTML output — no `innerHTML` of untrusted strings is ever unescaped.
- The JSON appendix is rendered inside a `<pre>` block as HTML-escaped text, not inside a `<script>` tag, so it cannot execute even if it contains script-like substrings.
- Download filenames are built from a slugified scenario name and run id (`[a-z0-9-]` only, length-capped), with safe fallbacks when either is missing.

## Known Limitations

- V0 does not attempt to reproduce the interactive organic stress-map visualization; the report uses structured tables for network state and causal paths instead.
- Older run-history entries created before this session (not possible today, since this ships with the run-history feature in the same session set, but relevant for future incompatible changes) degrade gracefully: missing fields render as "Not available" rather than throwing.
- There is no aggregate/global confidence score in the Executive Snapshot because the system does not currently compute one; this is stated in the report rather than invented.

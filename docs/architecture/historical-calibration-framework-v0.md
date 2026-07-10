# Historical Calibration Framework V0

Historical Calibration Framework V0 validates the existing engine's causal
routing against documented, human-written historical expectations. It does
**not** predict real-world market outcomes, does **not** backtest prices, and
adds **no new propagation logic**. It is a regression guard for one question
only: *given a stress input shaped like a documented historical episode, does
the unmodified graph route stress the way a human says it should?*

## What this is not

- Not a backtest against real market/price data.
- Not a forecast or prediction of future events.
- Not a new scoring, confidence, or ML model. Every check is a plain set
  overlap or ordered-subsequence comparison.
- Not a change to `backend/scenario.py`, `backend/contracts.py`, or any
  existing node/edge in `src/data/economicGraph.json`.

## Shape

Historical scenarios reuse the existing `EconomicEvent`/`EventShock` input
shape (`backend/contracts.py`) — no new input schema. Each entry in
`backend/historical_scenarios.py` pairs an `EconomicEvent` with a
`HistoricalExpectation`:

- `expected_stressed_nodes`: node ids a human expects to appear among the
  scenario's `top_stressed_nodes`.
- `expected_clusters`: cluster ids a human expects to appear among the
  scenario's top clusters by average stress.
- `expected_causal_pathway`: an ordered list of node ids a human expects the
  engine's `causal_trace` to reach, in that relative order (not necessarily
  contiguous — a valid subsequence of the graph's actual `effect_order`
  progression is enough).
- `notes`: the documented historical reasoning, including any known
  limitations of what V0's small sample graph can and cannot demonstrate.

`backend/calibration.py` exposes one pure function,
`calibrate(scenario_view, expected) -> CalibrationResult`, that diffs an
already-computed `ScenarioViewModel` (produced by the unmodified
`run_scenario`) against the expectation:

- **Stressed nodes**: set overlap between `expected_stressed_nodes` and the
  ids in `scenario_view.top_stressed_nodes`.
- **Clusters**: set overlap between `expected_clusters` and the top-`N`
  clusters (`N = len(expected_clusters)`) of `scenario_view.cluster_stress_summary`.
- **Causal pathway**: `scenario_view.causal_trace.node_changes` with
  classification `direct` or `downstream` are stable-sorted by
  `effect_order`; `expected_causal_pathway` must appear in that list as an
  ordered subsequence.

Each dimension gets its own verdict (`match` / `partial` / `mismatch`); the
overall `CalibrationResult.verdict` is the worst of the three. No dimension
is weighted, fuzzy-matched, or scored numerically beyond this.

## V0 historical scenarios

1. **2008 Housing Crisis** (`2008-housing-crisis-v0`) — direct shocks to
   Housing, Credit, Regional Banks, and Homebuilders. Expects those four as
   the most-stressed nodes, the Credit Cycle / Credit Intermediaries / Rate
   Sensitive clusters most elevated, and a routed downstream path from
   Housing through Homebuilders into Labor via the existing
   construction-employment edge.
2. **1973 Oil Shock** (`1973-oil-shock-v0`) — direct shocks to Energy and
   Commodities. Expects those two plus downstream Inflation as the
   most-stressed nodes, the Input Costs / Price Level clusters most
   elevated, and a routed path Energy → Commodities → Inflation via the
   existing input-cost-pass-through edges. The pathway deliberately stops at
   Inflation: V0's graph has only a weak (`weight 0.1`) Inflation → Rates
   policy-reaction edge, so a further hop into Rates is not a reliably
   material result at the engine's default 2-wave propagation depth and is
   not asserted here.

Both scenarios use only nodes, edges, and clusters that already exist in
`src/data/economicGraph.json`. No new graph elements were added for this
framework.

## Result

`tests/historical_calibration_test.py` runs both scenarios through the real,
unmodified engine and asserts `match` verdicts on all three dimensions for
both, plus targeted negative-path tests (a stressed node that's never
reached, a pathway node the engine never routes to, a reversed pathway
order) proving the comparator correctly reports `partial`/`mismatch` rather
than always reporting `match`. See `CURRENT_STATE.md` and the Session 15
entry in `WORKLOG.md` for the concrete calibration output.

## Limitations

- Two scenarios is a V0 starting point, not full historical coverage.
- The graph is a 12-node stylized sample, not a calibrated macro model;
  "match" here means "the existing toy graph routes stress the way a human
  says it should," not "this matches what actually happened in 2008 or
  1973."
- The `expected_causal_pathway` check accepts non-contiguous subsequences by
  design (it validates relative ordering of reached nodes, not that every
  intermediate hop is asserted), so it cannot catch every possible routing
  error — only ones that violate the specific ordered claims a human wrote
  down.

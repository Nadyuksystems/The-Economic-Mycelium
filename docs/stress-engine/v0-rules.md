# Stress Engine V0 Rules

Economic Mycelium V0 is a private macro stress visualization prototype. It uses local sample JSON only and does not connect to real APIs, databases, OpenBB, or market-data terminals.

## Node Model

Each economic node represents a simplified macro, financial, sector, or sentiment pressure point.

Required fields:

- `id`: stable machine-readable identifier.
- `label`: display name.
- `type`: broad node category.
- `cluster`: grouping used for future filtering and layout.
- `stress`: current stress signal from 0 to 1.
- `liquidity`: local liquidity condition score.
- `inflation_heat`: local price-pressure score.
- `credit_stress`: local credit-pressure score.
- `volatility`: local instability score.
- `growth_pressure`: local pressure on growth or activity.
- `resilience`: stress points subtracted each propagation wave.
- `description`: concise interpretation of the node.
- `evidence`: local sample evidence notes.

The V0 graph has exactly these 12 nodes: Rates, Liquidity, Inflation, Credit, Housing, Labor, Energy, Commodities, Consumer, Regional Banks, Homebuilders, and Market Sentiment.

## Edge Model

Each edge describes a stylized transmission channel between nodes.

Required fields:

- `source`: source node id.
- `target`: target node id.
- `relationship_type`: machine-readable relationship label.
- `weight`: strength of the branch from 0 to 1.
- `delay`: propagation wave when the branch first becomes active.
- `confidence`: confidence in this simplified local relationship from 0 to 1.
- `direction`: `pressure` increases target stress; `relief` reduces target stress.
- `explanation`: human-readable branch explanation.

## Stress Formula

For each propagation wave, the engine computes:

```text
new_stress = prior_stress * decay + direct_shock + weighted_neighbor_stress * sensitivity - resilience
```

The result is clamped to the 0 to 1 range.

V0 defaults:

- `decay = 0.92`
- `sensitivity = 0.4`
- `steps = 2`

Neighbor stress is calculated from active incoming edges:

```text
weighted_neighbor_stress = sum(source_prior_stress * edge.weight * edge.confidence * direction_multiplier)
```

`direction_multiplier` is `1` for `pressure` and `-1` for `relief`.

## Simulated Fed-Rate Event

The included event is `Fed rate hike`.

It originates at the Rates node and applies the largest direct shock there. The first wave also adds local sample pressure to Housing, Credit, Regional Banks, Homebuilders, and Liquidity. Consumer pressure appears with a delay. Labor pressure is mainly delayed through the Consumer and Homebuilders branches.

Expected V0 behavior:

- Rates reaches extreme stress.
- Housing reaches high stress.
- Credit reaches elevated stress.
- Regional Banks reaches elevated stress.
- Homebuilders reaches high stress.
- Consumer reaches moderate delayed stress.
- Labor shows mild delayed stress.
- Liquidity remains stable or only slightly pressured.

## Research Boundary

This prototype does not provide market-action instructions, account-position guidance, valuation calls, or market-clock claims. It is not calibrated to live market data. It is a private visualization of a simplified macro graph using sample data only.

The UI and engine should avoid financial-advice language. Future versions can add better data provenance and scenario controls, but the product should remain a stress visualization and research tool rather than a market-action application.

## Next Build Items

- ~~Add scenario presets beyond the Fed-rate shock.~~ Done in Session 9: `port-strike-v0` and `risk-off-sentiment-v0` presets, selectable via the sidebar and `ScenarioRunRequest.event_id`.
- Add editable local JSON controls for node and edge assumptions.
- Add side-by-side baseline versus scenario comparison.
- ~~Add per-edge contribution tables and branch-level explanations.~~ Done in Session 9: Edge Contributions table in the Explainability panel.
- Add import validation for local sample graph files.
- Add a future data-ingestion boundary without introducing API keys or live-data dependencies in V0.

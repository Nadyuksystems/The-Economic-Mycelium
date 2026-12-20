# Economic Mycelium Terminal Composition, Chunk 3 Handoff

Status: approved for Feel-Real Phase C implementation (2026-08-17).

Governing files:

- `AGENTS.md`
- `PROJECT_DOCTRINE.md`
- `docs/architecture/blended-research-synthesis-v0.md`
- `docs/architecture/mycelium-terminal-chunk-2-handoff.md`
- `docs/architecture/mycelium-terminal-ui-bridge-v0.md`

## Objective

Make one material shock readable in under five seconds on a 1366x768 desktop: root → traced tendrils → top exposed clusters, while calm states stay calm. Composition and emphasis only — no new metrics, no Chunk 4 data panels.

## In scope

1. **Node hierarchy / collisions** — keep compact LOD cards; raise z-index for root/direct/selected; avoid label clipping where CSS can help without changing layout coordinates.
2. **Cluster labels** — make organic-region titles more legible (contrast, weight); keep aria-hidden decorative layer.
3. **Root and selection emphasis** — stronger root marker/glow; selected node ring remains distinct from stress color.
4. **Tooltip / legend placement** — keep legend inside the map bottom edge; ensure hover popover does not cover the legend on typical laptop heights.
5. **Normalized-stress communication** — legend note that node scores are 0–1 normalized stress exposure, not prices or advice.

## Out of scope

Capital Flows, Regime Probabilities, Cycle/Sync, Data Layers, ticker/watchlist, adaptive mode, React rewrite, primary 3D path.

## Done when

At 1366x768, a Fed-rate or oil shock shows an obvious root body, traced edges, and readable cluster atmosphere without hunting; baseline remains calm; automated map/composition tests stay green.

# Economic Mycelium — Mockup-to-Production UI Bridge (V0)

Status: research and architecture handoff (Antigravity / Hermes track). No runtime implementation in this session.

Governing constraints: [PROJECT_DOCTRINE.md](../../PROJECT_DOCTRINE.md), [blended-research-synthesis-v0.md](./blended-research-synthesis-v0.md), [research-cockpit-v0.md](./research-cockpit-v0.md), [research-cockpit-v0-visual-language.md](./research-cockpit-v0-visual-language.md).

Reference visuals: high-fidelity “ECONOMIC MYCELIUM” terminal mockups (focused Housing–Rates–Credit subcluster; global macro view with telemetry rails). Saved locally at [assets/economic-mycelium-terminal-mockup.jpg](./assets/economic-mycelium-terminal-mockup.jpg).

---

## 1. Visual & UI anatomy breakdown

### 1.1 Mockup component hierarchy (target product shell)

The mockups describe a **full macro intelligence terminal**, not the current **research cockpit**. Map mockup regions to intended modules (React/Next.js names are the target stack from synthesis; today’s app is vanilla JS — see §4).

```text
EconomicMyceliumApp
├── HeaderBar
│   ├── BrandMark / Title
│   ├── SystemClock (UTC)
│   ├── CycleBadge ("2025-05 Late Expansion")
│   ├── MycelialHealthChip (%, Growing/Stable)
│   ├── SignalModeSelect (Adaptive | …)
│   └── SyncStatusChip (%)
├── AppShell (grid)
│   ├── NavSidebar
│   │   ├── NavItem[] (Mycelium, Global View, Overview, Regimes, …)
│   │   └── DataLayersPanel (Monetary, Fiscal, Real Economy, … toggles)
│   ├── MainStage
│   │   ├── MyceliumGraphCanvas (hero)
│   │   │   ├── GraphWebGLLayer | GraphCanvasLayer
│   │   │   ├── ClusterHullLayer (RATES, HOUSING, CREDIT, …)
│   │   │   ├── NodeSpriteLayer (macro + ticker entities)
│   │   │   ├── EdgeStrandLayer (glowing tendrils)
│   │   │   ├── StressPulseOverlay (bottleneck rings)
│   │   │   └── FloatingEventAnchors ("Fed Rate Hike" cards)
│   │   └── GraphContextCard (cluster drill-down metrics)
│   ├── TelemetrySidebar (right stack)
│   │   ├── StressPropagationIndex
│   │   ├── SectorExposureHeatmap
│   │   ├── CapitalFlows
│   │   ├── RegimeProbabilities
│   │   └── RadarAnalysis (Rates pentagon)
│   └── BottomTelemetryBar
│       ├── LiveEventFeed
│       ├── LiveTickerRibbon
│       └── WatchlistTable
└── CommandOverlays (modals / drawers — scenarios, workbench — not fully shown)
```

### 1.2 Current implemented hierarchy (Research Cockpit V0)

```text
#app (.app-shell)
├── .cockpit-rail (CommandRail)
├── .cockpit-main
│   ├── .map-header / .cockpit-command-bar
│   ├── .graph-canvas.organic-stress-map.cockpit-map (MyceliumGraphCanvas analogue)
│   ├── .current-run-strip
│   └── .workspace-dock (#cockpit-workspace)
│       ├── Scenario | Ingest | History | Trace panels
└── .cockpit-inspector (#selection-inspector)
```

Implemented in `src/app.js` (`renderCommandRail`, `renderMapWorkspace`, `renderWorkspaceDock`, `renderSelectionInspector`). Styling: `src/styles.css` semantic tokens (`--stress-material`, `--stress-high`, calm moss/teal).

### 1.3 Color & state semantics

| Signal (mockup) | Meaning | Current code |
| --- | --- | --- |
| Teal / green glow | Stable or growth-aligned cluster | `.organic-region.stable`, calm chips, low stress bands on `.node-button` |
| Amber / orange | Elevated stress, caution | `.edge.warm`, `.status-chip--material`, `--stress-material` |
| Red pulse / bottleneck ring | High stress, propagation choke | `.edge.hot` / `.edge.traced`, high stress band, cluster `amplified` |
| Floating event card | External macro event anchored to graph | **Not implemented** (scenario shocks only) |
| Heatmap green/red | Sector exposure vs benchmark (30D) | **Not implemented** |
| Donut regime % | Bayesian/heuristic regime mix | **Not implemented** |

**Doctrine-aligned mapping:** stress color encodes **propagation and exposure**, not buy/sell. Provenance (sample / fixture / live) must stay a **separate axis** from stress — already specified in visual-language doc; mockup conflates “market green” with exposure — product should label exposure as **relative stress or allocation proxy**, not trading guidance.

**Node role semantics (implemented):** `root | direct | downstream | unaffected | baseline` from `buildOrganicStressMapModel()` + backend `causal_trace`. Edge roles: `traced | quiet`.

---

## 2. Graph & network architecture (the Mycelium graph)

### 2.1 Rendering strategy evaluation

| Approach | Fit for mockup | Fit for current 12-node V0 | Scale path |
| --- | --- | --- | --- |
| **SVG + CSS** (current) | Poor for fibrous glow, thousands of strands | **Excellent** — deterministic, testable, `file://` safe | ~40 macro nodes max before paint cost |
| **Canvas 2D + d3-force** | Good mid-tier glow via gradients | Good Phase 1 upgrade | hundreds–low thousands layout frames |
| **PixiJS / WebGL 2D** | Strong for bioluminescent edges, batch sprites | Overkill for 12 nodes | thousands of edges at 60 FPS |
| **Sigma.js** | Matches “network terminal” feel | Good when graph > ~100 visible edges | large sparse graphs |
| **Three.js / R3F** | Matches mockup depth, 3D toggle fantasy | **Defer** per doctrine Phase 5 | immersive mode later |

**Recommendation (staged):**

1. **Now:** Keep SVG/CSS Organic Stress Map for scenario explainability; add Canvas overlay only for **animated pulse on traced paths** if needed.
2. **Phase 1 terminal (40–120 macro nodes):** `@react-sigma/core` or **PixiJS** graph layer with **precomputed layout** (force layout offline → JSON positions), live updates only for stress uniforms.
3. **Phase 2+ (tickers under clusters):** **Level-of-detail** — cluster hulls always visible; ticker sprites appear on zoom/drill-down; never render full DENUE-scale graphs in one view.

Target: **60 FPS** via (a) fixed layout in JSON, (b) instanced edge rendering, (c) dirty-region updates on WebSocket tick, (d) `requestAnimationFrame` batching, (e) `prefers-reduced-motion` static fallbacks (already a visual-language requirement).

### 2.2 Node & edge data schema (extension of existing contracts)

Backend source of truth: `backend/contracts.py` (`EconomicNode`, `EconomicEdge`, `EconomicGraph`). Frontend mirror: `src/types.ts`.

**View-model extension for terminal graph (additive JSON schema):**

```typescript
/** Graph entity kinds — hierarchical, not a flat ER random graph */
type GraphEntityKind =
  | "regime"
  | "cluster"
  | "sector"
  | "macro_node"      // maps to EconomicNode.id today
  | "indicator"
  | "security"        // ticker / ETF
  | "establishment";  // Phase 3+

interface MyceliumGraphNode {
  id: string;
  label: string;
  kind: GraphEntityKind;
  /** Parent cluster for LOD grouping */
  cluster_id: string;
  /** Optional link to EconomicNode when kind === "macro_node" */
  macro_node_id?: string;
  type: NodeType; // existing enum
  stress: number; // 0..1 normalized in API; sample JSON uses 0..100 legacy in file — normalize at boundary
  state: {
    liquidity: number;
    inflation_heat: number;
    credit_stress: number;
    volatility: number;
    growth_pressure: number;
    resilience: number;
  };
  layout: { x: number; y: number; z?: number };
  visual: {
    band: "calm" | "warm" | "hot";
    role?: "root" | "direct" | "downstream" | "unaffected" | "baseline";
    bottleneck?: boolean;
    pulse_phase_ms?: number;
  };
  evidence_ids: string[];
}

type EdgeTransmissionKind =
  | "stress_propagation"
  | "flow_velocity"
  | "correlation"
  | "supply_chain"
  | "ownership";

interface MyceliumGraphEdge {
  id: string;
  source: string;
  target: string;
  kind: EdgeTransmissionKind;
  relationship_type: string; // existing EconomicEdge field
  weight: number;
  delay: number;
  confidence: number;
  direction: "pressure" | "relief";
  /** Scenario-time contribution from causal trace */
  contribution?: number;
  traced?: boolean;
  explanation: string;
}

interface MyceliumGraphSnapshot {
  version: "1.0";
  as_of: string; // ISO
  regime_label?: string;
  nodes: MyceliumGraphNode[];
  edges: MyceliumGraphEdge[];
  provenance: SourceProvenance[];
  /** Derived telemetry for right-rail widgets */
  telemetry?: {
    stress_propagation_index?: number;
    regime_probabilities?: Record<string, number>;
    sector_exposure_heatmap?: Array<{ sector_id: string; delta_30d: number }>;
  };
}
```

**Edge cases:** mockup tickers (JPM, LEN) attach as `kind: "security"` children of `credit` / `housing` clusters; edges inherit `confidence` and `evidence_items` from existing `EconomicEdge`.

### 2.3 Layout today

Fixed percent layout in `src/app.js` (`layout` map, 12 ids). Cluster hulls derived from node positions in `renderOrganicRegions()`. Edges: curved SVG paths via `getCurvedPath()`.

---

## 3. State management & real-time data pipeline

### 3.1 Current state model (monolithic IIFE)

| State | Owner | Persistence |
| --- | --- | --- |
| `activeGraph`, scenario, baseline | `src/app.js` | Session |
| `cockpitUiState` | workspace tab, accordions | Session |
| `runHistory`, comparison | frontend | Session cap 20 |
| `selectedNodeId`, `selectedEdgeKey` | map selection | Session |
| Backend scenario | `POST /scenario/run`, causal trace | Stateless |

Full re-render via `renderScenario()` → innerHTML replacement. Selection preserved through variables + `syncFormDraftsFromDom()` on navigation.

### 3.2 Target architecture for mockup-grade sync

```text
┌─────────────────────────────────────────────────────────┐
│ Ingestion (FastAPI)                                      │
│  FRED/BLS/BEA adapters → CanonicalObservation           │
│  GDELT/news (Phase 1+) → EconomicEvent                   │
│  Market proxy feed (Phase 1+) → TickerTick               │
└───────────────────────────┬─────────────────────────────┘
                            │ SSE or WebSocket (/stream/v1)
                            ▼
┌─────────────────────────────────────────────────────────┐
│ Local stream multiplexer (backend or Tauri-sidecar)      │
│  topics: graph.stress | events | ticks | regime        │
└───────────────────────────┬─────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────┐
│ Client store (Zustand or Redux Toolkit)                  │
│  graphSnapshot | telemetry | selection | timeCursor       │
└───┬─────────────┬──────────────┬────────────────────────┘
    │             │              │
    ▼             ▼              ▼
 GraphCanvas  TelemetrySidebar  BottomBar
```

**Event types (JSON):**

```json
{
  "type": "stress.node.updated",
  "node_id": "rates",
  "stress": 0.86,
  "delta_bps_display": 41,
  "as_of": "2026-05-15T18:00:00Z",
  "provenance_id": "fred-DGS10"
}
```

```json
{
  "type": "macro.event",
  "severity": "high",
  "headline": "Fed Rate Hike",
  "anchor_node_ids": ["rates"],
  "evidence_id": "…"
}
```

**Bidirectional interaction (required behaviors):**

| User action | Graph | Right rail | Bottom bar |
| --- | --- | --- | --- |
| Click macro node | highlight hull + incident edges | filter heatmap row, radar axis | filter event feed |
| Click ticker (future) | zoom cluster | security exposure detail | watchlist row highlight |
| Select regime slice (future) | dim non-member nodes | donut sync | — |
| Run scenario (existing) | traced paths | SPI spike from trace | causal feed from `event_feed_entries` |

**Implementation note:** Today, scenario run is **request/response**. Live mockup behavior needs **incremental patches** (`graphSnapshot` merge) without full cockpit re-render — prerequisite for React + graph library extraction from `app.js`.

### 3.3 WebSocket vs polling

- **V1:** Server-Sent Events for macro releases + heartbeat; poll `GET /data/freshness` (already exists) for SLA chips.
- **V2:** WebSocket multiplex when tick frequency > 1 Hz sustained (market ribbon).

---

## 4. Current codebase vs mockup — gap analysis

### 4.1 Implemented (production-grade within V0 scope)

| Mockup element | Current analogue |
| --- | --- |
| Central network | Organic Stress Map (`buildOrganicStressMapModel`, SVG edges, HTML node buttons) |
| Cluster labels | `renderOrganicRegions` (monetary, housing, etc.) |
| Stress coloring | Stress bands + traced edges |
| Node drill-down card | `#selection-inspector` (baseline/scenario/delta, reasons) |
| Event feed | Trace workspace `renderEventFeed` (causal waves, not live GDELT) |
| Scenario shocks | Scenario/Ingest workspaces, shock matrix, external signals |
| Explainability | Causal trace, edge contributions, path sensitivity (V2.2) |
| Header context | Command rail + map header (mode, state chips) |

### 4.2 Partial / different shape

| Mockup | Gap |
| --- | --- |
| Left nav (12 modules) | Only 4 workspaces (Scenario/Ingest/History/Trace) |
| Dark bioluminescent theme | Light mineral default; dark observatory spec’d but disabled (Session 21) |
| “Mycelial Health 78%” | Average stress in Trace summary only; no branded health index |
| Global vs subcluster views | Single fixed 12-node layout; no zoom LOD |
| Data layer toggles | No graph layer filtering |

### 4.3 Not implemented (mockup-only)

- `StressPropagationIndex` time series (72/100 score)
- `SectorExposureHeatmap` (4×10 grid, 30D changes)
- `CapitalFlows` bilateral bars
- `RegimeProbabilities` donut
- `RadarAnalysis` pentagon chart
- `LiveTicker` ribbon (SPX, BTC, …) with sparklines
- `Watchlist` table
- Ticker-level nodes (JPM, BAC, LEN, …)
- WebGL fibrous strands, bottleneck pulse rings, 3D mode
- Real-time sync % and adaptive signal mode
- Floating anchored “Line Event” cards on graph

### 4.4 Stack gap

| Mockup assumption | Reality |
| --- | --- |
| React / Next.js | `index.html` + `src/app.js` (~3.6k lines IIFE), no bundler in prod path |
| Thousands of nodes | 12 macro nodes in `src/data/economicGraph.json` |
| WebSocket telemetry | REST scenario + optional live FRED single-series fetch |

Doctrine explicitly allows future **Vite + React + TS**; migration should **preserve** `file://` fallback or accept a build step as a product decision.

---

## 5. Actionable implementation roadmap

Prioritized by **explainability impact** and **dependency order**. Aligns with tier roadmap (V2.3 branding next in CURRENT_STATE; terminal shell is parallel product track).

### Phase A — Graph engine foundation (4–6 sessions)

1. Extract `buildOrganicStressMapModel`, layout, and renderers into `src/graph/` modules (still vanilla) with unchanged tests (`tests/organicStressMap.test.ts`).
2. Introduce `MyceliumGraphSnapshot` TypeScript types extending `EconomicGraph`; normalize stress 0..1 at JSON load.
3. Spike **Canvas overlay** for traced-edge pulse (1 animation, reduced-motion off).
4. Decision record: Sigma vs Pixi for Phase B (benchmark 500 edges @ 60 FPS).

### Phase B — State plumbing (3–4 sessions)

1. Introduce lightweight client store; stop full-app innerHTML on selection-only changes.
2. `selection` → inspector + edge contributions (already logically coupled; decouple DOM).
3. Add `GET /graph/snapshot` returning nodes + telemetry placeholders computed from latest scenario or baseline.
4. SSE prototype: push `stress.node.updated` after external signal ingest.

### Phase C — Component modularization (6–10 sessions)

1. Vite + React shell **without** removing classic entry (parallel `index-react.html` until parity).
2. Implement mockup rails incrementally:
   - `TelemetrySidebar`: start with **StressPropagationIndex** derived from existing trace (no new math — max downstream delta aggregate).
   - `BottomTelemetryBar`: reuse causal feed + add static ticker fixture strip.
3. Nav sidebar: map items to existing workspaces first (no dead links).
4. Full dark observatory theme: complete token pass per visual-language doc (Session 21 blocker).

### Phase D — Real-time event streaming (Phase 1 data doctrine)

1. Wire GDELT/BLS calendar → `macro.event` stream.
2. Market proxy adapter → ticker ribbon (clear **non-advice** labeling).
3. Sector heatmap from public sector ETFs or internal sector stress aggregates — document uncertainty.
4. Regime probabilities: simple heuristic from macro feature vector + explicit confidence band (not ML black box in V1).

### Phase E — LOD drill-down (Phase 2 doctrine)

1. Cluster zoom reveals ticker nodes from SEC spine.
2. Scenario overlay on subgraph only.
3. Optional R3F “immersive” mode behind feature flag.

---

## 6. Component tree mapping (mockup → reuse)

| Mockup component | Reuse from `app.js` |
| --- | --- |
| `MyceliumGraphCanvas` | `renderMapWorkspace`, `renderOrganicRegions`, `renderEdges`, `renderNodeButton` |
| `GraphContextCard` | Inspector sections in `renderOrganicNodeInspector` |
| `LiveEventFeed` | `renderEventFeed` / `renderBackendEventFeed` |
| `HeaderBar` | `renderCommandRail` + extend |
| `TelemetrySidebar` | **New** — data from `ScenarioViewModel`, `causal_trace`, future `telemetry` |
| `Scenario controls` | `renderScenarioWorkspace`, shock matrix |
| `RiskTable` | Edge contributions + comparison matrix |

---

## 7. Verification hooks

- Preserve `npm test` (JS + Python); any graph extraction must keep `tests/organicStressMap.test.ts` green.
- Browser: node/edge selection, workspace tab sync, Backend vs Local parity.
- Performance budget: 16ms frame time @ 100 visible edges on Intel iGPU when Canvas/WebGL lands.
- Doctrine scan: no market-action copy in new telemetry labels.

---

## 8. Antigravity pickup checklist

- [ ] Confirm product scope: **research cockpit evolution** vs **parallel full terminal shell**.
- [ ] Choose graph renderer for Phase B (Sigma vs Pixi) with spike criteria above.
- [ ] Decide React migration strategy vs incremental vanilla modules.
- [ ] Prioritize first telemetry widget (SPI from trace vs regime donut).
- [ ] Align with V2.3 PDF/branding session or defer terminal shell to Phase C.

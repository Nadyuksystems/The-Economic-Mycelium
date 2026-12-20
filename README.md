# Economic Mycelium

**An open-source, local-first production-network and macro stress propagation observatory.**

Economies are not flat spreadsheets—they are coupled dependency networks. When a central bank hikes rates, a maritime strait closes, an energy corridor tightens, or a credit wall hits leveraged sectors, pressure does not hit everywhere evenly. It travels hop-by-hop through input-output linkages, inventory buffers, and balance-sheet feedback loops.

**Economic Mycelium** models and visualizes those propagation pathways with inspectable math, SHA-256 data provenance, and zero-key offline reproducibility.

> **Hard Doctrine Boundary ([PROJECT_DOCTRINE.md](PROJECT_DOCTRINE.md)):** Economic Mycelium is a **descriptive macro, supply-chain, and operational resilience research tool**. It is **not** a trading bot, does **not** forecast asset prices, and never emits buy/sell or portfolio allocation advice.

![Economic Mycelium V2 Institutional Cockpit](docs/assets/cockpit-v2-global-hero.png)

---

## Performance: Compiled Rust (`PyO3` + `rayon`) & WebAssembly Kernel

The core 4-state coupled solver lives in [`crates/mycelium-core/`](crates/mycelium-core/) and compiles to **both** a native multi-threaded Python extension (`PyO3` + `rayon`, releasing the GIL) and **WebAssembly (`wasm32-unknown-unknown`)**, with automatic NumPy fallback when unbuilt:

| Workload (`global-oecd-icio`, 16 nodes × 4 coupled steps) | Runtime | Speedup | Max `|Rust − NumPy|` |
| :--- | ---: | ---: | ---: |
| **Rust (`mycelium-core` + `rayon`)** | **45.2 ms** | **28.56×** | **$7.22 \times 10^{-16}$** |
| Vectorized NumPy fallback | 1,291.3 ms | 1.00× | reference |

---

## Key Capabilities

* **Coupled Production-Financial Dynamical Solver (`backend/dynamics/`)**:
  * **Bi-directional propagation**: Separates downstream cost-push / capacity bottlenecks (**Ghosh / CES complementarity** with inventory buffers) from upstream demand-pull contractions (**Leontief allocation**).
  * **Endogenous financial accelerator**: Corporate debt maturity walls and stressed Interest Coverage Ratios (ICR) feed back into working capital and credit-intermediary stress via smooth logistic hazard curves—no hard `[0, 1]` linear clipping artifacts.
  * **Spectral & Ihara non-backtracking criticality**: Computes both the linearized Jacobian spectral radius $\rho(J)$ (subcritical absorption vs. critical slowing down vs. supercritical cascade) and the **Ihara / Hashimoto non-backtracking spectral radius** $\rho(B)$ to isolate true multi-node economic feedback loops without edge ping-ponging.
  * **Exact analytical sensitivities & heavy-tail Monte Carlo**: Chain-rule path sensitivities and vectorized Multivariate Student-$t$ copula ensembles with $\text{CVaR}_{95}$ tail risk.
* **Verifiable Local-First Data Spine**:
  * Immutable SHA-256 raw snapshots, canonical observations, SQLite vintage storage (`mycelium_vintages.db`), SLA freshness monitoring, and atomic last-known-good (LKG) promotion.
  * Built-in adapters for **FRED**, **BLS**, and **BEA** (keys read strictly from local environment variables, never exposed to the browser).
* **Modular Worldwide Packs (`packs/`)**:
  * Ships with a global OECD ICIO-style macro-bloc & maritime-chokepoint starter pack (`packs/global-oecd-icio/`) plus a `packs/template-country-pack/` so contributors worldwide can plug in regional economies (Eurostat, StatCan, INEGI, BoJ, etc.) without touching core engine code.
* **Research Cockpit & Offline Fallback**:
  * 4-region local web cockpit (Command Rail, Organic Stress Map with LOD 0–2, Scenario/Ingest/History/Trace Dock, Telemetry Inspector), standalone self-contained HTML/PDF scenario report export, and full offline browser fallback (`file://` or `npm start`).

---

## Quick Start (Zero API Keys Required)

```bash
# 1. Install Python backend dependencies
pip install -r requirements.txt

# 2. Run the full JS + Python test suite (100% offline)
npm test

# 3. Start the authoritative FastAPI backend (Terminal 1)
python -m uvicorn backend.main:app --port 8000

# 4. Start the local frontend server (Terminal 2)
npm start
```

Open `http://localhost:5173`. If the backend is not running, the frontend automatically falls back to deterministic local browser execution (`Local fallback mode`).

### Optional: Live Official Data Ingestion
Live pulls are strictly opt-in and never required to run or test the app:

```bash
# Set any subset of official keys locally in your shell
export FRED_API_KEY="..."
export BLS_API_KEY="..."
export BEA_API_KEY="..."
```

---

## Repository Layout

```text
backend/
  dynamics/         # V2 coupled production-financial solver, spectral & Ihara B-matrix, Student-t MC
  scenario.py       # Unified scenario orchestrator (v2 coupled default + v1 legacy parity)
  contracts.py      # Strict Pydantic v2 data & API contracts
  vintage_store.py  # Local SQLite vintage & revision persistence
  pack_refresh.py   # Registered-pack live refresh & LKG replay
  plugin_system.py  # Extensible local plugin & pack loader
packs/
  global-oecd-icio/ # Worldwide macro-bloc, sector & maritime chokepoint starter I-O pack
  template-country-pack/ # Contributor starter template for regional packs
src/                # Local-first Research Cockpit UI + deterministic JS fallback engine
tests/              # Offline JS (node:test) + Python (unittest) suites with outbound network guard
blender/            # Optional pure-Python procedural 3D propagation scene scripts
docs/               # Architecture specs and development history
```

---

## Contributing

We welcome contributions worldwide—especially **Country/Regional I-O Packs**, **Supply-Chain Chokepoint Graphs**, **Historical Crisis Benchmarks**, and **Dynamical Calibration Improvements**. See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

## License

Released under the [MIT License](LICENSE).

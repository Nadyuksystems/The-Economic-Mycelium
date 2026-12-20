# Contributing to Economic Mycelium

Thank you for helping build an open-source, transparent, and globally useful economic shock-propagation observatory.

## Core Doctrine (Non-Negotiable)

Before opening a PR, read [PROJECT_DOCTRINE.md](PROJECT_DOCTRINE.md):

1. **Descriptive resilience & dependency intelligence only** — no buy/sell signals, price targets, portfolio allocation advice, or trading bots.
2. **Honest provenance** — never present synthetic fixtures or heuristic parameters as live or empirical data. Every external dataset must carry source citation, vintage date, and SHA-256 snapshot integrity.
3. **Zero-key offline reproducibility** — `npm test` must pass with **no outbound network access** and **no API keys** (outbound sockets are actively blocked by `tests/__init__.py`).

---

## High-Impact Ways to Contribute

### 1. Country & Regional Data Packs (`packs/`)
We want Economic Mycelium to work worldwide without hardcoding one country's economy into the core solver.
* Start from `packs/template-country-pack/` and define:
  * `pack.json` (metadata, citations, SHA-256 checksums, node/edge declarations)
  * Empirical Input-Output flows (`io_flows.json` derived from OECD ICIO, Eurostat, BEA, StatCan, INEGI, BoJ, etc.)
  * Optional live adapter (e.g., ECB Statistical Data Warehouse, Eurostat, Bank of Canada, Banxico)
* All live adapters must read API keys from environment variables only, never log secrets, and include offline mock fixtures.

### 2. Supply-Chain Corridor & Chokepoint Packs
Add documented maritime straits, energy pipelines, semiconductor fabrication hubs, or rail/port corridors with realistic transit delays, capacity ratios, and short-run CES substitutability ($\sigma$).

### 3. Historical Crisis Benchmarks
Expand `backend/historical_scenarios.py` with documented historical disruptions (e.g., 2021 Suez blockage, 2022 European natural-gas shock, 2011 Tōhoku supply-chain shock) paired with verifiable sector/corridor propagation pathways.

### 4. Dynamical-Systems & Calibration Improvements (`backend/dynamics/`)
Improvements to the coupled production-financial solver, Ihara non-backtracking spectral diagnostics, or empirical copula calibration are welcome—include mathematical derivation notes and unit tests verifying invariants (conservation, monotonicity, stability bounds).

---

## Local Development Workflow

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Run the full JS + Python test suite (offline, zero keys)
npm test

# 3. Start backend + frontend locally
python -m uvicorn backend.main:app --port 8000
npm start
```

### Pull Request Checklist
- [ ] `npm test` passes cleanly (all JS + Python tests green).
- [ ] `node --check src/app.js` and `python -m compileall -q backend` pass.
- [ ] New external data or parameters cite their source and mark provenance (`official` vs `sample`).
- [ ] No API keys, `.env` files, local SQLite databases, or large binary renders committed.

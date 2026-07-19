# Economic Mycelium V1 Data and Reliability Definition

Status: approved direction; V1.0 complete.

## V1.0 Implementation Status

V1.0 is complete on `agent/v1-data-contract-snapshot`:

- strict `SourceDefinition`, `SourceRegistry`, `ObservationRecord`,
  `ValidationIssue`, `RawSnapshotRecord`, and `IngestionManifest` contracts
- a two-entry versioned registry for `FEDFUNDS` and `DCOILWTICO`
- canonical JSON serialization, SHA-256 checksums, path containment, and atomic
  immutable snapshot writes
- saved raw FRED fixtures with observation and vintage dates
- offline replay through the existing `ExternalSignal -> normalize_signal ->
  EconomicEvent -> run_scenario` path
- deterministic event and causal-trace checksums
- explicit missing, malformed, stale, duplicate, unknown-source,
  rule-version-mismatch, path-escape, and checksum-mismatch behavior
- live FRED routing through source registration, immutable raw snapshots,
  replay/validation, immutable checksummed manifests, and atomic
  latest-known-good promotion
- quarantine without promotion for malformed payloads, no persistence for
  transport failures, and prior-pointer preservation when promotion fails
- an unchanged successful browser response contract and no API-key exposure in
  snapshots, manifests, responses, or the frontend

The next recommended slice is V1.1 source-pack design and review. Exact series,
transformations, freshness policies, and provenance fields should be approved
before source coverage or frontend scope expands.

Economic Mycelium V1 is a trustworthy local macro-data pipeline feeding the
existing deterministic causal engine. V1 is not a larger visualization, an
automated trading system, a general-purpose news analyzer, or an attempt to
model every company and establishment.

## V1 Product Outcome

V1 should let a researcher answer four questions for every displayed stress
state:

1. What official observation entered the system?
2. When was it observed, published, retrieved, and—if applicable—revised?
3. Which explicit versioned rule translated it into an engine shock?
4. Can the exact run be replayed offline and produce the same result?

The V1 north star is:

> Official observation -> immutable snapshot -> validated normalized record ->
> versioned signal rule -> deterministic economic event -> reproducible causal
> trace.

The engine remains authoritative for propagation. Data adapters may supply
observations; they may not silently invent graph relationships, causal paths,
shock directions, or confidence.

## Hard Boundaries

- Preserve `index.html` and Local fallback mode.
- Preserve FastAPI as the authoritative scenario boundary when available.
- Preserve the existing `ExternalSignal -> normalize_signal -> EconomicEvent ->
  run_scenario` separation.
- Do not let the frontend calculate new causal or normalization rules.
- Do not use an LLM to classify observations or create shocks.
- Do not convert missing, stale, malformed, revised, or unknown data into a
  plausible-looking zero.
- Do not make a network request during deterministic replay or automated tests.
- Do not expose API keys to the browser, logs, snapshots, run manifests, or
  reports.
- Do not add market-action guidance, price targets, account-position guidance,
  or claims that a stress state predicts a market outcome.
- Do not add Kafka, a graph database, or a hosted production stack in V1.

## V1 Data Layers

V1 uses five explicit layers. Each layer is inspectable and may reject input
without mutating the next layer.

### 1. Source Registry

A version-controlled registry defines every allowed source and series before
it can enter the engine.

Each source definition includes:

- `source_id`
- `provider`
- `series_id`
- `title`
- `description`
- `native_unit`
- `native_frequency`
- `expected_release_cadence`
- `freshness_policy`
- `revision_policy`
- `adapter_id`
- `normalization_rule_id`
- `enabled`

Unknown series remain visible as unmatched data and never generate a shock.

### 2. Immutable Raw Snapshot

Every successful fetch is saved before transformation. A raw snapshot includes:

- provider response body
- request-safe metadata with secrets removed
- `retrieved_at`
- HTTP status
- adapter version
- SHA-256 content checksum

Raw snapshots are append-only. A failed fetch does not replace the most recent
known-good snapshot.

### 3. Canonical Observation

Adapters translate provider-specific responses into one strict observation
contract:

```text
ObservationRecord
  observation_id
  source_id
  series_id
  observation_date
  published_at           optional when the provider does not expose it
  retrieved_at
  vintage_date           optional
  value
  unit
  frequency
  seasonal_adjustment    optional
  revision_status        initial | revised | unknown
  raw_snapshot_checksum
  adapter_version
  validation_status
  validation_issues[]
```

`observation_date`, `published_at`, `retrieved_at`, and `vintage_date` are
different facts and must never be collapsed into one timestamp.

### 4. Versioned Signal Transformation

A transformation consumes validated observations and produces the existing
`ExternalSignal` shape plus a transformation record.

Every transformation declares:

- input observation identifiers
- calculation (`level`, `change`, `percent_change`, `year_over_year`, or an
  explicitly named custom formula)
- comparison period
- missing-value policy
- unit conversion
- direction
- magnitude thresholds
- target manual-input/shock category
- rule version

Transformations are code and data rules under version control. Provider-side
transformations may be requested only when they are recorded explicitly in the
manifest; local calculation is preferred when it improves replayability.

### 5. Reproducible Scenario Run

Each live-data run produces a manifest containing:

- `run_id`
- observation identifiers and checksums
- source-registry version
- adapter versions
- transformation-rule versions
- graph checksum
- engine options and engine version
- resulting event/shock packet
- causal-trace checksum
- warnings such as stale or revised inputs

Replay reads saved snapshots and the recorded manifest only. Given the same
versions and inputs, it must produce the same event and causal trace without
network access.

## Validation and Failure Model

Validation occurs before normalization and again before scenario execution.

Required checks:

- schema and type validity
- finite numeric value
- known unit and frequency
- chronological consistency
- duplicate observation detection
- registry membership
- freshness relative to that series' declared cadence
- implausible jump detection using declared, series-specific bounds
- raw checksum match
- transformation input completeness
- supported engine mapping

Validation severity:

- `error`: cannot enter normalization or the engine
- `warning`: may enter only with the warning preserved through the run and UI
- `info`: provenance or revision context

Failure behavior:

- Network failure: retain last-known-good data; label it with its real age.
- Partial provider response: quarantine the fetch; do not partially promote it.
- Unknown series: store as unmatched; do not fabricate a shock.
- Stale observation: show stale status; do not relabel it as current.
- Revision: store both vintages and identify which vintage a run used.
- Transformation failure: produce no scenario run.
- Corrupt snapshot/checksum mismatch: block replay and report the mismatch.

There is no generic "fresh for 30 minutes" rule. Freshness is defined per
series because daily market observations, monthly labor releases, quarterly
GDP, and periodic input-output tables have different legitimate cadences.

## Local Storage Shape

V1 starts with boring local storage:

```text
data/
  registry/
    sources.v1.json
  raw/
    <source_id>/
      <retrieval timestamp>-<checksum>.json
  normalized/
    observations.jsonl
  manifests/
    ingestion/
    scenario-runs/
```

The first implementation should use atomic filesystem writes and immutable
files. SQLite may be added for catalog/search metadata after the contracts and
replay path are proven. DuckDB and Parquet become appropriate when observation
history is large enough to justify columnar analysis. Neither is a prerequisite
for the first reliable slice.

## Source Roadmap

### Tier 1: Harden FRED and Add Vintage Awareness

The existing FRED adapter becomes the reference implementation for snapshots,
validation, source registration, redaction, last-known-good behavior, and
offline replay.

Initial coverage should be a small reviewed set spanning rates, inflation,
labor, credit, housing, energy, and real activity. Exact series IDs and
transformations must be approved in the source registry; breadth is not a goal.

FRED/ALFRED supports observations, real-time periods, vintage dates, and initial
versus revised releases. Those capabilities make it the right first source for
proving revision-aware replay:

- https://fred.stlouisfed.org/docs/api/fred/overview.html
- https://fred.stlouisfed.org/docs/api/fred/series_observations.html

### Tier 2: Direct Official Macro Sources

Add one adapter at a time after the FRED reliability path is green:

1. BLS Public Data API for direct labor and price time series.
2. BEA API for GDP-by-industry, regional data, and structural input-output
   tables.

Official references:

- https://www.bls.gov/developers/home.htm
- https://apps.bea.gov/api/signup/

BEA input-output data should inform reviewed structural edge assumptions. It
must not automatically rewrite graph edges in response to every fetch.

### Tier 3: Public-Company Evidence

SEC EDGAR submissions and XBRL company facts are the first company-depth
source, added only after macro observation replay is reliable:

- https://www.sec.gov/search-filings/edgar-application-programming-interfaces

EDGAR data enriches evidence and drill-down. It does not become a direct shock
generator until a separate, reviewed company-to-macro mapping contract exists.

### Deferred Beyond the First V1 Release

- noisy live-news/event feeds
- automated entity resolution across countries
- establishment-scale ingestion
- generalized market-price feeds
- self-modifying graph weights
- model-generated causal explanations
- streaming infrastructure

These are deferred because they multiply ambiguity before the observation,
revision, and replay contracts are proven.

## V1 Delivery Milestones

### V1.0 — Data Contract and Snapshot Foundation

- Add source-registry, observation, ingestion-manifest, and validation-issue
  contracts.
- Implement atomic immutable raw snapshots and checksums.
- Wrap the existing FRED path with the new contracts without expanding series
  coverage.
- Add fixture-backed replay and failure tests.
- No frontend feature work.

Exit gate: the same saved FRED fixture replays offline to the identical
`ExternalSignal`, event packet, and causal-trace checksum.

### V1.1 — Reviewed Macro Series Pack

- Approve a small cross-cluster source registry.
- Add explicit transformation rules and per-series freshness policies.
- Surface source, observation date, retrieval time, vintage/revision state, and
  stale warnings in Ingest, Explainability, and exported reports.
- Preserve unmatched and quarantined states.

Exit gate: every live-data run is traceable from UI result to immutable source
snapshot and versioned rule.

### V1.2 — BLS Adapter

- Add direct BLS labor/price observations through the same contracts.
- Prove provider independence: FRED and BLS adapters produce canonical records,
  while shared validation, storage, transformation, and replay code remains
  provider-neutral.

Exit gate: provider failure or malformed data cannot corrupt the latest-good
dataset or change an unrelated source.

### V1.3 — BEA Structural Calibration

- Import reviewed BEA industry/input-output extracts.
- Produce edge-assumption comparison reports.
- Require human approval before updating graph weights or relationships.
- Extend historical calibration to record graph and source-registry versions.

Exit gate: a structural-data update produces a reviewable diff and never
silently changes scenario behavior.

### V1.4 — Reliability Closure

- Add ingestion health/status reporting.
- Add deterministic end-to-end replay over saved manifests.
- Add backup/export of registry, snapshots, and manifests.
- Document recovery from partial writes, provider outage, stale data, revision,
  and checksum failure.

Exit gate: a fresh clone can reproduce a selected historical run offline from
its exported evidence bundle.

## V1 Reliability Scorecard

V1 is complete only when:

- 100% of engine-bound live observations have registry entries and raw
  checksums.
- 100% of live-data scenario runs have replay manifests.
- Fixture and replay tests perform zero outbound network calls.
- Unknown series and invalid values produce zero fabricated shocks.
- A failed fetch never replaces the latest-known-good observation.
- Revisions preserve prior vintages rather than overwriting history.
- Source age and revision state are visible wherever a live result is used.
- Exported reports identify observation, source, rule, graph, and engine
  versions.
- A selected saved run reproduces the same event packet and causal-trace
  checksum offline.
- Financial-advice boundary scans remain clean.

## First Implementation Session

Start `V1.0 — Data Contract and Snapshot Foundation` as a backend-and-tests-only
session.

The first branch should:

1. Define `SourceDefinition`, `ObservationRecord`, `ValidationIssue`, and
   `IngestionManifest`.
2. Add a two-entry versioned registry for the already-supported `FEDFUNDS` and
   `DCOILWTICO` series.
3. Save and checksum raw fixture responses atomically.
4. Normalize saved snapshots into `ObservationRecord`.
5. Replay the existing normalization and scenario path with networking blocked.
6. Prove missing, malformed, stale, unknown, duplicate, and checksum-mismatch
   behavior in tests.

Do not add BLS, BEA, a database, or new UI in that first session. The purpose is
to make the existing live boundary trustworthy before making it broader.

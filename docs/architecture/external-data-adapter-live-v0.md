# External Data Adapter Live V0

> V1 reliability update: `POST /signal/fetch-live` now preserves this document's
> successful response contract while routing provider payloads through source
> registration, immutable raw snapshots, deterministic replay/validation,
> checksummed ingestion manifests, and atomic latest-known-good promotion. See
> `v1-data-reliability-definition.md`.

External Data Adapter Live V0 adds an opt-in live fetch from the real FRED
API and a frontend "External Signal" panel on top of Session 16's static
External Data Adapter V0. Static-fixture-only is no longer the full story —
but the same doctrine boundaries hold, tightened around the two new risks
this session introduces: a real outbound network dependency and this
codebase's first secret/environment-variable read.

## What this is

- A pure network module, `backend/fred_client.py`, that fetches the two
  most recent observations for a FRED `series_id` and converts them into
  the existing `ExternalSignal` shape (`value_change` = latest minus
  previous observation).
- Two backend routes: `POST /signal/ingest` (an explicit `ExternalSignal`
  body — static fixture or manual entry, no network) and
  `POST /signal/fetch-live` (`{series_id}` body — the only route in the app
  that imports `fred_client`).
- A sidebar "External Signal" panel: a fixture-signal dropdown (always
  available) and a live `series_id` fetch control (Backend-mode only).

## What this is not

- Not a change to `backend/external_adapter.py`'s `normalize_signal` — it
  stays pure and deterministic, with no network import. Both routes call it
  unchanged; the only difference is whether the `ExternalSignal` it's given
  came from a static fixture or a live HTTP response.
- Not a change to `backend/scenario.py`, `backend/contracts.py`'s existing
  models, or the propagation engine. Both routes end by handing an ordinary
  `EconomicEvent` to the unmodified `run_scenario`, exactly like every prior
  session.
- Not a way for the browser to hold, see, or transmit a FRED API key. The
  frontend never calls FRED directly; live fetch is Backend-mode-only, and
  local-fallback mode offers only the static fixture signals.
- Not production-grade external-API handling: no retry, backoff, caching,
  or rate-limit-specific logic. A single request per click, matching
  doctrine's "boring engine that works" over premature robustness.
- Not a change to the test suite's network posture: automated tests make
  zero real network calls, enforced by `httpx.MockTransport` in
  `tests/fred_client_test.py` and a real-connection-blocking guard in
  `tests/__init__.py`.

## FRED_API_KEY handling

`backend/fred_client.py:get_fred_api_key()` is the only place in this
codebase that reads an environment variable (`os.environ.get("FRED_API_KEY")`).
It is:

- **Never committed, hardcoded, or logged.** `FredClientError` messages are
  built only from known-safe fields (`series_id`, HTTP status) — never from
  a raw `httpx` exception, which embeds the full request URL (including the
  API key as a query parameter) in its string representation.
- **Never returned to the caller.** `POST /signal/fetch-live` returns
  `HTTPException(503, ...)` with a fixed, key-free guidance message when
  the key is absent, and `HTTPException(502, detail=str(exc))` on upstream
  failure — `str(exc)` is already redacted by `FredClientError`'s contract.
- **The user's own responsibility.** Registering a FRED API key and its
  terms of service are between the user and FRED; this session does not
  obtain, store, or suggest a key on the user's behalf.

Manual verification (see below) confirmed both failure modes end-to-end,
including with a real (intentionally invalid) key value hitting the real
FRED API, with no key ever appearing in backend stdout or an HTTP response.

## Route shape

Two routes, not one flag-based route, so the network-capable code path is
physically isolated at the routing layer:

- `POST /signal/ingest` → `SignalIngestionResult`. `normalize_signal(request.signal)`
  then `run_scenario(graph, normalization.event)`. No network I/O.
- `POST /signal/fetch-live` → `SignalIngestionResult`. No key →
  `503`. Fetch failure (`FredClientError`) → `502`. Success →
  `fetch_latest_observation` → `normalize_signal` → `run_scenario`, the
  same result shape as the fixture route. This is the only route that
  imports `backend/fred_client.py` — confirmed by grep during verification.

`SignalIngestionRequest`, `LiveSignalFetchRequest`, and `SignalIngestionResult`
live in `backend/external_adapter.py` alongside `ExternalSignal` and
`SignalNormalizationResult`, not `backend/contracts.py` — `contracts.py`
importing from `external_adapter.py` would create a circular import, since
`external_adapter.py` already imports from `contracts.py`. This keeps
`contracts.py`, `scenario.py`, and the propagation engine's own contracts
completely untouched.

## Test-suite network isolation

`tests/__init__.py` installs a guard at package-import time (before
`unittest discover` collects any test module) that blocks any real
non-loopback socket connection for the whole test run — a second layer of
protection beyond `fred_client_test.py`'s `httpx.MockTransport` usage, so a
future careless test can never accidentally reach the real FRED API.
Loopback connections are explicitly allowed, since FastAPI's `TestClient`
and asyncio's own event-loop internals (Windows' `ProactorEventLoop`
self-pipe, in particular) use real loopback sockets even for fully
in-process test traffic.

(The plan that scoped this session referred to this as `tests/conftest.py`,
the `pytest` convention — this project's test runner is `python -m unittest
discover`, under which a `conftest.py` file is inert. `tests/__init__.py`
is the equivalent hook for `unittest discover`, which imports the `tests`
package before collecting any test module.)

## Frontend

- `renderExternalSignalControl()`: fixture-signal `<select>` (the 3
  Session 16 entries, always available, backend or local) + "Load Fixture
  Signal" button, and a `series_id` text input + "Fetch Live (FRED)"
  button, enabled only in Backend mode. Disabled in local-fallback mode
  with an explanatory note.
- `runLiveSignalFetch()` is guarded to only execute when
  `activeRuntimeMode === BACKEND_MODE`, checked in the handler itself, not
  just via the disabled attribute. On a `502`/`503`, it renders a calm
  inline error inside the panel (`lastSignalFetchError`) — it does **not**
  call the app's top-level `renderError`, which replaces the entire sidebar
  with a full-page error and would otherwise wipe out the running scenario
  view for what is an expected, handled condition.
- `renderExternalSignalResultPanel()` mirrors `renderEventMappingPanel()`
  and always shows a "Live FRED reading" vs. "Static fixture" badge so
  provenance is never ambiguous, per doctrine's evidence/uncertainty
  requirement.
- `normalizeSignalLocal()` is a JS parity port of the same 2-entry
  `SIGNAL_RULES` table, used only in local-fallback mode — there is no
  local-fallback live fetch; the browser never needs, sees, or transmits a
  key.

## Manual verification (this session)

Performed via Claude Code's browser preview tool against the real dev
servers (`uvicorn backend.main:app --port 8000`, `node server.mjs`).

**No live key present** (backend started without `FRED_API_KEY`):
"Fetch Live (FRED)" returned `503` and rendered the calm inline message
"FRED_API_KEY is not configured on this backend..." with the rest of the
sidebar and running scenario fully intact — no crash, no full-page error.
"Load Fixture Signal" (default FEDFUNDS entry) returned `200` from
`POST /signal/ingest` and produced Rates `0.68`, Housing `0.49`, Homebuilders
`0.52`, Credit `0.43`, Regional Banks `0.45` with a `MATERIAL CAUSAL PATHS`
organic map state and a "Static fixture" badge — tagged `Fixture signal:`
/ `External-Signal-Fixture` in Run History. Stopping the backend and
reloading correctly showed `Local fallback mode`; the live control rendered
disabled with its explanatory note, while loading the same FEDFUNDS fixture
signal fully offline reproduced the identical result (Rates `0.68`, same
downstream nodes) via `normalizeSignalLocal`, with zero console errors —
confirming JS/Python parity. Reset Baseline correctly returned to Rates
`0.28` and cleared the signal result panel.

**Key present, live call attempted** (since obtaining a real FRED key is
the user's own responsibility, this was verified with an intentionally
invalid placeholder key value, which still exercises a genuine live network
call to the real FRED API): `fetch_latest_observation("FEDFUNDS")` with
`FRED_API_KEY` set made a real request to `api.stlouisfed.org`, which
rejected the invalid key with HTTP 400; this was caught and re-raised as
`FredClientError("FRED returned HTTP 400 for series 'FEDFUNDS'.")`.
Both a direct `fetch_latest_observation` call and a full
`POST /signal/fetch-live` request through `TestClient` and a real running
`uvicorn` process (`curl`) confirmed the same redacted `502` response, and
`grep` over the backend process's stdout log confirmed the placeholder key
value never appeared anywhere in the output. A successful live fetch with a
genuine, valid key was not performed in this session, since Claude must not
obtain or supply a real credential — the fixture-signal path and the mocked
`test_successful_live_fetch_mocked_returns_scenario` route test both
already exercise the identical success code path (`normalize_signal` →
`run_scenario`) that a valid key would trigger.

Browser network tab confirmed no direct frontend request to
`api.stlouisfed.org` at any point — only `localhost:8000` requests
(`/signal/ingest`, `/signal/fetch-live`) — and no console errors were
captured in either mode across the full verification pass.

## Limitations

- Only two `series_id` mappings exist (`FEDFUNDS`, `DCOILWTICO`) —
  unchanged from Session 16; extending coverage means adding entries to
  `SIGNAL_RULES`, not new engine or fetch logic.
- No retry, backoff, caching, or staleness handling on the live path — a
  single request per click.
- `value_change` direction is not modeled beyond magnitude, the same
  limitation Session 16 and Session 13 (`federal-rate-cut-v0`) documented.
- A genuine end-to-end "valid key returns a real reading" pass was not
  performed by this session, since that requires the user's own registered
  FRED API key; the mocked/parity coverage above is believed sufficient,
  but the user may want to do one live click themselves after providing a
  key to `FRED_API_KEY` locally.

See `CURRENT_STATE.md` and the Session 17 entry in `WORKLOG.md` for the
full test-suite results.

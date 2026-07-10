# External Data Adapter V0

External Data Adapter V0 builds the translation layer described by:
External Data -> Signal Normalizer -> Economic Event -> Mycelium Engine.

**No live data, no APIs, no network calls, no credentials.** This session
adds a normalization/adapter layer against **static local fixture data**
only (`backend/fixtures/sample_external_signals.json`). It does not make an
HTTP request, does not read an API key or secret, and does not connect to
FRED or any other external service. It consumes only static local fixture
readings and produces the same event/shock shape every prior session already
produces. Doctrine's "external feeds only when intentionally added" and
every prior V0 doc's "no live data, no APIs" stance both apply here — this
session is explicitly the adapter/normalizer boundary only, preparing for a
separately and intentionally scoped future live-fetch session.

## What this is not

- Not a live HTTP client. No `requests.get()`, no API key config, no
  scheduler/cron, no caching layer.
- Not a change to `backend/scenario.py`, `backend/contracts.py`, or the
  propagation engine. The engine has no knowledge of external sources.
- Not a frontend feature. Backend-only for V0.
- Not support for arbitrary/unknown external schemas — only the fixed
  `series_id` rule table below.

## Shape

`ExternalSignal` (`backend/external_adapter.py`) is a small local input
shape:

```json
{
  "source": "FRED",
  "series_id": "FEDFUNDS",
  "value_change": 1.00,
  "unit": "pct_points",
  "as_of_date": "2026-06-01"
}
```

For V0 these are read only from
`backend/fixtures/sample_external_signals.json`, a static file committed to
the repo.

`normalize_signal(signal: ExternalSignal) -> SignalNormalizationResult`
deterministically maps a known `series_id` to a shock input, the same style
as `SHOCK_RULES` in `backend/event_mapper.py`. `SignalNormalizationResult`
mirrors `EventMapping`'s matched/unmatched shape (`contracts.py:154-166`)
for the structured-signal case — a plain `EconomicEvent` return alone cannot
distinguish "unmapped, zero shocks" from "mapped, but this reading happened
to be a genuine zero," so the result wraps the produced `EconomicEvent`
alongside an explicit `matched` flag and `unmapped_series_id`.

## Known series_id mappings (V0)

| series_id | node_id | scale_divisor | rule |
|---|---|---|---|
| `FEDFUNDS` | `rates` | 2.0 | federal funds policy-rate change |
| `DCOILWTICO` | `energy` | 50.0 | WTI crude oil spot price change |

Shock magnitude is `clamp(abs(value_change) / scale_divisor, 0, 1)` — a
fixed, deterministic divisor per series (the `value_change` that would
produce a full `1.0` shock), not a live-calibrated model. Every mapped
result populates `EconomicEvent.source_provenance` with the original
signal's source, series id, and `as_of_date` (`contracts.py:121-131`), the
first session to use that previously-unused field.

An unknown `series_id` never fabricates a shock: `normalize_signal` returns
`matched=False`, an `unmapped_series_id`, `normalization_confidence=0`, and
an `EconomicEvent` with an empty `shocks` list — mirroring Session 10's
"unmapped text never fabricates a causal trace" rule
(`event_mapper.py:77-152`) for the structured-signal case.

## Engine boundary

The normalized `EconomicEvent` is handed to the existing, completely
unmodified `run_scenario` (`backend/scenario.py`) exactly as any other
`EconomicEvent` already is — no adapter-aware branching was added to
`scenario.py` or the engine itself. The engine has no knowledge of where a
shock's data came from; it only ever consumes the event/shock shape every
prior session already produces.

## Limitations

- Only two `series_id` mappings exist in V0 (`FEDFUNDS`, `DCOILWTICO`).
  Extending coverage means adding entries to `SIGNAL_RULES`, not new engine
  logic.
- `value_change` direction is not modeled beyond magnitude: a rate cut and a
  rate hike of the same size produce the same shock magnitude, since the
  existing engine's `rates`/`energy` nodes only represent upward stress
  pressure (there is no rate-relief or oil-price-relief shock shape yet, the
  same limitation Session 13 documented for `federal-rate-cut-v0`). A future
  session would need to add that direction handling explicitly, not have
  this adapter invent it silently.
- No caching, retry, deduplication, or staleness handling — each call to
  `normalize_signal` is a pure, stateless function over one `ExternalSignal`.
- No frontend "Load External Signal" panel yet; that is explicitly deferred
  to a future session once live fetching is intentionally introduced.

See the Session 16 entry in `WORKLOG.md` for verification results.

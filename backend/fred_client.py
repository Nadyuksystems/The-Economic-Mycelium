from __future__ import annotations

import os

import httpx

from .external_adapter import ExternalSignal

FRED_API_BASE = "https://api.stlouisfed.org/fred/series/observations"
FRED_API_KEY_ENV_VAR = "FRED_API_KEY"

# FRED's sentinel value for a missing/not-yet-published observation.
_MISSING_VALUE = "."


class FredClientError(Exception):
    """Raised for any live-fetch failure. Messages are built only from
    known-safe fields (series_id, HTTP status) — never from a raw httpx
    exception, which embeds the full request URL (including the API key
    query parameter) in its string representation."""


def get_fred_api_key() -> str | None:
    """The only place in this codebase that reads FRED_API_KEY. Never
    logged, never returned to a caller, never hardcoded."""

    return os.environ.get(FRED_API_KEY_ENV_VAR)


def fetch_latest_observation(
    series_id: str,
    *,
    client: httpx.Client | None = None,
) -> ExternalSignal:
    """Fetch the two most recent observations for series_id from the live
    FRED API and convert them into an ExternalSignal (value_change = latest
    minus previous). Raises FredClientError on any failure, including a
    missing API key, an HTTP error, a timeout, or an unusable response —
    never a raw httpx exception."""

    payload = fetch_observation_payload(series_id, client=client)
    observations = payload.get("observations")
    if not isinstance(observations, list):
        raise FredClientError(
            f"FRED response for series '{series_id}' was not in the expected shape."
        )

    usable = [
        obs
        for obs in observations
        if isinstance(obs, dict)
        and obs.get("value") not in (None, _MISSING_VALUE)
        and obs.get("date")
    ]

    if len(usable) < 2:
        raise FredClientError(
            f"FRED did not return two usable observations for series '{series_id}'."
        )

    try:
        latest, previous = usable[0], usable[1]
        latest_value = float(latest["value"])
        previous_value = float(previous["value"])
    except (KeyError, ValueError):
        raise FredClientError(
            f"FRED observation values for series '{series_id}' were not numeric."
        ) from None

    return ExternalSignal(
        source="FRED",
        series_id=series_id,
        value_change=latest_value - previous_value,
        unit="fred_native_units",
        as_of_date=latest["date"],
    )


def fetch_observation_payload(
    series_id: str,
    *,
    client: httpx.Client | None = None,
) -> dict:
    """Fetch and return the provider-shaped JSON object for a FRED series.

    This is the V1 snapshot boundary: it verifies transport, HTTP status, and
    JSON-object decoding, but intentionally leaves observation validation to
    `fred_replay.py` after the raw response has been checksummed and saved.
    """

    api_key = get_fred_api_key()
    if not api_key:
        raise FredClientError(
            f"{FRED_API_KEY_ENV_VAR} is not set; no live request was attempted."
        )

    owns_client = client is None
    resolved_client = client or httpx.Client(timeout=10.0)

    try:
        response = resolved_client.get(
            FRED_API_BASE,
            params={
                "series_id": series_id,
                "api_key": api_key,
                "file_type": "json",
                "sort_order": "desc",
                "limit": 2,
            },
        )
    except httpx.HTTPError as exc:
        raise FredClientError(
            f"Request to FRED for series '{series_id}' failed: {type(exc).__name__}."
        ) from None
    finally:
        if owns_client:
            resolved_client.close()

    if response.status_code != 200:
        raise FredClientError(
            f"FRED returned HTTP {response.status_code} for series '{series_id}'."
        )

    try:
        payload = response.json()
    except ValueError:
        raise FredClientError(
            f"FRED response for series '{series_id}' was not valid JSON."
        ) from None
    if not isinstance(payload, dict):
        raise FredClientError(
            f"FRED response for series '{series_id}' was not a JSON object."
        )
    return payload

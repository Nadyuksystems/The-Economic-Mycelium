from __future__ import annotations

import os

import httpx

from .external_adapter import ExternalSignal

BLS_API_BASE = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
BLS_API_KEY_ENV_VAR = "BLS_API_KEY"


class BlsClientError(Exception):
    """Raised for any live-fetch failure. Messages are built only from
    known-safe fields (series_id, HTTP status) — never from a raw httpx
    exception, which could embed sensitive params."""


def get_bls_api_key() -> str | None:
    """The only place in this codebase that reads BLS_API_KEY."""

    return os.environ.get(BLS_API_KEY_ENV_VAR)


def fetch_bls_observation_payload(
    series_id: str,
    *,
    client: httpx.Client | None = None,
) -> dict:
    """Fetch raw JSON payload for series_id from BLS API."""

    api_key = get_bls_api_key()
    if not api_key:
        raise BlsClientError(
            f"BLS API key is not configured. Set '{BLS_API_KEY_ENV_VAR}' in the environment."
        )

    headers = {"Content-Type": "application/json"}
    body = {
        "seriesid": [series_id],
        "registrationkey": api_key,
    }

    managed_client = client is None
    c = client or httpx.Client(timeout=10.0)
    try:
        response = c.post(BLS_API_BASE, json=body, headers=headers)
    except httpx.TimeoutException as exc:
        raise BlsClientError(f"Request to BLS API timed out for series '{series_id}'.") from exc
    except httpx.RequestError as exc:
        raise BlsClientError(
            f"Could not connect to BLS API for series '{series_id}'."
        ) from exc
    finally:
        if managed_client:
            c.close()

    if response.status_code != 200:
        raise BlsClientError(
            f"BLS API returned unexpected HTTP status {response.status_code} for series '{series_id}'."
        )

    try:
        return response.json()
    except Exception as exc:
        raise BlsClientError(
            f"BLS API returned invalid JSON for series '{series_id}'."
        ) from exc


def fetch_latest_bls_observation(
    series_id: str,
    *,
    client: httpx.Client | None = None,
) -> ExternalSignal:
    """Fetch recent observations for series_id from BLS and build ExternalSignal."""

    payload = fetch_bls_observation_payload(series_id, client=client)
    results = payload.get("Results", {}).get("series", [])
    if not results or not isinstance(results, list):
        raise BlsClientError(
            f"BLS response for series '{series_id}' was not in the expected shape."
        )

    series_data = results[0].get("data", [])
    if not isinstance(series_data, list) or len(series_data) < 2:
        raise BlsClientError(
            f"BLS did not return two usable observations for series '{series_id}'."
        )

    try:
        latest = float(series_data[0]["value"])
        prev = float(series_data[1]["value"])
        value_change = round(latest - prev, 4)
        as_of_date = f"{series_data[0]['year']}-{series_data[0]['period'].replace('M', '').replace('Q', ''):0>2}-01"
    except (KeyError, ValueError, TypeError) as exc:
        raise BlsClientError(
            f"Could not parse numeric observations from BLS payload for series '{series_id}'."
        ) from exc

    return ExternalSignal(
        source="BLS",
        series_id=series_id,
        value_change=value_change,
        unit="pct_points",
        as_of_date=as_of_date,
    )

from __future__ import annotations

import os

import httpx

from .external_adapter import ExternalSignal

BEA_API_BASE = "https://apps.bea.gov/api/data"
BEA_API_KEY_ENV_VAR = "BEA_API_KEY"


class BeaClientError(Exception):
    """Raised for any live-fetch failure. Messages are built only from
    known-safe fields (series_id, HTTP status) — never from raw httpx
    exceptions that could embed sensitive parameters."""


def get_bea_api_key() -> str | None:
    """The only place in this codebase that reads BEA_API_KEY."""

    return os.environ.get(BEA_API_KEY_ENV_VAR)


def fetch_bea_observation_payload(
    series_id: str,
    *,
    client: httpx.Client | None = None,
) -> dict:
    """Fetch raw JSON payload for series_id from BEA API."""

    api_key = get_bea_api_key()
    if not api_key:
        raise BeaClientError(
            f"BEA API key is not configured. Set '{BEA_API_KEY_ENV_VAR}' in the environment."
        )

    params = {
        "UserID": api_key,
        "method": "GetData",
        "datasetname": "NIPA",
        "TableName": series_id,
        "Frequency": "Q",
        "Year": "X",
        "ResultFormat": "JSON",
    }

    managed_client = client is None
    c = client or httpx.Client(timeout=10.0)
    try:
        response = c.get(BEA_API_BASE, params=params)
    except httpx.TimeoutException as exc:
        raise BeaClientError(f"Request to BEA API timed out for series '{series_id}'.") from exc
    except httpx.RequestError as exc:
        raise BeaClientError(
            f"Could not connect to BEA API for series '{series_id}'."
        ) from exc
    finally:
        if managed_client:
            c.close()

    if response.status_code != 200:
        raise BeaClientError(
            f"BEA API returned unexpected HTTP status {response.status_code} for series '{series_id}'."
        )

    try:
        return response.json()
    except Exception as exc:
        raise BeaClientError(
            f"BEA API returned invalid JSON for series '{series_id}'."
        ) from exc


def fetch_latest_bea_observation(
    series_id: str,
    *,
    client: httpx.Client | None = None,
) -> ExternalSignal:
    """Fetch recent observations for series_id from BEA and build ExternalSignal."""

    payload = fetch_bea_observation_payload(series_id, client=client)
    data = payload.get("BEAAPI", {}).get("Results", {}).get("Data", [])
    if not isinstance(data, list) or len(data) < 2:
        raise BeaClientError(
            f"BEA did not return two usable observations for series '{series_id}'."
        )

    try:
        latest = float(data[-1]["DataValue"].replace(",", ""))
        prev = float(data[-2]["DataValue"].replace(",", ""))
        value_change = round(latest - prev, 4)
        as_of_date = f"{data[-1]['TimePeriod'][:4]}-01-01"
    except (KeyError, ValueError, TypeError) as exc:
        raise BeaClientError(
            f"Could not parse numeric observations from BEA payload for series '{series_id}'."
        ) from exc

    return ExternalSignal(
        source="BEA",
        series_id=series_id,
        value_change=value_change,
        unit="pct_points",
        as_of_date=as_of_date,
    )

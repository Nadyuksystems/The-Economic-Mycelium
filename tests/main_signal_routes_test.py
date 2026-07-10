import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.external_adapter import ExternalSignal
from backend.fred_client import FRED_API_KEY_ENV_VAR, FredClientError
from backend.main import app


class SignalIngestRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_known_series_signal_produces_matched_result_and_scenario(self):
        response = self.client.post(
            "/signal/ingest",
            json={
                "signal": {
                    "source": "FRED",
                    "series_id": "FEDFUNDS",
                    "value_change": 1.00,
                    "unit": "pct_points",
                    "as_of_date": "2026-06-01",
                }
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["normalization"]["matched"])
        self.assertEqual(len(payload["normalization"]["event"]["shocks"]), 1)
        self.assertEqual(payload["normalization"]["event"]["shocks"][0]["nodeId"], "rates")
        self.assertTrue(payload["scenario"]["view"]["causal_trace"]["material_downstream_propagation"])

    def test_unknown_series_signal_stays_calm_without_fabrication(self):
        response = self.client.post(
            "/signal/ingest",
            json={
                "signal": {
                    "source": "FRED",
                    "series_id": "UNKNOWN_SERIES_ID",
                    "value_change": 3.0,
                    "unit": "unspecified",
                    "as_of_date": "2026-06-20",
                }
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload["normalization"]["matched"])
        self.assertEqual(payload["normalization"]["event"]["shocks"], [])
        self.assertFalse(payload["scenario"]["view"]["causal_trace"]["material_downstream_propagation"])

    def test_ingest_rejects_malformed_body(self):
        response = self.client.post("/signal/ingest", json={})

        self.assertEqual(response.status_code, 422)


class SignalFetchLiveRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self._env_backup = os.environ.pop(FRED_API_KEY_ENV_VAR, None)

    def tearDown(self):
        if self._env_backup is not None:
            os.environ[FRED_API_KEY_ENV_VAR] = self._env_backup
        else:
            os.environ.pop(FRED_API_KEY_ENV_VAR, None)

    def test_missing_key_returns_503_with_no_leak(self):
        response = self.client.post("/signal/fetch-live", json={"series_id": "FEDFUNDS"})

        self.assertEqual(response.status_code, 503)
        detail = response.json()["detail"]
        self.assertIn("FRED_API_KEY", detail)
        self.assertNotIn("api_key", detail)

    def test_successful_live_fetch_mocked_returns_scenario(self):
        os.environ[FRED_API_KEY_ENV_VAR] = "test-key-value"
        fake_signal = ExternalSignal(
            source="FRED",
            series_id="FEDFUNDS",
            value_change=1.00,
            unit="fred_native_units",
            as_of_date="2026-06-01",
        )

        with patch("backend.main.fetch_latest_observation", return_value=fake_signal) as mocked:
            response = self.client.post("/signal/fetch-live", json={"series_id": "FEDFUNDS"})

        mocked.assert_called_once_with("FEDFUNDS")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["normalization"]["matched"])
        self.assertEqual(payload["normalization"]["event"]["shocks"][0]["nodeId"], "rates")

    def test_fetch_failure_returns_502_with_no_leak(self):
        os.environ[FRED_API_KEY_ENV_VAR] = "super-secret-should-never-leak"

        with patch(
            "backend.main.fetch_latest_observation",
            side_effect=FredClientError("FRED returned HTTP 400 for series 'BOGUS'."),
        ):
            response = self.client.post("/signal/fetch-live", json={"series_id": "BOGUS"})

        self.assertEqual(response.status_code, 502)
        detail = response.json()["detail"]
        self.assertIn("BOGUS", detail)
        self.assertNotIn("super-secret-should-never-leak", detail)

    def test_fetch_live_rejects_malformed_body(self):
        os.environ[FRED_API_KEY_ENV_VAR] = "test-key-value"

        response = self.client.post("/signal/fetch-live", json={})

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()

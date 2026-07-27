import unittest
from unittest.mock import patch

import httpx

from backend.bea_client import (
    BEA_API_KEY_ENV_VAR,
    BeaClientError,
    fetch_bea_observation_payload,
    fetch_latest_bea_observation,
)


def _mock_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


class BeaClientTests(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    def test_missing_api_key_raises_bea_client_error(self):
        with self.assertRaises(BeaClientError) as ctx:
            fetch_latest_bea_observation("GDP")
        self.assertIn("BEA API key is not configured", str(ctx.exception))

    @patch.dict("os.environ", {BEA_API_KEY_ENV_VAR: "test-bea-key"})
    def test_successful_bea_fetch(self):
        payload = {
            "BEAAPI": {
                "Results": {
                    "Data": [
                        {"TimePeriod": "2026Q1", "DataValue": "2.5"},
                        {"TimePeriod": "2026Q2", "DataValue": "1.0"},
                    ]
                }
            }
        }

        def handler(request):
            return httpx.Response(200, json=payload)

        signal = fetch_latest_bea_observation("GDP", client=_mock_client(handler))
        self.assertEqual(signal.source, "BEA")
        self.assertEqual(signal.series_id, "GDP")
        self.assertAlmostEqual(signal.value_change, -1.5)


if __name__ == "__main__":
    unittest.main()

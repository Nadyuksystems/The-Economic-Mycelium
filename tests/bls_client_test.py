import unittest
from unittest.mock import patch

import httpx

from backend.bls_client import (
    BLS_API_KEY_ENV_VAR,
    BlsClientError,
    fetch_bls_observation_payload,
    fetch_latest_bls_observation,
)


def _mock_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


class BlsClientTests(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    def test_missing_api_key_raises_bls_client_error(self):
        with self.assertRaises(BlsClientError) as ctx:
            fetch_latest_bls_observation("PPIACO")
        self.assertIn("BLS API key is not configured", str(ctx.exception))

    @patch.dict("os.environ", {BLS_API_KEY_ENV_VAR: "test-bls-key"})
    def test_successful_bls_fetch(self):
        payload = {
            "Results": {
                "series": [
                    {
                        "seriesID": "PPIACO",
                        "data": [
                            {"year": "2026", "period": "M05", "value": "265.0"},
                            {"year": "2026", "period": "M04", "value": "260.0"},
                        ],
                    }
                ]
            }
        }

        def handler(request):
            return httpx.Response(200, json=payload)

        signal = fetch_latest_bls_observation("PPIACO", client=_mock_client(handler))
        self.assertEqual(signal.source, "BLS")
        self.assertEqual(signal.series_id, "PPIACO")
        self.assertAlmostEqual(signal.value_change, 5.0)


if __name__ == "__main__":
    unittest.main()

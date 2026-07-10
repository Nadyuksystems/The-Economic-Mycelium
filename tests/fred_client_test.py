import unittest

import httpx

from backend.fred_client import FRED_API_KEY_ENV_VAR, FredClientError, fetch_latest_observation


def _mock_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def _observations_response(observations):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"observations": observations})

    return handler


class FredClientTests(unittest.TestCase):
    def setUp(self):
        self._env_backup = __import__("os").environ.pop(FRED_API_KEY_ENV_VAR, None)

    def tearDown(self):
        import os

        if self._env_backup is not None:
            os.environ[FRED_API_KEY_ENV_VAR] = self._env_backup
        else:
            os.environ.pop(FRED_API_KEY_ENV_VAR, None)

    def test_missing_api_key_raises_before_any_request(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.fail("No request should have been attempted without an API key.")

        with self.assertRaises(FredClientError) as ctx:
            fetch_latest_observation("FEDFUNDS", client=_mock_client(handler))

        self.assertIn(FRED_API_KEY_ENV_VAR, str(ctx.exception))

    def test_successful_fetch_computes_value_change_from_latest_two(self):
        import os

        os.environ[FRED_API_KEY_ENV_VAR] = "test-key-value"
        handler = _observations_response(
            [
                {"date": "2026-06-01", "value": "5.50"},
                {"date": "2026-05-01", "value": "5.25"},
            ]
        )

        signal = fetch_latest_observation("FEDFUNDS", client=_mock_client(handler))

        self.assertEqual(signal.source, "FRED")
        self.assertEqual(signal.series_id, "FEDFUNDS")
        self.assertAlmostEqual(signal.value_change, 0.25)
        self.assertEqual(signal.as_of_date, "2026-06-01")

    def test_missing_observation_sentinel_raises(self):
        import os

        os.environ[FRED_API_KEY_ENV_VAR] = "test-key-value"
        handler = _observations_response(
            [
                {"date": "2026-06-01", "value": "."},
                {"date": "2026-05-01", "value": "5.25"},
            ]
        )

        with self.assertRaises(FredClientError):
            fetch_latest_observation("FEDFUNDS", client=_mock_client(handler))

    def test_too_few_observations_raises(self):
        import os

        os.environ[FRED_API_KEY_ENV_VAR] = "test-key-value"
        handler = _observations_response([{"date": "2026-06-01", "value": "5.50"}])

        with self.assertRaises(FredClientError):
            fetch_latest_observation("FEDFUNDS", client=_mock_client(handler))

    def test_http_error_status_raises_without_leaking_request(self):
        import os

        os.environ[FRED_API_KEY_ENV_VAR] = "super-secret-key-should-never-leak"

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(400, json={"error_message": "Bad Request."})

        with self.assertRaises(FredClientError) as ctx:
            fetch_latest_observation("FEDFUNDS", client=_mock_client(handler))

        message = str(ctx.exception)
        self.assertIn("400", message)
        self.assertNotIn("super-secret-key-should-never-leak", message)
        self.assertNotIn("api_key", message)

    def test_transport_error_raises_without_leaking_request(self):
        import os

        os.environ[FRED_API_KEY_ENV_VAR] = "super-secret-key-should-never-leak"

        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectTimeout("simulated timeout", request=request)

        with self.assertRaises(FredClientError) as ctx:
            fetch_latest_observation("FEDFUNDS", client=_mock_client(handler))

        message = str(ctx.exception)
        self.assertNotIn("super-secret-key-should-never-leak", message)
        self.assertNotIn("api_key", message)

    def test_non_numeric_value_raises(self):
        import os

        os.environ[FRED_API_KEY_ENV_VAR] = "test-key-value"
        handler = _observations_response(
            [
                {"date": "2026-06-01", "value": "not-a-number"},
                {"date": "2026-05-01", "value": "5.25"},
            ]
        )

        with self.assertRaises(FredClientError):
            fetch_latest_observation("FEDFUNDS", client=_mock_client(handler))


if __name__ == "__main__":
    unittest.main()

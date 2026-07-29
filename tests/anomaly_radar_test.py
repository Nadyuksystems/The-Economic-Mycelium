import unittest
from fastapi.testclient import TestClient

from backend.anomaly_radar import calculate_z_score, scan_anomaly_radar
from backend.contracts import AnomalyRadarReport, MacroAnomalyAlert
from backend.main import app


class TestAnomalyRadar(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_calculate_z_score(self):
        z = calculate_z_score(5.0, 2.5, 1.0)
        self.assertEqual(z, 2.5)

    def test_scan_anomaly_radar_default_fixtures(self):
        report = scan_anomaly_radar()
        self.assertIsInstance(report, AnomalyRadarReport)
        self.assertEqual(report.monitored_series_count, 12)
        self.assertIn(report.highest_severity, ("CALM", "INFO", "WARNING", "CRITICAL"))

    def test_scan_anomaly_radar_custom_signals(self):
        custom_signals = [
            {"series_id": "FEDFUNDS", "value_change": 6.5, "unit": "pct_points", "as_of_date": "2026-07-28"},
            {"series_id": "DCOILWTICO", "value_change": 0.5, "unit": "USD/barrel", "as_of_date": "2026-07-28"},
        ]
        report = scan_anomaly_radar(custom_signals)
        self.assertEqual(report.highest_severity, "CRITICAL")
        self.assertTrue(len(report.active_alerts) >= 1)
        alert = report.active_alerts[0]
        self.assertEqual(alert.series_id, "FEDFUNDS")
        self.assertEqual(alert.severity, "CRITICAL")

    def test_get_telemetry_radar_api(self):
        response = self.client.get("/telemetry/radar")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["monitored_series_count"], 12)
        self.assertIn("highest_severity", data)
        self.assertIn("active_alerts", data)

    def test_post_telemetry_scan_api(self):
        custom_signals = [
            {"series_id": "MORTGAGE30US", "value_change": 4.0, "unit": "pct_points", "as_of_date": "2026-07-28"}
        ]
        response = self.client.post("/telemetry/scan", json=custom_signals)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["highest_severity"], "WARNING")
        self.assertEqual(len(data["active_alerts"]), 1)


if __name__ == "__main__":
    unittest.main()

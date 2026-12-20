import unittest
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend.freshness_monitor import evaluate_registry_freshness
from backend.main import app
from backend.source_registry import load_source_registry

# Reference evaluation time for deterministic test runs
FIXED_REF_TIME = datetime(2026, 6, 20, 12, 0, tzinfo=timezone.utc)

# Standard mock observation dates matching sample fixtures
ALL_FRESH_DATES = {
    "FEDFUNDS": "2026-06-01",
    "DCOILWTICO": "2026-06-15",
    "MORTGAGE30US": "2026-06-18",
    "T10Y2Y": "2026-06-19",
    "CPIAUCSL": "2026-06-10",
    "UNRATE": "2026-06-05",
    "BAMLH0A0HYM2": "2026-06-19",
    "GDP": "2026-06-01",
    "PCE": "2026-06-10",
    "PPIACO": "2026-06-12",
    "ECI": "2026-06-15",
    "CES0000000001": "2026-06-05",
}


class FreshnessMonitorTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.registry = load_source_registry()

    def test_evaluate_registry_freshness_default_eval(self):
        report = evaluate_registry_freshness(
            self.registry, eval_date=FIXED_REF_TIME, custom_dates=ALL_FRESH_DATES
        )

        self.assertEqual(report.total_sources, 12)
        self.assertEqual(report.fresh_count, 12)
        self.assertEqual(report.overall_health, "healthy")
        self.assertEqual(len(report.sources), 12)

    def test_stale_warning_classification(self):
        # Setting observation date for DCOILWTICO to 9 days old (max_age 7 -> STALE_WARNING)
        custom = dict(ALL_FRESH_DATES)
        custom["DCOILWTICO"] = "2026-06-11"  # 9 days old on 2026-06-20
        report = evaluate_registry_freshness(
            self.registry, eval_date=FIXED_REF_TIME, custom_dates=custom
        )

        dcoil_info = next(s for s in report.sources if s.series_id == "DCOILWTICO")
        self.assertEqual(dcoil_info.status, "STALE_WARNING")
        self.assertEqual(dcoil_info.age_days, 9)
        self.assertEqual(report.warning_count, 1)
        self.assertEqual(report.overall_health, "degraded")

    def test_expired_critical_classification(self):
        # Setting observation date for DCOILWTICO to 20 days old (max_age 7 -> EXPIRED_CRITICAL)
        custom = dict(ALL_FRESH_DATES)
        custom["DCOILWTICO"] = "2026-05-31"  # 20 days old on 2026-06-20
        report = evaluate_registry_freshness(
            self.registry, eval_date=FIXED_REF_TIME, custom_dates=custom
        )

        dcoil_info = next(s for s in report.sources if s.series_id == "DCOILWTICO")
        self.assertEqual(dcoil_info.status, "EXPIRED_CRITICAL")
        self.assertEqual(report.critical_count, 1)
        self.assertEqual(report.overall_health, "critical")

    def test_get_freshness_route(self):
        response = self.client.get("/data/freshness")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["total_sources"], 12)
        self.assertIn("evaluated_at", data)
        self.assertIn(data["overall_health"], ["healthy", "degraded", "critical"])
        self.assertEqual(len(data["sources"]), 12)
        # Without vintage observations the route must not fabricate Fresh.
        self.assertEqual(data["fresh_count"] + data["unobserved_count"]
                         + data["warning_count"] + data["critical_count"], 12)

    def test_default_evaluation_is_unobserved_without_dates(self):
        report = evaluate_registry_freshness(
            self.registry, eval_date=FIXED_REF_TIME
        )
        self.assertEqual(report.unobserved_count, 12)
        self.assertEqual(report.fresh_count, 0)
        self.assertEqual(report.overall_health, "critical")


if __name__ == "__main__":
    unittest.main()

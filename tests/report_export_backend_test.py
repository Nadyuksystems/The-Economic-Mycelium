from __future__ import annotations

import unittest
from fastapi.testclient import TestClient

from backend.main import app


class ReportExportBackendTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_post_report_export_default_branding(self) -> None:
        res = self.client.post(
            "/report/export",
            json={"run_id": "run-test-123"},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["run_id"], "run-test-123")
        self.assertIn("filename", data)
        self.assertEqual(data["report_model"]["branding"]["institution_title"], "Macro Stress Terminal")
        self.assertEqual(data["report_model"]["branding"]["classification_label"], "UNCLASSIFIED")

    def test_post_report_export_custom_branding(self) -> None:
        res = self.client.post(
            "/report/export",
            json={
                "run_id": "run-test-456",
                "branding": {
                    "institution_title": "Acme Capital Research Desk",
                    "analyst_notes": "High rate stress detected in regional housing markets.",
                    "classification_label": "CONFIDENTIAL",
                    "brand_color": "#0f766e",
                },
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["report_model"]["branding"]["institution_title"], "Acme Capital Research Desk")
        self.assertEqual(data["report_model"]["branding"]["classification_label"], "CONFIDENTIAL")
        self.assertIn("High rate stress", data["report_model"]["branding"]["analyst_notes"])


if __name__ == "__main__":
    unittest.main()

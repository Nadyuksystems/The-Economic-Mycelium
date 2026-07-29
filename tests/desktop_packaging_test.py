import os
import unittest
from fastapi.testclient import TestClient

from backend.contracts import DesktopStatusReport
from backend.main import app
from desktop.desktop_launcher import (
    check_backend_health,
    load_desktop_config,
)


class TestDesktopPackaging(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_desktop_config_loading(self):
        config = load_desktop_config()
        self.assertEqual(config.get("environment"), "desktop_native")
        self.assertEqual(config.get("port_backend"), 8000)
        self.assertEqual(config.get("port_frontend"), 5173)
        self.assertEqual(config.get("window_width"), 1440)
        self.assertEqual(config.get("window_height"), 900)

    def test_desktop_status_report_contract(self):
        report = DesktopStatusReport(
            app_version="0.0.1",
            environment="desktop_native",
            backend_pid=1234,
            is_backend_alive=True,
            window_dimensions={"width": 1440, "height": 900},
        )
        self.assertEqual(report.environment, "desktop_native")
        self.assertEqual(report.backend_pid, 1234)
        self.assertTrue(report.is_backend_alive)

    def test_get_desktop_status_api(self):
        response = self.client.get("/desktop/status")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["app_version"], "0.0.1")
        self.assertEqual(data["environment"], "desktop_native")
        self.assertTrue(data["is_backend_alive"])
        self.assertIsNotNone(data["backend_pid"])
        self.assertEqual(data["window_dimensions"]["width"], 1440)


if __name__ == "__main__":
    unittest.main()

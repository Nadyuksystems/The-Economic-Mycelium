from __future__ import annotations

import unittest
from fastapi.testclient import TestClient

from backend.main import app
from backend.plugin_system import (
    BaseMyceliumPlugin,
    PluginManager,
    get_plugin_registry_report,
    reload_plugins,
)
from backend.contracts import PluginRegistryReport, PluginManifest


class TestPluginSystem(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_plugin_discovery_and_registry(self):
        report = get_plugin_registry_report()
        self.assertIsInstance(report, PluginRegistryReport)
        self.assertGreaterEqual(len(report.active_plugins), 1)

        cre_manifest = next(
            (p for p in report.active_plugins if p.plugin_id == "cre_exposure"), None
        )
        self.assertIsNotNone(cre_manifest)
        if cre_manifest:
            self.assertEqual(cre_manifest.plugin_name, "Commercial Real Estate & Private Credit Risk Plugin")
            self.assertEqual(cre_manifest.custom_nodes_count, 1)
            self.assertEqual(cre_manifest.custom_edges_count, 2)

    def test_custom_nodes_and_edges_registration(self):
        pm = PluginManager.get_instance()
        nodes = pm.get_all_custom_nodes()
        edges = pm.get_all_custom_edges()

        self.assertGreaterEqual(len(nodes), 1)
        self.assertGreaterEqual(len(edges), 2)

        cre_node = next((n for n in nodes if n.get("id") == "commercial_real_estate"), None)
        self.assertIsNotNone(cre_node)
        if cre_node:
            self.assertEqual(cre_node["label"], "Commercial Real Estate Debt")
            self.assertEqual(cre_node["cluster"], "housing")

    def test_plugins_list_and_reload_api(self):
        resp_list = self.client.get("/plugins/list")
        self.assertEqual(resp_list.status_code, 200)
        data_list = resp_list.json()
        self.assertIn("active_plugins", data_list)
        self.assertGreaterEqual(len(data_list["active_plugins"]), 1)

        resp_reload = self.client.post("/plugins/reload")
        self.assertEqual(resp_reload.status_code, 200)
        data_reload = resp_reload.json()
        self.assertIn("total_custom_nodes", data_reload)


if __name__ == "__main__":
    unittest.main()

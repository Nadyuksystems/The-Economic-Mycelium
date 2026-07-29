from __future__ import annotations

import unittest
from fastapi.testclient import TestClient

from backend.contracts import LODLevel, NodeType, SectorNode, SupplyChainEdge
from backend.main import app
from backend.sample_data import load_graph


class SectorCorridorBackendTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_load_graph_contains_sectors_and_corridors(self) -> None:
        graph = load_graph()
        self.assertGreaterEqual(len(graph.nodes), 36)
        self.assertGreaterEqual(len(graph.sectors), 24)
        self.assertGreaterEqual(len(graph.corridors), 5)
        self.assertGreaterEqual(len(graph.supply_chain_edges), 2)

    def test_lod_0_macro_only(self) -> None:
        graph = load_graph()
        macro_graph = graph.filter_by_lod(LODLevel.MACRO_ONLY)
        self.assertFalse(any(n.id.startswith("gics_") for n in macro_graph.nodes))
        self.assertNotIn(NodeType.CORRIDOR, {n.type for n in macro_graph.nodes})
        self.assertNotIn(NodeType.SUPPLY_CHAIN, {n.type for n in macro_graph.nodes})
        self.assertEqual(len(macro_graph.nodes), 12)

    def test_lod_1_sectoral(self) -> None:
        graph = load_graph()
        sector_graph = graph.filter_by_lod(LODLevel.SECTORAL)
        node_types = {n.type for n in sector_graph.nodes}
        self.assertIn(NodeType.SECTOR, node_types)
        self.assertNotIn(NodeType.CORRIDOR, node_types)
        self.assertNotIn(NodeType.SUPPLY_CHAIN, node_types)

    def test_lod_2_full_detail(self) -> None:
        graph = load_graph()
        full_graph = graph.filter_by_lod(LODLevel.FULL_DETAIL)
        node_types = {n.type for n in full_graph.nodes}
        self.assertIn(NodeType.CORRIDOR, node_types)
        self.assertIn(NodeType.SUPPLY_CHAIN, node_types)
        self.assertEqual(len(full_graph.nodes), len(graph.nodes))

    def test_get_graph_endpoint_lod_filtering(self) -> None:
        res0 = self.client.get("/graph?lod=0")
        self.assertEqual(res0.status_code, 200)
        data0 = res0.json()
        self.assertEqual(len(data0["nodes"]), 12)

        res2 = self.client.get("/graph?lod=2")
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertGreaterEqual(len(data2["nodes"]), 36)

    def test_get_sectors_endpoint(self) -> None:
        res = self.client.get("/sectors")
        self.assertEqual(res.status_code, 200)
        sectors = res.json()
        self.assertGreaterEqual(len(sectors), 24)
        tech_sector = next((s for s in sectors if s["id"] == "gics_software"), None)
        self.assertIsNotNone(tech_sector)
        self.assertEqual(tech_sector["gics_sector"], "Information Technology")

    def test_get_corridors_endpoint(self) -> None:
        res = self.client.get("/corridors")
        self.assertEqual(res.status_code, 200)
        corridors = res.json()
        self.assertGreaterEqual(len(corridors), 5)
        suez = next((c for c in corridors if c["id"] == "choke_suez"), None)
        self.assertIsNotNone(suez)
        self.assertEqual(suez["chokepoint_type"], "maritime_canal")


if __name__ == "__main__":
    unittest.main()

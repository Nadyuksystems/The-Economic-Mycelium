"""Tests for official OECD ICIO CSV ingestion and the Eurozone regional I-O pack."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.contracts import EconomicEvent, EventShock
from backend.dynamics.solver import CoupledDynamicsConfig, run_coupled_dynamics
from backend.main import app
from backend.oecd_icio_importer import (
    classify_oecd_code,
    import_oecd_icio_csv_to_pack,
    load_oecd_icio_csv_operators,
)
from backend.pack_loader import list_available_packs, load_pack_operators


SAMPLE_OECD_CSV = """CODE,USA_C26,DEU_C29,TWN_C26,JPN_H50,OUT
USA_C26,0.0,120.5,45.0,15.0,900.0
DEU_C29,25.0,0.0,12.0,30.0,1100.0
TWN_C26,310.0,180.0,0.0,65.0,850.0
JPN_H50,90.0,75.0,140.0,0.0,520.0
"""


class OecdIcioAndEurozonePackTest(unittest.TestCase):
    def test_oecd_icio_csv_importer_round_trip_with_sha256_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_path = tmp_path / "oecd_icio_sample.csv"
            csv_path.write_text(SAMPLE_OECD_CSV, encoding="utf-8")

            manifest = import_oecd_icio_csv_to_pack(
                csv_path=csv_path,
                pack_id="oecd-sample-test",
                pack_name="OECD Sample Slice",
                output_dir=tmp_path / "packs",
            )
            self.assertEqual(manifest["pack_id"], "oecd-sample-test")
            self.assertEqual(manifest["provenance"]["source_type"], "official")
            self.assertEqual(len(manifest["provenance"]["source_sha256"]), 64)
            self.assertEqual(len(manifest["nodes"]), 4)

            ops = load_pack_operators("oecd-sample-test", packs_dir=tmp_path / "packs")
            self.assertEqual(ops.node_ids, ["USA_C26", "DEU_C29", "TWN_C26", "JPN_H50"])
            # C26 semiconductors should get low short-run CES elasticity (0.20)
            self.assertAlmostEqual(float(ops.sigma[ops.node_index["TWN_C26"]]), 0.20, places=4)

            # Direct operator loader should match round-trip pack
            direct_ops = load_oecd_icio_csv_operators(csv_path)
            self.assertEqual(direct_ops.node_ids, ops.node_ids)

            event = EconomicEvent(
                id="twn-fab-shock",
                label="TWN_C26 shock",
                origin="TWN_C26",
                summary="Semiconductor fab shock",
                description="OECD ICIO test",
                shocks=[EventShock(nodeId="TWN_C26", shock=0.85, delay=0, duration=2, note="fab")],
                confidence=0.95,
            )
            traj = run_coupled_dynamics(ops, event, CoupledDynamicsConfig(steps=3))
            calm = run_coupled_dynamics(ops, event.model_copy(update={"shocks": []}), CoupledDynamicsConfig(steps=3))
            self.assertGreater(
                float(traj.observable_stress[-1, ops.node_index["USA_C26"]]),
                float(calm.observable_stress[-1, ops.node_index["USA_C26"]]) + 0.05,
            )

    def test_eurozone_pack_loads_and_propagates_ttf_gas_shock_via_api(self) -> None:
        pack_ids = [p["pack_id"] for p in list_available_packs()]
        self.assertIn("eu-eurostat-ecb", pack_ids)

        client = TestClient(app)
        resp = client.post(
            "/packs/eu-eurostat-ecb/simulate",
            json={"shock_node_id": "eu_ttf_gas_lng", "shock_magnitude": 0.85, "steps": 4},
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["pack_id"], "eu-eurostat-ecb")
        self.assertEqual(len(body["nodes"]), 10)
        deltas = {n["node_id"]: n["delta"] for n in body["nodes"]}
        self.assertGreater(deltas["eu_power_grid"], 0.05)
        self.assertGreater(deltas["eu_chemicals_materials"], 0.05)


if __name__ == "__main__":
    unittest.main()

"""Mathematical invariant and integration tests for Economic Mycelium V2 coupled dynamics."""

from __future__ import annotations

import unittest

import numpy as np
from fastapi.testclient import TestClient

from backend.contracts import EconomicEvent, EventShock, ManualScenarioInputs, MonteCarloRequest, NodeType, PropagationOptions
from backend.dynamics.copula_mc import run_student_t_monte_carlo
from backend.dynamics.operators import build_operators_from_graph, build_operators_from_io_flows
from backend.dynamics.solver import CoupledDynamicsConfig, run_coupled_dynamics
from backend.dynamics.spectral import (
    analyze_spectral_regime,
    compute_exact_shock_sensitivity,
    compute_ihara_nonbacktracking_metrics,
)
from backend.main import app
from backend.monte_carlo import run_monte_carlo_simulation
from backend.pack_loader import list_available_packs, load_pack_operators
from backend.sample_data import load_events, load_graph
from backend.scenario import run_scenario


class DynamicsV2MathInvariantsTest(unittest.TestCase):
    def test_ces_complementarity_amplifies_critical_chokepoint_over_linear(self) -> None:
        """A single disrupted critical supplier (low sigma) must choke downstream production
        strictly more strongly than a linear (sigma = 1) cost-share average."""
        node_ids = ["chip_fab", "commodity_alt", "auto_mfg"]
        # chip_fab has a small 10% flow share into auto_mfg; commodity_alt has 50%
        z = np.array(
            [
                [0.0, 0.0, 1.0],
                [0.0, 0.0, 5.0],
                [0.0, 0.0, 0.0],
            ],
            dtype=np.float64,
        )
        y = np.array([5.0, 10.0, 10.0], dtype=np.float64)
        types = [NodeType.SUPPLY_CHAIN, NodeType.COMMODITY, NodeType.SECTOR]

        ops_complements = build_operators_from_io_flows(
            node_ids, z, y, node_types=types, sigma_overrides={"auto_mfg": 0.18}
        )
        ops_linear = build_operators_from_io_flows(
            node_ids, z, y, node_types=types, sigma_overrides={"auto_mfg": 1.00}
        )

        event = EconomicEvent(
            id="fab-shock",
            label="Fab outage",
            origin="chip_fab",
            summary="Severe disruption to critical semiconductor supplier",
            description="Unit test event",
            shocks=[EventShock(nodeId="chip_fab", shock=0.95, delay=0, duration=3, note="fab outage")],
            confidence=1.0,
        )
        cfg = CoupledDynamicsConfig(steps=4)
        traj_comp = run_coupled_dynamics(ops_complements, event, cfg)
        traj_lin = run_coupled_dynamics(ops_linear, event, cfg)

        auto_stress_comp = float(traj_comp.observable_stress[-1, 2])
        auto_stress_lin = float(traj_lin.observable_stress[-1, 2])
        self.assertGreater(auto_stress_comp, auto_stress_lin)
        self.assertLess(auto_stress_comp, 1.0)

    def test_bidirectional_causality_supply_forward_and_demand_backward(self) -> None:
        """Supply shocks propagate forward (supplier -> buyer) while demand contractions
        propagate backward (buyer -> upstream supplier via Ghosh allocation G)."""
        node_ids = ["upstream_raw", "downstream_retail"]
        z = np.array([[0.0, 6.0], [0.0, 0.0]], dtype=np.float64)
        y = np.array([10.0, 10.0], dtype=np.float64)
        ops = build_operators_from_io_flows(
            node_ids, z, y, node_types=[NodeType.COMMODITY, NodeType.HOUSEHOLD]
        )
        cfg = CoupledDynamicsConfig(steps=3)

        demand_event = EconomicEvent(
            id="retail-demand-drop",
            label="Retail contraction",
            origin="downstream_retail",
            summary="Demand contraction at downstream buyer",
            description="Unit test",
            shocks=[EventShock(nodeId="downstream_retail", shock=0.80, delay=0, duration=2, note="demand drop")],
            confidence=1.0,
        )
        calm_event = demand_event.model_copy(update={"shocks": []})

        traj_dem = run_coupled_dynamics(ops, demand_event, cfg)
        traj_calm = run_coupled_dynamics(ops, calm_event, cfg)

        # Upstream supplier's demand-contraction channel must rise above calm counterfactual
        self.assertGreater(
            float(traj_dem.states[-1, 0, 1]),
            float(traj_calm.states[-1, 0, 1]) + 0.05,
        )

    def test_ihara_nonbacktracking_eliminates_two_node_ping_pong_and_detects_true_cycles(self) -> None:
        """Hashimoto non-backtracking matrix B must give rho(B)=0 on a 2-node bidirectional edge
        (no ping-pong echo) and rho(B)>0 on a genuine 3-node feedback loop."""
        # 1. Two-node mutual edge A <-> B (only backtracking walks exist)
        z_two = np.array([[0.0, 4.0], [4.0, 0.0]], dtype=np.float64)
        y_two = np.array([10.0, 10.0], dtype=np.float64)
        ops_two = build_operators_from_io_flows(["a", "b"], z_two, y_two)
        rho_two, thresh_two, has_cyc_two, _ = compute_ihara_nonbacktracking_metrics(ops_two)
        self.assertAlmostEqual(rho_two, 0.0, places=5)
        self.assertFalse(has_cyc_two)
        self.assertIsNone(thresh_two)

        # 2. Genuine 3-node feedback loop A -> B -> C -> A
        z_three = np.array(
            [
                [0.0, 4.0, 0.0],
                [0.0, 0.0, 4.0],
                [4.0, 0.0, 0.0],
            ],
            dtype=np.float64,
        )
        y_three = np.array([10.0, 10.0, 10.0], dtype=np.float64)
        ops_three = build_operators_from_io_flows(["a", "b", "c"], z_three, y_three)
        rho_three, thresh_three, has_cyc_three, top_edges = compute_ihara_nonbacktracking_metrics(ops_three)
        self.assertGreater(rho_three, 0.35)
        self.assertTrue(has_cyc_three)
        self.assertIsNotNone(thresh_three)
        self.assertEqual(len(top_edges), 3)

    def test_v2_coupled_scenario_and_exact_jacobian_sensitivity(self) -> None:
        graph = load_graph().filter_by_lod(0)
        event = load_events()[0]
        res = run_scenario(
            graph,
            event,
            options=PropagationOptions(steps=3, engine_version="v2_coupled"),
        )
        self.assertEqual(res.state, "scenario_applied")
        for node in res.view.current_nodes:
            self.assertGreaterEqual(node.stress, 0.0)
            self.assertLess(node.stress, 1.0)

        ops = build_operators_from_graph(graph)
        sens = compute_exact_shock_sensitivity(ops, "rates", shock_magnitude=0.5)
        self.assertGreater(sens["rates"], 0.0)
        self.assertGreater(sens["housing"], 0.0)

    def test_student_t_copula_monte_carlo_ordering_and_cvar(self) -> None:
        req = MonteCarloRequest(
            iterations=200,
            manual_inputs=ManualScenarioInputs(rates_up=0.45, oil_price_up=0.35),
            shock_variance=0.20,
            engine_version="v2_coupled",
            degrees_of_freedom=4.0,
        )
        report = run_monte_carlo_simulation(req)
        self.assertEqual(report.iterations_run, 200)
        self.assertGreater(len(report.top_tail_risk_nodes), 0)
        for dist in report.node_distributions.values():
            self.assertIsNotNone(dist.cvar_95)
            self.assertGreaterEqual(dist.cvar_95, dist.p95_stress - 1e-4)
            self.assertGreaterEqual(dist.p95_stress, dist.median_stress - 1e-4)
            self.assertGreaterEqual(dist.median_stress, dist.p05_stress - 1e-4)

    def test_global_oecd_icio_pack_loads_and_propagates_hormuz_chokepoint(self) -> None:
        packs = list_available_packs()
        pack_ids = [p["pack_id"] for p in packs]
        self.assertIn("global-oecd-icio", pack_ids)

        ops = load_pack_operators("global-oecd-icio")
        self.assertEqual(len(ops.node_ids), 16)

        spec = analyze_spectral_regime(ops)
        self.assertGreater(spec.jacobian_spectral_radius, 0.0)
        self.assertTrue(spec.has_feedback_cycles)

        hormuz_event = EconomicEvent(
            id="hormuz-closure",
            label="Strait of Hormuz disruption",
            origin="corridor_hormuz",
            summary="Severe transit restriction across Strait of Hormuz",
            description="Global chokepoint test",
            shocks=[EventShock(nodeId="corridor_hormuz", shock=0.90, delay=0, duration=3, note="chokepoint")],
            confidence=0.9,
        )
        calm_event = hormuz_event.model_copy(update={"shocks": []})
        traj_shock = run_coupled_dynamics(ops, hormuz_event, CoupledDynamicsConfig(steps=4))
        traj_calm = run_coupled_dynamics(ops, calm_event, CoupledDynamicsConfig(steps=4))

        energy_idx = ops.node_index["sec_energy_refining"]
        eu_idx = ops.node_index["bloc_eu"]
        self.assertGreater(
            float(traj_shock.observable_stress[-1, energy_idx]),
            float(traj_calm.observable_stress[-1, energy_idx]) + 0.08,
        )
        self.assertGreater(
            float(traj_shock.observable_stress[-1, eu_idx]),
            float(traj_calm.observable_stress[-1, eu_idx]) + 0.02,
        )

    def test_api_dynamics_spectral_endpoint(self) -> None:
        client = TestClient(app)
        resp = client.get("/dynamics/spectral?lod=0")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn(body["regime"], ("absorptive", "fragile_critical", "supercritical_cascade"))
        self.assertGreaterEqual(body["jacobian_spectral_radius"], 0.0)
        self.assertGreaterEqual(body["ihara_nonbacktracking_radius"], 0.0)
        self.assertTrue(body.get("backend_engine"))

    def test_api_global_pack_list_and_simulate_endpoint(self) -> None:
        client = TestClient(app)
        list_resp = client.get("/packs/list")
        self.assertEqual(list_resp.status_code, 200)
        pack_ids = [p["pack_id"] for p in list_resp.json()["packs"]]
        self.assertIn("global-oecd-icio", pack_ids)

        sim_resp = client.post(
            "/packs/global-oecd-icio/simulate",
            json={"shock_node_id": "corridor_hormuz", "shock_magnitude": 0.85, "steps": 4},
        )
        self.assertEqual(sim_resp.status_code, 200)
        body = sim_resp.json()
        self.assertEqual(body["pack_id"], "global-oecd-icio")
        self.assertEqual(len(body["nodes"]), 16)
        self.assertTrue(body["spectral"]["has_feedback_cycles"])
        self.assertGreater(body["nodes"][0]["delta"], 0.05)

    def test_rust_core_matches_numpy_solver_to_machine_precision(self) -> None:
        from backend.dynamics.solver import _try_import_rust_core, run_coupled_dynamics_batch

        if _try_import_rust_core() is None:
            self.skipTest("_mycelium_core Rust extension not built in this environment")

        ops = load_pack_operators("global-oecd-icio")
        rng = np.random.default_rng(42)
        n = len(ops.node_ids)
        shock_batch = rng.uniform(0.0, 0.75, size=(64, n, 3))
        cfg = CoupledDynamicsConfig(steps=4)

        rust_out = run_coupled_dynamics_batch(ops, shock_batch, cfg, use_rust=True)
        numpy_out = run_coupled_dynamics_batch(ops, shock_batch, cfg, use_rust=False)
        np.testing.assert_allclose(rust_out, numpy_out, atol=1e-11, rtol=1e-11)


if __name__ == "__main__":
    unittest.main()

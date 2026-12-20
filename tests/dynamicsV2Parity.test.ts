import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const src = fs.readFileSync(path.resolve("src/dynamicsEngine.js"), "utf8");
const sandbox: Record<string, any> = { globalThis: {} };
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
vm.runInNewContext(src, sandbox);
const { runCoupledDynamicsLocal } = sandbox.EconomicMyceliumDynamicsV2;

test("V2 JS dynamics fallback mirror propagates supply shock smoothly inside [0, 1)", () => {
  const graph = {
    nodes: [
      { id: "corridor_hormuz", label: "Hormuz", type: "corridor", stress: 0.2, liquidity: 0.5, resilience: 0.15 },
      { id: "energy", label: "Energy", type: "commodity", stress: 0.2, liquidity: 0.5, resilience: 0.15 },
      { id: "mfg", label: "Manufacturing", type: "sector", stress: 0.2, liquidity: 0.5, resilience: 0.15 },
    ],
    edges: [
      { source: "corridor_hormuz", target: "energy", weight: 0.85, confidence: 0.9, delay: 0, direction: "pressure" },
      { source: "energy", target: "mfg", weight: 0.75, confidence: 0.9, delay: 0, direction: "pressure" },
    ],
  };

  const shockEvent = {
    id: "hormuz-js-test",
    shocks: [{ nodeId: "corridor_hormuz", shock: 0.85, delay: 0, duration: 2 }],
  };
  const calmEvent = { id: "calm", shocks: [] };

  const shocked = runCoupledDynamicsLocal(graph, shockEvent, { steps: 3 });
  const calm = runCoupledDynamicsLocal(graph, calmEvent, { steps: 3 });

  for (const node of shocked.finalNodes) {
    assert.ok(node.stress >= 0 && node.stress < 1, `Expected smooth stress in [0,1), got ${node.stress}`);
  }
  const energyShocked = shocked.finalNodes.find((n: any) => n.id === "energy");
  const energyCalm = calm.finalNodes.find((n: any) => n.id === "energy");
  assert.ok(energyShocked.stress > energyCalm.stress + 0.05, "Expected downstream energy stress rise");
});

test("Cockpit UI wires V2 dynamics engine selector, Spectral Criticality card, and Global I-O Pack Simulator", () => {
  const appSrc = fs.readFileSync(path.resolve("src/app.js"), "utf8");
  const htmlSrc = fs.readFileSync(path.resolve("index.html"), "utf8");
  assert.ok(htmlSrc.includes("dynamicsEngine.js"), "index.html should load dynamicsEngine.js");
  assert.ok(appSrc.includes("renderSpectralTelemetrySection"), "app.js should render Spectral Criticality card");
  assert.ok(appSrc.includes("renderGlobalPackSimulator"), "app.js should render Global I-O Pack Simulator");
  assert.ok(appSrc.includes("/packs/global-oecd-icio/simulate"), "app.js should call global pack simulation route");
  assert.ok(appSrc.includes("/dynamics/spectral"), "app.js should fetch spectral criticality metrics");
});

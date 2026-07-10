import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../src/scenarioLibrary.js", import.meta.url), "utf8");

function loadLibrary() {
  const window: Record<string, unknown> = {};
  vm.runInNewContext(source, { window });
  return window.EconomicMyceliumScenarioLibrary as any;
}

test("Scenario Laboratory registry has unique, complete deterministic definitions", () => {
  const library = loadLibrary();
  assert.equal(library.validateScenarioLibrary(), true);
  assert.equal(library.scenarios.length, 5);
  assert.equal(new Set(library.scenarios.map((scenario: any) => scenario.id)).size, 5);
  for (const scenario of library.scenarios) {
    assert.ok(scenario.id && scenario.name && scenario.description && scenario.category && scenario.version);
    assert.ok(Array.isArray(scenario.tags) && Array.isArray(scenario.expected_channels));
    assert.ok(scenario.inputs.event_id && scenario.inputs.manual_inputs);
  }
});

test("loading a library scenario returns stable inputs without mutating its definition", () => {
  const library = loadLibrary();
  const scenario = library.getScenario("oil-supply-shock-v0");
  const first = library.cloneInputs(scenario.inputs);
  first.manual_inputs.oil_price_up = 0.99;
  const second = library.cloneInputs(scenario.inputs);
  assert.equal(second.event_id, "port-strike-v0");
  assert.equal(second.manual_inputs.oil_price_up, 0);
});

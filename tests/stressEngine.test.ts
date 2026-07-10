import test from "node:test";
import assert from "node:assert/strict";
import graph from "../src/data/economicGraph.json" with { type: "json" };
import event from "../src/data/fedRateHikeEvent.json" with { type: "json" };
import {
  getDirectShockForStep,
  getStressBand,
  runStressPropagation,
  type EconomicGraph,
  type StressEvent
} from "../src/stressEngine.ts";

test("Fed rate hike scenario produces the expected V0 stress bands", () => {
  const result = runStressPropagation(
    graph as EconomicGraph,
    event as StressEvent
  );
  const final = new Map(result.finalGraph.nodes.map((node) => [node.id, node]));

  assert.equal(result.timeline.length, 3);
  result.finalGraph.nodes.forEach((node) => {
    assert.ok(node.stress >= 0, `${node.id} stress should not be below 0`);
    assert.ok(node.stress <= 1, `${node.id} stress should not exceed 1`);
  });
  assert.ok((final.get("rates")?.stress ?? 0) >= 0.9, "Rates should be extreme");
  assert.ok((final.get("housing")?.stress ?? 0) >= 0.6, "Housing should be high");
  assert.ok(
    (final.get("homebuilders")?.stress ?? 0) >= 0.65,
    "Homebuilders should be high"
  );
  assert.ok(
    (final.get("credit")?.stress ?? 0) >= 0.5 &&
      (final.get("credit")?.stress ?? 1) <= 0.7,
    "Credit should be elevated"
  );
  assert.ok(
    (final.get("regional_banks")?.stress ?? 0) >= 0.5 &&
      (final.get("regional_banks")?.stress ?? 1) <= 0.7,
    "Regional Banks should be elevated"
  );
  assert.ok(
    (final.get("consumer")?.stress ?? 0) >= 0.3 &&
      (final.get("consumer")?.stress ?? 1) <= 0.5,
    "Consumer should be moderate or delayed"
  );
  assert.ok(
    (final.get("labor")?.stress ?? 0) >= 0.18 &&
      (final.get("labor")?.stress ?? 1) <= 0.3,
    "Labor should show mild delayed stress"
  );
  assert.ok(
    (final.get("liquidity")?.stress ?? 1) <= 0.25,
    "Liquidity should be stable or only slightly pressured"
  );
});

test("edge delays control when branch stress becomes active", () => {
  const result = runStressPropagation(
    graph as EconomicGraph,
    event as StressEvent
  );

  const waveOne = result.timeline[1];
  const waveTwo = result.timeline[2];
  const housingToConsumerWaveOne = waveOne.edgeImpacts.find(
    (impact) => impact.source === "housing" && impact.target === "consumer"
  );
  const housingToConsumerWaveTwo = waveTwo.edgeImpacts.find(
    (impact) => impact.source === "housing" && impact.target === "consumer"
  );

  assert.equal(housingToConsumerWaveOne?.active, false);
  assert.equal(housingToConsumerWaveTwo?.active, true);
  assert.ok((housingToConsumerWaveTwo?.contribution ?? 0) > 0);
});

test("stress formula applies decay, direct shock, neighbor stress, and resilience", () => {
  const tinyGraph: EconomicGraph = {
    nodes: [
      {
        id: "source",
        label: "Source",
        type: "macro",
        cluster: "test",
        stress: 50,
        liquidity: 0,
        inflation_heat: 0,
        credit_stress: 0,
        volatility: 0,
        growth_pressure: 0,
        resilience: 0,
        description: "Test source",
        evidence: []
      },
      {
        id: "target",
        label: "Target",
        type: "macro",
        cluster: "test",
        stress: 20,
        liquidity: 0,
        inflation_heat: 0,
        credit_stress: 0,
        volatility: 0,
        growth_pressure: 0,
        resilience: 2,
        description: "Test target",
        evidence: []
      }
    ],
    edges: [
      {
        source: "source",
        target: "target",
        relationship_type: "test_pressure",
        weight: 0.4,
        delay: 1,
        confidence: 1,
        direction: "pressure",
        explanation: "Test edge"
      }
    ]
  };
  const tinyEvent: StressEvent = {
    id: "tiny",
    label: "Tiny shock",
    origin: "source",
    summary: "Tiny test shock",
    description: "Test event",
    shocks: [
      {
        nodeId: "target",
        shock: 5,
        delay: 0,
        duration: 1,
        note: "Direct shock"
      }
    ]
  };

  const result = runStressPropagation(tinyGraph, tinyEvent, {
    decay: 0.5,
    sensitivity: 0.1,
    steps: 1
  });
  const target = result.finalGraph.nodes.find((node) => node.id === "target");

  assert.equal(target?.stress, 0.15);
});

test("direct shock windows are based on wave delay and duration", () => {
  assert.equal(getDirectShockForStep(event as StressEvent, "consumer", 1), 0);
  assert.equal(getDirectShockForStep(event as StressEvent, "consumer", 2), 0.05);
  assert.equal(getDirectShockForStep(event as StressEvent, "consumer", 3), 0);
  assert.equal(getStressBand(0.96), "extreme");
});

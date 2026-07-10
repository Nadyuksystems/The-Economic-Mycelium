// Scenario Laboratory V0: static inputs and metadata only; the existing engine executes every run.
(() => {
  const emptyInputs = () => ({ rates_up: 0, oil_price_up: 0, shipping_delay: 0, consumer_demand_down: 0, labor_pressure_up: 0 });
  const SCENARIOS = Object.freeze([
    { id: "federal-rate-hike-v0", name: "Federal Rate Hike", description: "Tests modeled monetary-tightening transmission through rate-sensitive branches.", category: "Monetary policy", version: "v0", tags: ["rates", "housing", "credit", "regional-banks", "consumer"], inputs: { event_id: "fed-rate-hike-v0", manual_inputs: emptyInputs() }, expected_channels: ["Rates", "Housing", "Credit", "Regional Banks", "Consumer"] },
    { id: "federal-rate-cut-v0", name: "Federal Rate Cut", description: "V0 has no easing-direction event yet, so this scenario intentionally reuses the Federal Rate Hike tightening shock as a labeled control; it will not produce rate-relief output until an easing event exists.", category: "Monetary policy", version: "v0", tags: ["rates", "housing", "credit", "regional-banks", "consumer", "control"], inputs: { event_id: "fed-rate-hike-v0", manual_inputs: emptyInputs() }, expected_channels: ["Rates", "Housing", "Credit", "Regional Banks", "Consumer"] },
    { id: "oil-supply-shock-v0", name: "Oil Supply Shock", description: "Tests commodity and energy input-cost transmission in the local sample graph.", category: "Commodity shock", version: "v0", tags: ["oil", "energy", "inflation", "rates", "consumer"], inputs: { event_id: "port-strike-v0", manual_inputs: emptyInputs() }, expected_channels: ["Energy", "Inflation", "Rates", "Consumer"] },
    { id: "banking-stress-v0", name: "Banking Stress", description: "Tests the existing risk-appetite and credit-intermediation branch as a controlled financial-stress experiment.", category: "Financial conditions", version: "v0", tags: ["credit", "regional-banks", "liquidity", "consumer"], inputs: { event_id: "risk-off-sentiment-v0", manual_inputs: emptyInputs() }, expected_channels: ["Credit", "Regional Banks", "Liquidity", "Consumer"] },
    { id: "housing-downturn-v0", name: "Housing Downturn", description: "Tests the existing rate-sensitive housing branch as a controlled real-estate stress experiment.", category: "Real economy", version: "v0", tags: ["housing", "homebuilders", "labor", "consumer"], inputs: { event_id: "fed-rate-hike-v0", manual_inputs: emptyInputs() }, expected_channels: ["Housing", "Homebuilders", "Labor", "Consumer"] }
  ]);
  function getScenario(id) { return SCENARIOS.find((scenario) => scenario.id === id) ?? null; }
  function cloneInputs(inputs) { return { event_id: inputs.event_id, manual_inputs: { ...inputs.manual_inputs } }; }
  function validateScenarioLibrary() {
    const fields = ["id", "name", "description", "category", "version", "tags", "inputs", "expected_channels"];
    const ids = new Set();
    SCENARIOS.forEach((scenario) => { fields.forEach((field) => { if (scenario[field] === undefined || scenario[field] === null || scenario[field] === "") throw new Error(`Scenario missing ${field}`); }); if (ids.has(scenario.id)) throw new Error(`Duplicate scenario id: ${scenario.id}`); ids.add(scenario.id); if (!scenario.inputs.event_id || !scenario.inputs.manual_inputs || !Array.isArray(scenario.tags) || !Array.isArray(scenario.expected_channels)) throw new Error(`Invalid scenario ${scenario.id}`); });
    return true;
  }
  window.EconomicMyceliumScenarioLibrary = Object.freeze({ scenarios: SCENARIOS, getScenario, cloneInputs, validateScenarioLibrary });
})();

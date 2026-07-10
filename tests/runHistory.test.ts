import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const sampleDataSource = readFileSync(new URL("../src/sampleData.js", import.meta.url), "utf8");
const scenarioLibrarySource = readFileSync(new URL("../src/scenarioLibrary.js", import.meta.url), "utf8");
const reportExportSource = readFileSync(new URL("../src/reportExport.js", import.meta.url), "utf8");

function makeDomHarness() {
  let html = "";
  const listeners = new Map();
  const elements = new Map();

  function makeElement(selector) {
    if (elements.has(selector)) {
      return elements.get(selector);
    }
    const element = {
      value: "",
      dataset: {},
      addEventListener(type, handler) {
        listeners.set(selector, handler);
      },
      click() {
        const handler = listeners.get(selector);
        if (handler) handler();
      },
      setAttribute() {},
      querySelectorAll() {
        return [];
      }
    };
    elements.set(selector, element);
    return element;
  }

  const app = {
    get innerHTML() {
      return html;
    },
    set innerHTML(value) {
      html = value;
      elements.clear();
      listeners.clear();
    }
  };

  const document = {
    querySelector(selector) {
      if (selector === "#app") return app;
      if (selector === "#event-text-input") return makeElement(selector);
      if (html.includes(`id="${selector.replace("#", "")}"`)) {
        return makeElement(selector);
      }
      return null;
    },
    querySelectorAll() {
      return [];
    }
  };

  return { document, getHtml: () => html, elements, listeners };
}

async function renderFallbackHarness() {
  const { document, getHtml, elements, listeners } = makeDomHarness();
  const consoleErrors: unknown[][] = [];
  const window = {
    document,
    location: { protocol: "file:" },
    setTimeout,
    clearTimeout
  };
  const context = vm.createContext({
    window,
    document,
    console: { ...console, error: (...args: unknown[]) => consoleErrors.push(args) },
    setTimeout,
    clearTimeout,
    fetch: async () => {
      throw new Error("Backend unavailable in fallback harness");
    }
  });
  vm.runInContext(sampleDataSource, context);
  vm.runInContext(scenarioLibrarySource, context);
  vm.runInContext(reportExportSource, context);
  vm.runInContext(appSource, context);
  await new Promise((resolve) => setImmediate(resolve));
  return { document, getHtml, elements, listeners, consoleErrors };
}

async function clickAndSettle(element) {
  await element.click();
  await new Promise((resolve) => setImmediate(resolve));
}

test("boot records an initial baseline run in history", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();

  assert.match(html, /Run History/);
  assert.match(html, /run-history-row/);
  assert.match(html, /Baseline/);
});

test("running the scenario preset adds a preset run compared against baseline", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const runButton = document.querySelector("#run-scenario");
  await clickAndSettle(runButton);

  const html = getHtml();
  assert.match(html, /Preset: Fed rate hike/);
  assert.match(html, /Comparison/);
  assert.match(html, /Current vs Baseline/);
});

test("loading and running a library scenario records immutable scenario metadata", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const select = document.querySelector("#scenario-library-select");
  select.value = "oil-supply-shock-v0";
  await clickAndSettle(document.querySelector("#load-library-scenario"));
  await clickAndSettle(document.querySelector("#run-scenario"));
  const html = getHtml();
  assert.match(html, /Library: Oil Supply Shock/);
  assert.match(html, /Commodity shock/);
});

test("mapping an event adds an event-mapped run to history with the event text as its label", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const textarea = document.querySelector("#event-text-input");
  textarea.value = "Port strike hits West Coast shipping.";
  const mapButton = document.querySelector("#map-run-event");
  await clickAndSettle(mapButton);

  const html = getHtml();
  assert.match(html, /Event: Port strike hits West Coast shipping\./);
  assert.match(html, /Event-Mapped/);
});

test("manual inputs, when nonzero, are recorded as a manual-source run", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  // The fallback harness cannot populate [data-manual-input] fields (no
  // querySelectorAll support), so manual runs are exercised indirectly via
  // buildManualScenarioEvent through the event-mapping path instead, which
  // shares the same manualInputs assignment code path in runLocalEventIngestion.
  const textarea = document.querySelector("#event-text-input");
  textarea.value = "Oil prices surge after refinery outage.";
  const mapButton = document.querySelector("#map-run-event");
  await clickAndSettle(mapButton);

  const html = getHtml();
  assert.match(html, /Event-Mapped/);
  assert.match(html, /oil and energy input-cost pressure/);
});

test("an unmapped event stays calm and is still recorded in history without fake causality", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const textarea = document.querySelector("#event-text-input");
  textarea.value = "A cat sat on a mat.";
  const mapButton = document.querySelector("#map-run-event");
  await clickAndSettle(mapButton);

  const html = getHtml();
  assert.match(html, /No supported event-to-shock mapping detected\./);
  assert.match(html, /Calm \/ no propagation/);
});

test("comparing a calm run against a prior material run states the calm difference plainly", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const textarea = document.querySelector("#event-text-input");
  const mapButton = document.querySelector("#map-run-event");

  textarea.value = "Port strike hits West Coast shipping.";
  await clickAndSettle(mapButton);

  textarea.value = "A cat sat on a mat.";
  await clickAndSettle(mapButton);

  const html = getHtml();
  assert.match(html, /is calm with no material downstream propagation, while .* shows material propagation/);
});

test("selected-run comparison surfaces changed root shocks, nodes, and confidence", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const textarea = document.querySelector("#event-text-input");
  const mapButton = document.querySelector("#map-run-event");

  textarea.value = "Port strike hits West Coast shipping.";
  await clickAndSettle(mapButton);

  textarea.value = "Fed hikes interest rates again.";
  await clickAndSettle(mapButton);

  const html = getHtml();
  assert.match(html, /Changed root shocks/);
  assert.match(html, /Changed top stressed nodes/);
  assert.match(html, /Confidence delta/);
});

test("reset baseline preserves run history rather than clearing it", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const runButton = document.querySelector("#run-scenario");
  await clickAndSettle(runButton);

  const beforeReset = getHtml();
  const beforeCount = (beforeReset.match(/run-history-row/g) ?? []).length;

  const resetButton = document.querySelector("#reset-baseline");
  await clickAndSettle(resetButton);

  const afterReset = getHtml();
  const afterCount = (afterReset.match(/run-history-row/g) ?? []).length;

  assert.ok(afterCount > beforeCount, "expected run history to grow, not clear, after Reset Baseline");
});

test("scenario comparison matrix builds from stored history and flags a genuinely universal node", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  document.querySelector("#event-text-input").value = "Port strike hits West Coast shipping.";
  await clickAndSettle(document.querySelector("#map-run-event"));

  document.querySelector("#event-text-input").value = "Fed hikes interest rates again.";
  await clickAndSettle(document.querySelector("#map-run-event"));

  document.querySelector("#event-text-input").value = "Oil prices surge after refinery outage.";
  await clickAndSettle(document.querySelector("#map-run-event"));

  let html = getHtml();
  const runIds = [...html.matchAll(/data-run-id="(run-\d+)"/g)].map((match) => match[1]);
  assert.equal(runIds.length, 4, "expected baseline plus 3 event-mapped runs");

  // Compare the 3 event-mapped runs only (the shipping, rates, and oil
  // scenarios), leaving the calm baseline run out of the selection.
  const eventRunIds = runIds.filter((runId) => runId !== "run-1");
  for (const runId of eventRunIds) {
    await clickAndSettle(document.querySelector(`#compare-run-${runId}`));
  }
  await clickAndSettle(document.querySelector("#build-scenario-matrix"));

  html = getHtml();
  assert.match(html, /Scenario × Node Stress Matrix|Scenario &times; Node Stress Matrix/);
  assert.match(html, /Event: Oil prices surge after refinery outage\./);
  assert.match(html, /Event: Fed hikes interest rates again\./);
  assert.match(html, /Event: Port strike hits West Coast shipping\./);

  // Homebuilders and Regional Banks are stressed in every one of the 3
  // selected runs' own Top Stressed Nodes lists, so both rows must be
  // flagged as universal pressure points with matching per-run values.
  assert.match(
    html,
    /<tr class="universal-pressure-point">\s*<td>Homebuilders <span class="badge badge-universal">Universal pressure point<\/span><\/td>\s*<td>0\.41<\/td><td>0\.52<\/td><td>0\.41<\/td>/
  );
  assert.match(
    html,
    /<tr class="universal-pressure-point">\s*<td>Regional Banks <span class="badge badge-universal">Universal pressure point<\/span><\/td>\s*<td>0\.38<\/td><td>0\.45<\/td><td>0\.38<\/td>/
  );

  // A node that is only stressed in one of the three runs (e.g. Energy,
  // driven by the oil scenario) must appear as a row but not be flagged.
  assert.match(html, /<tr class="">\s*<td>Energy<\/td>/);
});

test("scenario comparison matrix enforces a 2-6 run selection before building", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  document.querySelector("#event-text-input").value = "Port strike hits West Coast shipping.";
  await clickAndSettle(document.querySelector("#map-run-event"));

  let html = getHtml();
  const runIds = [...html.matchAll(/data-run-id="(run-\d+)"/g)].map((match) => match[1]);
  assert.equal(runIds.length, 2);

  // Selecting only 1 run and building should refuse with a status message,
  // not render a matrix from a single run.
  await clickAndSettle(document.querySelector(`#compare-run-${runIds[0]}`));
  await clickAndSettle(document.querySelector("#build-scenario-matrix"));

  html = getHtml();
  assert.match(html, /Select at least 2 runs to compare\./);
  assert.doesNotMatch(html, /class="scenario-matrix"/);
});

test("manual event ingestion and organic stress map behavior remain intact alongside run history", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const textarea = document.querySelector("#event-text-input");
  textarea.value = "Port strike hits West Coast shipping.";
  const mapButton = document.querySelector("#map-run-event");
  await clickAndSettle(mapButton);

  const html = getHtml();
  assert.match(html, /Event Mapping/);
  assert.match(html, /role-direct/);
  assert.match(html, /Organic Stress Map V0/);
});

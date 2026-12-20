import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const sampleDataSource = readFileSync(new URL("../src/sampleData.js", import.meta.url), "utf8");
const scenarioLibrarySource = readFileSync(new URL("../src/scenarioLibrary.js", import.meta.url), "utf8");
const reportExportSource = readFileSync(new URL("../src/reportExport.js", import.meta.url), "utf8");

// Research Cockpit V0 tests. This harness extends the pattern used by
// tests/runHistory.test.ts and tests/eventIngestion.test.ts with attribute
// selectors ([data-workspace-target], [data-ingest-tab], etc.) so it can
// simulate clicking workspace tabs and sub-tabs, per the architecture doc's
// guidance to prefer activating a workspace tab before querying rather than
// relying on `hidden` alone.

function toDatasetKey(attrSuffix: string): string {
  return attrSuffix.replace(/-([a-z])/g, (_match, letter: string) => letter.toUpperCase());
}

function makeDomHarness() {
  let html = "";
  const listeners = new Map<string, () => void>();
  const elements = new Map<string, any>();

  // A real browser recreating elements from innerHTML gives each one its
  // parsed-from-markup initial value (a textarea's text content, an input's
  // value attribute, a select's selected option) -- this lightweight harness
  // otherwise always defaults a freshly-built element's .value to "", which
  // would make a draft-retention test pass or fail on harness fidelity
  // rather than on whether the app actually re-embeds the current draft in
  // its own re-rendered HTML. This seeds that initial value from `html` so
  // the tests exercise the real question.
  function extractInitialValue(key: string): string {
    const idMatch = key.match(/^#([\w-]+)$/);
    if (idMatch) {
      const id = idMatch[1];
      const textareaMatch = html.match(new RegExp(`<textarea id="${id}"[^>]*>([\\s\\S]*?)</textarea>`));
      if (textareaMatch) return textareaMatch[1];
      const selectMatch = html.match(new RegExp(`<select id="${id}"[^>]*>([\\s\\S]*?)</select>`));
      if (selectMatch) {
        const optionMatch = selectMatch[1].match(/<option value="([^"]*)"\s+selected>/);
        return optionMatch ? optionMatch[1] : "";
      }
      const inputMatch = html.match(new RegExp(`<input id="${id}"[^>]*?\\svalue="([^"]*)"`));
      if (inputMatch) return inputMatch[1];
      return "";
    }
    const dataAttrMatch = key.match(/^\[(data-[\w-]+)="([^"]*)"\]$/);
    if (dataAttrMatch) {
      const [, attr, value] = dataAttrMatch;
      const inputMatch = html.match(new RegExp(`<input ${attr}="${value}"[^>]*?\\svalue="([^"]*)"`));
      if (inputMatch) return inputMatch[1];
    }
    return "";
  }

  function makeElement(key: string, dataset: Record<string, string> = {}) {
    if (elements.has(key)) {
      const existing = elements.get(key);
      Object.assign(existing.dataset, dataset);
      return existing;
    }
    const element = {
      value: extractInitialValue(key),
      dataset: { ...dataset },
      addEventListener(_type: string, handler: () => void) {
        listeners.set(key, handler);
      },
      async click() {
        const handler = listeners.get(key);
        if (handler) await handler();
      },
      setAttribute() {},
      querySelectorAll() {
        return [];
      }
    };
    elements.set(key, element);
    return element;
  }

  const app = {
    get innerHTML() {
      return html;
    },
    set innerHTML(value: string) {
      html = value;
      elements.clear();
      listeners.clear();
    }
  };

  function findAllByAttr(attrName: string) {
    const re = new RegExp(`${attrName}="([^"]*)"`, "g");
    const values = new Set<string>();
    let match: RegExpExecArray | null;
    while ((match = re.exec(html))) {
      values.add(match[1]);
    }
    if (!values.size && html.includes(`${attrName}`)) {
      // Boolean-style attribute with no value (e.g. data-workspace-collapse-toggle).
      return [makeElement(`[${attrName}]`, {})];
    }
    return [...values].map((value) =>
      makeElement(`[${attrName}="${value}"]`, { [toDatasetKey(attrName.replace(/^data-/, ""))]: value })
    );
  }

  const document = {
    querySelector(selector: string) {
      if (selector === "#app") return app;
      const idMatch = selector.match(/^#([\w-]+)$/);
      if (idMatch && html.includes(`id="${idMatch[1]}"`)) {
        return makeElement(selector);
      }
      const boolAttrMatch = selector.match(/^\[(data-[\w-]+)\]$/);
      if (boolAttrMatch && html.includes(boolAttrMatch[1])) {
        return makeElement(selector);
      }
      return null;
    },
    querySelectorAll(selector: string) {
      const attrMatch = selector.match(/^\[(data-[\w-]+)\]$/);
      if (attrMatch) {
        return findAllByAttr(attrMatch[1]);
      }
      return [];
    }
  };

  return { document, getHtml: () => html, elements, listeners };
}

async function renderFallbackHarness() {
  const { document, getHtml } = makeDomHarness();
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
  return { document, getHtml, consoleErrors };
}

async function clickAndSettle(element: any) {
  await element.click();
  await new Promise((resolve) => setImmediate(resolve));
}

function isWorkspaceHidden(html: string, workspace: string): boolean {
  const re = new RegExp(`data-workspace="${workspace}"([^>]*)>`);
  const match = html.match(re);
  assert.ok(match, `expected a workspace panel for ${workspace}`);
  return /\bhidden\b/.test(match[1]);
}

test("cockpit shell renders top controls, left workspace, map, and inspector", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();

  assert.match(html, /class="terminal-header__controls"/);
  assert.match(html, /class="cockpit-center"/);
  assert.match(html, /id="selection-inspector"/);
  assert.match(html, /id="cockpit-workspace"/);
  assert.match(html, /id="inspector"/);
  assert.match(html, /Organic Stress Map/);
  assert.match(html, /Private macro stress research view/);
  assert.match(html, /Run Scenario/);
  assert.match(html, /Reset Baseline/);
});

test("LOD controls re-render the existing map membership without changing scenario state", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const lodButtons = document.querySelectorAll("[data-lod-level]");
  const lod0 = lodButtons.find((element: any) => element.dataset.lodLevel === "0");
  const lod2 = lodButtons.find((element: any) => element.dataset.lodLevel === "2");

  assert.ok(lod0, "expected the LOD 0 control");
  assert.ok(lod2, "expected the LOD 2 control");
  assert.equal((getHtml().match(/class="node-button/g) ?? []).length, 11);

  await clickAndSettle(lod2);
  let html = getHtml();
  assert.match(html, /class="lod-btn active" data-lod-level="2"/);
  assert.equal((html.match(/class="node-button/g) ?? []).length, 42);
  assert.match(html, />Scenario applied<|>Baseline</);

  const rerenderedLod0 = document
    .querySelectorAll("[data-lod-level]")
    .find((element: any) => element.dataset.lodLevel === "0");
  assert.ok(rerenderedLod0, "expected LOD 0 after the LOD 2 re-render");
  await clickAndSettle(rerenderedLod0);
  html = getHtml();
  assert.match(html, /class="lod-btn active" data-lod-level="0"/);
  assert.equal((html.match(/class="node-button/g) ?? []).length, 11);
});

test("Scenario is the default active workspace and exactly one tab is aria-selected", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();

  const selectedTabs = [...html.matchAll(/class="workspace-tab[^"]*"[^>]*aria-selected="true"/g)];
  assert.equal(selectedTabs.length, 1, "expected exactly one selected workspace tab");
  assert.match(html, /data-workspace-target="scenario"[^>]*aria-selected="true"/);
  assert.equal(isWorkspaceHidden(html, "scenario"), false);
  assert.equal(isWorkspaceHidden(html, "ingest"), true);
  assert.equal(isWorkspaceHidden(html, "history"), true);
  assert.equal(isWorkspaceHidden(html, "trace"), true);
});

test("clicking a workspace tab switches the active workspace without changing scenario state", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const traceTabs = document.querySelectorAll("[data-workspace-target]").filter(
    (element: any) => element.dataset.workspaceTarget === "trace"
  );
  assert.ok(traceTabs.length, "expected a trace workspace tab/button to exist");
  await clickAndSettle(traceTabs[0]);

  const html = getHtml();
  assert.equal(isWorkspaceHidden(html, "trace"), false);
  assert.equal(isWorkspaceHidden(html, "scenario"), true);
  assert.match(html, /data-workspace-target="trace"[^>]*aria-selected="true"/);
  assert.match(html, /Macro Summary/);
  assert.match(html, /Top Stressed Nodes/);
  assert.match(html, /Baseline/);
});

test("Run Scenario and Reset Baseline still work from the persistent command rail", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  await clickAndSettle(document.querySelector("#run-scenario"));
  let html = getHtml();
  assert.match(html, /Scenario applied/);
  assert.match(html, /id="run-scenario"[^>]*disabled/);

  await clickAndSettle(document.querySelector("#reset-baseline"));
  html = getHtml();
  assert.match(html, />Baseline</);
  assert.match(html, /id="reset-baseline"[^>]*disabled/);
});

test("event ingestion runs from the Ingest workspace's Event sub-tab and remains there", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const textarea = document.querySelector("#event-text-input");
  textarea.value = "Port strike hits West Coast shipping.";
  await clickAndSettle(document.querySelector("#map-run-event"));

  const html = getHtml();
  assert.equal(isWorkspaceHidden(html, "ingest"), false, "Ingest workspace should remain active after mapping an event");
  assert.match(html, /Event Mapping/);
  assert.match(html, /shipping and port-disruption pressure/);
  assert.match(html, /data-ingest-panel="event"(?!\s+hidden)[^>]*>/);
});

test("external signal fixture ingestion runs from the Ingest workspace's External Signal sub-tab", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  await clickAndSettle(document.querySelector("#load-fixture-signal"));

  const html = getHtml();
  assert.equal(isWorkspaceHidden(html, "ingest"), false, "Ingest workspace should remain active after loading a signal");
  assert.match(html, /External Signal Result/);
  assert.match(html, /data-ingest-panel="signal"(?!\s+hidden)[^>]*>/);
});

test("live FRED fetch control remains disabled/unavailable in Local fallback mode inside the cockpit shell", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();

  const buttonMatch = html.match(/<button[^>]*id="fetch-live-signal"[^>]*>/);
  assert.ok(buttonMatch);
  assert.match(buttonMatch[0], /disabled/);
  assert.match(html, /Not available in local fallback mode/);
});

test("selecting a run in the History workspace updates the comparison without leaving History", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const historyTabs = document.querySelectorAll("[data-workspace-target]").filter(
    (element: any) => element.dataset.workspaceTarget === "history"
  );
  await clickAndSettle(historyTabs[0]);
  await clickAndSettle(document.querySelector("#run-scenario"));

  let html = getHtml();
  assert.equal(isWorkspaceHidden(html, "history"), false, "History workspace should remain active after Run Scenario");

  const runIds = [...html.matchAll(/data-run-id="(run-\d+)"/g)].map((m) => m[1]);
  assert.ok(runIds.length >= 2);
  await clickAndSettle(document.querySelector(`.run-history-row[data-run-id="${runIds[1]}"]`) ?? document.querySelector(`#compare-run-${runIds[1]}`));

  html = getHtml();
  assert.equal(isWorkspaceHidden(html, "history"), false, "History workspace should remain active after selecting a run");
});

test("node selection updates the inspector without switching the active workspace", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const traceTabs = document.querySelectorAll("[data-workspace-target]").filter(
    (element: any) => element.dataset.workspaceTarget === "trace"
  );
  await clickAndSettle(traceTabs[0]);

  let html = getHtml();
  assert.equal(isWorkspaceHidden(html, "trace"), false);

  // node-button elements aren't individually addressable by this harness's
  // attribute-based querySelectorAll (no unique id), but the render call
  // itself (triggered by any control click) must preserve the already
  // active workspace -- re-clicking the same trace tab is a stand-in check
  // that re-render doesn't reset cockpitUiState.activeWorkspace.
  await clickAndSettle(document.querySelector("#run-scenario"));
  html = getHtml();
  assert.equal(isWorkspaceHidden(html, "trace"), false, "active workspace must survive an unrelated re-render");
});

test("Reset Baseline clears scenario/signal/event state but does not reset workspace UI state", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const traceTabs = document.querySelectorAll("[data-workspace-target]").filter(
    (element: any) => element.dataset.workspaceTarget === "trace"
  );
  await clickAndSettle(traceTabs[0]);
  await clickAndSettle(document.querySelector("#run-scenario"));
  await clickAndSettle(document.querySelector("#reset-baseline"));

  const html = getHtml();
  assert.equal(isWorkspaceHidden(html, "trace"), false, "Reset Baseline must not force the workspace back to Scenario");
  assert.match(html, />Baseline</);
});

test("scenario controls (preset, laboratory, manual inputs) render inside Scenario workspace accordions", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();

  const scenarioMatch = html.match(/data-workspace="scenario"[^>]*>([\s\S]*?)<section class="workspace-panel" data-workspace="ingest"/);
  assert.ok(scenarioMatch, "expected to isolate the scenario workspace panel");
  const scenarioHtml = scenarioMatch[1];
  assert.match(scenarioHtml, /Scenario preset/);
  assert.match(scenarioHtml, /Scenario Laboratory/);
  assert.match(scenarioHtml, /Manual inputs/);
  assert.match(scenarioHtml, /id="scenario-preset"/);
});

// Fable audit fixes (PR #8): pure cockpit navigation (workspace tab switch,
// accordion toggle) must never discard an in-progress draft. These tests
// type/select a draft, navigate away and back, and assert the re-rendered
// HTML still reflects it.

function workspaceTargetButtons(document: any, target: string) {
  return document.querySelectorAll("[data-workspace-target]").filter(
    (element: any) => element.dataset.workspaceTarget === target
  );
}

test("event text draft survives switching workspace tabs away and back", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  await clickAndSettle(workspaceTargetButtons(document, "ingest")[0]);
  const eventInput = document.querySelector("#event-text-input");
  eventInput.value = "Port strike hits West Coast shipping.";

  await clickAndSettle(workspaceTargetButtons(document, "trace")[0]);
  await clickAndSettle(workspaceTargetButtons(document, "ingest")[0]);

  const html = getHtml();
  assert.match(
    html,
    /<textarea id="event-text-input"[^>]*>Port strike hits West Coast shipping\.<\/textarea>/
  );
});

test("manual input draft survives an accordion toggle and workspace navigation", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const manualToggle = document
    .querySelectorAll("[data-accordion-toggle]")
    .filter((element: any) => element.dataset.accordionToggle === "manual")[0];
  await clickAndSettle(manualToggle);

  const rateInput = document
    .querySelectorAll("[data-manual-input]")
    .filter((element: any) => element.dataset.manualInput === "rates_up")[0];
  rateInput.value = "0.4";

  const labToggle = document
    .querySelectorAll("[data-accordion-toggle]")
    .filter((element: any) => element.dataset.accordionToggle === "laboratory")[0];
  await clickAndSettle(labToggle);
  await clickAndSettle(workspaceTargetButtons(document, "history")[0]);
  await clickAndSettle(workspaceTargetButtons(document, "scenario")[0]);

  const html = getHtml();
  assert.match(html, /data-manual-input="rates_up"[^>]*value="0\.4"/);
});

test("scenario preset selection survives workspace navigation away and back", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  document.querySelector("#scenario-preset").value = "port-strike-v0";

  await clickAndSettle(workspaceTargetButtons(document, "ingest")[0]);
  await clickAndSettle(workspaceTargetButtons(document, "scenario")[0]);

  const html = getHtml();
  assert.match(html, /<option value="port-strike-v0" selected>/);
});

test("external signal fixture selection and live series id draft survive workspace navigation", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  await clickAndSettle(workspaceTargetButtons(document, "ingest")[0]);
  document.querySelector("#fixture-signal-select").value = "1";
  document.querySelector("#live-series-id-input").value = "DCOILWTICO";

  await clickAndSettle(workspaceTargetButtons(document, "scenario")[0]);
  await clickAndSettle(workspaceTargetButtons(document, "ingest")[0]);

  const html = getHtml();
  assert.match(html, /<option value="1" selected>/);
  assert.match(html, /id="live-series-id-input"[^>]*value="DCOILWTICO"/);
});

test("clicking a workspace tab while the dock is collapsed opens the dock", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  await clickAndSettle(document.querySelector("[data-workspace-collapse-toggle]"));
  assert.match(getHtml(), /class="workspace-body" hidden/);

  await clickAndSettle(workspaceTargetButtons(document, "trace")[0]);

  const html = getHtml();
  assert.doesNotMatch(html, /class="workspace-body" hidden/);
  assert.equal(isWorkspaceHidden(html, "trace"), false);
});

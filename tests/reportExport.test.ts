import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const sampleDataSource = readFileSync(new URL("../src/sampleData.js", import.meta.url), "utf8");
const reportExportSource = readFileSync(new URL("../src/reportExport.js", import.meta.url), "utf8");

function makeDomHarness() {
  let html = "";
  const listeners = new Map();
  const elements = new Map();
  const downloads: { filename: string; href: string }[] = [];

  function makeElement(selector: string) {
    if (elements.has(selector)) {
      return elements.get(selector);
    }
    const element = {
      value: "",
      dataset: {} as Record<string, string>,
      addEventListener(type: string, handler: () => void) {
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

  const exportButtons: any[] = [];

  const app = {
    get innerHTML() {
      return html;
    },
    set innerHTML(value: string) {
      html = value;
      elements.clear();
      listeners.clear();
      exportButtons.length = 0;
      const matches = [...value.matchAll(/data-export-run-id="([^"]+)"/g)];
      matches.forEach((match) => {
        const runId = match[1];
        const button = {
          dataset: { exportRunId: runId },
          addEventListener(type: string, handler: () => void) {
            listeners.set(`export:${runId}`, handler);
          },
          click() {
            const handler = listeners.get(`export:${runId}`);
            if (handler) handler();
          }
        };
        exportButtons.push(button);
      });
    }
  };

  const statusElement = {
    textContent: ""
  };

  const anchorEl = {
    href: "",
    download: "",
    click() {
      downloads.push({ filename: this.download, href: this.href });
    },
    remove() {}
  };

  const document = {
    body: {
      appendChild() {}
    },
    createElement(tag: string) {
      if (tag === "a") return { ...anchorEl };
      return { setAttribute() {}, appendChild() {} };
    },
    querySelector(selector: string) {
      if (selector === "#app") return app;
      if (selector === "#export-status") return statusElement;
      if (selector === "#event-text-input") return makeElement(selector);
      if (html.includes(`id="${selector.replace("#", "")}"`)) {
        return makeElement(selector);
      }
      return null;
    },
    querySelectorAll(selector: string) {
      if (selector === "[data-export-run-id]") return exportButtons;
      return [];
    }
  };

  return { document, getHtml: () => html, elements, listeners, statusElement, downloads };
}

async function renderFallbackHarness() {
  const { document, getHtml, elements, listeners, statusElement, downloads } = makeDomHarness();
  const capturedBlobs: string[] = [];
  const window = {
    document,
    location: { protocol: "file:" },
    setTimeout,
    clearTimeout,
    EconomicMyceliumReport: undefined as unknown
  };
  const context = vm.createContext({
    window,
    document,
    console,
    setTimeout,
    clearTimeout,
    fetch: async () => {
      throw new Error("Backend unavailable in fallback harness");
    },
    Blob: class {
      parts: unknown[];
      constructor(parts: unknown[]) {
        this.parts = parts;
        capturedBlobs.push(String(parts[0]));
      }
    },
    URL: {
      createObjectURL: () => "blob:mock-url",
      revokeObjectURL: () => {}
    }
  });
  vm.runInContext(sampleDataSource, context);
  vm.runInContext(reportExportSource, context);
  vm.runInContext(appSource, context);
  await new Promise((resolve) => setImmediate(resolve));
  return { document, getHtml, elements, listeners, statusElement, downloads, capturedBlobs, window, context };
}

async function clickAndSettle(element: any) {
  await element.click();
  await new Promise((resolve) => setImmediate(resolve));
}

function getReportApi(context: vm.Context) {
  return vm.runInContext("window.EconomicMyceliumReport", context);
}

function makeMinimalRun(overrides: Record<string, unknown> = {}) {
  return {
    runId: "run-1",
    runSource: "preset",
    label: "Preset: Fed rate hike",
    scenarioApplied: true,
    timestamp: "2026-01-01T00:00:00.000Z",
    confidence: 0.8,
    eventId: "fed-rate-hike-v0",
    eventLabel: "Fed rate hike",
    executionMode: "local_fallback",
    event: {
      id: "fed-rate-hike-v0",
      label: "Fed rate hike",
      confidence: 0.8,
      shocks: [{ nodeId: "rates", shock: 0.7, delay: 0, duration: 2, note: "Primary shock." }]
    },
    baselineNodes: [
      { id: "rates", label: "Rates", cluster: "monetary", stress: 0.28 },
      { id: "housing", label: "Housing", cluster: "rate_sensitive", stress: 0.32 }
    ],
    currentNodes: [
      { id: "rates", label: "Rates", cluster: "monetary", stress: 0.6 },
      { id: "housing", label: "Housing", cluster: "rate_sensitive", stress: 0.4 }
    ],
    edges: [
      {
        source: "rates",
        target: "housing",
        relationship_type: "mortgage_affordability",
        weight: 0.64,
        delay: 1,
        confidence: 0.92,
        direction: "pressure",
        explanation: "Higher rates increase financing pressure on housing activity."
      }
    ],
    edgeImpacts: [
      { source: "rates", target: "housing", active: true, contribution: 0.12, confidence: 0.9 }
    ],
    scenarioView: null,
    organicMap: null,
    manualInputs: null,
    mappedEventInputs: null,
    eventText: null,
    selectedPresetId: "fed-rate-hike-v0",
    propagationOptions: { decay: 0.92, sensitivity: 0.4, steps: 2 },
    ...overrides
  };
}

test("report model generation is deterministic for the same stored run", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun();

  const first = api.buildScenarioReportModel(run, "2026-01-02T00:00:00.000Z");
  const second = api.buildScenarioReportModel(run, "2026-01-02T00:00:00.000Z");

  assert.deepEqual(first, second);
});

test("HTML generation is deterministic for the same stored run", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun();
  const model = api.buildScenarioReportModel(run, "2026-01-02T00:00:00.000Z");

  const htmlA = api.renderScenarioReportHtml(model);
  const htmlB = api.renderScenarioReportHtml(model);

  assert.equal(htmlA, htmlB);
});

test("HTML report includes all required stable sections", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun();
  const html = api.renderScenarioReportHtml(api.buildScenarioReportModel(run));

  assert.match(html, /A\. Report Header/);
  assert.match(html, /B\. Executive Snapshot/);
  assert.match(html, /C\. Scenario Inputs/);
  assert.match(html, /D\. Modeled Network State/);
  assert.match(html, /E\. Top Stressed Nodes/);
  assert.match(html, /F\. Cluster Summary/);
  assert.match(html, /G\. Causal Trace/);
  assert.match(html, /H\. Event Feed/);
  assert.match(html, /I\. Baseline Comparison/);
  assert.match(html, /J\. Method and Limitations/);
  assert.match(html, /K\. Machine-Readable Appendix/);
  assert.match(html, /Scenario Report V0/);
  assert.match(html, /<!doctype html>/i);
});

test("required disclaimer language is present", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const html = api.renderScenarioReportHtml(api.buildScenarioReportModel(makeMinimalRun()));

  assert.match(html, /does not constitute investment, legal, accounting, tax, or policy advice/);
  assert.match(html, /must not be used as an instruction to buy, sell, or hold a security/);
  assert.match(html, /not verified real-world causation/);
});

test("HTML escapes hostile or malformed strings in scenario, node, and event fields", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const hostileRun = makeMinimalRun({
    label: '<script>alert("scenario")</script>',
    eventText: '<img src=x onerror=alert(1)>',
    baselineNodes: [{ id: "rates", label: '<b>Rates</b>', cluster: "monetary<script>", stress: 0.2 }],
    currentNodes: [{ id: "rates", label: '<b>Rates</b>', cluster: "monetary<script>", stress: 0.5 }]
  });

  const html = api.renderScenarioReportHtml(api.buildScenarioReportModel(hostileRun));

  assert.doesNotMatch(html, /<script>alert\("scenario"\)<\/script>/);
  assert.doesNotMatch(html, /<img src=x onerror=alert\(1\)>/);
  assert.doesNotMatch(html, /<b>Rates<\/b>/);
  assert.match(html, /&lt;script&gt;/);
});

test("JSON appendix is escaped and remains valid JSON once unescaped", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const hostileRun = makeMinimalRun({ eventText: 'Port strike "hits" <shipping> & more' });
  const model = api.buildScenarioReportModel(hostileRun);
  const html = api.renderScenarioReportHtml(model);

  const match = html.match(/<pre class="report-json">([\s\S]*?)<\/pre>/);
  assert.ok(match, "expected a JSON appendix block");
  const unescaped = match![1]
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
  const parsed = JSON.parse(unescaped);
  assert.equal(parsed.event_text, 'Port strike "hits" <shipping> & more');
});

test("node, cluster, causal-path, and event ordering is stable across repeated builds", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun();

  const modelA = api.buildScenarioReportModel(run, "t");
  const modelB = api.buildScenarioReportModel(run, "t");

  assert.deepEqual(
    modelA.nodes.map((n: any) => n.id),
    modelB.nodes.map((n: any) => n.id)
  );
  assert.deepEqual(
    modelA.topStressedNodes.map((n: any) => n.node_id),
    modelB.topStressedNodes.map((n: any) => n.node_id)
  );
  assert.deepEqual(modelA.clusterSummary, modelB.clusterSummary);
  assert.deepEqual(modelA.causalPaths, modelB.causalPaths);
  assert.deepEqual(modelA.eventFeed, modelB.eventFeed);
});

test("exported filename is sanitized and stable", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun({ label: "Fed / Rate <Hike>?? V0!!" });
  const model = api.buildScenarioReportModel(run);
  const filename = api.buildReportFileName(model);

  assert.match(filename, /^economic-mycelium-scenario-report-[a-z0-9-]+-run-1\.html$/);

  const longRunId = api.buildReportFileName({
    header: { scenario_name: "Scenario", run_id: "x".repeat(500) }
  });
  assert.equal(longRunId, `economic-mycelium-scenario-report-scenario-${"x".repeat(60)}.html`);
});

test("graceful handling of an older, incomplete history record", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const incompleteRun = {
    runId: "run-old",
    label: "Legacy run",
    scenarioApplied: true,
    timestamp: "2025-01-01T00:00:00.000Z"
  };

  const model = api.buildScenarioReportModel(incompleteRun);
  const html = api.renderScenarioReportHtml(model);

  assert.equal(model.nodes.length, 0);
  assert.equal(model.header.execution_mode, null);
  assert.match(html, /Legacy run/);
  assert.match(html, /No baseline-relative changes recorded/);
  assert.match(html, /Scenario metadata unavailable/);
});

test("library metadata is preserved in the exported report without recalculation", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun({
    runSource: "library",
    label: "Library: Oil Supply Shock",
    scenarioMetadata: { id: "oil-supply-shock-v0", name: "Oil Supply Shock", version: "v0", category: "Commodity shock", tags: ["oil", "energy"] }
  });
  const html = api.renderScenarioReportHtml(api.buildScenarioReportModel(run));
  assert.match(html, /This run originated from Scenario Library\./);
  assert.match(html, /Oil Supply Shock/);
  assert.match(html, /Commodity shock/);
});

test("missing optional fields do not crash generation", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun({ confidence: undefined, manualInputs: null, mappedEventInputs: null, eventText: null });

  assert.doesNotThrow(() => {
    const model = api.buildScenarioReportModel(run);
    api.renderScenarioReportHtml(model);
  });
});

test("exporting a run does not mutate the stored run object", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun();
  const before = JSON.stringify(run);

  api.buildScenarioReportModel(run);

  assert.equal(JSON.stringify(run), before);
});

test("backend-mode run export uses the stored backend view model rather than local derivation", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const backendRun = makeMinimalRun({
    executionMode: "backend",
    scenarioView: {
      top_stressed_nodes: [{ id: "rates", label: "Rates", stress: 0.6, band: "elevated" }],
      cluster_stress_summary: [{ cluster: "monetary", count: 2, average_stress: 0.5 }],
      baseline_changes: [
        { node_id: "rates", label: "Rates", baseline_stress: 0.28, current_stress: 0.6, change: 0.32 }
      ],
      causal_trace: {
        paths: [
          {
            root_shock_id: "rates",
            node_ids: ["rates", "housing"],
            edge_keys: ["rates->housing"],
            effect_order: 1,
            confidence: 0.9,
            reason: "Backend-computed causal path."
          }
        ],
        node_changes: [
          { node_id: "rates", node_label: "Rates" },
          { node_id: "housing", node_label: "Housing" }
        ],
        clusters: [
          { cluster: "monetary", change: 0.32, confidence: 0.9, response: "amplified" }
        ]
      },
      event_feed_entries: [
        { kind: "shock", wave_label: "Wave 1", title: "Rates", body: "Backend shock.", stress_delta: 0.32, confidence: 0.9 }
      ]
    }
  });

  const model = api.buildScenarioReportModel(backendRun);

  assert.equal(model.header.execution_mode, "Backend");
  assert.equal(model.causalPaths[0].explanation, "Backend-computed causal path.");
  assert.equal(model.eventFeed[0].body, "Backend shock.");
  assert.equal(model.clusterSummary[0].status, "amplified");
});

test("local-fallback run export derives sections from stored local data", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const localRun = makeMinimalRun({ executionMode: "local_fallback", scenarioView: null });

  const model = api.buildScenarioReportModel(localRun);

  assert.equal(model.header.execution_mode, "Local fallback");
  assert.equal(model.nodes.length, 2);
  assert.ok(model.clusterSummary.length > 0);
});

test("export flow selects the exact stored run by id and does not rerun the scenario", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const runButton = document.querySelector("#run-scenario");
  await clickAndSettle(runButton);

  const htmlBefore = getHtml();
  const exportButtons: any[] = document.querySelectorAll("[data-export-run-id]");
  assert.ok(exportButtons.length > 0, "expected at least one export button in run history");

  await clickAndSettle(exportButtons[0]);

  const htmlAfter = getHtml();
  assert.equal(htmlAfter, htmlBefore, "export must not re-render or mutate application state");
});

test("export produces a downloadable standalone HTML file with success feedback", async () => {
  const { document, downloads, statusElement } = await renderFallbackHarness();
  const runButton = document.querySelector("#run-scenario");
  await clickAndSettle(runButton);

  const exportButtons: any[] = document.querySelectorAll("[data-export-run-id]");
  await clickAndSettle(exportButtons[0]);

  assert.equal(downloads.length, 1);
  assert.match(downloads[0].filename, /^economic-mycelium-scenario-report-.*\.html$/);
  assert.match(statusElement.textContent, /^Exported economic-mycelium-scenario-report-/);
});

test("custom branding options inject institution title, classification badge, and analyst commentary", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun();

  const branding = {
    institution_title: "Acme Macro Desk",
    analyst_notes: "Elevated regional stress observed.",
    classification_label: "CONFIDENTIAL"
  };

  const model = api.buildScenarioReportModel(run, branding);
  assert.equal(model.branding.institution_title, "Acme Macro Desk");
  assert.equal(model.branding.classification_label, "CONFIDENTIAL");

  const html = api.renderScenarioReportHtml(model);
  assert.match(html, /Acme Macro Desk/);
  assert.match(html, /CONFIDENTIAL/);
  assert.match(html, /Elevated regional stress observed\./);
});

test("triggerPrintPdfReport returns valid print status structure", async () => {
  const { context } = await renderFallbackHarness();
  const api = getReportApi(context);
  const run = makeMinimalRun();

  const res = api.triggerPrintPdfReport(run, { institution_title: "Print Test" });
  assert.ok(typeof res.ok === "boolean");
});


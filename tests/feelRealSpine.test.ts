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
  vm.runInContext(reportExportSource, context);
  vm.runInContext(appSource, context);
  await new Promise((resolve) => setImmediate(resolve));
  return { document, getHtml, elements, listeners, consoleErrors };
}

test("freshness helpers never hardcode 12/12 Fresh in app source", () => {
  assert.doesNotMatch(appSource, /🟢 12\/12 Fresh/);
  assert.match(appSource, /function evaluateFreshnessLocal\(/);
  assert.match(appSource, /function renderFreshnessStatusChip\(/);
  assert.match(appSource, /Unobserved \/ offline/);
});

test("Local fallback freshness chip and table stay Unobserved / offline", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();
  assert.match(html, /Unobserved \/ offline/);
  assert.doesNotMatch(html, /12\/12 Fresh/);
  assert.match(html, /Unobserved/);
  assert.match(html, /id="refresh-registered-pack"/);
  assert.match(html, /id="run-from-lkg"/);
  assert.match(html, /Radar idle/);
  assert.doesNotMatch(html, /11 Anomaly Alert/);
  assert.match(html, /Registered Pack/);
  assert.match(html, /offline/);
});

test("app wires pack refresh and LKG run controls", () => {
  assert.match(appSource, /\/signal\/refresh-pack/);
  assert.match(appSource, /\/signal\/run-from-lkg/);
  assert.match(appSource, /function runRefreshRegisteredPack\(/);
  assert.match(appSource, /function runFromLkgOrFixturePack\(/);
  assert.match(appSource, /Provenance/);
  assert.match(appSource, /function summarizePackByProvider\(/);
});

test("Chunk 3 map communicates normalized stress and root emphasis", () => {
  assert.match(appSource, /normalized stress exposure/);
  assert.match(appSource, /organic-map-legend__note/);
  assert.match(appSource, /run-calibration-2008/);
});

test("report export includes provenance and freshness header fields", () => {
  assert.match(reportExportSource, /provenance_label/);
  assert.match(reportExportSource, /freshness_summary/);
  assert.match(reportExportSource, /research_boundary/);
  assert.doesNotMatch(
    reportExportSource,
    /The system does not currently use live macroeconomic data\./
  );
});

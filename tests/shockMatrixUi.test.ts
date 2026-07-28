import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const sampleDataSource = readFileSync(new URL("../src/sampleData.js", import.meta.url), "utf8");
const scenarioLibrarySource = readFileSync(new URL("../src/scenarioLibrary.js", import.meta.url), "utf8");
const reportExportSource = readFileSync(new URL("../src/reportExport.js", import.meta.url), "utf8");

function toDatasetKey(attrSuffix: string): string {
  return attrSuffix.replace(/-([a-z])/g, (_match, letter: string) => letter.toUpperCase());
}

function makeDomHarness() {
  let html = "";
  const listeners = new Map<string, () => void>();
  const elements = new Map<string, any>();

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
      removeAttribute() {},
      querySelector() { return null; }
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
      if (selector === "[data-matrix-row]") {
        const matches = [...html.matchAll(/class="shock-matrix-row"[^>]*data-matrix-row="(\d+)"/g)];
        return matches.map((m) => makeElement(`[data-matrix-row="${m[1]}"]`, { matrixRow: m[1] }));
      }
      return [];
    }
  };

  return {
    document,
    getHtml: () => html,
    elements,
    listeners
  };
}

async function renderFallbackHarness() {
  const harness = makeDomHarness();
  const window = {
    document: harness.document,
    location: { protocol: "file:" },
    setTimeout,
    clearTimeout
  };
  const context = vm.createContext({
    window,
    document: harness.document,
    console,
    setTimeout,
    clearTimeout,
    fetch: async () => {
      throw new Error("Backend unavailable in test");
    }
  });

  vm.runInContext(sampleDataSource, context);
  vm.runInContext(scenarioLibrarySource, context);
  vm.runInContext(reportExportSource, context);
  vm.runInContext(appSource, context);

  await new Promise((resolve) => setImmediate(resolve));
  return { harness, document: harness.document };
}

test("Shock Matrix Builder accordion renders inside Scenario workspace", async () => {
  const { harness } = await renderFallbackHarness();
  assert.match(harness.getHtml(), /Shock Matrix Builder/);
  assert.match(harness.getHtml(), /Multi-Shock Composer/);
});

test("Shock Matrix Builder renders initial shock rows", async () => {
  const { harness } = await renderFallbackHarness();
  assert.match(harness.getHtml(), /data-matrix-row="0"/);
  assert.match(harness.getHtml(), /data-matrix-row="1"/);
  assert.match(harness.getHtml(), /Execute Shock Matrix/);
});

test("clicking Execute Shock Matrix runs compound scenario and updates HTML", async () => {
  const { harness, document } = await renderFallbackHarness();
  const executeBtn = document.querySelector("#execute-shock-matrix");
  assert.ok(executeBtn, "#execute-shock-matrix element should be present in harness");

  await executeBtn.click();
  await new Promise((resolve) => setImmediate(resolve));

  assert.match(harness.getHtml(), /Compound shock matrix scenario/);
  assert.match(harness.getHtml(), /Scenario applied/);
});

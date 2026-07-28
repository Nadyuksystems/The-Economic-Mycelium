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
      querySelectorAll() { return []; }
    };
    elements.set(key, element);
    return element;
  }

  function findAllByAttr(attrName: string) {
    const re = new RegExp(`${attrName}="([^"]*)"`, "g");
    const values = new Set<string>();
    let match: RegExpExecArray | null;
    while ((match = re.exec(html))) {
      values.add(match[1]);
    }
    if (!values.size && html.includes(`${attrName}`)) {
      return [makeElement(`[${attrName}]`, {})];
    }
    return [...values].map((value) =>
      makeElement(`[${attrName}="${value}"]`, { [toDatasetKey(attrName.replace(/^data-/, ""))] : value })
    );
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
      const attrMatch = selector.match(/^\[(data-[\w-]+)\]$/);
      if (attrMatch) {
        return findAllByAttr(attrMatch[1]);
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

test("Path Sensitivity Inspector section renders inside Trace workspace", async () => {
  const { harness, document } = await renderFallbackHarness();
  const traceTabs = document.querySelectorAll("[data-workspace-target]");
  const traceTab = traceTabs.find((el: any) => el.dataset.workspaceTarget === "trace");
  assert.ok(traceTab, "Trace workspace tab should be present");

  await traceTab.click();
  await new Promise((resolve) => setImmediate(resolve));

  assert.match(harness.getHtml(), /Path Sensitivity Inspector/);
  assert.match(harness.getHtml(), /Attenuation Rate/);
  assert.match(harness.getHtml(), /Marginal Sensitivity/);
  assert.match(harness.getHtml(), /Primary transmission bottleneck/);
});

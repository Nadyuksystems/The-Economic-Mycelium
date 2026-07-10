import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const sampleDataSource = readFileSync(new URL("../src/sampleData.js", import.meta.url), "utf8");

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
  vm.runInContext(appSource, context);
  await new Promise((resolve) => setImmediate(resolve));
  return { document, getHtml, elements, listeners, consoleErrors };
}

test("event mapper JS constants mirror backend keyword rule categories", () => {
  assert.match(appSource, /shipping_delay/);
  assert.match(appSource, /oil_price_up/);
  assert.match(appSource, /rates_up/);
  assert.match(appSource, /consumer_demand_down/);
  assert.match(appSource, /labor_pressure_up/);
  assert.match(appSource, /risk-off-sentiment-v0/);
  assert.match(appSource, /No supported event-to-shock mapping detected\./);
});

test("Event Input UI renders a textarea and Map & Run Event button", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();

  assert.match(html, /Describe an event/);
  assert.match(html, /id="event-text-input"/);
  assert.match(html, /id="map-run-event"/);
  assert.match(html, /Map &amp; Run Event/);
});

test("mapping port/shipping event text produces a shipping_delay-rooted trace", async () => {
  const { document, getHtml, elements } = await renderFallbackHarness();
  const textarea = document.querySelector("#event-text-input");
  textarea.value = "Port strike hits West Coast shipping.";

  const button = document.querySelector("#map-run-event");
  await button.click();
  await new Promise((resolve) => setImmediate(resolve));

  const html = getHtml();
  assert.match(html, /Event Mapping/);
  assert.match(html, /shipping and port-disruption pressure/);
  assert.match(html, /role-direct/);
});

test("mapping an unknown event does not fabricate a causal trace", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const textarea = document.querySelector("#event-text-input");
  textarea.value = "A cat sat on a mat.";

  const button = document.querySelector("#map-run-event");
  await button.click();
  await new Promise((resolve) => setImmediate(resolve));

  const html = getHtml();
  assert.match(html, /No supported event-to-shock mapping detected\./);
  assert.match(html, /Calm \/ low propagation/);
});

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

test("external signal JS constants mirror the backend series_id rule table", () => {
  assert.match(appSource, /FEDFUNDS/);
  assert.match(appSource, /DCOILWTICO/);
  assert.match(appSource, /No supported external signal mapping detected for this series_id\./);
});

test("External Signal UI renders a fixture selector, live input, and both buttons", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();

  assert.match(html, /External Signal/);
  assert.match(html, /id="fixture-signal-select"/);
  assert.match(html, /id="load-fixture-signal"/);
  assert.match(html, /id="live-series-id-input"/);
  assert.match(html, /id="fetch-live-signal"/);
});

test("live fetch button is disabled in local fallback mode", async () => {
  const { getHtml } = await renderFallbackHarness();
  const html = getHtml();

  const buttonMatch = html.match(/<button[^>]*id="fetch-live-signal"[^>]*>/);
  assert.ok(buttonMatch, "fetch-live-signal button should be present");
  assert.match(buttonMatch[0], /disabled/);
});

test("loading the default (FEDFUNDS) fixture signal produces a matched rates-rooted result", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const button = document.querySelector("#load-fixture-signal");
  await button.click();
  await new Promise((resolve) => setImmediate(resolve));

  const html = getHtml();
  assert.match(html, /External Signal Result/);
  assert.match(html, /Static fixture/);
  assert.match(html, /Mapped FEDFUNDS to node &#39;rates&#39;/);
  assert.match(html, /rates: 0\.50/);
});

test("loading the unmapped fixture signal does not fabricate a shock", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const select = document.querySelector("#fixture-signal-select");
  select.value = "12"; // UNKNOWN_SERIES_ID is the last fixture entry
  const button = document.querySelector("#load-fixture-signal");
  await button.click();
  await new Promise((resolve) => setImmediate(resolve));

  const html = getHtml();
  assert.match(html, /No supported external signal mapping detected for this series_id\./);
  assert.match(html, /Calm \/ low propagation/);
});

test("fetch-live click is a guarded no-op outside Backend mode", async () => {
  const { document, getHtml } = await renderFallbackHarness();
  const beforeHtml = getHtml();

  const button = document.querySelector("#fetch-live-signal");
  await button.click();
  await new Promise((resolve) => setImmediate(resolve));

  const afterHtml = getHtml();
  assert.equal(afterHtml, beforeHtml, "clicking the disabled live-fetch control must not change render state");
  assert.doesNotMatch(afterHtml, /Live FRED reading/);
});

test("loading a fixture signal is classified and labeled distinctly in Run History", async () => {
  const { document, getHtml } = await renderFallbackHarness();

  const button = document.querySelector("#load-fixture-signal");
  await button.click();
  await new Promise((resolve) => setImmediate(resolve));

  const html = getHtml();
  assert.match(html, /Fixture signal:/);
  assert.match(html, /External-Signal-Fixture/);
});

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const sampleDataSource = readFileSync(new URL("../src/sampleData.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

async function renderDirectOpenFallback() {
  let html = "";
  const consoleErrors: unknown[][] = [];
  const app = {
    get innerHTML() {
      return html;
    },
    set innerHTML(value) {
      html = value;
    }
  };
  const document = {
    querySelector(selector: string) {
      return selector === "#app" ? app : null;
    },
    querySelectorAll() {
      return [];
    }
  };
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
    clearTimeout
  });
  vm.runInContext(sampleDataSource, context);
  vm.runInContext(appSource, context);
  await new Promise((resolve) => setImmediate(resolve));
  return { html, consoleErrors };
}

test("Organic Stress Map renders deterministic trace roles and tendrils", () => {
  assert.match(appSource, /function buildOrganicStressMapModel/);
  assert.match(appSource, /\? "root"/);
  assert.match(appSource, /\? "direct"/);
  assert.match(appSource, /\? "downstream"/);
  assert.match(appSource, /class="edge \$\{stressClass\}/);
  assert.match(stylesSource, /\.edge\.traced/);
  assert.match(stylesSource, /\.organic-region/);
  assert.doesNotMatch(appSource, /marker-end=/);
  assert.doesNotMatch(appSource, /<marker id="arrow"/);
  assert.doesNotMatch(stylesSource, /\.arrow-head/);
});

test("Organic Stress Map holds calm state when the trace reports no material propagation", () => {
  assert.match(appSource, /materialDownstreamPropagation/);
  assert.match(appSource, /No material downstream propagation detected from this input\./);
  assert.match(appSource, /downstreamIds\.has\(node\.id\) && materialDownstreamPropagation/);
  assert.match(appSource, /role: traced \? "traced" : "quiet"/);
});

test("Organic Stress Map selection exposes deterministic detail and keeps trace rows addressable", () => {
  assert.match(appSource, /showMapNodeTooltip/);
  assert.match(appSource, /showMapEdgeTooltip/);
  assert.match(appSource, /renderOrganicEdgeInspector/);
  assert.match(appSource, /data-trace-node/);
  assert.match(appSource, /data-trace-edge/);
  assert.match(appSource, /selectedEdgeKey = null/);
});

test("direct-open local fallback renders a calm Organic Stress Map without backend data", async () => {
  const { html, consoleErrors } = await renderDirectOpenFallback();
  assert.match(html, /Local fallback mode/);
  assert.match(html, /Organic Stress Map/);
  assert.match(html, /Calm \/ low propagation/);
  assert.match(html, /role-baseline/);
  assert.deepEqual(consoleErrors, []);
});

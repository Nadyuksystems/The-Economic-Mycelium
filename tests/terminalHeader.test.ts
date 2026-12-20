import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

// Terminal header + telemetry rail (mycelium-terminal-ui-bridge-v0.md Phase C
// start): a dark header bar and a Stress Propagation Index / Sector Exposure
// telemetry panel, both derived only from already-computed run data (average
// stress, cluster stress) -- no fabricated sync/regime/ML numbers.

test("app.js renders a terminal header derived from real run summary data, not fabricated numbers", () => {
  assert.match(appSource, /function renderTerminalHeader\(/);
  assert.match(appSource, /terminal-header/);
  assert.match(appSource, /Mycelial Health/);
  assert.match(appSource, /Math\.round\(\(1 - summary\.averageStress\) \* 100\)/);
  assert.match(appSource, /Signal Mode/);
  assert.match(appSource, />Deterministic</);
});

test("app.js starts a live UTC clock guarded against the test DOM harness's missing timer globals", () => {
  assert.match(appSource, /function startTerminalClock\(/);
  assert.match(appSource, /terminal-clock/);
  assert.match(appSource, /typeof setInterval === "function"/);
});

test("app.js renders a telemetry rail (Stress Propagation Index + Sector Exposure) reusing computeClusterExposure", () => {
  assert.match(appSource, /function renderTelemetryRail\(/);
  assert.match(appSource, /function computeClusterExposure\(/);
  assert.match(appSource, /Stress Propagation Index/);
  assert.match(appSource, /Sector Exposure/);
  assert.match(appSource, /Not a market signal/);
  assert.match(appSource, /not investment guidance/);
  assert.match(appSource, /function summarizePackByProvider\(/);
  assert.match(appSource, /Registered Pack/);
  assert.match(appSource, /not capital flows or market action/);
});

test("renderSelectionInspector embeds the telemetry rail inside the existing inspector aside (no new grid column)", () => {
  assert.match(
    appSource,
    /function renderSelectionInspector\(telemetryHtml = ""\) \{[\s\S]*?<aside class="cockpit-inspector selection-inspector"[\s\S]*?<section class="inspector-telemetry"[\s\S]*?\$\{telemetryHtml\}/
  );
});

test("styles.css defines a self-contained dark terminal header and telemetry rail palette", () => {
  assert.match(stylesSource, /\.terminal-header \{/);
  assert.match(stylesSource, /\.telemetry-rail \{/);
  assert.match(stylesSource, /\.telemetry-heatmap__cell \{/);
  assert.match(stylesSource, /grid-template-rows: auto 1fr;/);
});

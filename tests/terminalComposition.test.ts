import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("selection inspector separates fixed telemetry from independently scrollable detail", () => {
  assert.match(appSource, /class="inspector-telemetry" aria-label="Current run telemetry"/);
  assert.match(appSource, /class="inspector-detail" aria-labelledby="inspector-detail-heading"/);
  assert.match(appSource, /id="inspector" tabindex="0" aria-label="Selected item detail; scroll for all metrics and evidence"/);
  assert.match(stylesSource, /\.cockpit-inspector \{[\s\S]*?overflow: hidden;/);
  assert.match(stylesSource, /#inspector \{[\s\S]*?overflow-y: auto;[\s\S]*?scrollbar-gutter: stable;/);
});

test("Sector Exposure cells expose complete labels to pointer and keyboard users", () => {
  assert.match(appSource, /class="telemetry-heatmap__cell \$\{getTelemetryTier\(cluster\.averageStress\)\}"[\s\S]*?tabindex="0"/);
  assert.match(appSource, /role="group"[\s\S]*?aria-label="\$\{clusterSummary\}"[\s\S]*?title="\$\{clusterSummary\}"/);
  assert.match(stylesSource, /\.telemetry-heatmap__cell span:first-child \{[\s\S]*?white-space: normal;[\s\S]*?text-overflow: clip;/);
  assert.match(stylesSource, /\.telemetry-heatmap__cell:focus-visible,/);
  assert.match(stylesSource, /\.lod-btn:focus-visible,/);
  assert.doesNotMatch(stylesSource, /\.view-toggle-btn:focus-visible/);
  assert.match(stylesSource, /outline: 2px solid var\(--focus-ring\);/);
});

test("runtime mode has one primary passive status and one subordinate visual duplicate", () => {
  assert.match(appSource, /runtime-status runtime-status--primary"[\s\S]*?role="status"/);
  assert.match(appSource, /runtime-status runtime-status--secondary" aria-hidden="true"/);
  assert.match(appSource, /runtime-status__label">Runtime<\/span><strong>\$\{getRuntimeModeLabel\(\)\}/);
  assert.match(stylesSource, /\.runtime-status--primary \{[\s\S]*?width: 100%;[\s\S]*?flex-wrap: wrap;[\s\S]*?border-style: dashed;[\s\S]*?background: transparent;/);
  assert.match(stylesSource, /\.mode-chip\.runtime-status--secondary \{[\s\S]*?border: 0;[\s\S]*?opacity: 0\.72;/);
});

test("desktop composition puts controls on top, workspace left, and keeps the map central", () => {
  assert.match(
    stylesSource,
    /grid-template-columns: minmax\(168px, 196px\) minmax\(520px, 1fr\) minmax\(310px, 340px\);/
  );
  assert.match(appSource, /class="terminal-header__controls"/);
  assert.match(appSource, /\$\{renderWorkspaceDock\(workspacePanels\)\}\s*<div class="cockpit-center">/);
  assert.match(stylesSource, /\.workspace-dock \{[\s\S]*?grid-column: 1;/);
  assert.match(stylesSource, /\.cockpit-center \{[\s\S]*?grid-column: 2;[\s\S]*?grid-template-rows: auto minmax\(0, 1fr\) auto;/);
  assert.match(stylesSource, /\.workspace-tabs \{[\s\S]*?flex-direction: column;/);
});

test("narrow composition retains map-first ordering and bounded selected-detail scrolling", () => {
  assert.match(stylesSource, /\.cockpit-map \{[\s\S]*?order: 3;/);
  assert.match(stylesSource, /\.cockpit-inspector \{[\s\S]*?order: 4;/);
  assert.match(stylesSource, /\.current-run-strip \{[\s\S]*?order: 5;/);
  assert.match(stylesSource, /\.workspace-dock \{[\s\S]*?order: 6;/);
  assert.match(stylesSource, /\.inspector-detail \{[\s\S]*?max-height: 50vh;/);
});

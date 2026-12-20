import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("V4.1 app.js contains Anomaly Radar sub-tab and status chip", () => {
  assert.match(appSource, /data-ingest-tab="radar"/);
  assert.match(appSource, /id="anomaly-radar-chip"/);
  assert.match(appSource, /function formatRadarStatusChip\(/);
  assert.match(appSource, /Radar idle/);
  assert.match(appSource, /trigger-radar-scan-btn/);
  assert.match(appSource, /apply-radar-anomaly-shocks-btn/);
});

test("V4.1 styles.css contains status-chip--radar-alert and anomaly-alert-card", () => {
  assert.match(stylesSource, /\.status-chip--radar-alert/);
  assert.match(stylesSource, /\.anomaly-alert-card/);
});

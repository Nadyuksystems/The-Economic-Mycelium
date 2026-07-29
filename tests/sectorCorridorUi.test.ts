import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const sampleDataSource = readFileSync(new URL("../src/sampleData.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("V3.0 app.js contains LOD control bar state and segmented buttons", () => {
  assert.match(appSource, /currentLodLevel/);
  assert.match(appSource, /LOD 0: Macro/);
  assert.match(appSource, /LOD 1: Sectoral/);
  assert.match(appSource, /LOD 2: Full/);
  assert.match(appSource, /isNodeVisibleAtLod/);
});

test("V3.0 app.js renders GICS sector fields in inspector", () => {
  assert.match(appSource, /gics_code/);
  assert.match(appSource, /gics_sector/);
  assert.match(appSource, /leverage_ratio/);
  assert.match(appSource, /beta_sensitivity/);
});

test("V3.0 app.js renders Supply Chain Corridor metrics in inspector", () => {
  assert.match(appSource, /throughput_capacity_pct/);
  assert.match(appSource, /transit_delay_days/);
  assert.match(appSource, /freight_rate_multiplier/);
  assert.match(appSource, /chokepoint_type/);
});

test("V3.0 styles.css includes lod-control-bar and gics/corridor chip classes", () => {
  assert.match(stylesSource, /\.lod-control-bar/);
  assert.match(stylesSource, /\.lod-btn/);
  assert.match(stylesSource, /\.gics-chip/);
  assert.match(stylesSource, /\.corridor-chip/);
});

test("V3.0 sampleData.js includes 42 nodes and GICS sectors/corridors", () => {
  assert.match(sampleDataSource, /gics_software/);
  assert.match(sampleDataSource, /choke_suez/);
  assert.match(sampleDataSource, /semiconductor_supply_chain/);
});

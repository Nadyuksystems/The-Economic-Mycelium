import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("V3.3 app.js contains Regional Contagion Simulator subtab and functions", () => {
  assert.match(appSource, /Regional Contagion/);
  assert.match(appSource, /renderRegionalContagionControl/);
  assert.match(appSource, /renderRegionalContagionResultPanel/);
  assert.match(appSource, /simulateRegionalContagionLocal/);
  assert.match(appSource, /runRegionalContagionSimulation/);
});

test("V3.3 app.js contains regional node definitions and trade spillover matrix", () => {
  assert.match(appSource, /REGIONAL_NODES_LOCAL/);
  assert.match(appSource, /TRADE_SPILLOVER_MATRIX_LOCAL/);
  assert.match(appSource, /reg_us/);
  assert.match(appSource, /reg_eu/);
  assert.match(appSource, /reg_cn/);
  assert.match(appSource, /reg_jp/);
  assert.match(appSource, /reg_uk/);
  assert.match(appSource, /reg_em/);
});

test("V3.3 app.js renders Contagion Spillover Index and Trade Spillover Matrix table", () => {
  assert.match(appSource, /Contagion Spillover Index \(CSI\)/);
  assert.match(appSource, /Bilateral Trade Spillover Matrix/);
  assert.match(appSource, /simulate-contagion-btn/);
  assert.match(appSource, /contagion-us-rate-input/);
});

test("V3.3 styles.css contains regional contagion and sovereign card styles", () => {
  assert.match(stylesSource, /\.regional-contagion-input/);
  assert.match(stylesSource, /\.csi-gauge-meter/);
  assert.match(stylesSource, /\.trade-spillover-table/);
  assert.match(stylesSource, /\.sovereign-card/);
  assert.match(stylesSource, /\.contagion-risk-crisis/);
});

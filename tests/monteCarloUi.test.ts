import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("V4.2 app.js contains Monte Carlo simulation accordion and controls", () => {
  assert.match(appSource, /renderAccordion\("montecarlo"/);
  assert.match(appSource, /runMonteCarloSimulationLocal/);
  assert.match(appSource, /run-monte-carlo-btn/);
  assert.match(appSource, /mc-iterations-slider/);
  assert.match(appSource, /mc-variance-slider/);
});

test("V4.2 styles.css contains mc-percentile-table and mc-percentile-bar", () => {
  assert.match(stylesSource, /\.mc-percentile-table/);
  assert.match(stylesSource, /\.mc-percentile-bar/);
});

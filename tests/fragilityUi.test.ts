import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("V3.1 app.js contains renderFinancialFragilityCard and SECTOR_DEBT_PROFILES_LOCAL", () => {
  assert.match(appSource, /renderFinancialFragilityCard/);
  assert.match(appSource, /SECTOR_DEBT_PROFILES_LOCAL/);
  assert.match(appSource, /gics_reits/);
  assert.match(appSource, /gics_software/);
});

test("V3.1 app.js calculates ICR and Debt Maturity Wall metrics", () => {
  assert.match(appSource, /Fragility Score \(FFI\)/);
  assert.match(appSource, /Base ICR/);
  assert.match(appSource, /Stressed ICR/);
  assert.match(appSource, /Refi Spread/);
  assert.match(appSource, /Debt Maturity Wall/);
});

test("V3.1 styles.css contains fragility card and debt maturity wall styles", () => {
  assert.match(stylesSource, /\.fragility-inspector-card/);
  assert.match(stylesSource, /\.fragility-score-header/);
  assert.match(stylesSource, /\.distress-badge/);
  assert.match(stylesSource, /\.debt-maturity-wall/);
  assert.match(stylesSource, /\.debt-segment/);
});

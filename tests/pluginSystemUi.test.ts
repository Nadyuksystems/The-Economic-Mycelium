import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("V4.3 app.js contains Plugin Manager sub-tab, control, and result panel", () => {
  assert.match(appSource, /data-ingest-tab="plugins"/);
  assert.match(appSource, /renderPluginControl/);
  assert.match(appSource, /renderPluginResultPanel/);
  assert.match(appSource, /evaluatePluginsLocal/);
  assert.match(appSource, /reload-plugins-btn/);
  assert.match(appSource, /plugin-status-chip/);
});

test("V4.3 styles.css contains plugin-status-chip and plugin-card classes", () => {
  assert.match(stylesSource, /\.status-chip--plugin/);
  assert.match(stylesSource, /\.plugin-manager-input/);
  assert.match(stylesSource, /\.plugin-card/);
});

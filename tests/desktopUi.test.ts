import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");
const packageSource = readFileSync(new URL("../package.json", import.meta.url), "utf8");
const configSource = readFileSync(new URL("../desktop/config.json", import.meta.url), "utf8");

test("V4.0 app.js contains desktop status chip", () => {
  assert.match(appSource, /desktop-status-chip/);
  assert.match(appSource, /Desktop Native/);
});

test("V4.0 styles.css contains status-chip--desktop class", () => {
  assert.match(stylesSource, /\.status-chip--desktop/);
});

test("V4.0 package.json contains desktop launch script", () => {
  assert.match(packageSource, /"desktop": "python desktop\/desktop_launcher\.py"/);
});

test("V4.0 desktop config.json defines desktop environment settings", () => {
  const config = JSON.parse(configSource);
  assert.equal(config.environment, "desktop_native");
  assert.equal(config.port_backend, 8000);
  assert.equal(config.port_frontend, 5173);
  assert.equal(config.window_width, 1440);
  assert.equal(config.window_height, 900);
});

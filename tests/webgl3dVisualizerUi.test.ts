import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("organic map is a single 2D view with hover detail, not a 2D/3D switcher", () => {
  assert.doesNotMatch(appSource, /id="view-mode-2d-btn"/);
  assert.doesNotMatch(appSource, /id="view-mode-3d-btn"/);
  assert.doesNotMatch(appSource, /function init3DMyceliumVisualizer/);
  assert.doesNotMatch(appSource, /function bindViewModeToggles/);
  assert.match(appSource, /node-hover-popover/);
  assert.match(appSource, /bindHoverPopover/);
  assert.match(appSource, /let currentLodLevel = 0/);
});

test("V5.0 styles still define compact nodes and hover popover", () => {
  assert.match(stylesSource, /\.node-button--compact/);
  assert.match(stylesSource, /#node-hover-popover/);
});

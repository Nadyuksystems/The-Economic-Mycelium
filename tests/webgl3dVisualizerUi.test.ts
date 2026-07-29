import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");
const stylesSource = readFileSync(new URL("../src/styles.css", import.meta.url), "utf8");

test("V5.0 app.js contains 2D/3D Spatial View toggles, hover popover, and 3D WebGL renderer", () => {
  assert.match(appSource, /view-mode-2d-btn/);
  assert.match(appSource, /view-mode-3d-btn/);
  assert.match(appSource, /sector-watermark/);
  assert.match(appSource, /node-hover-popover/);
  assert.match(appSource, /mycelium-3d-canvas/);
  assert.match(appSource, /init3DMyceliumVisualizer/);
  assert.match(appSource, /bindHoverPopover/);
});

test("V5.0 styles.css contains 3D visualizer, faint watermark, and hover popover styles", () => {
  assert.match(stylesSource, /\.map-view-toggle/);
  assert.match(stylesSource, /\.view-toggle-btn/);
  assert.match(stylesSource, /\.sector-watermark/);
  assert.match(stylesSource, /#node-hover-popover/);
  assert.match(stylesSource, /#mycelium-3d-canvas/);
});

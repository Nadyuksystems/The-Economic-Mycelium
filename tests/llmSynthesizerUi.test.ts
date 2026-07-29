import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/app.js", import.meta.url), "utf8");

test("V3.2 app.js contains LLM News Synthesizer subtab and functions", () => {
  assert.match(appSource, /LLM News Synthesizer/);
  assert.match(appSource, /renderLlmSynthesizerControl/);
  assert.match(appSource, /renderLlmSynthesizerResultPanel/);
  assert.match(appSource, /synthesizeNewsLocal/);
  assert.match(appSource, /runNewsSynthesis/);
});

test("V3.2 app.js supports prompt strategies and shock matrix application", () => {
  assert.match(appSource, /news-prompt-strategy/);
  assert.match(appSource, /fomc_statement/);
  assert.match(appSource, /earnings_call/);
  assert.match(appSource, /geopolitical_news/);
  assert.match(appSource, /supply_chain_report/);
  assert.match(appSource, /apply-synthesized-shocks/);
});

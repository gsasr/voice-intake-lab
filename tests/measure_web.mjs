import { readFileSync } from "node:fs";
import { performance } from "node:perf_hooks";
import { inspect } from "../web/session.mjs";

const samples = JSON.parse(readFileSync(new URL("../demo/cenarios.json", import.meta.url), "utf8"));
const drafts = samples.map(sample => JSON.stringify(sample.draft));
const timings = [];
for (let iteration = 0; iteration < 1100; iteration += 1) {
  for (const draft of drafts) {
    const start = performance.now();
    inspect(draft);
    const elapsed = performance.now() - start;
    if (iteration >= 100) timings.push(elapsed);
  }
}
timings.sort((first, second) => first - second);
const p95 = timings[Math.ceil(timings.length * 0.95) - 1];
console.log(JSON.stringify({ node: process.version, samples: timings.length, p95_ms: Number(p95.toFixed(4)) }));

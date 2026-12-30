"use strict";

const iterations = 100_000_000;
const warmups = 3;
const samples = 15;

function runKernel(n) {
  let state = 1;
  for (let i = 0; i < n; i++) {
    state = (state * 1664525 + 1013904223) % 2147483647;
  }
  return state;
}

let sink = 0;
for (let w = 0; w < warmups; w++) {
  sink = runKernel(iterations);
}

let checksum = 0;
for (let s = 0; s < samples; s++) {
  const t0 = process.hrtime.bigint();
  checksum = runKernel(iterations);
  const t1 = process.hrtime.bigint();
  sink = checksum;
  process.stdout.write(`SAMPLE_NS ${t1 - t0}\n`);
}

if (sink === -1) {
  process.stdout.write("unreachable\n");
}
process.stdout.write(String(checksum) + "\n");

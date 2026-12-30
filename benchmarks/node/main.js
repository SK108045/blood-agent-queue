"use strict";

const iterations = 100_000_000;
let state = 1;

for (let i = 0; i < iterations; i++) {
  state = (state * 1664525 + 1013904223) % 2147483647;
}

process.stdout.write(String(state) + "\n");

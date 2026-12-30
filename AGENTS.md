# Agent instructions

This repository is a small Blood language experiment.

- Read the official Blood agent skill: https://github.com/anomalyco/blood/blob/dev/skills/blood/SKILL.md
- The compiler is pinned to 0.0.28 in package.blood.
- Keep the project dependency-free unless a package is clearly justified.
- Preserve deterministic scheduling: priority descending, then sequence ascending.
- Keep retry backoff capped at 60 seconds.
- Before proposing a change, run:
  - blood check
  - blood test
  - blood lint
  - blood build --dev agent_queue.main -o ./dist/agent-queue
- Do not describe this in-memory planner as a distributed or production-ready queue.

# Agent Queue

A small, dependency-free agent task scheduler written in **Blood**.

This is a language experiment, not a production queue. It demonstrates features that are interesting for agent systems: deterministic priority selection, stable FIFO tie-breaking, bounded retry backoff, compile-time checks, tests, and structured concurrency.

## What it does

- Selects the next task by highest priority, excluding tasks that have exhausted their retry budget.
- Breaks equal-priority ties by enqueue sequence (oldest first).
- Calculates exponential retry delays, capped at 60 seconds.
- Exposes a retry-budget check.
- Includes a structured-concurrency race test using Blood's deterministic task provider.

The queue is deliberately an in-memory scheduling core. It does not claim to be a distributed queue, persist jobs, call an LLM, or manage real worker processes.

## Requirements

- Blood **0.0.28** (pinned in package.blood).
- A supported Linux x86-64 or macOS Apple Silicon environment for the upstream setup action. See the [Blood website](https://blood-lang.org/) for other platforms.

## Run it

Install Blood using the [official instructions](https://blood-lang.org/), then:

~~~sh
blood --version
blood check
blood test
blood run src/main.blood
~~~

Build a native executable:

~~~sh
blood build --dev agent_queue.main -o ./dist/agent-queue
./dist/agent-queue
~~~

## Example output

~~~text
AGENT QUEUE / dispatch preview
Tasks ready: 3
Next assignment: task #702 (priority 10, sequence 1)
Retry delay after attempt 3: 8s
~~~

## Why Blood?

The project is intentionally small so you can inspect the language rather than a framework:

- **Ownership without a garbage collector:** the task record is a value type.
- **Fast feedback workflow:** CI runs blood check, blood test, and blood lint.
- **Structured concurrency:** a test races two deterministic tasks and checks that the faster one wins.
- **Pinned compiler:** GitHub Actions installs the exact compiler version declared by the package.

## CI

Every push and pull request runs the Blood compiler checks, tests, lint, and a native build. The workflow is in .github/workflows/ci.yml.

## Important caveat

Blood is early pre-alpha and its ownership checker has known gaps. Do not use this sample, or Blood's unaudited cryptography/TLS packages, as a reason to put experimental code into production systems. See the [upstream warning](https://github.com/anomalyco/blood#warning).

## License

MIT.

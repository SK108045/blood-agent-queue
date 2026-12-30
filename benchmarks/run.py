#!/usr/bin/env python3
"""Build and benchmark identical integer kernels, then write the Pages data file."""

from __future__ import annotations

import json
import os
import platform
import random
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "language-speed-lab"
OUT = ROOT / "site" / "results" / "latest.json"
ITERATIONS = 100_000_000
SAMPLES = 5
WARMUPS = 1
MODULUS = 2_147_483_647
MULTIPLIER = 1_664_525
INCREMENT = 1_013_904_223


def run(command: list[str], *, capture: bool = True) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(command), flush=True)
    return subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=capture,
        check=True,
        timeout=180,
    )


def version(command: list[str]) -> str:
    result = subprocess.run(
        command, cwd=ROOT, text=True, capture_output=True, check=False, timeout=30
    )
    output = (result.stdout + "\n" + result.stderr).strip()
    return output.splitlines()[0] if output else "version unavailable"


def cpu_name() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def expected_checksum() -> int:
    # Closed form for x[n+1] = a*x[n] + c (mod m), with x[0] = 1.
    a_to_n = pow(MULTIPLIER, ITERATIONS, MODULUS)
    geometric = ((a_to_n - 1) * pow(MULTIPLIER - 1, -1, MODULUS)) % MODULUS
    return (a_to_n + INCREMENT * geometric) % MODULUS


def compile_all() -> list[dict]:
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "java").mkdir(exist_ok=True)

    specs = [
        {
            "id": "c",
            "name": "C",
            "version": version(["gcc", "--version"]),
            "compile": ["gcc", "-O3", "-march=native", "-DNDEBUG",
                        "benchmarks/c/main.c", "-o", str(BUILD / "c")],
            "command": [str(BUILD / "c")],
        },
        {
            "id": "cpp",
            "name": "C++",
            "version": version(["g++", "--version"]),
            "compile": ["g++", "-O3", "-march=native", "-DNDEBUG",
                        "benchmarks/cpp/main.cpp", "-o", str(BUILD / "cpp")],
            "command": [str(BUILD / "cpp")],
        },
        {
            "id": "rust",
            "name": "Rust",
            "version": version(["rustc", "--version"]),
            "compile": ["rustc", "-C", "opt-level=3", "-C", "target-cpu=native",
                        "benchmarks/rust/main.rs", "-o", str(BUILD / "rust")],
            "command": [str(BUILD / "rust")],
        },
        {
            "id": "zig",
            "name": "Zig",
            "version": version(["zig", "version"]),
            "compile": ["zig", "build-exe", "benchmarks/zig/main.zig",
                        "-O", "ReleaseFast", "-mcpu=native",
                        "-femit-bin=" + str(BUILD / "zig")],
            "command": [str(BUILD / "zig")],
        },
        {
            "id": "go",
            "name": "Go",
            "version": version(["go", "version"]),
            "compile": ["go", "build", "-trimpath", "-o", str(BUILD / "go"),
                        "benchmarks/go/main.go"],
            "command": [str(BUILD / "go")],
        },
        {
            "id": "java",
            "name": "Java",
            "version": version(["java", "-version"]),
            "compile": ["javac", "-d", str(BUILD / "java"),
                        "benchmarks/java/Main.java"],
            "command": ["java", "-Xms64m", "-Xmx64m", "-cp",
                        str(BUILD / "java"), "Main"],
        },
        {
            "id": "node",
            "name": "JavaScript (Node)",
            "version": version(["node", "--version"]),
            "compile": None,
            "command": ["node", "benchmarks/node/main.js"],
        },
        {
            "id": "blood",
            "name": "Blood",
            "version": version(["blood", "--version"]),
            "compile": ["blood", "build", "--release", "blood_bench.main",
                        "-o", str(BUILD / "blood")],
            "command": [str(BUILD / "blood")],
        },
    ]

    for spec in specs:
        if spec["compile"]:
            start = time.perf_counter_ns()
            run(spec["compile"], capture=False)
            spec["compile_ms"] = (time.perf_counter_ns() - start) / 1_000_000
        else:
            spec["compile_ms"] = None
        print(f"Built {spec['name']} ({spec['version']})", flush=True)

    return specs


def read_checksum(command: list[str]) -> tuple[int, int]:
    start = time.perf_counter_ns()
    result = run(command)
    elapsed = time.perf_counter_ns() - start
    combined = result.stdout + "\n" + result.stderr
    matches = re.findall(r"(?m)^\s*(\d+)\s*$", combined)
    if not matches:
        raise RuntimeError(
            f"{command[0]} did not print a numeric checksum. Output:\n{combined}"
        )
    return int(matches[-1]), elapsed


def main() -> None:
    expected = expected_checksum()
    specs = compile_all()

    # One discarded warm-up per runtime; measured rounds are shuffled to reduce
    # systematic ordering and thermal bias.
    for spec in specs:
        checksum, _ = read_checksum(spec["command"])
        if checksum != expected:
            raise RuntimeError(
                f"{spec['name']} checksum mismatch: got {checksum}, expected {expected}"
            )

    measured: dict[str, list[int]] = {spec["id"]: [] for spec in specs}
    for sample in range(SAMPLES):
        order = specs[:]
        random.Random(20261230 + sample).shuffle(order)
        for spec in order:
            checksum, elapsed = read_checksum(spec["command"])
            if checksum != expected:
                raise RuntimeError(
                    f"{spec['name']} checksum mismatch on sample {sample + 1}"
                )
            measured[spec["id"]].append(elapsed)

    rows = []
    for spec in specs:
        times = measured[spec["id"]]
        median_ns = int(statistics.median(times))
        rows.append({
            "id": spec["id"],
            "name": spec["name"],
            "version": spec["version"],
            "compile_ms": round(spec["compile_ms"], 2)
                if spec["compile_ms"] is not None else None,
            "sample_ms": [round(t / 1_000_000, 3) for t in times],
            "median_ms": round(median_ns / 1_000_000, 3),
            "median_ns": median_ns,
            "operations_per_second": round(ITERATIONS * 1_000_000_000 / median_ns, 2),
        })

    rows.sort(key=lambda row: row["median_ns"])
    fastest = rows[0]["operations_per_second"]
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank
        row["speed_index"] = round(row["operations_per_second"] / fastest * 100, 2)

    run_id = os.getenv("GITHUB_RUN_ID")
    run_url = None
    if run_id and os.getenv("GITHUB_SERVER_URL") and os.getenv("GITHUB_REPOSITORY"):
        run_url = (
            os.getenv("GITHUB_SERVER_URL") + "/" +
            os.getenv("GITHUB_REPOSITORY") + "/actions/runs/" + run_id
        )

    result = {
        "status": "complete",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "commit": os.getenv("GITHUB_SHA", "local"),
        "run_number": os.getenv("GITHUB_RUN_NUMBER"),
        "run_url": run_url,
        "workload": {
            "id": "integer-recurrence-v1",
            "name": "Integer recurrence",
            "iterations": ITERATIONS,
            "description": (
                "100 million dependent 64-bit integer updates using the same "
                "multiply-add-modulo recurrence in every language."
            ),
            "checksum": expected,
        },
        "method": {
            "samples": SAMPLES,
            "warmups": WARMUPS,
            "timing": "External wall-clock time per process invocation; process startup is included.",
            "optimization": (
                "Optimized/native builds where supported: GCC/G++ -O3, Rust -O3, "
                "Zig ReleaseFast, Blood --release; Go compiler defaults; Java and "
                "Node use their normal runtimes/JITs."
            ),
            "caveat": (
                "This is one single-threaded arithmetic microbenchmark, not a universal "
                "ranking of programming languages. Startup costs and the shared runner "
                "affect results. Use the same workload and hardware when comparing runs."
            ),
        },
        "system": {
            "os": platform.platform(),
            "machine": platform.machine(),
            "cpu": cpu_name(),
            "logical_cpus": os.cpu_count(),
            "python": platform.python_version(),
        },
        "languages": rows,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("\nRESULTS")
    for row in rows:
        print(
            f"{row['rank']:>2}. {row['name']:<18} "
            f"{row['median_ms']:>9.3f} ms  "
            f"{row['operations_per_second'] / 1_000_000:>8.2f} M ops/s"
        )
    print(f"\nWrote {OUT}")
    print("\\nBENCHMARK_JSON_BEGIN")
    print(json.dumps(result, indent=2))
    print("BENCHMARK_JSON_END")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"BENCHMARK FAILED: {exc}", file=sys.stderr)
        raise

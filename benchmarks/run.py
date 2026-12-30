#!/usr/bin/env python3
"""Build and benchmark identical integer kernels with steady-state timing."""

from __future__ import annotations

import json
import math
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
SAMPLES = 15
WARMUPS = 3
EXTERNAL_SAMPLES = 10
EXTERNAL_WARMUPS = 2
MODULUS = 2_147_483_647
MULTIPLIER = 1_664_525
INCREMENT = 1_013_904_223
SAMPLE_RE = re.compile(r"(?m)^SAMPLE_NS\s+(\d+)\s*$")


def run(command: list[str], *, capture: bool = True) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(command), flush=True)
    return subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=capture,
        check=True,
        timeout=300,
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
    a_to_n = pow(MULTIPLIER, ITERATIONS, MODULUS)
    geometric = ((a_to_n - 1) * pow(MULTIPLIER - 1, -1, MODULUS)) % MODULUS
    return (a_to_n + INCREMENT * geometric) % MODULUS


def percentile(sorted_values: list[int], p: float) -> int:
    if not sorted_values:
        return 0
    idx = (len(sorted_values) - 1) * p
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_values[lo]
    return int(round(sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (idx - lo)))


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
            "in_process_timing": True,
        },
        {
            "id": "cpp",
            "name": "C++",
            "version": version(["g++", "--version"]),
            "compile": ["g++", "-O3", "-march=native", "-DNDEBUG",
                        "benchmarks/cpp/main.cpp", "-o", str(BUILD / "cpp")],
            "command": [str(BUILD / "cpp")],
            "in_process_timing": True,
        },
        {
            "id": "rust",
            "name": "Rust",
            "version": version(["rustc", "--version"]),
            "compile": ["rustc", "-C", "opt-level=3", "-C", "target-cpu=native",
                        "benchmarks/rust/main.rs", "-o", str(BUILD / "rust")],
            "command": [str(BUILD / "rust")],
            "in_process_timing": True,
        },
        {
            "id": "zig",
            "name": "Zig",
            "version": version(["zig", "version"]),
            "compile": ["zig", "build-exe", "benchmarks/zig/main.zig",
                        "-O", "ReleaseFast", "-mcpu=native",
                        "-femit-bin=" + str(BUILD / "zig")],
            "command": [str(BUILD / "zig")],
            "in_process_timing": True,
        },
        {
            "id": "go",
            "name": "Go",
            "version": version(["go", "version"]),
            "compile": ["go", "build", "-trimpath", "-o", str(BUILD / "go"),
                        "benchmarks/go/main.go"],
            "command": [str(BUILD / "go")],
            "in_process_timing": True,
        },
        {
            "id": "java",
            "name": "Java",
            "version": version(["java", "-version"]),
            "compile": ["javac", "-d", str(BUILD / "java"),
                        "benchmarks/java/Main.java"],
            "command": ["java", "-Xms64m", "-Xmx64m", "-cp",
                        str(BUILD / "java"), "Main"],
            "in_process_timing": True,
        },
        {
            "id": "node",
            "name": "JavaScript (Node)",
            "version": version(["node", "--version"]),
            "compile": None,
            "command": ["node", "benchmarks/node/main.js"],
            "in_process_timing": True,
        },
        {
            "id": "blood",
            "name": "Blood",
            "version": version(["blood", "--version"]),
            "compile": ["blood", "build", "--release", "blood_bench.main",
                        "-o", str(BUILD / "blood")],
            "command": [str(BUILD / "blood")],
            "in_process_timing": False,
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


def measure_spec(spec: dict, expected: int) -> tuple[list[int], int | None, str]:
    """Return (kernel_samples_ns, wall_total_ms_or_none, timing_mode)."""
    if spec["in_process_timing"]:
        start = time.perf_counter_ns()
        result = run(spec["command"])
        wall_ns = time.perf_counter_ns() - start
        combined = result.stdout + "\n" + result.stderr
        samples = [int(v) for v in SAMPLE_RE.findall(combined)]
        matches = re.findall(r"(?m)^\s*(\d+)\s*$", combined)
        if not matches:
            raise RuntimeError(
                f"{spec['name']} did not print a numeric checksum. Output:\n{combined}"
            )
        checksum = int(matches[-1])
        if checksum != expected:
            raise RuntimeError(
                f"{spec['name']} checksum mismatch: got {checksum}, expected {expected}"
            )
        if len(samples) != SAMPLES:
            raise RuntimeError(
                f"{spec['name']} emitted {len(samples)} SAMPLE_NS lines, expected {SAMPLES}"
            )
        return samples, wall_ns, "in-process monotonic clock (steady state)"

    # Fallback for runtimes without verified in-process monotonic clock harness.
    for _ in range(EXTERNAL_WARMUPS):
        result = run(spec["command"])
        combined = result.stdout + "\n" + result.stderr
        matches = re.findall(r"(?m)^\s*(\d+)\s*$", combined)
        if not matches or int(matches[-1]) != expected:
            raise RuntimeError(f"{spec['name']} checksum mismatch during warmup")

    samples: list[int] = []
    for sample in range(EXTERNAL_SAMPLES):
        start = time.perf_counter_ns()
        result = run(spec["command"])
        elapsed = time.perf_counter_ns() - start
        combined = result.stdout + "\n" + result.stderr
        matches = re.findall(r"(?m)^\s*(\d+)\s*$", combined)
        if not matches or int(matches[-1]) != expected:
            raise RuntimeError(f"{spec['name']} checksum mismatch on sample {sample + 1}")
        samples.append(elapsed)
    return samples, int(statistics.median(samples)), "external wall-clock (includes process startup)"


def main() -> None:
    expected = expected_checksum()
    specs = compile_all()

    # Shuffle order across languages so thermal/background drift doesn't favor one runtime.
    order = specs[:]
    random.Random(20261230).shuffle(order)

    results_by_id: dict[str, dict] = {}
    for spec in order:
        samples, wall_ns, timing_mode = measure_spec(spec, expected)
        sorted_samples = sorted(samples)
        median_ns = int(statistics.median(sorted_samples))
        mean_ns = statistics.mean(sorted_samples)
        stdev_ns = statistics.stdev(sorted_samples) if len(sorted_samples) > 1 else 0.0
        cv_pct = (stdev_ns / mean_ns * 100.0) if mean_ns else 0.0
        p95_ns = percentile(sorted_samples, 0.95)
        results_by_id[spec["id"]] = {
            "id": spec["id"],
            "name": spec["name"],
            "version": spec["version"],
            "timing_mode": timing_mode,
            "compile_ms": round(spec["compile_ms"], 2)
                if spec["compile_ms"] is not None else None,
            "sample_ms": [round(t / 1_000_000, 3) for t in samples],
            "min_ms": round(sorted_samples[0] / 1_000_000, 3),
            "median_ms": round(median_ns / 1_000_000, 3),
            "mean_ms": round(mean_ns / 1_000_000, 3),
            "p95_ms": round(p95_ns / 1_000_000, 3),
            "stdev_ms": round(stdev_ns / 1_000_000, 3),
            "cv_pct": round(cv_pct, 2),
            "median_ns": median_ns,
            "wall_total_ms": round(wall_ns / 1_000_000, 3) if wall_ns is not None else None,
            "operations_per_second": round(ITERATIONS * 1_000_000_000 / median_ns, 2),
        }

    rows = list(results_by_id.values())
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
            "id": "integer-recurrence-v2",
            "name": "Integer recurrence (steady-state)",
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
            "timing": (
                "In-process monotonic clock around the kernel loop after warmups "
                "(no process startup overhead); Blood falls back to external wall-clock "
                "until its monotonic clock API is wired in."
            ),
            "optimization": (
                "Optimized/native builds where supported: GCC/G++ -O3 -march=native, "
                "Rust -C opt-level=3 -C target-cpu=native, Zig ReleaseFast -mcpu=native, "
                "Blood --release; Go compiler defaults; Java and Node use their normal JITs."
            ),
            "caveat": (
                "Single-threaded serial loop-carried dependency microbenchmark "
                "(mostly sensitive to % 2147483647 lowering latency), not a universal "
                "ranking of programming languages or real queue throughput."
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
            f"(min {row['min_ms']:.3f}, p95 {row['p95_ms']:.3f}, cv {row['cv_pct']:.2f}%)  "
            f"{row['operations_per_second'] / 1_000_000:>8.2f} M ops/s  "
            f"[{row['timing_mode']}]"
        )
    print(f"\nWrote {OUT}")
    print("\nBENCHMARK_JSON_BEGIN")
    print(json.dumps(result, indent=2))
    print("BENCHMARK_JSON_END")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"BENCHMARK FAILED: {exc}", file=sys.stderr)
        raise

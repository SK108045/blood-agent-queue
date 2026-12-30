use std::hint::black_box;
use std::time::Instant;

const ITERATIONS: u64 = 100_000_000;
const WARMUPS: usize = 3;
const SAMPLES: usize = 15;

fn run_kernel(iterations: u64) -> u64 {
    let mut state: u64 = 1;
    for _ in 0..iterations {
        state = (state * 1_664_525 + 1_013_904_223) % 2_147_483_647;
    }
    state
}

fn main() {
    for _ in 0..WARMUPS {
        black_box(run_kernel(black_box(ITERATIONS)));
    }

    let mut checksum = 0u64;
    for _ in 0..SAMPLES {
        let t0 = Instant::now();
        checksum = run_kernel(black_box(ITERATIONS));
        let elapsed = t0.elapsed().as_nanos();
        black_box(checksum);
        println!("SAMPLE_NS {elapsed}");
    }

    println!("{checksum}");
}

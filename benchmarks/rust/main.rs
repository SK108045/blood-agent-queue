const ITERATIONS: u64 = 100_000_000;

fn main() {
    let mut state: u64 = 1;

    for _ in 0..ITERATIONS {
        state = (state * 1_664_525 + 1_013_904_223) % 2_147_483_647;
    }

    println!("{state}");
}

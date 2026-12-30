#include <chrono>
#include <cstdint>
#include <iostream>

static std::uint64_t run_kernel(std::uint64_t iterations) {
    std::uint64_t state = 1;
    for (std::uint64_t i = 0; i < iterations; ++i) {
        state = (state * 1664525ULL + 1013904223ULL) % 2147483647ULL;
    }
    return state;
}

int main() {
    constexpr std::uint64_t iterations = 100000000ULL;
    constexpr int warmups = 3;
    constexpr int samples = 15;
    volatile std::uint64_t sink = 0;

    for (int w = 0; w < warmups; ++w) {
        sink = run_kernel(iterations);
    }

    std::uint64_t checksum = 0;
    for (int s = 0; s < samples; ++s) {
        auto t0 = std::chrono::steady_clock::now();
        checksum = run_kernel(iterations);
        auto t1 = std::chrono::steady_clock::now();
        sink = checksum;
        auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
        std::cout << "SAMPLE_NS " << ns << '\n';
    }

    (void)sink;
    std::cout << checksum << '\n';
    return 0;
}

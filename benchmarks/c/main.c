#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <time.h>

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static uint64_t run_kernel(uint64_t iterations) {
    uint64_t state = 1;
    for (uint64_t i = 0; i < iterations; ++i) {
        state = (state * 1664525ULL + 1013904223ULL) % 2147483647ULL;
    }
    return state;
}

int main(void) {
    const uint64_t iterations = 100000000ULL;
    const int warmups = 3;
    const int samples = 15;
    volatile uint64_t sink = 0;

    for (int w = 0; w < warmups; ++w) {
        sink = run_kernel(iterations);
    }

    uint64_t checksum = 0;
    for (int s = 0; s < samples; ++s) {
        uint64_t t0 = now_ns();
        checksum = run_kernel(iterations);
        uint64_t t1 = now_ns();
        sink = checksum;
        printf("SAMPLE_NS %llu\n", (unsigned long long)(t1 - t0));
    }

    (void)sink;
    printf("%llu\n", (unsigned long long)checksum);
    return 0;
}

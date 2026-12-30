#include <stdint.h>
#include <stdio.h>

int main(void) {
    const uint64_t iterations = 100000000ULL;
    uint64_t state = 1;

    for (uint64_t i = 0; i < iterations; ++i) {
        state = (state * 1664525ULL + 1013904223ULL) % 2147483647ULL;
    }

    printf("%llu\n", (unsigned long long)state);
    return 0;
}

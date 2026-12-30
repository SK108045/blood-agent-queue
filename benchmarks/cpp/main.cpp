#include <cstdint>
#include <iostream>

int main() {
    constexpr std::uint64_t iterations = 100000000ULL;
    std::uint64_t state = 1;

    for (std::uint64_t i = 0; i < iterations; ++i) {
        state = (state * 1664525ULL + 1013904223ULL) % 2147483647ULL;
    }

    std::cout << state << '\n';
    return 0;
}

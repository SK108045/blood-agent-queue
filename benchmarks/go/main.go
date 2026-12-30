package main

import "fmt"

func main() {
    const iterations uint64 = 100_000_000
    var state uint64 = 1

    for i := uint64(0); i < iterations; i++ {
        state = (state*1664525 + 1013904223) % 2147483647
    }

    fmt.Println(state)
}

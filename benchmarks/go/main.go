package main

import (
	"fmt"
	"time"
)

var sink uint64

func runKernel(iterations uint64) uint64 {
	var state uint64 = 1
	for i := uint64(0); i < iterations; i++ {
		state = (state*1664525 + 1013904223) % 2147483647
	}
	return state
}

func main() {
	const iterations uint64 = 100_000_000
	const warmups = 3
	const samples = 15

	for w := 0; w < warmups; w++ {
		sink = runKernel(iterations)
	}

	var checksum uint64
	for s := 0; s < samples; s++ {
		t0 := time.Now()
		checksum = runKernel(iterations)
		elapsed := time.Since(t0).Nanoseconds()
		sink = checksum
		fmt.Printf("SAMPLE_NS %d\n", elapsed)
	}

	fmt.Println(checksum)
}

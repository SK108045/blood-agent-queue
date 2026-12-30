const std = @import("std");

fn runKernel(iterations: u64) u64 {
    var state: u64 = 1;
    for (0..iterations) |_| {
        state = @rem(state * 1664525 + 1013904223, 2147483647);
    }
    return state;
}

pub fn main() !void {
    const iterations: u64 = 100_000_000;
    const warmups: usize = 3;
    const samples: usize = 15;
    const stdout = std.io.getStdOut().writer();

    for (0..warmups) |_| {
        std.mem.doNotOptimizeAway(runKernel(iterations));
    }

    var checksum: u64 = 0;
    for (0..samples) |_| {
        var timer = try std.time.Timer.start();
        checksum = runKernel(iterations);
        const elapsed = timer.read();
        std.mem.doNotOptimizeAway(checksum);
        try stdout.print("SAMPLE_NS {d}\n", .{elapsed});
    }

    try stdout.print("{d}\n", .{checksum});
}

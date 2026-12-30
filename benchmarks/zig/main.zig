const std = @import("std");

fn runKernel(iterations: u64) u64 {
    var state: u64 = 1;
    for (0..iterations) |_| {
        state = @rem(state * 1664525 + 1013904223, 2147483647);
    }
    return state;
}

pub fn main(init: std.process.Init) !void {
    const iterations: u64 = 100_000_000;
    const warmups: usize = 3;
    const samples: usize = 15;
    var buffer: [1024]u8 = undefined;
    var out = std.Io.File.Writer.init(.stdout(), init.io, &buffer);
    const stdout = &out.interface;

    for (0..warmups) |_| {
        std.mem.doNotOptimizeAway(runKernel(iterations));
    }

    var checksum: u64 = 0;
    for (0..samples) |_| {
        const t0 = std.Io.Clock.now(.awake, init.io).toNanoseconds();
        checksum = runKernel(iterations);
        const t1 = std.Io.Clock.now(.awake, init.io).toNanoseconds();
        std.mem.doNotOptimizeAway(checksum);
        try stdout.print("SAMPLE_NS {d}\n", .{t1 - t0});
    }

    try stdout.print("{d}\n", .{checksum});
    try stdout.flush();
}

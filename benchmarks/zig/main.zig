const std = @import("std");

pub fn main() void {
    const iterations: u64 = 100_000_000;
    var state: u64 = 1;

    for (0..iterations) |_| {
        state = @rem(state * 1664525 + 1013904223, 2147483647);
    }

    std.debug.print("{d}\n", .{state});
}

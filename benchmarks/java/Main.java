public final class Main {
    private static volatile long sink;

    private static long runKernel(long iterations) {
        long state = 1L;
        for (long i = 0; i < iterations; i++) {
            state = (state * 1_664_525L + 1_013_904_223L) % 2_147_483_647L;
        }
        return state;
    }

    public static void main(String[] args) {
        final long iterations = 100_000_000L;
        final int warmups = 3;
        final int samples = 15;

        for (int w = 0; w < warmups; w++) {
            sink = runKernel(iterations);
        }

        long checksum = 0L;
        for (int s = 0; s < samples; s++) {
            long t0 = System.nanoTime();
            checksum = runKernel(iterations);
            long t1 = System.nanoTime();
            sink = checksum;
            System.out.println("SAMPLE_NS " + (t1 - t0));
        }

        System.out.println(checksum);
    }
}

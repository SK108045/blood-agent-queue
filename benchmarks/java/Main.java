public final class Main {
    public static void main(String[] args) {
        final long iterations = 100_000_000L;
        long state = 1L;

        for (long i = 0; i < iterations; i++) {
            state = (state * 1_664_525L + 1_013_904_223L) % 2_147_483_647L;
        }

        System.out.println(state);
    }
}

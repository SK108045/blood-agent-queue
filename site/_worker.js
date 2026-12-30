const RESULTS_URL = "https://raw.githubusercontent.com/SK108045/blood-agent-queue/main/site/results/latest.json";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // Resolve the benchmark JSON from the GitHub branch on every request.
    // The page can therefore show the newest successful Actions run without
    // needing another Pages deployment whenever the JSON file changes.
    if (url.pathname === "/results/latest.json") {
      const upstreamUrl = new URL(RESULTS_URL);
      upstreamUrl.searchParams.set("cache_bust", Date.now().toString());

      try {
        const upstream = await fetch(upstreamUrl.toString(), {
          headers: { accept: "application/json" },
          cf: { cacheTtl: 0 }
        });

        const headers = new Headers(upstream.headers);
        headers.set("content-type", "application/json; charset=utf-8");
        headers.set("cache-control", "no-store, no-cache, must-revalidate, max-age=0");
        headers.set("cdn-cache-control", "no-store");
        headers.set("expires", "0");

        return new Response(upstream.body, {
          status: upstream.status,
          headers
        });
      } catch {
        return Response.json(
          { status: "error", message: "Could not retrieve the latest benchmark results." },
          {
            status: 502,
            headers: { "cache-control": "no-store" }
          }
        );
      }
    }

    return env.ASSETS.fetch(request);
  }
};

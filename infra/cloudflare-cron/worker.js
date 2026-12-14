// ti-x-cloud-cron: Cloudflare Worker cron trigger that dispatches the
// x-cloud-collector GitHub Actions workflow every 15 minutes (offset :04/:19/:34/:49
// so it never collides with GitHub's own */15 schedule boundary).
// Secret: GH_PAT must be set via `wrangler secret put GH_PAT` (never commit it).

export default {
  async scheduled(event, env, ctx) {
    const resp = await fetch(
      "https://api.github.com/repos/BharatOk/tweet-intelligence/actions/workflows/x-cloud-collector.yml/dispatches",
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${env.GH_PAT}`,
          Accept: "application/vnd.github+json",
          "X-GitHub-Api-Version": "2022-11-28",
          "User-Agent": "ti-x-cloud-cron-worker",
        },
        body: JSON.stringify({ ref: "master" }),
      }
    );
    console.log({ cron: event.cron, status: resp.status, ok: resp.ok });
    if (!resp.ok) {
      throw new Error(`workflow dispatch failed: HTTP ${resp.status}`);
    }
  },

  async fetch(request, env, ctx) {
    // Health only — never triggers a dispatch, never exposes secrets.
    return new Response(
      JSON.stringify({
        service: "ti-x-cloud-cron",
        schedule: "4,19,34,49 * * * *",
        status: "ok",
      }),
      { headers: { "content-type": "application/json" } }
    );
  },
};

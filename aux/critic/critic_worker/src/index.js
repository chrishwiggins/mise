// Temporary Worker used only through `wrangler dev --remote` by
// src/critic.py. It forwards one inference call to Workers AI.
export default {
  async fetch(request, env) {
    if (request.method !== "POST") return new Response("POST only", { status: 405 });
    const body = await request.json();
    const { model, ...inputs } = body;
    try {
      const out = await env.AI.run(model, inputs);
      return new Response(JSON.stringify(out), {
        headers: { "content-type": "application/json" },
      });
    } catch (e) {
      return new Response(JSON.stringify({ error: String(e) }), {
        status: 502,
        headers: { "content-type": "application/json" },
      });
    }
  },
};

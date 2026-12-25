// Timestamp: 2026-12-26 | Version: G1.9 | Author & Credits: https://www.alawise.es/1-s
import vinext from "vinext/server/fetch-handler";
import { env } from "cloudflare:workers";
import { canal } from "./avatar.mjs";
import { gestionar } from "./guild.mjs";
import { rutas, plantilla } from "./shell.mjs";

// Public pages never embed a member, a secret, or a preloaded user list.
// Direct navigation works whether or not the asset layer serves directory indexes.
export default {
  async fetch(req: Request, entorno: Env, ctx: ExecutionContext) {
    const ruta = new URL(req.url).pathname;
    if (ruta === "/api/avatar" || ruta === "/api/avatar/") return canal(req, env);
    if (ruta === "/api/guild" || ruta === "/api/guild/") return gestionar(req, env);
    if (rutas.includes(ruta.replace(/\/index\.html$/, "/").replace(/\/$/, ""))) {
      return new Response(req.method === "HEAD" ? null : plantilla, {
        headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-cache" }
      });
    }
    return vinext.fetch(req, entorno, ctx);
  }
};

// Função "parear": o celular logado aprova o código que a TV mostrou; a TV recebe um acesso de uso único.
import { createClient } from "jsr:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (o: unknown, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { ...cors, "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  try {
    let chave = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";
    if (!chave) { try { chave = Object.values(JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS") || "{}"))[0] as string; } catch { /* */ } }
    const admin = createClient(Deno.env.get("SUPABASE_URL")!, chave, { auth: { persistSession: false } });
    const jwt = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
    const { data: { user }, error } = await admin.auth.getUser(jwt);
    if (error || !user?.email) return json({ erro: "Entre na sua conta primeiro." }, 401);
    const { codigo } = await req.json();
    const c = String(codigo || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
    const desde = new Date(Date.now() - 15 * 60e3).toISOString();
    const { data: row } = await admin.from("pareamentos").select("codigo").eq("codigo", c).is("token_hash", null)
      .gt("criado", desde).maybeSingle();
    if (!row) return json({ erro: "Código não encontrado ou vencido. Peça um novo na TV." }, 404);
    const { data: link, error: e2 } = await admin.auth.admin.generateLink({ type: "magiclink", email: user.email });
    if (e2 || !link?.properties?.hashed_token) return json({ erro: e2?.message || "falhou" }, 500);
    await admin.from("pareamentos").update({ token_hash: link.properties.hashed_token }).eq("codigo", c);
    return json({ ok: true });
  } catch (e) {
    return json({ erro: String(e) }, 500);
  }
});

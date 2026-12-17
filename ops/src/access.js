// Cloudflare Access가 붙여 주는 로그인 증명(JWT)을 직접 한 번 더 검증한다.
// Access 설정이 빠지거나 풀려도 이 검증을 통과하지 못하면 관리자 화면은 열리지 않는다.

let cache = { at: 0, team: "", keys: [] };

async function getKeys(team, force) {
  if (!force && cache.team === team && Date.now() - cache.at < 3600e3 && cache.keys.length) return cache.keys;
  const res = await fetch(`https://${team}/cdn-cgi/access/certs`);
  if (!res.ok) throw new Error("certs");
  const body = await res.json();
  cache = { at: Date.now(), team, keys: body.keys || [] };
  return cache.keys;
}

function b64url(s) {
  const pad = s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4);
  return Uint8Array.from(atob(pad), (c) => c.charCodeAt(0));
}

export async function verifyAccess(request, env) {
  const team = env.ACCESS_TEAM_DOMAIN;
  const aud = env.ACCESS_AUD;
  if (!team || !aud) return { ok: false, reason: "unconfigured" };

  const token = request.headers.get("Cf-Access-Jwt-Assertion");
  if (!token) return { ok: false, reason: "no-token" };

  try {
    const parts = token.split(".");
    if (parts.length !== 3) return { ok: false, reason: "malformed" };
    const dec = new TextDecoder();
    const header = JSON.parse(dec.decode(b64url(parts[0])));
    if (header.alg !== "RS256" || !header.kid) return { ok: false, reason: "alg" };

    let jwk = (await getKeys(team, false)).find((k) => k.kid === header.kid);
    if (!jwk) jwk = (await getKeys(team, true)).find((k) => k.kid === header.kid);
    if (!jwk) return { ok: false, reason: "kid" };

    const key = await crypto.subtle.importKey(
      "jwk",
      { kty: jwk.kty, n: jwk.n, e: jwk.e, alg: "RS256", ext: true },
      { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
      false,
      ["verify"]
    );
    const good = await crypto.subtle.verify(
      "RSASSA-PKCS1-v1_5",
      key,
      b64url(parts[2]),
      new TextEncoder().encode(parts[0] + "." + parts[1])
    );
    if (!good) return { ok: false, reason: "signature" };

    const claims = JSON.parse(dec.decode(b64url(parts[1])));
    const now = Math.floor(Date.now() / 1000);
    const auds = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
    if (!auds.includes(aud)) return { ok: false, reason: "aud" };
    if (claims.iss !== `https://${team}`) return { ok: false, reason: "iss" };
    if (!(claims.exp > now)) return { ok: false, reason: "expired" };
    if (claims.nbf && claims.nbf > now + 60) return { ok: false, reason: "nbf" };
    if (!claims.email) return { ok: false, reason: "no-identity" };
    return { ok: true, email: claims.email };
  } catch {
    return { ok: false, reason: "error" };
  }
}

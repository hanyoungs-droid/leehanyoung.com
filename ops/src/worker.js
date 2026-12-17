// leehanyoung.com 운영 Worker
//  1) 공개 사이트 앞에서 요청을 그대로 통과시키며 방문 기록(하루 합계)을 남긴다.
//  2) 관리자 주소에서는 Cloudflare Access 로그인을 통과한 요청에만 통계를 보여 준다.
// 기록이 실패해도 사이트 응답에는 영향이 없도록 한다.

import { classify } from "./classify.js";
import { verifyAccess } from "./access.js";
import { adminPage } from "./admin.js";
import { stats } from "./stats.js";

const ASSET = /\.(css|js|mjs|svg|png|jpe?g|webp|gif|ico|woff2?|ttf|map)$/i;
const RETAIN_DAYS = 400;

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    if (isAdmin(url, env)) return admin(request, env, url);

    if (url.pathname === "/_v") return beacon(request, env, ctx, url);

    // 로컬 개발에서는 요청이 http로 들어오므로 실제 사이트(https)로 바꿔 보낸다.
    const upstream = env.LOCAL_DEV === "1" ? new Request(url.href.replace(/^http:/, "https:"), request) : request;
    const response = await fetch(upstream);
    ctx.waitUntil(record(request, env, url, response.status).catch(() => {}));
    return response;
  },
};

// ---------- 날짜 (한국 시간) ----------

export function kstDay(offsetDays = 0) {
  return new Date(Date.now() + 9 * 3600e3 + offsetDays * 86400e3).toISOString().slice(0, 10);
}

// ---------- 방문 기록 ----------

async function record(request, env, url, status) {
  if (request.method !== "GET") return;
  let path;
  if (status === 200 || status === 304) {
    if (ASSET.test(url.pathname)) return;
    path = url.pathname.slice(0, 120);
  } else if (status === 404) {
    path = "(404)";
  } else {
    return;
  }

  const ua = request.headers.get("User-Agent") || "";
  const { kind, bot } = classify(ua);
  const country = (request.cf && request.cf.country) || "XX";
  const day = kstDay();

  const stmts = [
    env.DB.prepare(
      "INSERT INTO hits(day,path,kind,bot,country,n) VALUES(?,?,?,?,?,1) " +
        "ON CONFLICT(day,path,kind,bot,country) DO UPDATE SET n=n+1"
    ).bind(day, path, kind, bot, country),
  ];

  if (path !== "(404)") {
    const salt = await daySalt(env, day);
    const ip = request.headers.get("CF-Connecting-IP") || "";
    const h = await sha256(salt + "|" + ip + "|" + ua);
    stmts.push(env.DB.prepare("INSERT OR IGNORE INTO uniq(day,kind,h) VALUES(?,?,?)").bind(day, kind, h.slice(0, 20)));

    if (kind === "browser") {
      const host = refHost(request.headers.get("Referer"), url.hostname);
      if (host) {
        stmts.push(
          env.DB.prepare(
            "INSERT INTO refs(day,host,n) VALUES(?,?,1) ON CONFLICT(day,host) DO UPDATE SET n=n+1"
          ).bind(day, host)
        );
      }
    }
  }
  await env.DB.batch(stmts);
}

function refHost(ref, self) {
  if (!ref) return "";
  try {
    const h = new URL(ref).hostname.toLowerCase().replace(/^www\./, "");
    if (!h || h === self || h.endsWith("." + self) || !/^[a-z0-9.-]{1,80}$/.test(h)) return "";
    return h;
  } catch {
    return "";
  }
}

let saltCache = { day: "", salt: "" };

// 하루짜리 무작위 값. 날이 바뀌면 이전 값은 지워서 해시를 되돌릴 수 없게 한다.
async function daySalt(env, day) {
  if (saltCache.day === day) return saltCache.salt;
  const key = "salt:" + day;
  let row = await env.DB.prepare("SELECT v FROM meta WHERE k=?").bind(key).first();
  if (!row) {
    const fresh = crypto.randomUUID() + crypto.randomUUID();
    const cutoff = kstDay(-RETAIN_DAYS);
    await env.DB.batch([
      env.DB.prepare("DELETE FROM meta WHERE k LIKE 'salt:%' AND k<>?").bind(key),
      env.DB.prepare("INSERT OR IGNORE INTO meta(k,v) VALUES(?,?)").bind(key, fresh),
      env.DB.prepare("DELETE FROM hits WHERE day<?").bind(cutoff),
      env.DB.prepare("DELETE FROM uniq WHERE day<?").bind(cutoff),
      env.DB.prepare("DELETE FROM refs WHERE day<?").bind(cutoff),
      env.DB.prepare("DELETE FROM dwell WHERE day<?").bind(cutoff),
    ]);
    row = await env.DB.prepare("SELECT v FROM meta WHERE k=?").bind(key).first();
  }
  saltCache = { day, salt: row.v };
  return row.v;
}

async function sha256(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// ---------- 머무른 시간 ----------

async function beacon(request, env, ctx, url) {
  const done = new Response(null, { status: 204, headers: { "Cache-Control": "no-store" } });
  if (request.method !== "POST") return new Response(null, { status: 405 });
  const site = request.headers.get("Sec-Fetch-Site");
  const origin = request.headers.get("Origin");
  if (site ? site !== "same-origin" : origin !== url.origin) return done;
  if (Number(request.headers.get("Content-Length") || 0) > 300) return done;

  let data;
  try {
    const text = await request.text();
    if (text.length > 300) return done;
    data = JSON.parse(text);
  } catch {
    return done;
  }
  const path = data && data.p;
  const secs = Math.round(Number(data && data.t));
  if (typeof path !== "string" || !/^\/[A-Za-z0-9\-_./]{0,119}$/.test(path) || ASSET.test(path)) return done;
  if (!(secs >= 1)) return done;
  const t = Math.min(secs, 1800);
  const day = kstDay();

  // 오늘 실제로 조회된 페이지에 대해서만 받는다 (임의 경로로 표가 부풀지 않게).
  ctx.waitUntil(
    env.DB.prepare(
      "INSERT INTO dwell(day,path,n,secs) SELECT ?1,?2,1,?3 " +
        "WHERE EXISTS (SELECT 1 FROM hits WHERE day=?1 AND path=?2 AND kind='browser') " +
        "ON CONFLICT(day,path) DO UPDATE SET n=n+1, secs=secs+?3"
    )
      .bind(day, path, t)
      .run()
      .catch(() => {})
  );
  return done;
}

// ---------- 관리자 ----------

function isAdmin(url, env) {
  if (env.ADMIN_HOST && url.hostname === env.ADMIN_HOST) return true;
  // 로컬 개발 전용. 배포 설정에는 LOCAL_DEV가 없다.
  return env.LOCAL_DEV === "1" && url.pathname.startsWith("/__admin");
}

const SECURE = {
  "Cache-Control": "no-store",
  "X-Robots-Tag": "noindex, nofollow, noarchive",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer",
  "Strict-Transport-Security": "max-age=31536000",
};

async function admin(request, env, url) {
  const local = env.LOCAL_DEV === "1" && env.ADMIN_HOST !== url.hostname;
  if (!local) {
    const auth = await verifyAccess(request, env);
    if (!auth.ok) {
      const body = auth.reason === "unconfigured" ? "Admin is not configured yet." : "Forbidden";
      return new Response(body, { status: auth.reason === "unconfigured" ? 503 : 403, headers: SECURE });
    }
  }
  if (request.method !== "GET") return new Response("Method not allowed", { status: 405, headers: SECURE });

  const path = local ? url.pathname.replace(/^\/__admin/, "") || "/" : url.pathname;

  if (path === "/robots.txt") {
    return new Response("User-agent: *\nDisallow: /\n", { headers: { ...SECURE, "Content-Type": "text/plain" } });
  }
  if (path === "/api/stats") {
    const days = [1, 7, 30, 90, 365].includes(Number(url.searchParams.get("days")))
      ? Number(url.searchParams.get("days"))
      : 30;
    const data = await stats(env, days);
    return new Response(JSON.stringify(data), {
      headers: { ...SECURE, "Content-Type": "application/json; charset=utf-8" },
    });
  }
  if (path === "/") {
    const nonce = crypto.randomUUID().replace(/-/g, "");
    return new Response(adminPage(nonce, local ? "/__admin" : ""), {
      headers: {
        ...SECURE,
        "Content-Type": "text/html; charset=utf-8",
        "Content-Security-Policy":
          `default-src 'none'; script-src 'nonce-${nonce}'; style-src 'nonce-${nonce}'; ` +
          "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
      },
    });
  }
  return new Response("Not found", { status: 404, headers: SECURE });
}

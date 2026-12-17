// 관리자 화면용 집계. 읽기만 한다.

import { kstDay } from "./worker.js";

const all = async (stmt) => (await stmt.all()).results || [];

export async function stats(env, days) {
  const from = kstDay(-(days - 1));
  const to = kstDay();
  const db = env.DB;
  const HUMAN = "SUM(CASE WHEN kind='browser' THEN n ELSE 0 END)";
  const BOTS = "SUM(CASE WHEN kind<>'browser' THEN n ELSE 0 END)";

  const [byDay, uniqByDay, paths, countries, bots, botPaths, refs, dwell, notFound] = await Promise.all([
    all(db.prepare("SELECT day, kind, SUM(n) n FROM hits WHERE day>=? AND path<>'(404)' GROUP BY day, kind").bind(from)),
    all(db.prepare("SELECT day, kind, COUNT(*) n FROM uniq WHERE day>=? GROUP BY day, kind").bind(from)),
    all(
      db
        .prepare(
          `SELECT path, ${HUMAN} human, ${BOTS} bots FROM hits WHERE day>=? AND path<>'(404)' ` +
            "GROUP BY path ORDER BY SUM(n) DESC LIMIT 40"
        )
        .bind(from)
    ),
    all(
      db
        .prepare(
          `SELECT country, ${HUMAN} human, ${BOTS} bots FROM hits WHERE day>=? AND path<>'(404)' ` +
            "GROUP BY country ORDER BY SUM(n) DESC LIMIT 25"
        )
        .bind(from)
    ),
    all(
      db
        .prepare(
          "SELECT kind, bot, SUM(n) n, COUNT(DISTINCT path) pages, MAX(day) last FROM hits " +
            "WHERE day>=? AND kind<>'browser' AND path<>'(404)' GROUP BY kind, bot ORDER BY n DESC LIMIT 40"
        )
        .bind(from)
    ),
    all(
      db
        .prepare(
          "SELECT path, SUM(n) n FROM hits WHERE day>=? AND kind IN ('ai_agent','ai_search','ai_training') " +
            "AND path<>'(404)' GROUP BY path ORDER BY n DESC LIMIT 15"
        )
        .bind(from)
    ),
    all(db.prepare("SELECT host, SUM(n) n FROM refs WHERE day>=? GROUP BY host ORDER BY n DESC LIMIT 20").bind(from)),
    all(db.prepare("SELECT path, SUM(n) n, SUM(secs) secs FROM dwell WHERE day>=? GROUP BY path ORDER BY n DESC LIMIT 40").bind(from)),
    all(db.prepare("SELECT kind, SUM(n) n FROM hits WHERE day>=? AND path='(404)' GROUP BY kind").bind(from)),
  ]);

  return { days, from, to, byDay, uniqByDay, paths, countries, bots, botPaths, refs, dwell, notFound };
}

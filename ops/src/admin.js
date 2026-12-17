// 관리자 통계 화면 (읽기 전용). 외부 자원을 불러오지 않고, 표시하는 값은 모두 textContent로 넣는다.

const CSS = `
:root{color-scheme:light;--bg:#F7F8F8;--surface:#fff;--ink:#111417;--muted:#5d666f;--line:#e3e6e8;--accent:#1746D1;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#111315;--surface:#191919;--ink:#efefef;--muted:#9c9c9c;--line:#2c2f33;--accent:#8fb0ff;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",sans-serif}
main{max-width:1080px;margin:0 auto;padding:28px 20px 64px}
header{display:flex;flex-wrap:wrap;gap:12px;align-items:baseline;justify-content:space-between;margin-bottom:20px}
h1{font-size:20px;margin:0;text-wrap:balance}
h2{font-size:15px;margin:0 0 4px}
.sub{color:var(--muted);font-size:13px;margin:0 0 12px}
.range{display:flex;gap:4px}
.range button{font:inherit;font-size:13px;padding:6px 12px;border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:6px;cursor:pointer}
.range button[aria-pressed=true]{background:var(--ink);color:var(--surface);border-color:var(--ink)}
.range button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:16px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:16px}
.tile .k{color:var(--muted);font-size:13px}
.tile .v{font-size:28px;font-weight:650;font-variant-numeric:tabular-nums;line-height:1.25}
.tile .n{color:var(--muted);font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px;margin-top:12px}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--muted);margin:0 0 8px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px}
.chart{position:relative}
svg{display:block;width:100%;height:auto}
svg text{fill:var(--muted);font-size:11px;font-variant-numeric:tabular-nums}
.tip{position:absolute;pointer-events:none;background:var(--ink);color:var(--surface);font-size:12px;padding:8px 10px;border-radius:6px;white-space:nowrap;display:none;z-index:2;font-variant-numeric:tabular-nums}
.tip b{display:block;margin-bottom:2px}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:500;white-space:nowrap}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.path{word-break:break-all}
tr:last-child td{border-bottom:0}
.empty{color:var(--muted);font-size:13px;padding:8px 0}
details{margin-top:10px}summary{cursor:pointer;color:var(--muted);font-size:13px}
.err{background:var(--surface);border:1px solid #ec4647;border-radius:10px;padding:14px;margin-bottom:16px;display:none}
footer{color:var(--muted);font-size:12px;margin-top:24px}
`;

const JS = `
const BASE = document.documentElement.dataset.base;
const GROUPS = [
  {id:'human', label:'사람(브라우저)', color:'var(--s1)', kinds:['browser']},
  {id:'ai', label:'AI', color:'var(--s2)', kinds:['ai_agent','ai_search','ai_training']},
  {id:'search', label:'검색엔진', color:'var(--s3)', kinds:['search']},
  {id:'other', label:'기타 봇·스크립트', color:'var(--s4)', kinds:['other_bot','script']},
];
const KIND = {ai_agent:'AI 에이전트', ai_search:'AI 검색', ai_training:'AI 학습 수집', search:'검색엔진', other_bot:'기타 봇', script:'스크립트'};
const groupOf = k => GROUPS.find(g => g.kinds.includes(k)) || GROUPS[3];
const fmt = n => Number(n||0).toLocaleString('ko-KR');
const $ = id => document.getElementById(id);
let regions; try { regions = new Intl.DisplayNames(['ko'], {type:'region'}); } catch (e) {}
const country = c => { if (c==='XX'||c==='T1') return c==='T1'?'Tor':'알 수 없음'; try { return regions ? regions.of(c) : c; } catch (e) { return c; } };
const dur = s => { s = Math.round(s); return s < 60 ? s + '초' : Math.floor(s/60) + '분 ' + (s%60) + '초'; };

function el(tag, props, kids) {
  const e = document.createElement(tag);
  for (const k in (props||{})) { if (k === 'text') e.textContent = props[k]; else if (k === 'cls') e.className = props[k]; else e.setAttribute(k, props[k]); }
  (kids||[]).forEach(c => e.appendChild(c));
  return e;
}
function svg(tag, attrs) { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; }

function table(target, cols, rows, emptyText) {
  const box = $(target); box.replaceChildren();
  if (!rows.length) { box.appendChild(el('p', {cls:'empty', text: emptyText || '아직 기록이 없습니다.'})); return; }
  const head = el('tr', {}, cols.map(c => el('th', {cls: c.num ? 'num' : '', text: c.label, scope:'col'})));
  const body = rows.map(r => el('tr', {}, cols.map(c => el('td', {cls: c.num ? 'num' : (c.cls||''), text: String(c.get(r))}))));
  box.appendChild(el('div', {cls:'scroll'}, [el('table', {}, [el('thead', {}, [head]), el('tbody', {}, body)])]));
}

function dayList(from, to) { const out = []; for (let d = new Date(from + 'T00:00:00Z'); d.toISOString().slice(0,10) <= to; d = new Date(d.getTime() + 864e5)) out.push(d.toISOString().slice(0,10)); return out; }

function chart(data) {
  const days = dayList(data.from, data.to);
  const rows = days.map(day => { const r = {day, human:0, ai:0, search:0, other:0}; return r; });
  const idx = Object.fromEntries(rows.map((r,i) => [r.day, i]));
  data.byDay.forEach(x => { if (idx[x.day] !== undefined) rows[idx[x.day]][groupOf(x.kind).id] += x.n; });
  const total = r => r.human + r.ai + r.search + r.other;
  const max = Math.max(1, ...rows.map(total));
  const step = Math.pow(10, Math.floor(Math.log10(max)));
  const nice = [1,2,5,10].map(m => m*step).find(v => v >= max) || max;
  const W = 1000, H = 260, L = 44, R = 8, T = 10, B = 26, pw = W-L-R, ph = H-T-B;
  const s = svg('svg', {viewBox:'0 0 '+W+' '+H, role:'img', 'aria-label':'일별 요청 수, 방문자 종류별 누적 막대'});
  [0, .5, 1].forEach(f => {
    const y = T + ph - ph*f;
    s.appendChild(svg('line', {x1:L, x2:W-R, y1:y, y2:y, stroke:'var(--line)', 'stroke-width':1}));
    const t = svg('text', {x:L-6, y:y+4, 'text-anchor':'end'}); t.textContent = fmt(Math.round(nice*f)); s.appendChild(t);
  });
  const slot = pw / rows.length, bw = Math.max(1, Math.min(28, slot - 2));
  const tip = $('tip'), box = $('chart');
  const every = Math.ceil(rows.length / 10);
  rows.forEach((r, i) => {
    const x = L + slot*i + (slot-bw)/2; let y = T + ph;
    GROUPS.forEach(g => { const v = r[g.id]; if (!v) return; const h = ph * v / nice; y -= h;
      s.appendChild(svg('rect', {x:x, y:y, width:bw, height:Math.max(0, h - (h > 3 ? 2 : 0)), rx: bw > 6 ? 2 : 0, fill:g.color})); });
    if (i % every === 0) { const t = svg('text', {x:x+bw/2, y:H-8, 'text-anchor':'middle'}); t.textContent = r.day.slice(5).replace('-', '/'); s.appendChild(t); }
    const hit = svg('rect', {x:L+slot*i, y:T, width:slot, height:ph, fill:'transparent', tabindex:0, 'aria-label': r.day + ' 합계 ' + fmt(total(r))});
    const show = () => {
      tip.replaceChildren(el('b', {text:r.day}), ...GROUPS.map(g => el('div', {text: g.label + '  ' + fmt(r[g.id])})), el('div', {text:'합계  ' + fmt(total(r))}));
      tip.style.display = 'block';
      const bx = box.getBoundingClientRect(), px = (L + slot*(i+.5)) / W * bx.width;
      tip.style.left = Math.max(0, Math.min(bx.width - tip.offsetWidth, px - tip.offsetWidth/2)) + 'px'; tip.style.top = '0px';
    };
    hit.addEventListener('mouseenter', show); hit.addEventListener('focus', show);
    hit.addEventListener('mouseleave', () => tip.style.display = 'none'); hit.addEventListener('blur', () => tip.style.display = 'none');
    s.appendChild(hit);
  });
  box.replaceChildren(s, tip);
  table('daily', [{label:'날짜', get:r=>r.day}].concat(GROUPS.map(g => ({label:g.label, num:1, get:r=>fmt(r[g.id])})), [{label:'합계', num:1, get:r=>fmt(total(r))}]), rows.slice().reverse());
  return rows;
}

function render(data) {
  const rows = chart(data);
  const sum = id => rows.reduce((a, r) => a + r[id], 0);
  const visitors = data.uniqByDay.filter(x => x.kind === 'browser').reduce((a, x) => a + x.n, 0);
  const dn = data.dwell.reduce((a, x) => a + x.n, 0), ds = data.dwell.reduce((a, x) => a + x.secs, 0);
  $('k-views').textContent = fmt(sum('human'));
  $('k-visitors').textContent = fmt(visitors);
  $('k-ai').textContent = fmt(sum('ai'));
  $('k-bots').textContent = fmt(sum('search') + sum('other'));
  $('k-dwell').textContent = dn ? dur(ds / dn) : '–';
  $('k-dwell-n').textContent = dn ? '측정 ' + fmt(dn) + '회 기준' : '아직 측정값 없음';
  $('period').textContent = data.from + ' ~ ' + data.to + ' (한국 시간)';
  const dw = Object.fromEntries(data.dwell.map(x => [x.path, x]));
  table('paths', [{label:'페이지', cls:'path', get:r=>r.path}, {label:'사람', num:1, get:r=>fmt(r.human)}, {label:'봇', num:1, get:r=>fmt(r.bots)},
    {label:'평균 머문 시간', num:1, get:r=>dw[r.path] ? dur(dw[r.path].secs / dw[r.path].n) : '–'}], data.paths);
  table('countries', [{label:'국가', get:r=>country(r.country)}, {label:'사람', num:1, get:r=>fmt(r.human)}, {label:'봇', num:1, get:r=>fmt(r.bots)}], data.countries);
  table('bots', [{label:'종류', get:r=>KIND[r.kind]||r.kind}, {label:'이름', get:r=>r.bot}, {label:'요청', num:1, get:r=>fmt(r.n)},
    {label:'읽은 페이지 수', num:1, get:r=>fmt(r.pages)}, {label:'마지막 방문', num:1, get:r=>r.last}], data.bots, '아직 봇 방문 기록이 없습니다.');
  table('botpaths', [{label:'페이지', cls:'path', get:r=>r.path}, {label:'AI 요청', num:1, get:r=>fmt(r.n)}], data.botPaths, '아직 AI 방문 기록이 없습니다.');
  table('refs', [{label:'유입 사이트', cls:'path', get:r=>r.host}, {label:'방문', num:1, get:r=>fmt(r.n)}], data.refs, '아직 외부 유입 기록이 없습니다.');
  const nf = data.notFound.reduce((a, x) => a + x.n, 0);
  $('notfound').textContent = '없는 주소 요청(404): ' + fmt(nf) + '회. 대부분 취약점을 찾는 자동 스캔이며 통계에는 포함하지 않습니다.';
}

async function load(days) {
  document.querySelectorAll('.range button').forEach(b => b.setAttribute('aria-pressed', String(Number(b.dataset.days) === days)));
  const err = $('err'); err.style.display = 'none';
  try {
    const res = await fetch(BASE + '/api/stats?days=' + days, {credentials:'same-origin'});
    if (!res.ok) throw new Error('HTTP ' + res.status);
    render(await res.json());
  } catch (e) { err.textContent = '통계를 불러오지 못했습니다. 로그인이 만료됐다면 새로고침해 주세요. (' + e.message + ')'; err.style.display = 'block'; }
}
document.querySelectorAll('.range button').forEach(b => b.addEventListener('click', () => load(Number(b.dataset.days))));
$('legend').replaceChildren(...GROUPS.map(g => { const i = el('i'); i.style.background = g.color; return el('span', {}, [i, document.createTextNode(g.label)]); }));
load(30);
`;

export function adminPage(nonce, base) {
  return `<!doctype html>
<html lang="ko" data-base="${base}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>leehanyoung.com 운영 현황</title>
<style nonce="${nonce}">${CSS}</style>
</head>
<body>
<main>
<header>
  <div><h1>leehanyoung.com 운영 현황</h1><p class="sub" id="period"></p></div>
  <div class="range" role="group" aria-label="기간">
    <button data-days="1">오늘</button><button data-days="7">7일</button><button data-days="30">30일</button><button data-days="90">90일</button><button data-days="365">1년</button>
  </div>
</header>
<div class="err" id="err" role="alert"></div>
<section class="tiles">
  <div class="card tile"><div class="k">사람 조회 수</div><div class="v" id="k-views">–</div><div class="n">브라우저로 본 페이지 수</div></div>
  <div class="card tile"><div class="k">사람 방문자</div><div class="v" id="k-visitors">–</div><div class="n">하루 단위 방문자의 합</div></div>
  <div class="card tile"><div class="k">평균 머문 시간</div><div class="v" id="k-dwell">–</div><div class="n" id="k-dwell-n"></div></div>
  <div class="card tile"><div class="k">AI 요청</div><div class="v" id="k-ai">–</div><div class="n">에이전트·AI 검색·학습 수집</div></div>
  <div class="card tile"><div class="k">그 밖의 봇</div><div class="v" id="k-bots">–</div><div class="n">검색엔진·기타 봇·스크립트</div></div>
</section>
<section class="card">
  <h2>일별 요청</h2>
  <p class="sub">페이지와 봇용 파일(llms.txt, 마크다운 사본 등) 요청 수. 이미지·스타일 파일은 제외.</p>
  <div class="legend" id="legend"></div>
  <div class="chart" id="chart"><div class="tip" id="tip"></div></div>
  <details><summary>표로 보기</summary><div id="daily"></div></details>
</section>
<div class="grid">
  <section class="card"><h2>페이지</h2><p class="sub">많이 읽힌 순</p><div id="paths"></div></section>
  <section class="card"><h2>국가</h2><p class="sub">요청이 온 위치 기준</p><div id="countries"></div></section>
</div>
<div class="grid">
  <section class="card"><h2>봇·AI 방문</h2><p class="sub">스스로 밝힌 이름 기준 분류</p><div id="bots"></div></section>
  <section class="card"><h2>AI가 읽은 페이지</h2><p class="sub">AI 에이전트·검색·학습 수집 합계</p><div id="botpaths"></div></section>
</div>
<div class="grid">
  <section class="card"><h2>유입 경로</h2><p class="sub">사람 방문 중 다른 사이트에서 넘어온 경우</p><div id="refs"></div></section>
</div>
<footer>
  <p id="notfound"></p>
  <p>사람인 척하는 봇은 사람으로 집계됩니다. 머문 시간은 브라우저가 보낸 값만 반영하며 최대 30분으로 자릅니다. IP와 쿠키는 저장하지 않습니다.</p>
</footer>
</main>
<script nonce="${nonce}">${JS}</script>
</body>
</html>`;
}

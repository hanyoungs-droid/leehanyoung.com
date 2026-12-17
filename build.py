#!/usr/bin/env python3
"""leehanyoung.com 정적 사이트 빌드. 표준 라이브러리만 사용.

    python3 build.py                      # content/ + static/ -> dist/ (영문 /, 한글 /ko/)
    python3 build.py contacts email=me@example.com github=https://github.com/me
                                          # 연락처를 암호화해 site.json에 저장 (평문은 저장소에 남지 않음)
"""
import base64
import datetime
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
SITE_JSON = ROOT / "content/site.json"


def last_change():
    """수정일: 마지막 커밋 날짜(없으면 오늘). 빌드할 때마다 날짜가 바뀌지 않게 한다."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        return out or datetime.date.today().isoformat()
    except OSError:
        return datetime.date.today().isoformat()


TODAY = last_change()
PLACEHOLDER = re.compile(r"\[[^\]]+\]")
LANGS = ("en", "ko")
KEY = "lhy-contact"

site = json.loads(SITE_JSON.read_text(encoding="utf-8"))
topics = json.loads((ROOT / "content/topics.json").read_text(encoding="utf-8"))
BASE = site["url"].rstrip("/")
by_slug = {t["slug"]: t for t in topics}
e = html.escape

UI = {
    "ko": {
        "topics": "관심사", "about": "소개", "contact": "연락", "switch": "English",
        "hint": "주제를 고르면 관련 기록만 보입니다", "more": "소개 더 보기 →",
        "projects": "프로젝트", "records": "기록", "empty": "아직 공개한 기록이 없습니다.", "photos": "사진",
        "tagcard": "이 페이지에 붙는 태그 정보",
        "tagcard_desc": "화면에 보이는 태그와 같은 값이 봇이 읽는 구조화 데이터에도 들어갑니다.",
        "related": "이어지는 관심사", "tags": "태그",
        "tags_desc": "사이트 전체에서 쓰는 태그와 그 태그가 붙은 관심사입니다.",
        "machine": "기계 판독용", "private": "비공개 영역", "menu": "주요 메뉴", "here": "현재 위치",
        "reveal": "연락처 보기",
        "reveal_note": "자동 수집을 막기 위해 버튼을 눌러야 연락처가 보입니다.",
        "noscript": "연락처를 보려면 자바스크립트를 켜 주세요.",
        "contact_md": "연락처는 자동 수집을 막기 위해 웹 페이지에서만 확인할 수 있습니다",
    },
    "en": {
        "topics": "Interests", "about": "About", "contact": "Contact", "switch": "한국어",
        "hint": "Pick a topic to see only the notes that belong to it", "more": "More about me →",
        "projects": "Projects", "records": "Notes", "empty": "Nothing published here yet.", "photos": "Photos",
        "tagcard": "Tags attached to this page",
        "tagcard_desc": "The tags shown on screen are the same values written into the structured data that bots read.",
        "related": "Related interests", "tags": "Tags",
        "tags_desc": "Every tag used on this site and the interests it is attached to.",
        "machine": "Machine-readable", "private": "Private area", "menu": "Main menu", "here": "You are here",
        "reveal": "Show contact details",
        "reveal_note": "Contact details appear only after you press the button, to keep them away from automated collection.",
        "noscript": "Please enable JavaScript to see contact details.",
        "contact_md": "Contact details are shown only on the web page, to keep them away from automated collection",
    },
}

# 머무른 시간 측정: 화면에 보인 시간(초)을 페이지를 떠날 때 한 번만 같은 사이트로 보낸다. 쿠키·식별자 없음.
DWELL_JS = """<script>
(function(){var s=0,t=performance.now(),v=document.visibilityState==='visible',d=false;
function send(){if(v){s+=performance.now()-t}t=performance.now();if(d||s<1000)return;d=true;
try{navigator.sendBeacon('/_v',JSON.stringify({p:location.pathname,t:Math.round(s/1000)}))}catch(e){}}
document.addEventListener('visibilitychange',function(){if(document.visibilityState==='hidden'){send();v=false}else{v=true;t=performance.now()}});
addEventListener('pagehide',send);})();
</script>"""

REVEAL_JS = """<script>
document.querySelectorAll('[data-contact]').forEach(function (box) {
  var btn = box.querySelector('button');
  btn.addEventListener('click', function (ev) {
    if (!ev.isTrusted) return;
    var raw = atob(box.getAttribute('data-contact')), k = '__KEY__', b = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) b[i] = raw.charCodeAt(i) ^ k.charCodeAt(i % k.length);
    var d = JSON.parse(new TextDecoder().decode(b)), out = document.createElement('div');
    out.className = 'contacts';
    if (d.email) { var a = document.createElement('a'); a.href = 'mailto:' + d.email; a.textContent = d.email; out.appendChild(a); }
    if (d.github) { var g = document.createElement('a'); g.href = d.github; g.rel = 'nofollow noopener'; g.textContent = d.github.replace(/^https?:\\/\\//, ''); out.appendChild(g); }
    box.replaceChild(out, btn);
  });
});
</script>""".replace("__KEY__", KEY)


def tr(value, lang):
    """문자열이면 그대로, {"ko":..,"en":..}이면 해당 언어(없으면 한글)."""
    if isinstance(value, dict):
        return value.get(lang) or value.get("ko", "")
    return value


def P(lang, rel):
    return ("/ko" if lang == "ko" else "") + rel


def T(lang, slug):
    return P(lang, "/topics/" + slug + "/")


def TM(lang, slug):
    return P(lang, "/topics/" + slug + ".md")


def write(rel, text):
    path = DIST / rel.lstrip("/")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def hashtags(tags):
    return " ".join("#" + t for t in tags)


def ld(data):
    raw = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{raw}\n</script>'


def encode_contacts(data):
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    key = KEY.encode()
    return base64.b64encode(bytes(b ^ key[i % len(key)] for i, b in enumerate(raw))).decode()


def person(lang):
    # 이메일·GitHub 등 연락처는 의도적으로 구조화 데이터에 넣지 않는다.
    return {
        "@type": "Person",
        "@id": BASE + "/#person",
        "name": site["name"]["en"],
        "alternateName": site["name"]["ko"],
        "url": BASE + "/",
        "description": tr(site["tagline"], lang),
        "knowsAbout": [
            {"@type": "DefinedTerm", "name": tr(t["title"], lang), "url": BASE + T(lang, t['slug'])}
            for t in topics
        ],
    }


def contact_block(lang):
    u = UI[lang]
    if not site.get("contacts_encoded"):
        return ""
    return (
        f'<div data-contact="{e(site["contacts_encoded"])}"><button type="button" class="reveal">{u["reveal"]}</button></div>\n'
        f'<p class="note">{u["reveal_note"]}</p>\n<noscript><p class="note">{u["noscript"]}</p></noscript>'
    )


def layout(lang, title, description, rel, body, jsonld, md_rel=None, current="", script=False):
    u = UI[lang]
    other = "en" if lang == "ko" else "ko"

    def nav(href, label, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a href="{href}"{cur}>{label}</a>'

    alt_md = f'<link rel="alternate" type="text/markdown" href="{P(lang, md_rel)}" title="Markdown">' if md_rel else ""
    hreflang = "\n".join(
        f'<link rel="alternate" hreflang="{code}" href="{BASE}{P(l, rel)}">'
        for code, l in (("en", "en"), ("ko", "ko"), ("x-default", "en"))
    )
    private = f'<a href="{e(site["private_url"])}" rel="nofollow">{u["private"]}</a>' if site.get("private_url") else ""
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="author" content="{e(site['name']['en'])}">
<link rel="canonical" href="{BASE}{P(lang, rel)}">
{hreflang}
{alt_md}
<meta property="og:type" content="website">
<meta property="og:locale" content="{'ko_KR' if lang == 'ko' else 'en_US'}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{BASE}{P(lang, rel)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="/style.css">
{ld(jsonld)}
</head>
<body>
<header class="site-header">
<div class="wrap">
<a class="brand" href="{P(lang, '/')}">leehanyoung.com</a>
<nav aria-label="{u['menu']}">
{nav(P(lang, '/') + '#topics', u['topics'], 'topics')}
{nav(P(lang, '/about/'), u['about'], 'about')}
{nav(P(lang, '/about/') + '#contact', u['contact'], 'contact')}
<a class="lang" href="{P(other, rel)}" lang="{other}" hreflang="{other}">{u['switch']}</a>
</nav>
</div>
</header>
<main>
{body}
</main>
<footer class="site-footer">
<div class="wrap">
<div class="machine">
<span>{u['machine']}</span>
<a href="/llms.txt">/llms.txt</a>
<a href="/tags.json">/tags.json</a>
<a href="/sitemap.xml">/sitemap.xml</a>
</div>
{private}
</div>
</footer>
{REVEAL_JS if script else ''}
{DWELL_JS}
</body>
</html>
"""


def build_home(lang):
    u, other = UI[lang], ("en" if lang == "ko" else "ko")
    rows = "\n".join(
        f"""<li><a href="{T(lang, t['slug'])}">
<span class="topic-main"><span class="topic-title">{e(tr(t['title'], lang))}</span>
<span class="topic-summary">{e(tr(t['summary'], lang))}</span></span>
<span class="topic-tags mono">{e(hashtags(t['tags']))}</span>
</a></li>"""
        for t in topics
    )
    body = f"""<section class="hero wrap">
<h1>{e(site['name'][lang])} <span class="alt-name" lang="{other}">{e(site['name'][other])}</span></h1>
<p>{e(tr(site['tagline'], lang))}</p>
</section>
<section class="topics wrap" id="topics">
<div class="section-head"><h2>{u['topics']}</h2><div class="mono">{u['hint']}</div></div>
<ul class="topic-list">
{rows}
</ul>
</section>
<section class="strip">
<div class="wrap">
<div class="col-wide"><h2 class="label">{u['about']}</h2><p>{e(tr(site['about_short'], lang))}</p><a class="more" href="{P(lang, '/about/')}">{u['more']}</a></div>
<div class="col"><h2 class="label">{u['contact']}</h2><p>{e(tr(site['contact_note'], lang))}</p>
{contact_block(lang)}
</div>
</div>
</section>"""
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": site["name"]["en"],
             "alternateName": site["name"]["ko"], "inLanguage": list(LANGS), "author": {"@id": BASE + "/#person"}},
            person(lang),
        ],
    }
    title = f"{site['name']['ko']} · {site['name']['en']}" if lang == "ko" else f"{site['name']['en']} · {site['name']['ko']}"
    write(P(lang, "/index.html"), layout(lang, title, tr(site["tagline"], lang), "/", body, jsonld, "/index.md", script=True))
    md = [f"# {site['name'][lang]} ({site['name'][other]})", "", f"> {tr(site['tagline'], lang)}", "", f"## {u['topics']}", ""]
    md += [f"- [{tr(t['title'], lang)}]({BASE}{TM(lang, t['slug'])}): {tr(t['summary'], lang)} ({', '.join(t['tags'])})" for t in topics]
    md += ["", f"## {u['about']}", "", tr(site["about_short"], lang), "", f"[{u['about']}]({BASE}{P(lang, '/about.md')})", ""]
    write(P(lang, "/index.md"), "\n".join(md))


def build_topic(t, lang):
    u = UI[lang]
    slug, modified = t["slug"], t.get("modified", TODAY)
    rel = f"/topics/{slug}/"
    title, summary, intro = tr(t["title"], lang), tr(t["summary"], lang), tr(t["intro"], lang)
    chips = "\n".join(f'<li><a href="{P(lang, "/tags/")}#{e(x)}">#{e(x)}</a></li>' for x in t["tags"])
    recs = sorted(t["records"], key=lambda r: r.get("date", ""), reverse=True)

    if recs:
        items = []
        for r in recs:
            name = e(tr(r["title"], lang))
            if r.get("url"):
                name = f'<a href="{e(r["url"])}">{name}</a>'
            meta = " · ".join(x for x in [tr(r.get("type", ""), lang), r.get("date", ""), hashtags(r.get("tags", []))] if x)
            items.append(f'<li><span class="mono">{e(meta)}</span><span class="r-title">{name}</span>'
                         f'<span class="r-summary">{e(tr(r.get("summary", ""), lang))}</span></li>')
        records = '<ul class="records">\n' + "\n".join(items) + "\n</ul>"
    else:
        records = f'<p class="empty">{u["empty"]}</p>'

    projs = t.get("projects", [])
    cards = []
    for p in projs:
        meta = " · ".join(x for x in [tr(p.get("status", ""), lang), hashtags(p.get("tags", []))] if x)
        cards.append(
            f'<li id="{e(p["slug"])}"><img src="{e(p["image"]["src"])}" alt="{e(tr(p["image"]["alt"], lang))}" width="1200" height="675" loading="lazy">'
            f'<span class="mono">{e(meta)}</span><h3>{e(tr(p["title"], lang))}</h3><p>{e(tr(p["summary"], lang))}</p></li>'
        )
    projects_html = (
        f'<div id="projects"><div class="section-head"><h2>{u["projects"]}</h2></div>\n<ul class="projects">\n' + "\n".join(cards) + "\n</ul></div>\n"
        if projs else ""
    )
    records_html = "" if (projs and not recs) else f'<div><div class="section-head"><h2>{u["records"]}</h2></div>\n{records}\n</div>\n'

    figures = ""
    for im in t["images"]:
        alt = tr(im["alt"], lang)
        rows = [("alt", alt), ("tags", ", ".join(im.get("tags", [])))]
        rows += [(k, im[k]) for k in ("date", "license") if im.get(k)]
        dl = "\n".join(f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" for k, v in rows)
        figures += f"""<figure class="photo">
<img src="{e(im['src'])}" alt="{e(alt)}" loading="lazy">
<figcaption><div>{e(tr(im.get('caption', ''), lang))}</div><dl class="meta">
{dl}
</dl></figcaption>
</figure>
"""

    related = "\n".join(f'<a href="{T(lang, s)}">{e(tr(by_slug[s]["title"], lang))}</a>' for s in t.get("related", []))
    md_href = TM(lang, slug)
    body = f"""<section class="page-head wrap">
<nav class="crumb mono" aria-label="{u['here']}"><a href="{P(lang, '/')}#topics">{u['topics']}</a> / {e(slug)}</nav>
<h1>{e(title)}</h1>
<p>{e(intro)}</p>
<ul class="chips" aria-label="{u['tags']}">
{chips}
</ul>
</section>
<section class="columns wrap">
<div class="primary">
{projects_html}{records_html}{figures}</div>
<aside>
<div class="tagcard">
<h2>{u['tagcard']}</h2>
<p>{u['tagcard_desc']}</p>
<dl class="meta">
<div><dt>type</dt><dd>CollectionPage</dd></div>
<div><dt>about</dt><dd>{e(title)}</dd></div>
<div><dt>keywords</dt><dd>{e(', '.join(t['tags']))}</dd></div>
<div><dt>author</dt><dd>{e(site['name']['en'])}</dd></div>
<div><dt>modified</dt><dd><time datetime="{modified}">{modified}</time></dd></div>
<div><dt>markdown</dt><dd><a href="{md_href}">{md_href}</a></dd></div>
</dl>
</div>
<nav class="related" aria-label="{u['related']}"><div class="section-head"><h2>{u['related']}</h2></div>
{related}
</nav>
</aside>
</section>"""

    url = BASE + P(lang, rel)
    jsonld = {
        "@context": "https://schema.org", "@type": "CollectionPage", "@id": url, "url": url,
        "name": title, "description": summary, "inLanguage": lang, "keywords": ", ".join(t["tags"]),
        "about": {"@type": "DefinedTerm", "name": title, "termCode": slug},
        "author": {"@type": "Person", "@id": BASE + "/#person", "name": site["name"]["en"]},
        "dateModified": modified, "isPartOf": {"@id": BASE + "/#website"},
    }
    if recs:
        jsonld["hasPart"] = [
            {"@type": "CreativeWork", "name": tr(r["title"], lang), "description": tr(r.get("summary", ""), lang),
             "keywords": ", ".join(r.get("tags", [])),
             **({"url": r["url"]} if r.get("url") else {}),
             **({"datePublished": r["date"]} if r.get("date") else {})}
            for r in recs
        ]
    if projs:
        jsonld["hasPart"] = [
            {"@type": "CreativeWork", "@id": url + "#" + p["slug"], "name": tr(p["title"], lang),
             "description": tr(p["summary"], lang), "keywords": ", ".join(p.get("tags", [])),
             "image": {"@type": "ImageObject", "contentUrl": BASE + p["image"]["src"],
                       "description": tr(p["image"]["alt"], lang), "keywords": ", ".join(p.get("tags", []))}}
            for p in projs
        ] + jsonld.get("hasPart", [])
    if t["images"]:
        jsonld["image"] = [
            {"@type": "ImageObject",
             "contentUrl": BASE + im["src"] if im["src"].startswith("/") else im["src"],
             "description": tr(im["alt"], lang), "caption": tr(im.get("caption", ""), lang),
             "keywords": ", ".join(im.get("tags", [])),
             **({"dateCreated": im["date"]} if im.get("date") else {}),
             **({"license": im["license"]} if im.get("license", "").startswith("http") else {})}
            for im in t["images"]
        ]
    write(P(lang, f"/topics/{slug}/index.html"),
          layout(lang, f"{title} — {site['name'][lang]}", summary, rel, body, jsonld, f"/topics/{slug}.md", "topics"))

    md = [f"# {title}", "", f"> {summary}", "", f"Tags: {', '.join(t['tags'])}", f"Modified: {modified}", "", intro, "", f"## {u['records']}", ""]
    if projs:
        pm = [f"## {u['projects']}", ""]
        for p in projs:
            pm += [f"### {tr(p['title'], lang)}", "", tr(p["summary"], lang), "",
                   f"![{tr(p['image']['alt'], lang)}]({BASE}{p['image']['src']})", "", f"Tags: {', '.join(p.get('tags', []))}", ""]
        md[-2:-2] = pm
    if recs:
        for r in recs:
            name = f"[{tr(r['title'], lang)}]({r['url']})" if r.get("url") else tr(r["title"], lang)
            md.append(f"- {name} — {tr(r.get('type', ''), lang)}, {r.get('date', '')} — {tr(r.get('summary', ''), lang)} ({', '.join(r.get('tags', []))})")
    else:
        md.append(u["empty"])
    if t["images"]:
        md += ["", f"## {u['photos']}", ""]
        md += [f"- ![{tr(im['alt'], lang)}]({im['src']}) {tr(im.get('caption', ''), lang)} ({', '.join(im.get('tags', []))})" for im in t["images"]]
    md += ["", f"## {u['related']}", ""]
    md += [f"- [{tr(by_slug[s]['title'], lang)}]({BASE}{TM(lang, s)})" for s in t.get("related", [])]
    write(TM(lang, slug), "\n".join(md) + "\n")


def build_about(lang):
    u = UI[lang]
    paras = "\n".join(f"<p>{e(p)}</p>" for p in site["about"][lang])
    body = f"""<section class="page-head wrap"><h1>{u['about']}</h1><p>{e(tr(site['tagline'], lang))}</p></section>
<section class="prose wrap">
{paras}
<h2 class="label" id="contact">{u['contact']}</h2>
<p>{e(tr(site['contact_note'], lang))}</p>
{contact_block(lang)}
</section>"""
    jsonld = {"@context": "https://schema.org", "@type": "ProfilePage", "url": BASE + P(lang, "/about/"), "inLanguage": lang, "mainEntity": person(lang)}
    write(P(lang, "/about/index.html"),
          layout(lang, f"{u['about']} — {site['name'][lang]}", tr(site["about_short"], lang), "/about/", body, jsonld, "/about.md", "about", script=True))
    md = [f"# {u['about']} — {site['name'][lang]}", "", f"> {tr(site['tagline'], lang)}", ""] + [p + "\n" for p in site["about"][lang]]
    md += [f"## {u['contact']}", "", tr(site["contact_note"], lang), "", f"{u['contact_md']}: {BASE}{P(lang, '/about/')}#contact"]
    write(P(lang, "/about.md"), "\n".join(md) + "\n")


def tag_index():
    index = {}
    blank = lambda: {"topics": [], "projects": [], "records": [], "images": []}
    for t in topics:
        for tag in t["tags"]:
            index.setdefault(tag, blank())["topics"].append({
                "slug": t["slug"], "title": t["title"],
                "url": {l: BASE + T(l, t['slug']) for l in LANGS},
                "markdown": {l: BASE + TM(l, t['slug']) for l in LANGS},
            })
        for p in t.get("projects", []):
            for tag in p.get("tags", []):
                index.setdefault(tag, blank())["projects"].append({
                    "slug": p["slug"], "title": p["title"], "summary": p["summary"], "topic": t["slug"],
                    "image": BASE + p["image"]["src"],
                    "url": {l: BASE + T(l, t["slug"]) + "#" + p["slug"] for l in LANGS},
                })
        for r in t["records"]:
            for tag in r.get("tags", []):
                index.setdefault(tag, blank())["records"].append({"title": r["title"], "topic": t["slug"], "url": r.get("url") or f"{BASE}/topics/{t['slug']}/"})
        for im in t["images"]:
            for tag in im.get("tags", []):
                index.setdefault(tag, blank())["images"].append({"alt": im["alt"], "topic": t["slug"], "src": im["src"]})
    return dict(sorted(index.items()))


def build_tags(lang, index):
    u = UI[lang]
    rows = []
    for tag, v in index.items():
        slugs = {x["slug"] for x in v["topics"]} | {x["topic"] for x in v["records"] + v["images"] + v["projects"]}
        links = "\n".join(f'<a href="{T(lang, s)}">{e(tr(by_slug[s]["title"], lang))}</a>' for s in sorted(slugs))
        rows.append(f'<li id="{e(tag)}"><span class="t-name">#{e(tag)}</span><span class="t-links">{links}</span></li>')
    body = f"""<section class="page-head wrap"><h1>{u['tags']}</h1><p>{u['tags_desc']}</p></section>
<section class="wrap"><ul class="tag-index">
{chr(10).join(rows)}
</ul></section>"""
    jsonld = {"@context": "https://schema.org", "@type": "CollectionPage", "url": BASE + P(lang, "/tags/"), "name": u["tags"], "inLanguage": lang, "keywords": ", ".join(index)}
    write(P(lang, "/tags/index.html"), layout(lang, f"{u['tags']} — {site['name'][lang]}", u["tags_desc"], "/tags/", body, jsonld))


def build_meta(index):
    write("tags.json", json.dumps({"site": BASE + "/", "generated": TODAY, "languages": list(LANGS), "tags": index}, ensure_ascii=False, indent=2) + "\n")

    llms = [f"# {site['name']['en']} ({site['name']['ko']})", "", f"> {site['tagline']['en']} / {site['tagline']['ko']}", "",
            "This site is published in English (/) and Korean (/ko/). Every page has a Markdown copy.", ""]
    for lang, head in (("en", "Interests (English)"), ("ko", "관심사 (한국어)")):
        llms += [f"## {head}", ""]
        llms += [f"- [{tr(t['title'], lang)}]({BASE}{TM(lang, t['slug'])}): {tr(t['summary'], lang)}" for t in topics]
        llms += [f"- [{UI[lang]['about']}]({BASE}{P(lang, '/about.md')})", ""]
    llms += ["## Data", "", f"- [Tag index]({BASE}/tags.json): topics, notes and photos by tag (JSON, both languages)",
             f"- [Sitemap]({BASE}/sitemap.xml): all URLs with last-modified dates", ""]
    write("llms.txt", "\n".join(llms))

    rels = [("/", TODAY), ("/about/", TODAY), ("/tags/", TODAY)] + [(f"/topics/{t['slug']}/", t.get("modified", TODAY)) for t in topics]
    entries = []
    for rel, d in rels:
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{P(l, rel)}"/>' for l in LANGS)
        entries += [f"<url><loc>{BASE}{P(l, rel)}</loc><lastmod>{d}</lastmod>{alts}</url>" for l in LANGS]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
          + "\n".join(entries) + "\n</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    body = ('<section class="page-head wrap"><h1>Page not found</h1><p lang="ko">페이지를 찾을 수 없습니다.</p>'
            '<p><a href="/">Home</a> · <a href="/ko/" lang="ko">홈으로</a></p></section>')
    write("404.html", layout("en", f"404 — {site['name']['en']}", "Page not found", "/", body, {"@context": "https://schema.org", "@type": "WebPage", "name": "404"}))
    write("CNAME", BASE.split("//", 1)[1] + "\n")
    write(".nojekyll", "")


def placeholders():
    found = []

    def walk(node, where):
        if isinstance(node, str):
            if PLACEHOLDER.search(node):
                found.append(f"  {where}: {node}")
        elif isinstance(node, list):
            for i, x in enumerate(node):
                walk(x, f"{where}[{i}]")
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{where}.{k}")

    walk(site, "site.json")
    for t in topics:
        walk(t, f"topics.json:{t['slug']}")
    return found


def set_contacts(args):
    data = dict(a.split("=", 1) for a in args)
    unknown = set(data) - {"email", "github"}
    if unknown or not data:
        sys.exit("사용법: python3 build.py contacts email=주소 github=https://github.com/아이디")
    text = SITE_JSON.read_text(encoding="utf-8")
    new = re.sub(r'"contacts_encoded":\s*"[^"]*"', f'"contacts_encoded": "{encode_contacts(data)}"', text)
    SITE_JSON.write_text(new, encoding="utf-8")
    print("연락처를 암호화해 저장했습니다:", ", ".join(sorted(data)))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "contacts":
        return set_contacts(sys.argv[2:])
    for t in topics:
        for s in t.get("related", []):
            if s not in by_slug:
                sys.exit(f"오류: {t['slug']}의 related에 없는 주제 '{s}'")
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST)
    index = tag_index()
    for lang in LANGS:
        build_home(lang)
        for t in topics:
            build_topic(t, lang)
        build_about(lang)
        build_tags(lang, index)
    build_meta(index)
    print(f"빌드 완료: {len(list(DIST.rglob('*.html')))}개 페이지 -> {DIST}")
    if not site.get("contacts_encoded"):
        print("\n연락처가 아직 없습니다: python3 build.py contacts email=... github=...")
    left = placeholders()
    if left:
        print(f"\n아직 채우지 않은 자리표시자 {len(left)}곳:")
        print("\n".join(left))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""모든 요리 목록 페이지를 만든다 (Jade님 요청 2026-12-29: "이제껏 만든 모든 요리들이 모두 리스팅된 페이지").

  python3 scripts/build_index.py recipes/a.json recipes/b.json ... --out site
  -> site/index.html (영어), site/index.ko.html (한국어)

레시피 페이지를 먼저 만든 뒤에 돌린다. 대표 그림 주소는 만들어진 레시피 페이지에서 읽는다.
디자인은 레시피 페이지와 같은 토큰(색, Inter/Playfair, 반경 16/12/8, 카드 그림자 하나)을 쓴다.
"""
import argparse, html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
ICONS = ROOT / "design-spec" / "icons"

T = {
    "en": {"lang": "en", "brand": "K-Food Kitchen", "h1": "All Recipes", "count": "{n} recipes",
           "all": "All", "cats": {"mains": "Mains", "soups-stews": "Soups & Stews", "bunsik": "Street Snacks"},
           "new": "New", "serv": "{n} servings", "min": "{m}m", "hour": "{h}h", "other": "한국어",
           "other_href": "index.ko.html", "page": "{id}.html", "title": "All Recipes · K-Food Kitchen",
           "diff": "Difficulty {d} of 5", "time": "Prep and cook time", "filter": "Filter by type"},
    "ko": {"lang": "ko", "brand": "K-Food Kitchen", "h1": "모든 요리", "count": "요리 {n}가지",
           "all": "전체", "cats": {"mains": "메인 요리", "soups-stews": "국·찌개", "bunsik": "분식"},
           "new": "새 요리", "serv": "{n}인분", "min": "{m}분", "hour": "{h}시간", "other": "English",
           "other_href": "index.html", "page": "{id}.ko.html", "title": "모든 요리 · K-Food Kitchen",
           "diff": "난이도 5점 중 {d}", "time": "준비와 조리 시간", "filter": "종류로 보기"},
}

CSS = """@font-face{font-family:'Inter';font-style:normal;font-weight:400 700;font-display:swap;src:url(assets/fonts/inter-latin.woff2) format('woff2')}
@font-face{font-family:'Playfair Display';font-style:normal;font-weight:700;font-display:swap;src:url(assets/fonts/playfair-display-latin.woff2) format('woff2')}
:root{color-scheme:light;--black:#232323;--muted:#707070;--label:#9E9E9E;--light:#F9F9F9;--stroke:#D9D9D9;--orange:#F48B00}
*{box-sizing:border-box}body{margin:0;background:#fff;color:var(--black);font:400 12px/1.7 Inter,sans-serif;letter-spacing:-.01em}
a{color:inherit;text-decoration:none}button{font:inherit;color:inherit;cursor:pointer;border:0;background:none;padding:0}
a:focus-visible,button:focus-visible{outline:2px solid var(--orange);outline-offset:3px;border-radius:12px}
h1,h2,p{margin:0}h1,h2{font-family:'Playfair Display',serif;font-weight:700;letter-spacing:-.03em}
.page{max-width:375px;margin:auto;padding:24px 24px 48px;display:flex;flex-direction:column;gap:24px}
.header{display:flex;align-items:center;justify-content:space-between;height:26px}
.brand{font-size:16px;font-weight:600;line-height:1.65}.lang{color:var(--orange);font-weight:700;font-size:12px}
.intro{display:flex;flex-direction:column;gap:4px}.intro h1{font-size:24px;line-height:1.1}
.count{font-size:12px;font-weight:500;color:var(--label)}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{background:var(--light);border-radius:8px;padding:0 12px;font-weight:500;color:var(--label);line-height:28px;font-size:12px}
.chip[aria-pressed=true]{background:var(--orange);color:#fff}
.feature{position:relative;display:block;padding-top:calc(100% - 94px)}
.feature img{position:absolute;top:0;left:0;width:100%;height:auto;aspect-ratio:1;object-fit:cover;border-radius:16px}
.feature .card{position:relative;margin:0 24px;padding:16px;border-radius:12px;background:#fff;box-shadow:0 4px 15px rgba(0,0,0,.04);display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center}
.feature h2{font-size:24px;line-height:1.1}.feature .sub{color:var(--label);font-weight:500}
.feature .preview{color:var(--muted);font-weight:500;font-size:14px;line-height:1.6}
.badge{background:var(--orange);color:#fff;border-radius:8px;padding:0 10px;line-height:20px;font-weight:600;font-size:10px;letter-spacing:.02em}
.meta{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:4px 10px;color:var(--label);font-weight:500}
.meta .t{display:flex;align-items:center;gap:4px}.meta svg{width:14px;height:14px;display:block}
.stars{display:flex;gap:2px}.stars svg{width:12px;height:12px}
.grid{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px 15px}
.tile{display:flex;flex-direction:column;gap:8px}
.tile img{width:100%;height:auto;aspect-ratio:1;object-fit:cover;border-radius:16px}
.tile .txt{display:flex;flex-direction:column;gap:2px}
.tile h2{font-size:18px;line-height:1.05}.tile .sub{color:var(--label);font-weight:500}
.tile .meta{justify-content:flex-start}
.tile .badge{position:absolute;top:10px;left:10px}.tile .pic{position:relative}
.empty{color:var(--muted);font-size:14px}
[hidden]{display:none!important}
@media(max-width:599px){.page{width:100%;max-width:none}}
@media(min-width:600px){.page{max-width:600px;padding-left:32px;padding-right:32px}}
"""

JS = """const chips=[...document.querySelectorAll('.chip')],items=[...document.querySelectorAll('[data-cat]')];
function show(cat){chips.forEach(c=>c.setAttribute('aria-pressed',c.dataset.filter===cat));
let first=true;items.forEach(el=>{const ok=cat==='all'||el.dataset.cat===cat;
if(el.classList.contains('feature-wrap')){el.hidden=!(ok&&first);if(ok&&first)first=false;}
else{const twin=el.dataset.id&&document.querySelector('.feature-wrap[data-id="'+el.dataset.id+'"]');
el.hidden=!ok||(twin&&!twin.hidden);}});}
chips.forEach(c=>c.onclick=()=>show(c.dataset.filter));show('all');"""


def esc(s):
    return html.escape(s, quote=True)


def fmt_time(m, L):
    m = int(m)
    if m >= 60:
        h, r = divmod(m, 60)
        return L["hour"].format(h=h) + (" " + L["min"].format(m=r) if r else "")
    return L["min"].format(m=m)


def stars(d):
    f = lambda n: (ICONS / f"{n}.svg").read_text().replace("\n", "")
    full, half = int(d), (1 if d - int(d) >= 0.5 else 0)
    return "".join(f("star-filled") if i < full else f("star-half") if (half and i == full) else f("star-empty")
                   for i in range(5))


def clock():
    return (ICONS / "clock.svg").read_text().replace("\n", "").replace('stroke="white"', 'stroke="#9E9E9E"')


def hero_of(site, page):
    t = (site / page).read_text(encoding="utf-8")
    m = re.search(r'<img class="hero" src="([^"]+)" srcset="([^"]+)"', t)
    if not m:
        raise SystemExit(f"{page}: 대표 그림을 찾지 못했어요. 레시피 페이지를 먼저 만들어 주세요.")
    return m.group(1), m.group(2)


def build(recipes, site, lang):
    L = T[lang]
    rows = []
    for r in recipes:
        tx = r["text"][lang]
        page = L["page"].format(id=r["id"])
        src, srcset = hero_of(site, page)
        rows.append(dict(id=r["id"], cat=r["category"], page=page, src=src, srcset=srcset,
                         title=tx["title"], sub=tx["title_sub"],
                         preview=(tx.get("about_dish") or r["about_dish"])["preview"],
                         time=fmt_time(r["prep_minutes"] + r["cook_minutes"], L),
                         serv=L["serv"].format(n=r["base_servings"]), diff=float(r.get("difficulty", 0)),
                         picked=(r.get("source") or {}).get("picked") or ""))
    rows.sort(key=lambda x: x["picked"], reverse=True)
    newest = rows[0]["picked"]
    cats = [c for c in L["cats"] if any(x["cat"] == c for x in rows)]

    def meta(x):
        return (f'<div class="meta"><span class="t" aria-label="{esc(L["time"])}">{clock()}{esc(x["time"])}</span>'
                f'<span>{esc(x["serv"])}</span>'
                f'<span class="stars" role="img" aria-label="{esc(L["diff"].format(d=x["diff"]))}">{stars(x["diff"])}</span></div>')

    def badge(x):
        return f'<span class="badge">{esc(L["new"])}</span>' if x["picked"] and x["picked"] == newest else ""

    features = "".join(
        f'<a class="feature feature-wrap" data-cat="{x["cat"]}" data-id="{x["id"]}" href="{x["page"]}">'
        f'<img src="{x["src"]}" srcset="{x["srcset"]}" sizes="(min-width:600px) 536px, calc(100vw - 48px)" '
        f'width="660" height="660" alt="{esc(x["title"])}"{" fetchpriority=\"high\"" if i == 0 else " loading=\"lazy\""}>'
        f'<div class="card">{badge(x)}<h2>{esc(x["title"])}</h2><div class="sub">{esc(x["sub"])}</div>'
        f'<p class="preview">{esc(x["preview"])}</p>{meta(x)}</div></a>'
        for i, x in enumerate(rows))
    tiles = "".join(
        f'<li data-cat="{x["cat"]}" data-id="{x["id"]}"><a class="tile" href="{x["page"]}"><div class="pic">'
        f'<img src="{x["src"]}" srcset="{x["srcset"]}" sizes="(min-width:600px) 260px, calc(50vw - 32px)" '
        f'width="660" height="660" loading="lazy" alt="{esc(x["title"])}">{badge(x)}</div>'
        f'<div class="txt"><h2>{esc(x["title"])}</h2><div class="sub">{esc(x["sub"])}</div></div>{meta(x)}</a></li>'
        for x in rows)
    chips = (f'<button class="chip" data-filter="all" aria-pressed="true">{esc(L["all"])}</button>'
             + "".join(f'<button class="chip" data-filter="{c}" aria-pressed="false">{esc(L["cats"][c])}</button>'
                       for c in cats))
    out = f"""<!doctype html>
<html lang="{L['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light only">
<title>{esc(L['title'])}</title>
<link rel="preload" href="assets/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}</style>
</head>
<body>
<main class="page">
<header class="header"><div class="brand">{esc(L['brand'])}</div><a class="lang" href="{L['other_href']}" hreflang="{'ko' if lang == 'en' else 'en'}">{esc(L['other'])}</a></header>
<div class="intro"><h1>{esc(L['h1'])}</h1><div class="count">{esc(L['count'].format(n=len(rows)))}</div></div>
<div class="chips" role="group" aria-label="{esc(L['filter'])}">{chips}</div>
{features}
<ul class="grid">{tiles}</ul>
</main>
<script>{JS}</script>
</body>
</html>
"""
    name = "index.html" if lang == "en" else "index.ko.html"
    (site / name).write_text(out, encoding="utf-8")
    print(f"built {site / name} ({len(rows)} recipes)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("recipes", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rs = [json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in a.recipes]
    site = pathlib.Path(a.out)
    for lang in ("en", "ko"):
        build(rs, site, lang)

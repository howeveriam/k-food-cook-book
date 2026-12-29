#!/usr/bin/env python3
"""레시피 JSON -> 공용 자산을 쓰는 HTML 페이지 빌드 (Duet 버전).

사용법: python3 scripts/build_site.py recipes/<id>.json [recipes/<id2>.json ...] --out site

한국어판: 영어 페이지를 만들 때 늘 한국어 페이지도 같이 만든다 (주인님 규칙 2026-12-11).
  python3 scripts/build_site.py recipes/<id>.json --out <폴더> --lang ko  ->  <id>.ko.html
  레시피 JSON의 text.ko에 제목·칩·About·스텝 글을 넣는다. 한국어판은 주인님이 정하실
  때까지 비공개 미리보기로만 둔다.

예전 build_page.py와 다른 점
- 그림·폰트를 페이지에 base64로 넣지 않는다. 파일로 한 번만 만들고 주소로 부른다.
- 재료 그림은 재료마다 원본 하나만 두고, 웹용 webp도 재료마다 하나만 만든다.
  모든 페이지가 같은 파일을 함께 쓴다 (assets/ingredients/web/<재료>.webp).
- CSS와 JS는 assets/site.css, assets/recipe.js 하나씩을 모든 페이지가 함께 쓴다.
- 영상은 쓰지 않는다 (2026-11-14 결정). 요리 모드는 단계 그림을 보여 준다.
- 글자 크기와 움직임은 prototype/template.html 그대로다. 바뀐 것은 반응형 구간과
  재료 버튼 문구(Show less)뿐이다.
"""
import argparse
import html as htmlmod
import json
import pathlib
import re
import shutil

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "site-src"
ICONS = ROOT / "design-spec" / "icons"
ING_ORIGINALS = ROOT / "assets" / "illust" / "ingredients" / "codex"

HERO_WIDTHS = (660, 1080)      # 1:1
STEP_WIDTHS = (660, 1080)      # 틀 3:2, 그림은 비율 그대로
ING_SIZE = 160                 # 48px 원을 3배 화면까지 선명하게
VERSION_RE = re.compile(r"-v\d+$")

# 주인님 규칙(2026-12-11): 영어 페이지를 만들 때 한국어 페이지도 같이 만든다 (--lang ko, <id>.ko.html).
LANG = "en"
UNIT_KO = {"cup": "컵", "cups": "컵", "tbsp": "큰술", "tsp": "작은술", "g": "g", "kg": "kg",
           "lb": "파운드", "oz": "온스", "piece": "개", "pieces": "개", "": "개", "stalk": "대",
           "stalks": "대", "pack": "봉지", "packet": "봉지", "sheets": "장", "sheet": "장",
           "cloves": "쪽", "clove": "쪽", "leaves": "장", "pinch": "꼬집", "can": "캔",
           "liter": "L", "liters": "L", "ml": "ml", "handful": "줌"}
UI_KO = {"a pinch": "조금", "Show less": "접기", "Show all ingredients": "재료 전부 보기",
         "Close": "닫기", "More": "더 보기", "Remove from favorites": "저장 취소",
         "Save recipe": "레시피 저장", "Pause": "일시정지", "Resume": "계속",
         "Start timer": "타이머 시작", "Timer finished": "타이머 끝", "Done": "완료",
         "Next": "다음", "_sep": "", "_stepOf": "스텝 {n} / {t}"}
PAGE_KO = [('<html lang="en">', '<html lang="ko">'), ('aria-label="Go back"', 'aria-label="뒤로 가기"'),
           ('>Recipe Details<', '>레시피<'), ('aria-label="Recipe options"', 'aria-label="레시피 메뉴"'),
           ('>Print recipe<', '>레시피 인쇄<'), ('aria-label="Save recipe"', 'aria-label="레시피 저장"'),
           ('>About this dish<', '>이 요리는요<'), ('>More</button>', '>더 보기</button>'),
           ('>Difficulty<', '>난이도<'), ('Prep Time<strong>', '준비 시간<strong>'),
           ('Cook Time<strong>', '조리 시간<strong>'), ('Rest Time<strong>', '쉬는 시간<strong>'),
           ('>Ingredients<', '>재료<'), ('Servings<div', '인분<div'),
           ('aria-label="Decrease servings"', 'aria-label="인분 줄이기"'),
           ('aria-label="Increase servings"', 'aria-label="인분 늘리기"'),
           ('>Show all ingredients<', '>재료 전부 보기<'), ('>Nutrition Facts<', '>영양 정보<'),
           ('>Directions<', '>만드는 법<'), ('>Start cooking<', '>요리 시작<'),
           ('>Cooking mode<', '>요리 모드<'), ('>Close</button>', '>닫기</button>'),
           ('alt="Step illustration"', 'alt="스텝 그림"'), ('aria-label="Reset"', 'aria-label="처음으로"'),
           ('>Reset<', '>처음으로<'), ('aria-label="Start timer"', 'aria-label="타이머 시작"'),
           ('>Start timer<', '>타이머 시작<'), ('>Previous<', '>이전<'), ('>Next<', '>다음<')]


def ko():
    return LANG == "ko"


def unit_l(u):
    if not ko():
        return u or ""
    u = u or ""
    if u not in UNIT_KO:
        raise SystemExit(f"한국어 단위가 없습니다: '{u}' (UNIT_KO에 더해 주세요)")
    return UNIT_KO[u]


def esc(s):
    return htmlmod.escape(s, quote=False)


def attr(s):
    return htmlmod.escape(s, quote=True)


def fmt_qty(q):
    if q is None:
        return ""
    quarters = round(q * 4)
    if quarters == 0:
        return "조금" if ko() else "a pinch"
    whole, rem = divmod(quarters, 4)
    fr = ["", "¼", "½", "¾"][rem]
    if whole == 0:
        return fr
    return f"{whole}{fr}" if fr else str(whole)


# 주인님 규칙(2026-12-11): 스텝 글에도 재료 정량을 괄호로 적고, 인분을 바꾸면 같이 바뀐다.
# 스텝 글에 쓰는 표시: {재료그림이름} = 그 재료의 정량 전부, {재료그림이름:0.5} = 그 재료의 절반,
# {amt:1:liter} = 재료 목록에 없는 양(인분에 따라 같이 바뀜).
STEP_TOKEN = re.compile(r"\{([a-z0-9-]+)(?::([0-9.]+))?(?::([^}]+))?\}")


def step_parts(text, ingredients, where):
    by_slug = {}
    for i, ing in enumerate(ingredients):
        if ing.get("img"):
            by_slug.setdefault(ing["img"], []).append(i)
    parts, pos = [], 0
    for m in STEP_TOKEN.finditer(text):
        if m.start() > pos:
            parts.append(text[pos:m.start()])
        key, num, unit = m.group(1), m.group(2), m.group(3)
        if key == "amt":
            if num is None or unit is None:
                raise SystemExit(f"{where}: {m.group(0)} 는 {{amt:양:단위}} 모양이어야 합니다")
            parts.append({"q": float(num), "u": unit_l(unit)})
        else:
            idx = by_slug.get(key)
            if not idx or len(idx) > 1:
                raise SystemExit(f"{where}: {m.group(0)} 에 맞는 재료가 {'없' if not idx else '여러 개 있'}습니다")
            ing = ingredients[idx[0]]
            if ing.get("quantity") is None:
                raise SystemExit(f"{where}: {key} 는 정량이 없는 재료입니다")
            f = float(num) if num else 1.0
            parts.append({"q": ing["quantity"] * f, "u": unit_l(ing.get("unit"))})
        pos = m.end()
    if pos < len(text):
        parts.append(text[pos:])
    left = re.findall(r"[{}]", "".join(p for p in parts if isinstance(p, str)))
    if left:
        raise SystemExit(f"{where}: 짝이 안 맞는 괄호 표시가 남았습니다")
    return parts


def amt_text(q, u):
    return "(" + fmt_qty(q) + ((u if ko() else f" {u}") if u else "") + ")"


def step_html_text(parts):
    out = []
    for p in parts:
        if isinstance(p, str):
            out.append(esc(p))
        else:
            out.append(f'<span class="sq" data-q="{p["q"]}" data-u="{attr(p["u"])}">{esc(amt_text(p["q"], p["u"]))}</span>')
    return "".join(out)


def step_plain(parts):
    return "".join(p if isinstance(p, str) else amt_text(p["q"], p["u"]) for p in parts)


def fmt_time(m):
    m = int(m)
    if m >= 60:
        h, r = divmod(m, 60)
        if ko():
            return f"{h}시간" + (f" {r}분" if r else "")
        return f"{h}h" + (f"{r}m" if r else "")
    return f"{m}분" if ko() else f"{m}m"


def fresh(out: pathlib.Path, src: pathlib.Path) -> bool:
    """이미 만든 파일이 원본보다 새것이면 다시 만들지 않는다."""
    return out.exists() and out.stat().st_mtime >= src.stat().st_mtime


def save_webp(im: Image.Image, out: pathlib.Path, q: int):
    out.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(out, "WEBP", quality=q, method=6)


RATIO_WARNINGS = []


def hashed(out: pathlib.Path) -> str:
    """파일 내용이 바뀌면 이름도 바뀌게 한다 (예: step-2-660.1a2b3c4d.webp).
    같은 이름을 다시 쓰면 브라우저가 예전 그림을 기억해 고친 게 안 보이기 때문."""
    import hashlib, shutil
    h = hashlib.sha256(out.read_bytes()).hexdigest()[:8]
    dst = out.with_name(f"{out.stem}.{h}{out.suffix}")
    if not dst.exists():
        shutil.copyfile(out, dst)
    return dst.name


def ratio_off(src: pathlib.Path, tw: int, th: int) -> bool:
    with Image.open(src) as im:
        return abs(im.width / im.height - tw / th) > 0.01


def pad_white(src: pathlib.Path, out: pathlib.Path, tw: int, th: int, q: int):
    """스텝 그림 비율이 3:2가 아니면 자르지 않고 흰 여백을 붙여 맞춘다.
    (Muse 규칙: 스텝은 순백 배경, 사후 크롭 대신 사전 패딩)"""
    if fresh(out, src):
        return
    im = Image.open(src).convert("RGB")
    s = min(tw / im.width, th / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    canvas = Image.new("RGB", (tw, th), (255, 255, 255))
    canvas.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
    save_webp(canvas, out, q)


def keep(src: pathlib.Path, out: pathlib.Path, tw: int, q: int):
    """그림을 자르지도 여백을 붙이지도 않고 비율 그대로 폭만 줄인다.
    틀에 맞추는 일은 CSS(object-fit:contain, 높이 기준 채움)가 한다. (주인님 규칙 2026-12-11)"""
    if fresh(out, src):
        return
    im = Image.open(src).convert("RGB")
    im = im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS)
    save_webp(im, out, q)


def cover(src: pathlib.Path, out: pathlib.Path, tw: int, th: int, q: int):
    if fresh(out, src):
        return
    im = Image.open(src).convert("RGB")
    s = max(tw / im.width, th / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - tw) // 2, (im.height - th) // 2
    save_webp(im.crop((x, y, x + tw, y + th)), out, q)


def ingredient_key(slug: str) -> str:
    """'shiitake-v3' -> 'shiitake'. 다시 그린 판은 이름에 판 번호가 붙지만,
    페이지는 재료 이름 하나로만 부른다."""
    return VERSION_RE.sub("", slug)


def build_ingredient(slug: str, site: pathlib.Path, registry: dict):
    key = ingredient_key(slug)
    src = ING_ORIGINALS / f"{slug}.png"
    if not src.exists():
        return None
    prev = registry.get(key)
    if prev and prev["original"] != str(src.relative_to(ROOT)):
        raise SystemExit(
            f"재료 '{key}'의 원본이 두 개입니다: {prev['original']} / {src.relative_to(ROOT)}. "
            "어느 판을 쓸지 정해 주세요."
        )
    out = site / "assets" / "ingredients" / "web" / f"{key}.webp"
    if ratio_off(src, 1, 1):
        # 주인님 규칙(2026-12-11): 정사각이 아니면 짧은 쪽에 흰 여백을 더해 정사각으로
        RATIO_WARNINGS.append(f"재료 '{key}' 그림이 정사각이 아니라 흰 여백을 붙였습니다 ({src.name}).")
        pad_white(src, out, ING_SIZE, ING_SIZE, 78)
    elif not fresh(out, src):
        im = Image.open(src).convert("RGB").resize((ING_SIZE, ING_SIZE), Image.LANCZOS)
        save_webp(im, out, 78)
    web = f"assets/ingredients/web/{hashed(out)}"
    registry[key] = {"original": str(src.relative_to(ROOT)), "web": web}
    return web


SHARED = {}


def copy_shared(site: pathlib.Path):
    a = site / "assets"
    (a / "fonts").mkdir(parents=True, exist_ok=True)
    for f in ("inter-latin.woff2", "playfair-display-latin.woff2"):
        shutil.copy2(ROOT / "prototype" / "fonts" / f, a / "fonts" / f)
    shutil.copy2(SRC / "site.css", a / "site.css")
    clock = (ICONS / "clock.svg").read_text().replace("\n", "")
    js = (SRC / "recipe.js").read_text().replace(
        "__ICON_CLOCK_JS__", "'" + clock.replace("'", "\\'") + "'")
    (a / "recipe.js").write_text(js)
    # CSS·JS도 내용이 바뀌면 이름이 바뀌게 (예전 파일이 브라우저에 남아 안 바뀐 것처럼 보이는 문제 방지)
    return {"css": hashed(a / "site.css"), "js": hashed(a / "recipe.js")}


def build_recipe(recipe_path: pathlib.Path, site: pathlib.Path, registry: dict) -> pathlib.Path:
    recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
    rid = recipe["id"]
    T = recipe["text"][LANG]
    about = T.get("about_dish") or recipe["about_dish"]
    tags = T.get("tags") or recipe.get("tags", [])
    rdir = site / "recipes" / rid

    # 대표 그림과 단계 그림: 이 요리에만 쓰는 그림이라 요리 폴더에 둔다.
    hero_src = ROOT / recipe["illustration"]
    # 주인님 규칙(2026-12-11): 틀은 대표 정사각, 스텝 3:2. 그림은 자르지 않고 틀 안에 통째로 넣는다
    # (높이 기준으로 채우고 남는 좌우는 비워 둠). 틀과 비율이 다르면 알려 준다.
    if ratio_off(hero_src, 1, 1):
        RATIO_WARNINGS.append(f"{rid}: 대표 그림이 정사각이 아니라 정사각 틀 높이에 맞추면서 양옆이 잘립니다 ({hero_src.name}).")
    hero = {}
    for w in HERO_WIDTHS:
        out = rdir / f"hero-{w}.webp"
        keep(hero_src, out, w, 82)
        hero[w] = f"recipes/{rid}/{hashed(out)}"
    steps_img = []
    for i, s in enumerate(T["steps"]):
        urls = {}
        src = ROOT / s["img"]
        if ratio_off(src, 3, 2):
            RATIO_WARNINGS.append(f"{rid}: 스텝 {i + 1} 그림이 3:2가 아니라 틀 좌우나 위아래가 빕니다 ({src.name}).")
        for w in STEP_WIDTHS:
            out = rdir / f"step-{i + 1}-{w}.webp"
            keep(src, out, w, 80)
            urls[w] = f"recipes/{rid}/{hashed(out)}"
        steps_img.append(urls)

    ing_urls = {}
    for ing in recipe["ingredients"]:
        if ing.get("img"):
            url = build_ingredient(ing["img"], site, registry)
            if url:
                ing_urls[ing["img"]] = url

    # 페이지 안 JSON에는 화면이 쓰는 것만 담는다. 그림은 주소만.
    data = {k: recipe[k] for k in ("id", "base_servings", "ingredients")}
    if ko():
        data["ingredients"] = [dict(i, unit=unit_l(i.get("unit"))) for i in recipe["ingredients"]]
        data["ui"] = UI_KO
    parts_all = [step_parts(s["text"], recipe["ingredients"], f"{rid} 스텝 {i + 1}") for i, s in enumerate(T["steps"])]
    data["text"] = {"en": {"steps": [
        {"text": step_plain(p), "parts": p, **{k: s.get(k) for k in ("timer_minutes", "badge")}}
        for s, p in zip(T["steps"], parts_all)]}}
    data["_images"] = {"steps": [u[STEP_WIDTHS[0]] for u in steps_img]}
    data["_videos"] = {}

    def srcset(urls):
        return ", ".join(f"{u} {w}w" for w, u in urls.items())

    chips = "".join(f'<span class="chip">{esc(t)}</span>' for t in tags)
    about_full = "".join(f"<p>{esc(p)}</p>" for p in about["full"].split("\n\n"))

    rows = []
    for i, ing in enumerate(recipe["ingredients"]):
        unit = (unit_l(ing["unit"]) if ko() else (f' {ing["unit"]}' if ing["unit"] else ""))
        url = ing_urls.get(ing.get("img"))
        img = (f'<img src="{url}" alt="" width="48" height="48" loading="lazy" decoding="async">'
               if url else "")
        rows.append(
            f'<li class="ing" data-i="{i}" role="checkbox" tabindex="0" aria-checked="false"'
            + (" hidden" if i >= 5 else "") + ">"
            + img
            + f'<span class="qty">{fmt_qty(ing["quantity"])}{unit}</span>'
            + f'<span class="nm">{esc(ing["name"]["kr" if ko() else "en"])}</span>'
            + '<span class="tick">✓</span></li>'
        )

    N = recipe["nutrition"]
    divider = (ICONS / "divider-v.svg").read_text()
    NK = ("칼로리", "지방", "탄수화물", "단백질") if ko() else ("CALORIES", "FAT", "CARBS", "PROTEIN")
    nutri = divider.join([
        f'<div class="cell"><div class="k">{NK[0]}</div><div class="v">{N["kcal"]}</div></div>',
        f'<div class="cell"><div class="k">{NK[1]}</div><div class="v">{N["fat_g"]}g</div></div>',
        f'<div class="cell"><div class="k">{NK[2]}</div><div class="v">{N["carbs_g"]}g</div></div>',
        f'<div class="cell"><div class="k">{NK[3]}</div><div class="v">{N["protein_g"]}g</div></div>',
    ])
    step_word = "스텝" if ko() else "Step"

    clock = (ICONS / "clock.svg").read_text()
    step_html = []
    for i, s in enumerate(T["steps"]):
        badge = (f'<div class="step-badge">{clock}<span>{esc(s["badge"])}</span></div>'
                 if s.get("badge") else "")
        u = steps_img[i]
        step_html.append(
            f'<div class="step"><div class="s-label">{step_word} {i + 1}</div>'
            f'<div class="step-imgwrap"><img src="{u[STEP_WIDTHS[0]]}" srcset="{srcset(u)}" '
            f'sizes="(min-width:600px) 536px, calc(100vw - 48px)" width="660" height="440" '
            f'loading="lazy" decoding="async" alt="{step_word} {i + 1}">{badge}</div>'
            f"<p>{step_html_text(parts_all[i])}</p></div>"
        )

    subs = {}
    for icon in ICONS.glob("*.svg"):
        subs["__ICON_" + icon.stem.upper().replace("-", "_") + "__"] = icon.read_text()
    d = max(0.0, min(5.0, float(recipe.get("difficulty", 0))))
    full, half = int(d), (1 if d - int(d) >= 0.5 else 0)
    stars = "".join(
        subs["__ICON_STAR_FILLED__"] if i < full
        else subs["__ICON_STAR_HALF__"] if (half and i == full)
        else subs["__ICON_STAR_EMPTY__"]
        for i in range(5))

    head = (
        '<link rel="preload" href="assets/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>\n'
        '<link rel="preload" href="assets/fonts/playfair-display-latin.woff2" as="font" type="font/woff2" crossorigin>\n'
        f'<link rel="stylesheet" href="assets/{SHARED["css"]}">'
    )
    subs.update({
        "__HEAD_ASSETS__": head,
        "__ASSET_BASE__": "assets/",
        "__RECIPE_JS__": "assets/" + SHARED["js"],
        "__HERO__": f'{hero[HERO_WIDTHS[0]]}" srcset="{srcset(hero)}" '
                    f'sizes="(min-width:600px) 536px, calc(100vw - 48px)" width="660" height="660" fetchpriority="high',
        "__HERO_ALT__": attr(T["title"]),
        "__TITLE__": esc(T["title"]),
        "__CHIPS__": chips,
        "__ABOUT_PREVIEW__": esc(about["preview"]),
        "__ABOUT_FULL__": about_full,
        "__PREP__": fmt_time(recipe["prep_minutes"]),
        "__COOK__": fmt_time(recipe["cook_minutes"]),
        "__REST__": fmt_time(recipe.get("rest_minutes") or 0),
        "__SERVINGS__": str(recipe["base_servings"]),
        "__INGS__": "".join(rows),
        "__NUTRI__": nutri,
        "__STEPS__": "".join(step_html),
        "__DIFFICULTY__": stars,
        "__RECIPE_JSON__": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"),
    })
    page = (SRC / "page.html").read_text(encoding="utf-8")
    if ko():
        for a, b in PAGE_KO:
            if a not in page:
                raise SystemExit(f"페이지 틀에서 '{a}'를 못 찾았습니다 (한국어 바꾸기)")
            page = page.replace(a, b)
    for k, v in subs.items():
        page = page.replace(k, v)
    left = sorted(set(re.findall(r"__[A-Z_]+__", page)))
    if left:
        raise SystemExit(f"채우지 못한 자리: {left}")
    page = page.replace("<title>K-Food Kitchen</title>", f"<title>{esc(T['title'])} · K-Food Kitchen</title>")
    out = site / (f"{rid}.ko.html" if ko() else f"{rid}.html")
    out.write_text(page, encoding="utf-8")
    return out


def check_about_preview(recipe_path: pathlib.Path):
    r = json.loads(recipe_path.read_text(encoding="utf-8"))
    about = r["text"].get(LANG, {}).get("about_dish") or r["about_dish"]
    p, full = about["preview"], about["full"]
    problems = []
    if len(p) > 100:
        problems.append(f"미리보기가 {len(p)}자 (100자 넘음)")
    if full.startswith(p) and len(full) > len(p) and full[len(p)] not in " \n":
        problems.append("미리보기가 단어 중간에서 끊김")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recipes", nargs="+")
    ap.add_argument("--out", default="site")
    ap.add_argument("--lang", default="en", choices=("en", "ko"))
    a = ap.parse_args()
    global LANG
    LANG = a.lang
    site = (ROOT / a.out).resolve()
    site.mkdir(parents=True, exist_ok=True)
    reg_path = site / "assets" / "ingredients" / "index.json"
    registry = json.loads(reg_path.read_text()) if reg_path.exists() else {}
    SHARED.update(copy_shared(site))
    for rp in a.recipes:
        rp = pathlib.Path(rp)
        for p in check_about_preview(rp):
            print(f"[확인 필요] {rp.name}: {p}")
        out = build_recipe(rp, site, registry)
        print(f"built {out} ({out.stat().st_size // 1024} KB)")
    for w in RATIO_WARNINGS:
        print("[확인 필요] " + w)
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg_path.write_text(json.dumps(dict(sorted(registry.items())), ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""公開済み（status: published）の説教記事から、サイトのページを作り直す。

使い方:
  python tools/build.py            # ページを生成
  python tools/build.py --check    # 生成せず、記事データのチェックだけ

やること:
  1. content/sermons/*.json のうち status が "published" のものを日付の新しい順に読む
  2. site/sermons.html          … 最新の説教＋これまでの一覧
     site/sermon-YYYY-MM-DD.html … 1回分ずつの個別ページ
  3. site/index.html の「Message」カード（最新5件）を差し替える
     （<!--SERMON-CARDS:START--> と <!--SERMON-CARDS:END--> の間だけを書き換える）

任意の項目:
  - image        … 写真（site/ からの相対パス）。カードと記事の頭に表示
  - image_alt    … 写真の説明
  - scripture.text_ko / translation_ko … 韓国語の聖書本文（日韓併記）
  - sample: true … 表示確認用のサンプル。記事の頭とカードに「サンプル」と表示
  - title_ko / preacher_ko / scripture.ref_ko … 韓国語のタイトル・説教者・聖書箇所
  - intro_ko / points[].heading_ko / points[].body_ko / application_ko / title_ko
                 … 韓国語の全文（必須。2026-12-20 依頼者の決定で全文併記）。日本語の各段落の下に添える
  - summary_ko   … 以前の形式（韓国語の短いまとめ）。全文がない古い記事でだけ表示

公開の安全装置: 次のどれかがあると、その記事は公開せずに止まる
  - 本文に「[要確認]」が残っている
  - scripture.verified が true でない（聖書本文を人が確認していない）
  - approved_by（承認した人）が空
  - 韓国語の全文（title_ko・intro_ko・各 point の heading_ko/body_ko・application_ko）が欠けている
"""
import argparse
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content" / "sermons"
SITE = ROOT / "site"
TEMPLATE = ROOT / "templates" / "sermon_page.html"
YOUTUBE = "https://www.youtube.com/channel/UCvT4we_DUOTJrDzo_u7gYMg"
CARD_BG = ["#E8EEF2", "#F2EBDF", "#E3EBE1", "#EFE7DA"]
ARROW = '<svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M1 7h12M8 2l5 5-5 5"/></svg>'

e = lambda s: html.escape(str(s or ""), quote=True)


def split_p(text: str) -> list:
    return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]


def paras(text: str, cls: str = "body") -> str:
    return "".join(f'<p class="{cls}">{e(p).replace(chr(10), "<br>")}</p>' for p in split_p(text))


def bi(ja: str, ko: str = "") -> str:
    """日本語の段落の下に、対応する韓国語の段落を添える。段落数が違うときは、日本語のあとにまとめて置く。"""
    j, k = split_p(ja), split_p(ko)
    if not k:
        return paras(ja)
    one = lambda t, c: f'<p class="{c}">{e(t).replace(chr(10), "<br>")}</p>'
    if len(j) == len(k):
        return "".join(one(a, "body") + one(b, "body ko-p") for a, b in zip(j, k))
    return "".join(one(a, "body") for a in j) + "".join(one(b, "body ko-p") for b in k)


SERVICE_KO = {"主日礼拝": "주일예배"}


def kr(t: str) -> str:
    return f'<span class="kr">{e(t)}</span>' if t else ""


def dot(d: str) -> str:
    return d.replace("-", ".")


def problems(s: dict) -> list:
    out = []
    for k in ["date", "title", "preacher", "intro", "points", "application"]:
        if not s.get(k):
            out.append(f"{k} が空です")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s.get("date", "")):
        out.append("date は YYYY-MM-DD 形式にしてください")
    sc = s.get("scripture") or {}
    if not sc.get("ref"):
        out.append("scripture.ref（聖書箇所）が空です")
    if (sc.get("text") or sc.get("text_ko")) and not sc.get("verified"):
        out.append("scripture.verified が true ではありません（聖書本文を聖書と照らして確認してください）")
    if "[要確認]" in json.dumps(s, ensure_ascii=False):
        out.append("「[要確認]」が残っています")
    # 韓国語は全文を併記する（2026-12-20 依頼者の決定）
    for k in ["title_ko", "intro_ko", "application_ko"]:
        if not s.get(k):
            out.append(f"{k}（韓国語）が空です")
    for i, pt in enumerate(s.get("points") or [], 1):
        for k in ["heading_ko", "body_ko"]:
            if not pt.get(k):
                out.append(f"points の {i} 番目の {k}（韓国語）が空です")
    if not s.get("approved_by"):
        out.append("approved_by（公開を承認した人）が空です")
    return out


def load(check_only: bool):
    items, bad = [], False
    for p in sorted(CONTENT.glob("*.json")):
        if p.name.startswith("_"):
            continue
        s = json.loads(p.read_text(encoding="utf-8"))
        if s.get("status") != "published":
            continue
        errs = problems(s)
        if errs:
            bad = True
            print(f"× {p.name}: 公開できません")
            for x in errs:
                print(f"   - {x}")
            continue
        items.append(s)
        if check_only:
            print(f"○ {p.name}")
    items.sort(key=lambda s: s["date"], reverse=True)
    return items, bad


def read_min(s: dict) -> int:
    txt = "".join([s.get("intro") or "", s.get("application") or ""] + [p.get("body") or "" for p in s.get("points") or []])
    return max(1, round(len(re.sub(r"\s", "", txt)) / 500))


def article(s: dict) -> str:
    sc = s.get("scripture") or {}
    tr = f"（{e(sc.get('translation'))}）" if sc.get("translation") else ""
    out = []
    if s.get("sample"):
        out.append('<p class="sample-note rv"><b class="en">Sample</b>表示確認用のサンプル記事です。実際の礼拝で語られた説教ではありません。'
                   '<span class="ko">표시 확인용 샘플 글입니다. 실제 예배에서 전해진 설교가 아닙니다.</span></p>')
    out += [f'<div class="meta en rv"><span>{e(dot(s["date"]))}</span><span>{e(s.get("service") or "主日礼拝")}</span>'
            f'<span>聖書：{e(sc.get("ref"))}</span><span>説教：{e(s["preacher"])}</span><span>約{read_min(s)}分で読めます</span></div>',
            f'<div class="meta meta-ko kr rv"><span>{e(SERVICE_KO.get(s.get("service") or "主日礼拝", ""))}</span>'
            f'<span>성경: {e(sc.get("ref_ko") or sc.get("ref"))}</span>'
            + (f'<span>설교: {e(s["preacher_ko"])}</span>' if s.get("preacher_ko") else "")
            + (f'<span>약 {read_min(s)}분</span>' if s.get("intro_ko") else "") + '</div>',
            f'<h1 class="rv">{e(s["title"])}' + (f'<span class="kr">{e(s["title_ko"])}</span>' if s.get("title_ko") else "") + '</h1>']
    if s.get("image"):
        out.append(f'<figure class="post-img rv"><img src="{e(s["image"])}" alt="{e(s.get("image_alt"))}" decoding="async"></figure>')
    if sc.get("text") or sc.get("text_ko"):
        v = '<div class="verse rv"><small class="en">Today\'s Word</small>'
        if sc.get("text"):
            v += f'<p>{e(sc["text"])}</p><small>{e(sc.get("ref"))}{tr}</small>'
        if sc.get("text_ko"):
            trk = f"（{e(sc.get('translation_ko'))}）" if sc.get("translation_ko") else ""
            v += f'<p class="kr v-ko">{e(sc["text_ko"])}</p><small class="kr">{e(sc.get("ref_ko") or sc.get("ref"))}{trk}</small>'
        out.append(v + '</div>')
    out.append(f'<div class="rv"><h2>はじめに<span class="kr">들어가며</span></h2>{bi(s["intro"], s.get("intro_ko"))}</div>')
    for i, pt in enumerate(s.get("points") or [], 1):
        out.append(f'<div class="rv"><h2><span class="en pt-no">Point {i:02d}</span>{e(pt.get("heading"))}{kr(pt.get("heading_ko"))}</h2>'
                   f'{bi(pt.get("body"), pt.get("body_ko"))}</div>')
    out.append(f'<div class="apply rv"><h2>今週を生きるために<span class="kr">이번 주를 살아가며</span></h2>{bi(s["application"], s.get("application_ko"))}</div>')
    if s.get("summary_ko") and not s.get("intro_ko"):
        out.append(f'<div class="kr-sum rv"><h2 class="kr">한국어 요약</h2>{paras(s["summary_ko"], "body kr")}</div>')
    yt = s.get("youtube_url") or YOUTUBE
    label = "Watch this service" if s.get("youtube_url") else "Watch on YouTube"
    out.append(f'<a class="more rv" href="{e(yt)}" target="_blank" rel="noopener" data-magnetic>'
               f'<span>{label}</span><span class="circ">{ARROW}</span></a>')
    return "\n".join(out)


def archive(items, current: str) -> str:
    rows = []
    for s in items[:12]:
        if s["date"] == current:
            continue
        rows.append(f'<li><a href="sermon-{s["date"]}.html"><span><span class="en" style="color:var(--muted);font-size:13px;display:block">'
                    f'{e(dot(s["date"]))}</span>{e(s["title"])}{"（サンプル）" if s.get("sample") else ""}{f'<span class="kr" style="display:block;font-size:13px;color:var(--muted)">{e(s["title_ko"])}</span>' if s.get("title_ko") else ""}</span><span class="en">→</span></a></li>')
    return "".join(rows) or '<li><a href="sermons.html"><span>まだ過去の記事はありません</span><span class="en">→</span></a></li>'


def page(tpl: str, s: dict, items) -> str:
    desc = (s.get("intro") or "").replace("\n", " ")[:110]
    return (tpl.replace("{{PAGE_TITLE}}", e(f'{s["title"]}｜説教ブログ・설교 블로그｜在日大韓基督教会 福岡中央教会'))
               .replace("{{PAGE_DESC}}", e(desc))
               .replace("{{ARTICLE}}", article(s))
               .replace("{{ARCHIVE}}", archive(items, s["date"])))


def card(s: dict, i: int) -> str:
    bg = CARD_BG[i % len(CARD_BG)]
    if s.get("image"):
        pic = f'<img src="{e(s["image"])}" alt="" width="800" height="600" loading="lazy" decoding="async">'
    else:
        pic = (f'<svg aria-hidden="true" viewBox="0 0 800 600" preserveAspectRatio="xMidYMid slice"><rect width="800" height="600" fill="{bg}"/>'
               f'<path d="M260 380Q400 300 540 380V420Q400 340 260 420Z" fill="#FFFFFF"/><circle cx="{560 - i * 40}" cy="180" r="60" fill="#FBEFD3"/></svg>')
    tag = '<span class="card-tag en">Sample</span>' if s.get("sample") else ""
    sc = s.get("scripture") or {}
    ref = sc.get("ref", "")
    svc = s.get("service") or "主日礼拝"
    tko = f'<span class="kr card-ko">{e(s["title_ko"])}</span>' if s.get("title_ko") else ""
    rko = f'<span class="kr card-ko">{e(sc["ref_ko"])}</span>' if sc.get("ref_ko") else ""
    return (f'\n<a class="card" href="sermon-{s["date"]}.html" data-cursor="Read">\n<div class="card-img">{pic}{tag}</div>\n'
            f'<div class="card-meta"><span class="en">{e(dot(s["date"]))}</span><span>{e(svc)}　{kr(SERVICE_KO.get(svc, ""))}</span></div>\n'
            f'<p class="card-title">{e(s["title"])}{tko}</p><p class="card-sub">{e(ref)}{rko}</p></a>')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    items, bad = load(a.check)
    if a.check:
        print(f"公開対象: {len(items)} 件" + ("（問題のある記事があります）" if bad else ""))
        return 1 if bad else 0
    if not items:
        print("公開済み（status: published）の記事がありません。ページは変更しませんでした。")
        return 1 if bad else 0
    tpl = TEMPLATE.read_text(encoding="utf-8")
    for s in items:
        (SITE / f'sermon-{s["date"]}.html').write_text(page(tpl, s, items), encoding="utf-8")
    (SITE / "sermons.html").write_text(page(tpl, items[0], items), encoding="utf-8")

    idx_path = SITE / "index.html"
    idx = idx_path.read_text(encoding="utf-8")
    start, end = "<!--SERMON-CARDS:START-->", "<!--SERMON-CARDS:END-->"
    if start in idx and end in idx:
        cards = "".join(card(s, i) for i, s in enumerate(items[:5])) + "\n"
        idx = idx[: idx.index(start) + len(start)] + cards + idx[idx.index(end):]
        idx_path.write_text(idx, encoding="utf-8")
    else:
        print("※ index.html に SERMON-CARDS の目印が見つからないため、トップのカードは更新していません。")
    print(f"完了: {len(items)} 件の記事からページを作りました（最新: {items[0]['date']} {items[0]['title']}）")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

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

公開の安全装置: 次のどれかがあると、その記事は公開せずに止まる
  - 本文に「[要確認]」が残っている
  - scripture.verified が true でない（聖書本文を人が確認していない）
  - approved_by（承認した人）が空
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


def paras(text: str, cls: str = "body") -> str:
    parts = [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    return "".join(f'<p class="{cls}">{e(p).replace(chr(10), "<br>")}</p>' for p in parts)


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
    if sc.get("text") and not sc.get("verified"):
        out.append("scripture.verified が true ではありません（聖書本文を聖書と照らして確認してください）")
    if "[要確認]" in json.dumps(s, ensure_ascii=False):
        out.append("「[要確認]」が残っています")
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


def article(s: dict) -> str:
    sc = s.get("scripture") or {}
    tr = f"（{e(sc.get('translation'))}）" if sc.get("translation") else ""
    out = [f'<div class="meta en rv"><span>{e(dot(s["date"]))}</span><span>{e(s.get("service") or "主日礼拝")}</span>'
           f'<span>聖書：{e(sc.get("ref"))}</span><span>説教：{e(s["preacher"])}</span></div>',
           f'<h1 class="rv">{e(s["title"])}</h1>']
    if sc.get("text"):
        out.append(f'<div class="verse rv"><small class="en">Today\'s Word</small><p>{e(sc["text"])}</p>'
                   f'<small>{e(sc.get("ref"))}{tr}</small></div>')
    out.append(f'<div class="rv"><h2>はじめに</h2>{paras(s["intro"])}</div>')
    for i, pt in enumerate(s.get("points") or [], 1):
        out.append(f'<div class="rv"><h2>ポイント{i}　{e(pt.get("heading"))}</h2>{paras(pt.get("body"))}</div>')
    out.append(f'<div class="rv"><h2>今週を生きるために</h2>{paras(s["application"])}</div>')
    if s.get("summary_ko"):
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
                    f'{e(dot(s["date"]))}</span>{e(s["title"])}</span><span class="en">→</span></a></li>')
    return "".join(rows) or '<li><a href="sermons.html"><span>まだ過去の記事はありません</span><span class="en">→</span></a></li>'


def page(tpl: str, s: dict, items) -> str:
    desc = (s.get("intro") or "").replace("\n", " ")[:110]
    return (tpl.replace("{{PAGE_TITLE}}", e(f'{s["title"]}｜説教ブログ｜在日大韓基督教会 福岡中央教会'))
               .replace("{{PAGE_DESC}}", e(desc))
               .replace("{{ARTICLE}}", article(s))
               .replace("{{ARCHIVE}}", archive(items, s["date"])))


def card(s: dict, i: int) -> str:
    bg = CARD_BG[i % len(CARD_BG)]
    pic = (f'<svg aria-hidden="true" viewBox="0 0 800 600" preserveAspectRatio="xMidYMid slice"><rect width="800" height="600" fill="{bg}"/>'
           f'<path d="M260 380Q400 300 540 380V420Q400 340 260 420Z" fill="#FFFFFF"/><circle cx="{560 - i * 40}" cy="180" r="60" fill="#FBEFD3"/></svg>')
    ref = (s.get("scripture") or {}).get("ref", "")
    return (f'\n<a class="card" href="sermon-{s["date"]}.html" data-cursor="Read">\n<div class="card-img">{pic}</div>\n'
            f'<div class="card-meta"><span class="en">{e(dot(s["date"]))}</span><span>{e(s.get("service") or "主日礼拝")}</span></div>\n'
            f'<p class="card-title">{e(s["title"])}</p><p class="card-sub">{e(ref)}</p></a>')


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

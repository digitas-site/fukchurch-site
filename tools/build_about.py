#!/usr/bin/env python3
"""教会紹介ページ（site/about.html）と 404 ページ（site/404.html）を作る。

使い方:
  python tools/build_about.py

材料:
  - templates/sermon_page.html … 見た目（ヘッダー、メニュー、フッター、動き）を共有する
  - data/church.json           … 教会の基本情報、教団・地方会の要約
  - data/history.json          … 沿革

方針（CLAUDE.md「守ること」）:
  - data/ にある事実だけを使う。わからない所は [ ] のまま残す。
  - 牧師のごあいさつ全文、教団・地方会紹介の全文は、教会の了承が出てから載せる。
    それまでは要約と、現サイトの該当ページへのリンクにとどめる。
  - 役員・執事の個人名一覧は載せない。
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
TEMPLATE = ROOT / "templates" / "sermon_page.html"
church = json.loads((ROOT / "data" / "church.json").read_text(encoding="utf-8"))
history = json.loads((ROOT / "data" / "history.json").read_text(encoding="utf-8"))
greeting = json.loads((ROOT / "data" / "greeting.json").read_text(encoding="utf-8"))

e = lambda s: html.escape(str(s or ""), quote=True)
ARROW = '<svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M1 7h12M8 2l5 5-5 5"/></svg>'

# 現サイトの入力ミスと思われる年（教会に確認中）。確認が取れたら data/history.json を直し、ここを空にする。
UNCONFIRMED_YEARS = {1990, 2000}

EXTRA_CSS = """
<style>
/* about */
.ab-sec{padding:clamp(80px,10vw,140px) 0;border-bottom:1px solid var(--line)}
.ab-sec:last-of-type{border-bottom:0}
.ab-grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px;align-items:start}
.ab-hd{grid-column:1/5;position:sticky;top:120px}
.ab-body{grid-column:6/13;display:flex;flex-direction:column;gap:32px}
@media (max-width:900px){.ab-hd,.ab-body{grid-column:1/-1;position:static}}
.ab-hd .en{font-size:clamp(36px,5vw,64px);line-height:1.1}
.ab-hd h2{margin:8px 0 0;font-size:15px;font-weight:500;color:var(--muted);letter-spacing:.2em}
.facts{margin:0;border-top:1px solid var(--line)}
.facts div{display:grid;grid-template-columns:9em 1fr;gap:16px;padding:18px 0;border-bottom:1px solid var(--line)}
.facts dt{color:var(--muted)}.facts dd{margin:0}
@media (max-width:600px){.facts div{grid-template-columns:1fr;gap:2px}}
.note{font-size:14px;color:var(--muted);background:var(--bg2);padding:20px 24px;margin:0}
.greet-top{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px;align-items:end;margin-bottom:clamp(40px,5vw,64px)}
.greet-top>.ab-hd{grid-column:1/6}.greet-top>div:last-child{grid-column:6/13}
@media (max-width:900px){.greet-top>.ab-hd,.greet-top>div:last-child{grid-column:1/-1}}
.greet{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(20px,3vw,40px);align-items:start}
@media (max-width:900px){.greet{grid-template-columns:1fr}}
.letter{background:var(--bg);padding:clamp(28px,4vw,56px);display:flex;flex-direction:column;gap:1.1em;font-size:15.5px;line-height:2.1;border-top:2px solid var(--accent)}
.letter p{margin:0}
.letter.kr{font-family:'Noto Sans KR',sans-serif;letter-spacing:.01em;word-break:keep-all}
.letter-lang{font-size:13px;letter-spacing:.2em;color:var(--accent);margin-bottom:.4em}
.letter .sign{margin-top:1em;padding-top:1.2em;border-top:1px solid var(--line);text-align:right;color:var(--ink);font-weight:500}
.org{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}
@media (max-width:700px){.org{grid-template-columns:1fr}}
.org-card{background:var(--bg2);padding:clamp(28px,3vw,40px);display:flex;flex-direction:column;gap:16px}
.org-card .en{font-size:clamp(22px,2.4vw,30px);line-height:1.3}
.org-card h3{margin:0;font-size:18px;letter-spacing:.1em}
.org-card .body{font-size:15px}
/* timeline */
.decades{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 40px;padding:0;list-style:none}
.decades a{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:8px 18px;font-size:15px;transition:background .4s,color .4s,border-color .4s}
.decades a:hover,.decades a.on{background:var(--accent);color:#FFFFFF;border-color:var(--accent)}
.tl{list-style:none;margin:0;padding:0;position:relative}
.tl::before{content:"";position:absolute;left:104px;top:0;bottom:0;width:1px;background:var(--line)}
.tl-y{display:grid;grid-template-columns:104px 1fr;gap:0 32px;padding:28px 0;scroll-margin-top:120px}
.tl-y .yr{font-family:'Marcellus',serif;font-size:clamp(26px,3vw,34px);line-height:1.2;position:relative}
.tl-y .yr::after{content:"";position:absolute;right:-5px;top:.45em;width:9px;height:9px;border-radius:50%;background:var(--bg);border:1px solid var(--accent);transition:background .6s}
.tl-y.in .yr::after{background:var(--accent)}
.tl-y ul{list-style:none;margin:0;padding:0 0 0 8px;display:flex;flex-direction:column;gap:6px}
.tl-y li{display:grid;grid-template-columns:3.2em 1fr;gap:8px}
.tl-y li .m{font-family:'Marcellus',serif;color:var(--muted)}
.tl-y li .ko{font-size:.86em;margin-top:0;line-height:1.7}
.tl-y ul{gap:10px}
.tl-y li.chk{display:block;font-size:13px;color:var(--accent);margin-top:4px}
@media (max-width:600px){.tl::before{left:0}.tl-y{grid-template-columns:1fr;padding-left:24px}.tl-y .yr::after{left:-28px;right:auto}}
</style>
</head>"""


def head(tpl: str, title: str, desc: str) -> str:
    return (tpl.replace("{{PAGE_TITLE}}", e(title))
               .replace("{{PAGE_DESC}}", e(desc))
               .replace("</style>\n</head>", "</style>" + EXTRA_CSS, 1))


def replace_main(tpl: str, inner: str) -> str:
    start = tpl.index('<main id="top">') + len('<main id="top">')
    end = tpl.index('<div class="contact">')
    return tpl[:start] + "\n" + inner + "\n" + tpl[end:]


def more(href: str, label: str, ext: bool = False) -> str:
    t = ' target="_blank" rel="noopener"' if ext else ""
    return f'<a class="more rv" href="{e(href)}"{t}><span>{label}</span><span class="circ">{ARROW}</span></a>'


def letter(g: dict, label: str, lang: str) -> str:
    """牧師のごあいさつ。文言は data/greeting.json のまま（段落の区切りだけ整える）。"""
    sep = "" if lang == "ja" else " "
    cls = "" if lang == "ja" else ' kr'
    ps = "".join(f'<p>{e(sep.join(para))}</p>' for para in g["paragraphs"])
    return (f'<article class="letter{cls} rv" lang="{lang}"><span class="letter-lang">{label}</span>'
            f'{ps}<p class="sign">{e(g["signature"])}</p></article>')


def timeline() -> str:
    years = sorted(history["years"], key=lambda y: y["year"])
    decades = sorted({y["year"] // 10 * 10 for y in years})
    nav = "".join(f'<li><a href="#y{d if d > years[0]["year"] else years[0]["year"]}" class="en">{d}s</a></li>' for d in decades)
    rows = []
    for y in years:
        ev = "".join(f'<li><span class="m">{int(x["month"]):02d}</span><span>{e(x["text"])}'
                     + (f'<span class="ko" lang="ko">{e(x["text_ko"])}</span>' if x.get("text_ko") else "")
                     + '</span></li>' for x in y["events"])
        chk = ('<li class="chk">※この年の記録は現在、教会に確認しています。<span class="ko">※이 해의 기록은 현재 교회에 확인하고 있습니다.</span></li>'
               if y["year"] in UNCONFIRMED_YEARS else "")
        rows.append(f'<li class="tl-y rv" id="y{y["year"]}"><span class="yr">{y["year"]}</span><ul>{ev}{chk}</ul></li>')
    # 2021年以降の記録は現サイトにない
    rows.append('<li class="tl-y rv" id="y2021"><span class="yr">2021–</span><ul><li><span class="m">—</span><span>[2021年以降の歩みは準備中です]<span class="ko">[2021년 이후의 발자취는 준비 중입니다]</span></span></li></ul></li>')
    return f'<ul class="decades" aria-label="年代で移動">{nav}</ul><ol class="tl">{"".join(rows)}</ol>'


def about(tpl: str) -> str:
    c = church
    lt = c["long_texts"]
    langs = "・".join(["日本語", "韓国語"])
    founded = c["founded"].split("-")
    founded_ja = f"{int(founded[0])}年{int(founded[1])}月{int(founded[2])}日"
    since = c["pastor"]["since"].split("（")[0].split("-")
    inner = f"""
<div class="page-hd"><div class="wrap">
<div class="sec-hd" style="margin:0"><span class="en split">About</span><h2>教会について<span class="kr">교회 소개</span></h2></div>
<p class="lead split" style="margin-top:40px">ふたつのことばで、<br>ひとつの礼拝を。</p>
<p class="lead-ko rv">두 언어로, 하나의 예배를.</p>
<p class="body rv" style="margin-top:24px">{e(c["name"]["full_ja"])}のあらまし、牧師のごあいさつ、所属する教団と地方会、そして{founded[0]}年からの歩みをご紹介します。<span class="ko">후쿠오카중앙교회의 개요, 목사 인사말, 소속 교단과 지방회, 그리고 1985년부터의 발자취를 소개합니다.</span></p>
</div></div>

<section class="ab-sec" id="overview" style="padding-top:clamp(64px,8vw,112px)">
<div class="wrap ab-grid">
<div class="ab-hd"><span class="en split">Overview</span><h2>教会の概要<span class="kr">교회 개요</span></h2></div>
<div class="ab-body">
<dl class="facts rv">
<div><dt>名称<span class="ko">명칭</span></dt><dd>{e(c["name"]["full_ja"])}<br><span class="kr" style="color:var(--muted)">{e(c["denomination"]["ko"])} {e(c["name"]["ko"])}</span></dd></div>
<div><dt>創立<span class="ko">창립</span></dt><dd>{founded_ja}<span class="ko">{int(founded[0])}년 {int(founded[1])}월 {int(founded[2])}일</span></dd></div>
<div><dt>所属<span class="ko">소속</span></dt><dd>{e(c["denomination"]["ja"])} {e(c["denomination"]["regional"]["ja"])}<span class="ko">재일대한기독교회(KCCJ) 서남지방회</span></dd></div>
<div><dt>{e(c["pastor"]["title_ja"])}<span class="ko">담임목사</span></dt><dd>{e(c["pastor"]["name_ja"][0])} {e(c["pastor"]["name_ja"][1:])} 牧師 <span class="kr" style="color:var(--muted);margin-left:6px">{e(c["pastor"]["name_ko"])}</span></dd></div>
<div><dt>礼拝のことば<span class="ko">예배 언어</span></dt><dd>{langs}（説教は両方のことばで）<span class="ko">일본어・한국어 (설교는 두 언어로)</span></dd></div>
<div><dt>集う人々<span class="ko">함께하는 사람들</span></dt><dd>{e(c["members_background"])}<span class="ko">일본에서 태어난 한국 국적의 분, 한국에서 오신 분, 일본 국적의 분 등</span></dd></div>
<div><dt>所在地<span class="ko">주소</span></dt><dd>〒{e(c["address"]["postal"])} {e(c["address"]["ja"])}<span class="ko">{e(c["address"]["ko"])}</span>TEL <a href="tel:{c["tel"].replace("-", "")}">{e(c["tel"])}</a></dd></div>
<div><dt>最寄り駅<span class="ko">가까운 역</span></dt><dd>{e(c["nearest_station"]["ja"])}<span class="ko">{e(c["nearest_station"]["ko"])}</span><a href="{e(c["map_url"])}" target="_blank" rel="noopener" style="display:inline-block;margin-top:6px;border-bottom:1px solid currentColor;font-family:inherit">Googleマップで見る　<span class="kr">구글 지도에서 보기</span></a></dd></div>
<div><dt>駐車場<span class="ko">주차장</span></dt><dd>{e(c["parking"]["ja"])}<span class="ko">{e(c["parking"]["ko"])}</span></dd></div>
</dl>
{more("index.html#worship", "礼拝のご案内　예배 안내")}
</div>
</div>
</section>

<section class="ab-sec" id="greeting" style="background:var(--bg2)">
<div class="wrap">
<div class="greet-top">
<div class="ab-hd" style="position:static"><span class="en split">Greeting</span><h2>牧師のごあいさつ<span class="kr">목사 인사말</span></h2></div>
<div><p class="lead split">日本で暮らす、すべての方を<br>心から歓迎いたします。</p>
<p class="lead-ko rv">일본에서 살아가는 모든 분을 진심으로 환영합니다.</p></div>
</div>
<div class="greet">
{letter(greeting["ja"], "日本語", "ja")}
{letter(greeting["ko"], "한국어", "ko")}
</div>
</div>
</section>

<section class="ab-sec" id="kccj">
<div class="wrap ab-grid">
<div class="ab-hd"><span class="en split">Our Family</span><h2>教団と地方会<span class="kr">교단과 지방회</span></h2></div>
<div class="ab-body">
<div class="org">
<div class="org-card rv"><span class="en" style="display:flex;align-items:center;gap:14px"><img src="assets/img/kccj-emblem.webp" alt="在日大韓基督教会の紋章" width="97" height="120" style="width:auto;height:44px" loading="lazy" decoding="async">KCCJ</span><h3>{e(c["denomination"]["ja"])}</h3><p class="kr" style="margin:0;color:var(--muted);font-size:14px">{e(c["denomination"]["ko"])}</p>
<p class="body">1908年の東京での教会設立に始まり、戦後に新たな歩みを始めた教団です。マイノリティとしての歩み、教派をこえた交わり、多様性を大切にしています。<span class="ko">1908년 도쿄에서의 교회 설립으로 시작되어, 전후에 새로운 출발을 한 교단입니다. 소수자로서의 걸음, 교파를 넘어선 교제, 다양성을 소중히 여깁니다.</span></p>
{more(c["denomination"]["urls"]["kccj"], '教団のサイト　<span class="kr">교단 홈페이지</span>', ext=True)}</div>
<div class="org-card rv"><span class="en">Seinan</span><h3>{e(c["denomination"]["regional"]["ja"])}</h3><p class="kr" style="margin:0;color:var(--muted);font-size:14px">{e(c["denomination"]["regional"]["ko"])}</p>
<p class="body">九州・山口の一部・沖縄の11の教会が集う地方会です。1月の正初査経会、4月の総会、夏期修養会、12月のクリスマス連合音楽礼拝などを、ともに行っています。<span class="ko">규슈・야마구치 일부・오키나와의 11개 교회가 함께하는 지방회입니다. 1월 정초사경회, 4월 총회, 하계수양회, 12월 성탄 연합음악예배 등을 함께 하고 있습니다.</span></p>
{more(c["denomination"]["urls"]["seinan"], '地方会のページ　<span class="kr">지방회 페이지</span>', ext=True)}</div>
</div>
<p class="note rv">[教団・地方会の紹介文（辛治善牧師によるまとめ）の全文は、教会の了承をいただいてから掲載します]<span class="ko">[교단・지방회 소개글(신치선 목사 정리)의 전문은 교회의 승낙을 받은 후 게재합니다]</span></p>
</div>
</div>
</section>

<section class="ab-sec" id="history" style="background:var(--bg2)">
<div class="wrap ab-grid">
<div class="ab-hd"><span class="en split">History</span><h2>教会の歩み<span class="kr">교회 연혁</span></h2></div>
<div class="ab-body">
<p class="body rv">{founded[0]}年の創立から{history["years"][0]["year"]}年までの、おもな出来事です。（現サイト「35年の歩み」より）<span class="ko">창립부터 2020년까지의 주요 발자취입니다. (기존 홈페이지 「35년의 발자취」에서)</span></p>
{timeline()}
</div>
</div>
</section>
"""
    page = head(tpl, "教会について・교회 소개｜在日大韓基督教会 福岡中央教会", "在日大韓基督教会 福岡中央教会の概要、牧師のごあいさつ、所属する教団と地方会、1985年からの歩み。")
    page = replace_main(page, inner)
    # 年代ボタン：見ている年代に印を付ける（動きを止める設定でも問題ない、色の切り替えだけ）
    script = """<script>
(function(){var b=[].slice.call(document.querySelectorAll('.decades a'));if(!b.length||!('IntersectionObserver' in window))return;
var io=new IntersectionObserver(function(es){es.forEach(function(x){if(!x.isIntersecting)return;var y=parseInt(x.target.id.slice(1),10);var d=Math.floor(y/10)*10;
b.forEach(function(a){a.classList.toggle('on',a.textContent===d+'s')});x.target.classList.add('in')})},{rootMargin:'-45% 0px -50% 0px'});
[].slice.call(document.querySelectorAll('.tl-y')).forEach(function(r){io.observe(r)});})();
</script>
</body>"""
    return page.replace("</body>", script, 1)


def notfound(tpl: str) -> str:
    inner = f"""
<div class="page-hd" style="border:0;min-height:70vh;display:flex;align-items:center"><div class="wrap">
<div class="sec-hd" style="margin:0"><span class="en split">404</span><h2>ページが見つかりません<span class="kr">페이지를 찾을 수 없습니다</span></h2></div>
<p class="body rv" style="margin-top:32px">お探しのページは、移動したか、なくなった可能性があります。<span class="ko">찾으시는 페이지가 이동되었거나 삭제되었을 수 있습니다.</span></p>
<div style="margin-top:40px">{more("index.html", "トップページへ　홈으로")}</div>
</div></div>
"""
    page = head(tpl, "ページが見つかりません・페이지를 찾을 수 없습니다｜在日大韓基督教会 福岡中央教会", "お探しのページは見つかりませんでした。")
    page = replace_main(page, inner)
    # GitHub Pages の 404 はどの階層でも同じファイルを返すので、リンクを絶対パス化しない代わりに <base> は付けない。
    return page


def main():
    tpl = TEMPLATE.read_text(encoding="utf-8")
    (SITE / "about.html").write_text(about(tpl), encoding="utf-8")
    (SITE / "404.html").write_text(notfound(tpl), encoding="utf-8")
    print("完了: site/about.html と site/404.html を作りました")


if __name__ == "__main__":
    main()

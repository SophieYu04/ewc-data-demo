#!/usr/bin/env python3
"""由 data/public/ 建置靜態福利網站到 site/。

本程式「只讀取公開資料」，不會讀取 data/private/，確保個人點數資料不會進入網站。
環境變數 SITE_URL：正式網址（用於 sitemap、canonical），例如
  https://<帳號>.github.io/<repo>  或  https://<名稱>.azurestaticapps.net
"""
import json
import os
import shutil
from datetime import date, timedelta
from html import escape
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "data" / "public"
SRC = ROOT / "src"
SITE = ROOT / "site"
SITE_URL = (os.environ.get("SITE_URL") or "https://example.github.io/welfare-demo").rstrip("/")
BASE_PATH = urlparse(SITE_URL).path.rstrip("/") + "/"
SITE_NAME = "樂活福利網（虛擬示範）"
TYPE_LABEL = {"percent": "折扣", "amount": "滿額折抵", "points": "點數兌換", "gift": "消費贈品"}


def load(name, key):
    return json.loads((PUBLIC / name).read_text("utf-8"))[key]


def page(title, body, depth, description, path, extra_head=""):
    up = "../" * depth
    canonical = f"{SITE_URL}/{path}"
    return f"""<!doctype html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{escape(canonical)}">
<link rel="stylesheet" href="{up}assets/css/style.css">
{extra_head}</head>
<body>
<a class="skip" href="#main">跳至主要內容</a>
<header class="topbar"><div class="wrap">
  <a class="brand" href="{up}index.html">🎁 {SITE_NAME}</a>
  <nav><a href="{up}index.html">所有優惠</a><a href="{up}category/index.html">分類</a><a href="{up}about.html">關於本站</a></nav>
</div></header>
<div class="notice">⚠️ 本站所有商店、優惠與內容皆為虛構測試資料，非真實商家。</div>
<main id="main" class="wrap">
{body}
</main>
<footer class="footer"><div class="wrap">© 2026 {SITE_NAME}・示範用途・公開福利資料 <a href="{up}data/offers.json">JSON</a> / <a href="{up}data/offers.csv">CSV</a></div></footer>
<script src="{up}assets/js/app.js" defer></script>
</body>
</html>
"""


def card(o, m, cat, up):
    search = " ".join([m["name"], m["branch"], o["title"], o["summary"], m["city"], m["district"],
                       cat["name"], " ".join(m["tags"]), TYPE_LABEL[o["discount_type"]]])
    return f"""<article class="card" data-cat="{cat['slug']}" data-city="{escape(m['city'])}" data-type="{o['discount_type']}"
  data-from="{o['valid_from']}" data-to="{o['valid_to']}" data-featured="{int(o['featured'])}" data-name="{escape(m['name'])}" data-id="{o['offer_id']}"
  data-search="{escape(search)}">
  <div class="card-top"><span class="pill">{cat['icon']} {escape(cat['name'])}</span><span class="status" data-status></span></div>
  <h3><a href="{up}offers/{o['offer_id']}.html">{escape(o['title'])}</a></h3>
  <p class="merchant">{escape(m['name'])}・{escape(m['branch'])}</p>
  <p class="muted">📍 {escape(m['city'])}{escape(m['district'])}　🏷️ {TYPE_LABEL[o['discount_type']]}</p>
  <p class="muted small">有效期間 {o['valid_from']} ～ {o['valid_to']}</p>
</article>"""


def main():
    cats = load("categories.json", "categories")
    merchants = {m["merchant_id"]: m for m in load("merchants.json", "merchants")}
    offers = load("offers.json", "offers")
    catmap = {c["slug"]: c for c in cats}

    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(SRC, SITE)
    (SITE / ".nojekyll").write_text("", "utf-8")
    (SITE / "data").mkdir()
    for f in ["categories.json", "merchants.json", "offers.json", "categories.csv", "merchants.csv", "offers.csv"]:
        shutil.copy(PUBLIC / f, SITE / "data" / f)

    urls = ["", "about.html", "category/index.html"]

    # 首頁：搜尋 + 篩選（卡片已預先輸出，JS 只負責篩選，關閉 JS 仍可瀏覽）
    cities = sorted({m["city"] for m in merchants.values()})
    chips = "".join(f'<button type="button" class="chip" data-chip="{c["slug"]}">{c["icon"]} {escape(c["name"])}</button>' for c in cats)
    city_opts = "".join(f'<option value="{escape(c)}">{escape(c)}</option>' for c in cities)
    type_opts = "".join(f'<option value="{k}">{v}</option>' for k, v in TYPE_LABEL.items())
    cards = "\n".join(card(o, merchants[o["merchant_id"]], catmap[merchants[o["merchant_id"]]["category"]], "") for o in offers)
    body = f"""<section class="hero">
  <h1>員工專屬特約優惠</h1>
  <p>全臺 {len(merchants)} 家特約商店、{len(offers)} 項福利優惠，依分類、縣市與優惠類型快速找到適合的福利。</p>
</section>
<section class="filters" aria-label="搜尋與篩選">
  <label class="search"><span class="sr">搜尋</span><input id="q" type="search" placeholder="搜尋商店、優惠、地區或關鍵字，例如：咖啡、臺中、兌換" autocomplete="off"></label>
  <div class="chips" role="group" aria-label="分類"><button type="button" class="chip active" data-chip="">全部</button>{chips}</div>
  <div class="row">
    <label>縣市 <select id="city"><option value="">全部縣市</option>{city_opts}</select></label>
    <label>優惠類型 <select id="type"><option value="">全部類型</option>{type_opts}</select></label>
    <label>排序 <select id="sort"><option value="featured">推薦優先</option><option value="ending">即將到期優先</option><option value="name">商店名稱</option></select></label>
    <label class="check"><input id="hideExpired" type="checkbox" checked> 隱藏已結束</label>
  </div>
  <p id="count" class="muted" aria-live="polite"></p>
</section>
<section id="grid" class="grid">
{cards}
</section>
<p id="empty" class="empty" hidden>找不到符合條件的優惠，請調整關鍵字或篩選條件。</p>"""
    (SITE / "index.html").write_text(page(SITE_NAME, body, 0, "虛擬員工福利特約商店與優惠示範網站", ""), "utf-8")

    # 分類頁
    (SITE / "category").mkdir()
    cat_links = []
    for c in cats:
        cos = [o for o in offers if merchants[o["merchant_id"]]["category"] == c["slug"]]
        cat_links.append(f'<a class="cat-tile" href="{c["slug"]}.html"><span>{c["icon"]}</span>{escape(c["name"])}<small>{len(cos)} 項優惠</small></a>')
        cards = "\n".join(card(o, merchants[o["merchant_id"]], c, "../") for o in cos)
        body = f"""<nav class="crumb"><a href="../index.html">首頁</a> › <a href="index.html">分類</a> › {escape(c['name'])}</nav>
<h1>{c['icon']} {escape(c['name'])}</h1><p class="muted">共 {len(cos)} 項優惠</p>
<section class="grid">{cards}</section>"""
        (SITE / "category" / f"{c['slug']}.html").write_text(
            page(f"{c['name']}｜{SITE_NAME}", body, 1, f"{c['name']}類特約商店員工優惠", f"category/{c['slug']}.html"), "utf-8")
        urls.append(f"category/{c['slug']}.html")
    body = f"""<nav class="crumb"><a href="../index.html">首頁</a> › 分類</nav><h1>福利分類</h1>
<section class="cat-grid">{''.join(cat_links)}</section>"""
    (SITE / "category" / "index.html").write_text(page(f"福利分類｜{SITE_NAME}", body, 1, "依分類瀏覽員工福利", "category/index.html"), "utf-8")

    # 個別優惠頁
    (SITE / "offers").mkdir()
    for o in offers:
        m = merchants[o["merchant_id"]]
        c = catmap[m["category"]]
        related = [x for x in offers if merchants[x["merchant_id"]]["category"] == c["slug"] and x["offer_id"] != o["offer_id"]][:3]
        rel = "\n".join(card(x, merchants[x["merchant_id"]], c, "../") for x in related)
        terms = "".join(f"<li>{escape(t)}</li>" for t in o["terms"])
        tags = "".join(f'<span class="tag">#{escape(t)}</span>' for t in m["tags"])
        detail = []
        if o["min_spend"]:
            detail.append(f"<dt>最低消費</dt><dd>NT${o['min_spend']:,}</dd>")
        if o["points_required"]:
            detail.append(f"<dt>所需點數</dt><dd>{o['points_required']:,} 點</dd>")
        ld = {
            "@context": "https://schema.org", "@type": "Offer", "name": o["title"], "description": o["summary"],
            "validFrom": o["valid_from"], "validThrough": o["valid_to"], "url": f"{SITE_URL}/offers/{o['offer_id']}.html",
            "offeredBy": {"@type": "LocalBusiness", "name": m["name"], "telephone": m["phone"],
                          "address": {"@type": "PostalAddress", "addressRegion": m["city"], "addressLocality": m["district"],
                                      "streetAddress": m["address"], "addressCountry": "TW"}},
        }
        body = f"""<nav class="crumb"><a href="../index.html">首頁</a> › <a href="../category/{c['slug']}.html">{escape(c['name'])}</a> › {escape(m['name'])}</nav>
<article class="offer card" data-from="{o['valid_from']}" data-to="{o['valid_to']}">
  <div class="card-top"><span class="pill">{c['icon']} {escape(c['name'])}</span><span class="status" data-status></span></div>
  <h1>{escape(o['title'])}</h1>
  <p class="merchant big">{escape(m['name'])}・{escape(m['branch'])}</p>
  <p class="lead">{escape(o['summary'])}</p>
  <div class="cols">
    <section><h2>優惠資訊</h2><dl>
      <dt>優惠編號</dt><dd>{o['offer_id']}</dd>
      <dt>優惠類型</dt><dd>{TYPE_LABEL[o['discount_type']]}</dd>
      {''.join(detail)}
      <dt>適用對象</dt><dd>{escape(o['eligibility'])}</dd>
      <dt>有效期間</dt><dd>{o['valid_from']} ～ {o['valid_to']}</dd>
    </dl>
    <h2>使用方式</h2><p>{escape(o['how_to_use'])}</p>
    <h2>注意事項</h2><ul>{terms}</ul></section>
    <section><h2>商店資訊</h2><dl>
      <dt>地址</dt><dd>{escape(m['address'])}</dd>
      <dt>電話</dt><dd>{escape(m['phone'])}</dd>
      <dt>營業時間</dt><dd>{escape(m['opening_hours'])}</dd>
      <dt>網站</dt><dd><a href="{escape(m['website'])}" rel="nofollow noopener">{escape(m['website'])}</a></dd>
    </dl><p class="muted">{escape(m['description'])}</p><p>{tags}</p></section>
  </div>
</article>
<h2>同分類其他優惠</h2><section class="grid">{rel}</section>"""
        head = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
        (SITE / "offers" / f"{o['offer_id']}.html").write_text(
            page(f"{o['title']}｜{m['name']}｜{SITE_NAME}", body, 1, o["summary"], f"offers/{o['offer_id']}.html", head), "utf-8")
        urls.append(f"offers/{o['offer_id']}.html")

    # 關於本站
    body = f"""<h1>關於本站</h1>
<p>本網站為員工福利平台的<strong>虛擬示範</strong>，所有商店、地址、電話與優惠皆為虛構，僅供開發、測試與展示。</p>
<h2>資料分離原則</h2>
<ul><li>本站只包含<strong>公開福利資料</strong>：分類、特約商店、優惠（可下載 <a href="data/merchants.json">商店 JSON</a>、<a href="data/offers.json">優惠 JSON</a>、<a href="data/offers.csv">優惠 CSV</a>）。</li>
<li>員工點數、點數到期日與交易紀錄屬<strong>個人資料</strong>，存放於專案的 <code>data/private/</code>，不會建置或部署到本站。</li>
<li>本站沒有登入功能，也不會顯示任何個人點數。</li></ul>
<h2>資料基準日</h2><p>2026-12-21。優惠狀態（進行中、即將到期、即將開始、已結束）依瀏覽當天日期即時計算。</p>"""
    (SITE / "about.html").write_text(page(f"關於本站｜{SITE_NAME}", body, 0, "本示範網站說明與資料分離原則", "about.html"), "utf-8")

    # 404（任何路徑都可能顯示，因此使用絕對路徑）
    nf = (page(f"找不到頁面｜{SITE_NAME}", f'<h1>找不到頁面</h1><p><a href="{BASE_PATH}index.html">回到首頁</a></p>', 0, "找不到頁面", "404.html")
          .replace('href="assets/', f'href="{BASE_PATH}assets/').replace('src="assets/', f'src="{BASE_PATH}assets/')
          .replace('href="index.html"', f'href="{BASE_PATH}index.html"').replace('href="category/', f'href="{BASE_PATH}category/')
          .replace('href="about.html"', f'href="{BASE_PATH}about.html"').replace('href="data/', f'href="{BASE_PATH}data/'))
    (SITE / "404.html").write_text(nf, "utf-8")

    lastmod = date(2026, 12, 21).isoformat()
    sm = "".join(f"  <url><loc>{SITE_URL}/{u}</loc><lastmod>{lastmod}</lastmod></url>\n" for u in urls)
    (SITE / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n', "utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", "utf-8")
    print(f"built site/: {len(urls)} pages in sitemap, SITE_URL={SITE_URL}")


if __name__ == "__main__":
    main()

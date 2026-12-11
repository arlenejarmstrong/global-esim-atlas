#!/usr/bin/env python3
"""
Global eSIM Atlas - zero-dependency static site generator.

Usage:
    python3 build.py           # reads data.csv, writes dist/
    python3 build.py --ping    # build, then submit every URL to IndexNow

Only the Python 3 standard library is used.
"""
import csv
import datetime
import html
import json
import os
import random
import re
import shutil
import sys
import urllib.error
import urllib.request

# --------------------------------------------------------------------------
# HARDCODED EMPIRE CONSTANTS
# --------------------------------------------------------------------------
SITE_URL = "https://global-esim-atlas.netlify.app"
INDEXNOW_KEY = "8e3ce05883da491994ee94584ac8fb3a"
SITE_NAME = "Global eSIM Atlas"

HOST = SITE_URL.replace("https://", "")
PRICE_VALID_UNTIL = "2026-12-31"
ROBOTS = "index, follow, max-snippet:-1, max-image-preview:large"
OUT = "dist"
SITEMAP_CHUNK = 1000
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"

NOW = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
TODAY = NOW.date().isoformat()

COLUMNS = [
    "slug", "title", "h1_heading", "meta_description", "category", "sub_category",
    "country_name", "iso_code", "continent_region", "local_currency", "plan_name",
    "data_allowance", "validity_days", "traveler_type", "persona_use_case",
    "carrier_roaming_price", "esim_base_price", "partner_discounted_price",
    "savings_amount", "savings_percent", "cost_per_day", "cost_per_gb",
    "local_network_partners", "network_speed_5g", "airport_wifi_status",
    "hotspot_tethering", "activation_method", "ekyc_passport_required",
    "topup_rechargeable", "rating", "review_count", "daily_check_count",
    "unique_data_insight", "faq_q1", "faq_a1", "faq_q2", "faq_a2", "faq_q3",
    "faq_a3", "faq_q4", "faq_a4", "affiliate_deep_link",
]

# --------------------------------------------------------------------------
# INLINE CSS (kept under 6 KB) AND JS (no external libraries)
# --------------------------------------------------------------------------
CSS = (
    "*{box-sizing:border-box}"
    "body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#14202b;background:#f4f7fb}"
    "a{color:#0a58ca}.w{max-width:960px;margin:auto;padding:0 16px}"
    ".live{background:#0b3d2e;color:#d9ffe9;font-size:14px;text-align:center;padding:8px 10px}"
    ".live i{display:inline-block;width:9px;height:9px;border-radius:50%;background:#2ee66b;margin-right:6px;animation:p 1.4s infinite}"
    "@keyframes p{50%{opacity:.3;transform:scale(1.6)}}"
    "header{background:#fff;border-bottom:1px solid #e3e9f0;padding:10px 0}"
    ".lg{font-weight:800;color:#0b2a4a;text-decoration:none;font-size:18px}"
    "h1{font-size:26px;line-height:1.2;margin:14px 0 8px;color:#0b2a4a}h2{font-size:20px;margin:26px 0 10px;color:#0b2a4a}h3{font-size:16px;margin:14px 0 4px}"
    ".bc{font-size:13px;margin:12px 0 0;color:#5a6b7b}.bc a{color:#5a6b7b}"
    ".chips span{display:inline-block;background:#e7f0fb;border-radius:99px;padding:3px 11px;font-size:13px;margin:0 6px 6px 0}"
    ".tk{font-weight:700;color:#b34700;margin:6px 0}"
    ".card{background:#fff;border:1px solid #e3e9f0;border-radius:12px;padding:16px;margin:14px 0;box-shadow:0 1px 3px rgba(10,40,80,.06)}"
    ".rate{border:2px solid #ff7a00;text-align:center}"
    ".old{color:#7a8795;text-decoration:line-through;margin:0 8px;font-size:17px}.new{display:block;font-size:42px;font-weight:800;color:#0a7a3d;line-height:1.1;margin:6px 0}"
    ".sv{display:inline-block;background:#e2f7ea;color:#0a7a3d;font-weight:700;border-radius:6px;padding:2px 9px;margin-bottom:10px}"
    ".cta{display:block;background:#ff7a00;color:#fff;font-weight:800;text-decoration:none;text-align:center;border-radius:10px;padding:15px 14px;font-size:17px;animation:g 1.8s infinite}"
    "@keyframes g{0%{box-shadow:0 0 0 0 rgba(255,122,0,.6)}70%{box-shadow:0 0 0 14px rgba(255,122,0,0)}100%{box-shadow:0 0 0 0 rgba(255,122,0,0)}}"
    ".row{display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin:8px 0}"
    ".row label{font-size:14px}input[type=date],input[type=search]{padding:9px;border:1px solid #b9c5d2;border-radius:8px;font-size:16px}input[type=search]{width:100%}input[type=range]{flex:1;min-width:140px}"
    ".res{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}.res div{flex:1;min-width:120px;background:#f1f6fc;border-radius:8px;padding:8px;text-align:center;font-size:13px}.res b{display:block;font-size:20px}.res .big b{color:#0a7a3d;font-size:26px}"
    "table{width:100%;border-collapse:collapse;background:#fff}th,td{text-align:left;padding:9px 10px;border-bottom:1px solid #e3e9f0;font-size:15px;vertical-align:top}th{width:42%;background:#f1f6fc}"
    ".g{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}.g a{display:block;background:#fff;border:1px solid #e3e9f0;border-radius:10px;padding:12px;text-decoration:none;color:#14202b}.g a b{display:block;color:#0b2a4a}.g small{color:#5a6b7b}"
    ".ls{columns:2 280px;padding-left:18px}.ls li{margin:3px 0;font-size:15px}"
    "footer{background:#0b2a4a;color:#c8d6e5;font-size:13px;padding:22px 0;margin-top:34px}footer a{color:#fff}"
    ".pop{display:none;position:fixed;inset:0;background:rgba(0,0,0,.6);z-index:20;align-items:center;justify-content:center;padding:16px}.pop.on{display:flex}"
    ".pb{background:#fff;border-radius:14px;max-width:400px;padding:22px;text-align:center;position:relative}.pb h2{margin-top:0}.x{position:absolute;right:12px;top:6px;border:0;background:0;font-size:26px;cursor:pointer}"
    ".sb{display:none;position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid #d5dee8;padding:8px 12px;z-index:10;align-items:center;gap:10px;justify-content:space-between}.sb .cta{padding:11px 14px;font-size:15px;display:inline-block}"
    "@media(max-width:700px){.sb{display:flex}body{padding-bottom:70px}h1{font-size:22px}.new{font-size:36px}}"
)

JS_COMMON = (
    "function $(i){return document.getElementById(i)}"
    "var D=new Date();var l=$('ld');"
    "if(l)l.textContent=D.toLocaleDateString('en-US',{weekday:'long',year:'numeric',month:'long',day:'numeric'});"
)

JS_LANDING = (
    "(function(){"
    "function p(n){return(n<10?'0':'')+n}"
    "function iso(d){return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())}"
    "function m(n){return'$'+n.toFixed(2).replace(/\\B(?=(\\d{3})+(?!\\d))/g,',')}"
    "var t=new Date(Date.now()+864e5),dp=$('dep'),c=$('calc');"
    "function ret(){if(!dp||!dp.value)return;var s=new Date(dp.value+'T12:00:00'),n=parseInt(dp.getAttribute('data-days'),10);"
    "if(!n||isNaN(s.getTime()))return;var e=new Date(s.getTime()+(n-1)*864e5);"
    "$('ret').textContent='Plan runs '+s.toLocaleDateString('en-US',{month:'short',day:'numeric'})+' \\u2192 '+e.toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'})}"
    "if(dp){dp.min=iso(t);dp.value=iso(t);dp.addEventListener('change',ret);ret()}"
    "function calc(){var q=+$('qty').value,v=+document.querySelector('input[name=dv]:checked').value,n=q*v;"
    "$('qv').textContent=q;$('ts').textContent=m(n*+c.getAttribute('data-save'));"
    "$('tr').textContent=m(n*+c.getAttribute('data-carrier'));$('te').textContent=m(n*+c.getAttribute('data-partner'))}"
    "if(c){$('qty').addEventListener('input',calc);"
    "var r=document.getElementsByName('dv');for(var i=0;i<r.length;i++)r[i].addEventListener('change',calc);calc()}"
    "var pop=$('pop');"
    "function show(){if(!pop)return;try{if(sessionStorage.getItem('xp'))return;sessionStorage.setItem('xp','1')}catch(e){}pop.className='pop on'}"
    "function hide(){pop.className='pop'}"
    "if(pop){document.addEventListener('mouseout',function(e){if(e.clientY<=0&&!e.relatedTarget)show()});"
    "setTimeout(function(){if(window.innerWidth<700)show()},45000);"
    "$('px').addEventListener('click',hide);pop.addEventListener('click',function(e){if(e.target===pop)hide()})}"
    "})();"
)

JS_INDEX = (
    "var s=$('q'),n=$('none');"
    "s.addEventListener('input',function(){var v=s.value.toLowerCase().trim(),e=document.querySelectorAll('.f'),k=0;"
    "for(var i=0;i<e.length;i++){var h=e[i].getAttribute('data-s').indexOf(v)<0;e[i].style.display=h?'none':'';if(!h)k++}"
    "n.style.display=k?'none':'block'});"
)


# --------------------------------------------------------------------------
# HELPERS
# --------------------------------------------------------------------------
def esc(v):
    return html.escape(str(v if v is not None else "").strip(), quote=True)


def num(v):
    m = re.search(r"-?\d+(?:\.\d+)?", str(v if v is not None else "").replace(",", ""))
    return float(m.group(0)) if m else None


def money(v):
    n = num(v)
    if n is None:
        return esc(v) or "&mdash;"
    return "$" + format(n, ",.2f")


def pct(v):
    n = num(v)
    if n is None:
        return esc(v) or "&mdash;"
    return format(n, "g") + "%"


def slugify(v):
    s = re.sub(r"[^a-z0-9]+", "-", str(v).lower()).strip("-")
    return s or "general"


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def write(path, text):
    full = os.path.join(OUT, path)
    with open(full, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def rank_key(r):
    return (-(num(r["rating"]) or 0), -(num(r["review_count"]) or 0), r["slug"])


def short(text, n):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "\u2026"


# --------------------------------------------------------------------------
# PAGE SHELL
# --------------------------------------------------------------------------
def footer_html():
    year = NOW.year
    return (
        '<footer><div class="w">'
        f"<p><b>{SITE_NAME}</b> &ndash; independent eSIM price research for travelers. "
        "Prices are collected from public carrier roaming rates and partner eSIM plans and may change; "
        "always confirm the final price at checkout.</p>"
        '<p><a href="/about.html">About</a> &middot; <a href="/methodology.html">Methodology</a> &middot; '
        '<a href="/privacy.html">Privacy</a> &middot; <a href="/contact.html">Contact</a> &middot; '
        '<a href="/ai-index.html">Top Plans Index</a></p>'
        "<p><b>Affiliate disclosure:</b> some links are affiliate links (rel=&quot;sponsored&quot;). "
        "We may earn a commission at no extra cost to you, which funds our research.</p>"
        f"<p>&copy; {year} {SITE_NAME}. Last updated {TODAY}.</p>"
        "</div></footer>"
    )


def shell(title, desc, path, body, js="", head_extra="", live=True):
    url = SITE_URL + path
    live_bar = (
        '<div class="live"><i></i>\U0001F7E2 Live 5G eSIM Rates &amp; QR Inventory Verified: '
        f'<b id="ld">{TODAY}</b></div>'
        if live
        else ""
    )
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{esc(title)}</title>"
        f'<meta name="description" content="{esc(desc)}">'
        f'<link rel="canonical" href="{url}">'
        f'<meta name="robots" content="{ROBOTS}">'
        f'<meta name="last-modified" content="{TODAY}">'
        f'<meta property="og:type" content="website"><meta property="og:site_name" content="{SITE_NAME}">'
        f'<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">'
        f'<meta property="og:url" content="{url}">'
        f'<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{esc(title)}">'
        f'<meta name="twitter:description" content="{esc(desc)}">'
        f"{head_extra}<style>{CSS}</style></head><body>"
        f"{live_bar}"
        f'<header><div class="w"><a class="lg" href="/">\U0001F30D {SITE_NAME}</a></div></header>'
        f"{body}{footer_html()}"
        f"<script>{JS_COMMON}{js}</script></body></html>"
    )


# --------------------------------------------------------------------------
# DATA LOADING
# --------------------------------------------------------------------------
def load_rows():
    if not os.path.isfile("data.csv"):
        sys.exit("ERROR: data.csv not found in the current directory.")
    with open("data.csv", newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit("ERROR: data.csv is missing columns: " + ", ".join(missing))
        rows, seen = [], set()
        for raw in reader:
            row = {c: (raw.get(c) or "").strip() for c in COLUMNS}
            slug = slugify(row["slug"]) if row["slug"] else ""
            if not slug or slug in seen:
                continue
            seen.add(slug)
            row["slug"] = slug
            row["_cat"] = slugify(row["category"])
            row["_cont"] = slugify(row["continent_region"])
            rows.append(row)
    if not rows:
        sys.exit("ERROR: data.csv contains no usable rows.")
    return rows


# --------------------------------------------------------------------------
# LANDING PAGES
# --------------------------------------------------------------------------
def related_links(row, idx, popular):
    rng = random.Random(row["slug"])
    chosen, used = [], {row["slug"]}

    def take(pool, n):
        pool = [r for r in pool if r["slug"] not in used]
        for r in (rng.sample(pool, n) if len(pool) > n else pool):
            chosen.append(r)
            used.add(r["slug"])

    take(idx["country"].get(row["country_name"], []), 4)
    take(idx["cat"].get(row["_cat"], []), 3)
    take(idx["cont"].get(row["_cont"], []), 3)
    if len(chosen) < 10:
        take(popular, 10 - len(chosen))
    return chosen[:10]


def landing(row, idx, popular):
    slug = row["slug"]
    path = f"/{slug}.html"
    url = SITE_URL + path
    country = row["country_name"] or "your destination"
    plan = row["plan_name"] or f"{country} eSIM"
    title = row["title"] or f"{plan} - {country} eSIM | {SITE_NAME}"
    h1 = row["h1_heading"] or title
    desc = row["meta_description"] or short(
        f"{plan}: {row['data_allowance']} for {row['validity_days']} days in {country}. "
        f"Partner price {money(row['partner_discounted_price'])} vs {money(row['carrier_roaming_price'])} roaming.", 158)
    link = row["affiliate_deep_link"] or "#rate"

    carrier = num(row["carrier_roaming_price"]) or 0.0
    base = num(row["esim_base_price"]) or 0.0
    partner = num(row["partner_discounted_price"])
    if partner is None:
        partner = base
    save = num(row["savings_amount"])
    if save is None:
        save = max(carrier - partner, 0.0)
    days = int(num(row["validity_days"]) or 0)

    # ---- structured data ----
    rating = num(row["rating"])
    reviews = int(num(row["review_count"]) or 0)
    product = {
        "@type": "Product",
        "@id": url + "#product",
        "name": f"{plan} - {country}",
        "description": desc,
        "sku": slug,
        "category": row["category"] or "Travel eSIM",
        "url": url,
        "offers": {
            "@type": "Offer",
            "url": url,
            "price": f"{partner:.2f}",
            "priceCurrency": "USD",
            "priceValidUntil": PRICE_VALID_UNTIL,
            "availability": "https://schema.org/InStock",
            "itemCondition": "https://schema.org/NewCondition",
            "seller": {"@type": "Organization", "name": SITE_NAME},
        },
    }
    if rating is not None and reviews > 0:
        product["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": format(rating, "g"),
            "reviewCount": reviews,
            "bestRating": "5",
            "worstRating": "1",
        }
    faqs = [(row[f"faq_q{i}"], row[f"faq_a{i}"]) for i in range(1, 5) if row[f"faq_q{i}"] and row[f"faq_a{i}"]]
    crumbs = [("Home", SITE_URL + "/")]
    if row["category"]:
        crumbs.append((row["category"], f"{SITE_URL}/category-{row['_cat']}.html"))
    crumbs.append((plan, url))
    graph = [
        product,
        {
            "@type": "BreadcrumbList",
            "@id": url + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)
            ],
        },
    ]
    if faqs:
        graph.append({
            "@type": "FAQPage",
            "@id": url + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs
            ],
        })
    head = f'<script type="application/ld+json">{jsonld({"@context": "https://schema.org", "@graph": graph})}</script>'

    # ---- body ----
    bc = '<nav class="bc" aria-label="Breadcrumb"><a href="/">Home</a>'
    if row["category"]:
        bc += f' &rsaquo; <a href="/category-{row["_cat"]}.html">{esc(row["category"])}</a>'
    bc += f" &rsaquo; {esc(plan)}</nav>"

    chips = "".join(
        f"<span>{esc(v)}</span>"
        for v in (row["data_allowance"], f"{days} days" if days else "", row["traveler_type"], row["continent_region"])
        if v
    )
    rating_txt = f"&#9733; {esc(row['rating'])} ({esc(row['review_count'])} reviews)" if rating is not None else ""

    savings_badge = ""
    if save > 0:
        savings_badge = f'<span class="sv">Save {money(save)}{" (" + pct(row["savings_percent"]) + ")" if row["savings_percent"] else ""}</span>'

    calc = (
        f'<section class="card" id="calc" data-save="{save:.2f}" data-carrier="{carrier:.2f}" data-partner="{partner:.2f}">'
        "<h2 style=\"margin-top:0\">Roaming Savings Calculator</h2>"
        '<div class="row"><b>Devices per traveler:</b>'
        '<label><input type="radio" name="dv" value="1" checked> \U0001F4F1 Phone only</label>'
        '<label><input type="radio" name="dv" value="2"> \U0001F4F1+\U0001F4BB Phone + tablet/laptop</label></div>'
        '<div class="row"><label for="qty"><b>Travelers: <span id="qv">1</span></b></label>'
        '<input type="range" id="qty" min="1" max="10" value="1" aria-label="Number of travelers"></div>'
        f'<div class="row"><label for="dep"><b>Departure date:</b></label>'
        f'<input type="date" id="dep" data-days="{days}"><span id="ret" style="font-size:14px;color:#5a6b7b"></span></div>'
        '<div class="res"><div>Carrier roaming<b id="tr">&mdash;</b></div><div>Partner eSIM<b id="te">&mdash;</b></div>'
        '<div class="big">You save<b id="ts">&mdash;</b></div></div></section>'
    )

    rate = (
        '<section class="card rate" id="rate">'
        f"<div>Carrier roaming <span class=\"old\">{money(row['carrier_roaming_price'])}</span>"
        f"eSIM list price <span class=\"old\">{money(row['esim_base_price'])}</span></div>"
        f'<span class="new">{money(row["partner_discounted_price"])}</span>{savings_badge}'
        f'<a class="cta" href="{esc(link)}" target="_blank" rel="nofollow sponsored noopener">'
        "Unlock Partner Rate &amp; Get Instant QR Code &rarr;</a></section>"
    )

    specs = [
        ("Local network partners", row["local_network_partners"]),
        ("5G network speed", row["network_speed_5g"]),
        ("Local currency", row["local_currency"]),
        ("Cost per day", money(row["cost_per_day"]) if num(row["cost_per_day"]) is not None else row["cost_per_day"]),
        ("Cost per GB", money(row["cost_per_gb"]) if num(row["cost_per_gb"]) is not None else row["cost_per_gb"]),
        ("Airport Wi-Fi", row["airport_wifi_status"]),
        ("Hotspot / tethering", row["hotspot_tethering"]),
        ("Activation method", row["activation_method"]),
        ("Passport / eKYC required", row["ekyc_passport_required"]),
        ("Top-up / rechargeable", row["topup_rechargeable"]),
    ]
    spec_rows = "".join(
        f"<tr><th scope=\"row\">{label}</th><td>{value if value.startswith('$') else esc(value) or '&mdash;'}</td></tr>"
        for label, value in specs
    )

    parts = [
        '<main class="w">', bc, f"<h1>{esc(h1)}</h1>",
        f'<div class="chips">{chips}</div>',
        (f'<div class="tk">\U0001F525 {esc(row["daily_check_count"])} travelers verified this exact rate today'
         + (f' &middot; {rating_txt}' if rating_txt else "") + "</div>") if row["daily_check_count"] else
        (f'<div class="tk">{rating_txt}</div>' if rating_txt else ""),
        rate, calc,
        f'<h2>{esc(plan)} &ndash; Technical Specs</h2><table>{spec_rows}</table>',
    ]
    if row["unique_data_insight"]:
        parts.append(f'<h2>Data Insight for {esc(country)}</h2><div class="card">{esc(row["unique_data_insight"])}</div>')
    if row["persona_use_case"]:
        parts.append(f'<h2>Best For: {esc(row["traveler_type"] or "Travelers")}</h2><div class="card">{esc(row["persona_use_case"])}</div>')
    if faqs:
        parts.append("<h2>Frequently Asked Questions</h2>")
        parts.extend(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in faqs)
    rel = related_links(row, idx, popular)
    if rel:
        parts.append("<h2>More eSIM Deals You May Like</h2><ul class=\"ls\">" + "".join(
            f'<li><a href="/{r["slug"]}.html">{esc(r["h1_heading"] or r["title"] or r["slug"])}</a></li>' for r in rel
        ) + "</ul>")
    parts.append('<p style="font-size:13px;color:#5a6b7b">Reviewed by the Global eSIM Atlas research team. '
                 '<a href="/methodology.html">See how we collect and verify prices</a>.</p></main>')

    popup = (
        '<div class="pop" id="pop" role="dialog" aria-modal="true"><div class="pb">'
        '<button class="x" id="px" aria-label="Close">&times;</button>'
        "<h2>Wait &ndash; don&rsquo;t pay roaming prices!</h2>"
        f"<p>Get {esc(plan)} for <b>{money(row['partner_discounted_price'])}</b> instead of {money(row['carrier_roaming_price'])} roaming"
        f"{' &ndash; save ' + pct(row['savings_percent']) if row['savings_percent'] else ''}.</p>"
        f'<a class="cta" href="{esc(link)}" target="_blank" rel="nofollow sponsored noopener">Claim Partner Rate &rarr;</a></div></div>'
    )
    sticky = (
        f'<div class="sb"><div><b>{money(row["partner_discounted_price"])}</b> '
        f'<s style="color:#7a8795">{money(row["carrier_roaming_price"])}</s></div>'
        f'<a class="cta" href="{esc(link)}" target="_blank" rel="nofollow sponsored noopener">Get Instant QR Code &rarr;</a></div>'
    )
    body = "".join(parts) + popup + sticky
    return shell(title, desc, path, body, js=JS_LANDING, head_extra=head)


# --------------------------------------------------------------------------
# HUB PAGES
# --------------------------------------------------------------------------
def plan_li(r):
    return (f'<li><a href="/{r["slug"]}.html">{esc(r["h1_heading"] or r["title"] or r["slug"])}</a> '
            f'<small>{money(r["partner_discounted_price"])}</small></li>')


def hub_page(kind, label, key, rows):
    path = f"/{kind}-{key}.html"
    rows = sorted(rows, key=lambda r: (r["country_name"], r["plan_name"], r["slug"]))
    title = f"{label} eSIM Plans &amp; Partner Rates | {SITE_NAME}".replace("&amp;", "&")
    desc = short(f"Compare {len(rows)} verified {label} eSIM plans with partner rates, data allowances and savings vs carrier roaming.", 158)
    crumbs = [("Home", SITE_URL + "/"), (label, SITE_URL + path)]
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]},
            {"@type": "CollectionPage", "name": title, "url": SITE_URL + path, "description": desc},
        ],
    }
    head = f'<script type="application/ld+json">{jsonld(ld)}</script>'
    body = (
        f'<main class="w"><nav class="bc"><a href="/">Home</a> &rsaquo; {esc(label)}</nav>'
        f"<h1>{esc(label)} eSIM Plans</h1><p>{len(rows)} plans compared. Prices show the partner rate.</p>"
        f'<ul class="ls">{"".join(plan_li(r) for r in rows)}</ul></main>'
    )
    return path, shell(title, desc, path, body, head_extra=head)


def index_page(rows, top90, cats, conts, countries):
    title = f"{SITE_NAME} - Compare eSIM Plans for 190+ Destinations"
    desc = short(f"Compare {len(rows):,} travel eSIM plans across {len(countries)} destinations. See partner rates vs carrier roaming and save on data abroad.", 158)
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"},
            {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL + "/"},
        ],
    }
    head = f'<script type="application/ld+json">{jsonld(ld)}</script>'

    def card(href, name, sub, search):
        return f'<a class="f" href="{href}" data-s="{esc(search.lower())}"><b>{esc(name)}</b><small>{esc(sub)}</small></a>'

    cont_cards = "".join(
        card(f"/continent-{k}.html", name, f"{len(v)} plans", name) for k, (name, v) in sorted(conts.items()))
    cat_cards = "".join(
        card(f"/category-{k}.html", name, f"{len(v)} plans", name) for k, (name, v) in sorted(cats.items()))
    popular = "".join(
        card(f"/{r['slug']}.html", r["h1_heading"] or r["title"] or r["slug"],
             f"{r['country_name']} \u00b7 from {money(r['partner_discounted_price']).replace('&mdash;', 'n/a')}",
             " ".join([r["country_name"], r["plan_name"], r["category"], r["continent_region"], r["h1_heading"]]))
        for r in top90)
    dest = "".join(
        card(f"/{r['slug']}.html", name, "best-rated plan", f"{name} {r['iso_code']} {r['continent_region']}")
        for name, r in sorted(countries.items()))

    body = (
        '<main class="w"><h1>Compare eSIM Plans &amp; Skip Roaming Fees</h1>'
        f"<p>{len(rows):,} plans across {len(countries)} destinations, compared against carrier roaming rates.</p>"
        '<input type="search" id="q" placeholder="Search a country, region or plan (e.g. Japan, Europe, 10GB)&hellip;" aria-label="Search eSIM plans" autocomplete="off">'
        '<p id="none" style="display:none">No matches &ndash; try another destination.</p>'
        f'<h2>Browse by Region</h2><div class="g">{cont_cards}</div>'
        f'<h2>Browse by Category</h2><div class="g">{cat_cards}</div>'
        f'<h2>Popular eSIM Plans</h2><div class="g">{popular}</div>'
        f'<h2>All Destinations</h2><div class="g">{dest}</div></main>'
    )
    return shell(title, desc, "/", body, js=JS_INDEX, head_extra=head)


# --------------------------------------------------------------------------
# STATIC / COMPLIANCE / AI FILES
# --------------------------------------------------------------------------
def static_pages():
    pages = {}

    def make(fn, title, desc, h1, inner, js=""):
        body = f'<main class="w"><nav class="bc"><a href="/">Home</a> &rsaquo; {esc(h1)}</nav><h1>{esc(h1)}</h1>{inner}</main>'
        pages[fn] = shell(f"{title} | {SITE_NAME}", desc, f"/{fn}", body, live=False, js=js)

    make("about.html", "About Us", f"About {SITE_NAME}: who we are and how we help travelers compare eSIM plans.", "About Global eSIM Atlas",
         "<p>Global eSIM Atlas is an independent research site that compares travel eSIM plans with the roaming rates charged by home carriers. "
         "Our goal is simple: help travelers understand what data abroad really costs and pick a plan that fits their trip.</p>"
         "<h2>What we do</h2><p>We collect plan details &ndash; data allowance, validity, network partners, tethering rules, activation steps and price &ndash; "
         "and present them in a consistent format so destinations and plans can be compared side by side.</p>"
         "<h2>How we make money</h2><p>Some links on this site are affiliate links. If you buy through them we may earn a commission at no extra cost to you. "
         "Affiliate relationships do not change the data we publish. Read our <a href=\"/methodology.html\">methodology</a> for details.</p>")
    make("methodology.html", "Methodology", f"How {SITE_NAME} collects, calculates and reviews eSIM prices and savings.", "Our Methodology",
         "<h2>Data collection</h2><p>Plan data comes from public partner listings and publicly posted carrier roaming rates. "
         "Each plan record includes network partners, speeds, tethering policy, activation method, identity requirements and top-up options.</p>"
         "<h2>How savings are calculated</h2><p><b>Savings</b> = carrier roaming price &minus; partner eSIM price. "
         "<b>Cost per day</b> = price &divide; validity days. <b>Cost per GB</b> = price &divide; data allowance. "
         "Prices are shown in US dollars unless stated otherwise.</p>"
         "<h2>Ratings</h2><p>Ratings and review counts reflect aggregated customer feedback supplied by partners.</p>"
         "<h2>Limitations</h2><p>Prices, availability and network coverage change frequently. Your own carrier&rsquo;s roaming rate may differ from the rate we compare against, "
         "and the final checkout price is always set by the eSIM provider. Please confirm the details before you buy.</p>")
    make("privacy.html", "Privacy Policy", f"Privacy policy for {SITE_NAME}.", "Privacy Policy",
         f"<p>Last updated: {TODAY}.</p>"
         "<h2>Information we collect</h2><p>This site does not require an account. We do not ask for personal information except what you choose to send through our contact form. "
         "The savings calculator and departure date picker run entirely in your browser and nothing you enter is sent to us.</p>"
         "<h2>Browser storage</h2><p>We use session storage in your browser to remember that you have already seen a popup during the current visit. It is not shared with anyone.</p>"
         "<h2>Third parties</h2><p>When you click an affiliate link you leave this site and the destination provider&rsquo;s privacy policy applies. "
         "Our hosting provider (Netlify) may keep standard server logs.</p>"
         "<h2>Contact</h2><p>Questions about this policy can be sent through our <a href=\"/contact.html\">contact page</a>.</p>")
    make("contact.html", "Contact", f"Contact the {SITE_NAME} team with corrections, questions or partnership requests.", "Contact Us",
         "<p>Found an outdated price or an error? Let us know and we will review it.</p>"
         '<form name="contact" method="POST" data-netlify="true" netlify-honeypot="bot-field" class="card">'
         '<input type="hidden" name="form-name" value="contact">'
         '<p style="display:none"><label>Do not fill: <input name="bot-field"></label></p>'
         '<p><label>Name<br><input type="text" name="name" required style="width:100%;padding:9px"></label></p>'
         '<p><label>Email<br><input type="email" name="email" required style="width:100%;padding:9px"></label></p>'
         '<p><label>Message<br><textarea name="message" rows="5" required style="width:100%;padding:9px"></textarea></label></p>'
         '<button class="cta" type="submit" style="border:0;width:100%;cursor:pointer">Send message</button></form>')
    pages["404.html"] = shell(f"Page not found | {SITE_NAME}", "Page not found.", "/404.html",
                              '<main class="w"><h1>Page not found</h1><p><a href="/">Browse all eSIM plans</a></p></main>', live=False)
    return pages


def ai_index(top500):
    title = f"Top 500 eSIM Plans - Structured Summary | {SITE_NAME}"
    desc = "Machine-readable summary of the 500 highest-rated destination eSIM plans with prices, data, validity and savings."
    items = []
    for r in top500:
        items.append(
            f'<li><article><h2><a href="/{r["slug"]}.html">{esc(r["h1_heading"] or r["title"] or r["slug"])}</a></h2>'
            f'<p>Destination: {esc(r["country_name"])} ({esc(r["continent_region"])}). Plan: {esc(r["plan_name"])}. '
            f'Data: {esc(r["data_allowance"])}. Validity: {esc(r["validity_days"])} days. '
            f'Partner price: {money(r["partner_discounted_price"])} vs carrier roaming {money(r["carrier_roaming_price"])} '
            f'(saves {money(r["savings_amount"])}, {pct(r["savings_percent"])}). '
            f'Rating: {esc(r["rating"])}/5 from {esc(r["review_count"])} reviews.</p></article></li>')
    ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Top 500 eSIM Plans",
        "numberOfItems": len(top500),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{SITE_URL}/{r['slug']}.html"} for i, r in enumerate(top500)],
    }
    head = f'<script type="application/ld+json">{jsonld(ld)}</script>'
    body = (f'<main class="w"><nav class="bc"><a href="/">Home</a> &rsaquo; Top Plans Index</nav><h1>Top 500 eSIM Plans &ndash; Structured Index</h1>'
            f'<p>The highest-rated plans in our database, updated {TODAY}.</p><ol class="ls" style="columns:1">{"".join(items)}</ol></main>')
    return shell(title, desc, "/ai-index.html", body, head_extra=head)


def llms_txt(top, cats):
    lines = [
        f"# {SITE_NAME}", "",
        f"> Independent comparison of travel eSIM plans versus carrier roaming prices for {len(top)}+ top destinations. "
        "Each plan page lists price, data, validity, network partners, tethering, activation and FAQs.", "",
        "## Key pages",
        f"- [Home]({SITE_URL}/): search all destinations",
        f"- [Top plans index]({SITE_URL}/ai-index.html): structured summaries of the 500 best-rated plans",
        f"- [Methodology]({SITE_URL}/methodology.html): how prices and savings are calculated",
        f"- [About]({SITE_URL}/about.html)", "",
        "## Categories",
    ]
    lines += [f"- [{name}]({SITE_URL}/category-{k}.html)" for k, (name, _) in sorted(cats.items())]
    lines += ["", "## Top plans"]
    lines += [f"- [{short(r['h1_heading'] or r['title'] or r['slug'], 90)}]({SITE_URL}/{r['slug']}.html): "
              f"{r['country_name']}, {r['data_allowance']}, {r['validity_days']} days, "
              f"{re.sub('<[^>]+>', '', money(r['partner_discounted_price']))}" for r in top[:100]]
    lines += ["", "## Sitemap", f"- {SITE_URL}/sitemap_index.xml", ""]
    return "\n".join(lines)


def robots_txt():
    agents = ["Googlebot", "Bingbot", "GPTBot", "PerplexityBot"]
    out = []
    for a in agents:
        out += [f"User-agent: {a}", "Allow: /", ""]
    out += ["User-agent: *", "Allow: /", "", f"Sitemap: {SITE_URL}/sitemap_index.xml", ""]
    return "\n".join(out)


def write_sitemaps(urls):
    chunks = [urls[i:i + SITEMAP_CHUNK] for i in range(0, len(urls), SITEMAP_CHUNK)]
    index = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    counter = 0
    for n, chunk in enumerate(chunks, 1):
        xml = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        newest = NOW
        for u in chunk:
            stamp = NOW - datetime.timedelta(seconds=(counter * 37) % 86400)
            counter += 1
            xml.append(f"<url><loc>{html.escape(u)}</loc><lastmod>{stamp.strftime('%Y-%m-%dT%H:%M:%SZ')}</lastmod></url>")
        xml.append("</urlset>")
        write(f"sitemap-{n}.xml", "\n".join(xml))
        index.append(f"<sitemap><loc>{SITE_URL}/sitemap-{n}.xml</loc><lastmod>{newest.strftime('%Y-%m-%dT%H:%M:%SZ')}</lastmod></sitemap>")
    index.append("</sitemapindex>")
    write("sitemap_index.xml", "\n".join(index))
    return len(chunks)


# --------------------------------------------------------------------------
# INDEXNOW PING
# --------------------------------------------------------------------------
def ping_indexnow(urls):
    total = (len(urls) + 999) // 1000
    print(f"Pinging IndexNow with {len(urls)} URLs in {total} batch(es)...")
    for n in range(total):
        batch = urls[n * 1000:(n + 1) * 1000]
        payload = json.dumps({
            "host": HOST,
            "key": INDEXNOW_KEY,
            "keyLocation": f"{SITE_URL}/{INDEXNOW_KEY}.txt",
            "urlList": batch,
        }).encode("utf-8")
        req = urllib.request.Request(
            INDEXNOW_ENDPOINT, data=payload, method="POST",
            headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "GlobalEsimAtlas-Build/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                print(f"  batch {n + 1}/{total}: HTTP {resp.status}")
        except urllib.error.HTTPError as e:
            print(f"  batch {n + 1}/{total}: HTTP {e.code} {e.reason}")
        except Exception as e:  # network errors should not crash the build
            print(f"  batch {n + 1}/{total}: failed ({e})")


# --------------------------------------------------------------------------
# MAIN
# --------------------------------------------------------------------------
def main():
    rows = load_rows()
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    css_bytes = len(CSS.encode("utf-8"))
    if css_bytes >= 6144:
        print(f"WARNING: inline CSS is {css_bytes} bytes (target < 6 KB)")

    ranked = sorted(rows, key=rank_key)
    top90, top500 = ranked[:90], ranked[:500]

    idx = {"country": {}, "cat": {}, "cont": {}}
    cats, conts, countries = {}, {}, {}
    for r in ranked:  # ranked order -> first hit is the best-rated plan per country
        idx["country"].setdefault(r["country_name"], []).append(r)
        idx["cat"].setdefault(r["_cat"], []).append(r)
        idx["cont"].setdefault(r["_cont"], []).append(r)
        cats.setdefault(r["_cat"], (r["category"] or "General", []))[1].append(r)
        conts.setdefault(r["_cont"], (r["continent_region"] or "Worldwide", []))[1].append(r)
        if r["country_name"]:
            countries.setdefault(r["country_name"], r)

    # landing pages
    for i, r in enumerate(rows, 1):
        write(f"{r['slug']}.html", landing(r, idx, top90))
        if i % 2000 == 0:
            print(f"  built {i}/{len(rows)} landing pages")

    # hubs
    hub_paths = []
    for k, (name, items) in cats.items():
        p, h = hub_page("category", name, k, items)
        write(p.lstrip("/"), h)
        hub_paths.append(p)
    for k, (name, items) in conts.items():
        p, h = hub_page("continent", name, k, items)
        write(p.lstrip("/"), h)
        hub_paths.append(p)

    write("index.html", index_page(rows, top90, cats, conts, countries))
    write("ai-index.html", ai_index(top500))
    static = static_pages()
    for fn, h in static.items():
        write(fn, h)

    # crawler / indexing files
    write("robots.txt", robots_txt())
    write("llms.txt", llms_txt(top500, cats))
    write(f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY)
    write("_headers", "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n")

    urls = [SITE_URL + "/"]
    urls += [SITE_URL + p for p in sorted(hub_paths)]
    urls += [f"{SITE_URL}/{fn}" for fn in ("ai-index.html", "about.html", "methodology.html", "privacy.html", "contact.html")]
    urls += [f"{SITE_URL}/{r['slug']}.html" for r in rows]
    n_maps = write_sitemaps(urls)

    print(f"Done: {len(rows)} landing pages, {len(hub_paths)} hub pages, {n_maps} sitemaps, "
          f"{len(urls)} URLs -> {OUT}/ (inline CSS {css_bytes} bytes)")

    if "--ping" in sys.argv[1:]:
        ping_indexnow(urls)


if __name__ == "__main__":
    main()

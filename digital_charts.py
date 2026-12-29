"""The Digital products section of World Live.   python digital_charts.py SAVED.json OUT.html

Every list is in demand order, as its own source ranks it:
  Apple charts, by country      apps, songs, albums, e-books, audiobooks, podcasts
  Steam and GOG, by country     games, with prices and discounts
  itch.io                       independent e-books and soundtracks, with prices and discounts
  Microsoft Learn               online courses and security training, by its popularity score
  Wikipedia page views          security products, certifications, AI tools, software (interest, not sales)
"Trending" is the biggest climbers over about a day, or a week for Wikipedia.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html import escape

import digital_products as steam

COUNTRIES, FIRST, DAY = steam.COUNTRIES, "AU", 86400
APPLE = {"Paid apps": "apps/top-paid/20/apps", "Free apps": "apps/top-free/20/apps",
         "Songs": "music/most-played/20/songs", "Albums": "music/most-played/20/albums",
         "E-books": "books/top-paid/20/books", "Audiobooks": "audio-books/top/20/audio-books",
         "Podcasts": "podcasts/top/20/podcasts"}
GOG_MONEY = {"AU": "AUD", "GB": "GBP", "CA": "CAD", "DE": "EUR", "FR": "EUR", "BR": "BRL"}
ADULT = re.compile(r"18\s*\+|\+\s*18|nsfw|hentai|erotic|adult|porn|sex|lewd|futa|yiff", re.I)
WIKI = {
    "Cyber security products": """CrowdStrike|Palo Alto Networks|Fortinet|SentinelOne|Zscaler|Cloudflare|Okta, Inc.|Darktrace
        |Wiz, Inc.|Check Point|Trend Micro|Sophos|Microsoft Defender Antivirus|Norton AntiVirus|McAfee|Bitdefender|Kaspersky Anti-Virus
        |Malwarebytes|ESET NOD32|Avast|1Password|Bitwarden|LastPass|Dashlane|KeePass|NordVPN|ExpressVPN|Proton VPN|Surfshark|YubiKey
        |Splunk|Wireshark|Metasploit|Kali Linux|Burp Suite|Nmap""",
    "Certifications": """Certified Information Systems Security Professional|CompTIA|Certified Ethical Hacker
        |Offensive Security Certified Professional|Certified Information Security Manager|Certified Information Systems Auditor
        |CCNA|CCIE Certification|Project Management Professional|PRINCE2|ITIL|Chartered Financial Analyst
        |Certified Public Accountant|Association of Chartered Certified Accountants|Certified Financial Planner|Six Sigma
        |Microsoft Certified Professional|Red Hat Certification Program|International English Language Testing System
        |Test of English as a Foreign Language|Graduate Management Admission Test""",
    "AI tools": """ChatGPT|Claude (language model)|Google Gemini|Microsoft Copilot|Grok (chatbot)|DeepSeek (chatbot)|Perplexity AI
        |Midjourney|Stable Diffusion|Sora (text-to-video model)|GitHub Copilot|Cursor (code editor)|ElevenLabs|Suno AI
        |Runway (company)|Character.ai|Mistral AI|NotebookLM|Hugging Face""",
    "Software and online services": """Canva|Adobe Photoshop|Adobe Premiere Pro|Figma|Microsoft 365|Microsoft Excel|Notion (productivity software)
        |Slack (software)|Zoom (software)|AutoCAD|Blender (software)|DaVinci Resolve|Final Cut Pro|Ableton Live|FL Studio|Shopify
        |WordPress|Udemy|Coursera|Duolingo|Khan Academy|EdX|Skillshare|Spotify|Netflix|Audible (service)|Patreon|Substack""",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "world-live/1.0 (personal dashboard; github.com/drsinghap81/world-live)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def item(key, name, url, note="", **more):
    return {"id": str(key), "name": str(name), "url": url if str(url).startswith("https://") else "", "note": note or "", **more}


def apple(path, code):
    d = json.loads(get(f"https://rss.marketingtools.apple.com/api/v2/{code.lower()}/{path}.json"))
    return [item(i["id"], i["name"], i.get("url"), i.get("artistName")) for i in d["feed"]["results"]]


def gog(code, order):
    d = json.loads(get("https://catalog.gog.com/v1/catalog?limit=20&order=desc:%s&productType=in:game&countryCode=%s&currencyCode=%s&locale=en-US"
                       % (order, code, GOG_MONEY.get(code, "USD"))))
    out = []
    for i in d["products"]:
        p = i.get("price") or {}
        now, was = p.get("finalMoney") or {}, p.get("baseMoney") or {}
        if not now.get("amount") or not was.get("amount"):
            continue
        a, b = float(now["amount"]), float(was["amount"])
        out.append(item(i["id"], i["title"], i.get("storeLink"), price=a, was=b, currency=now["currency"],
                        percent=round((b - a) / b * 100) if b else 0))
    return out


def itch(kind):
    out = []
    for i in ET.fromstring(get(f"https://itch.io/{kind}/top-sellers.xml")).iter("item"):
        t = lambda k: (i.findtext(k) or "").strip()
        num = lambda k: float(re.sub(r"[^\d.]", "", t(k)) or 0)
        name = t("plainTitle") or t("title")
        if ADULT.search(name + " " + t("description")):
            continue
        a = num("price")
        out.append(item(t("guid") or t("link"), name, t("link"), price=a, was=num("fullPrice") or a,
                        currency=t("currency"), percent=int(num("discountpercent"))))
    return out[:20]


def learn():
    d = json.loads(get("https://learn.microsoft.com/api/catalog/?type=learningPaths&locale=en-us"))["learningPaths"]
    d.sort(key=lambda i: -(i.get("popularity") or 0))
    row = lambda i: item(i["uid"], i["title"], i["url"], f'{(i.get("duration_in_minutes") or 0) / 60:.1f} hours, free')
    safe = [i for i in d if "security" in " ".join(i.get("roles", []) + i.get("subjects", []) + [i["title"]]).lower()]
    return [row(i) for i in d[:20]], [row(i) for i in safe[:20]]


def wiki(names, now, bad):
    """Readers of each page over the last 7 full days, and the change from the 7 days before."""
    names = [" ".join(n.split()) for n in names.split("|")]
    today, views, goes = time.strftime("%Y-%m-%d", time.gmtime(now)), {}, {}
    ask = {"action": "query", "format": "json", "formatversion": 2, "prop": "pageviews", "pvipdays": 17,
           "redirects": 1, "maxlag": 5, "titles": "|".join(names)}
    more = {}
    for _ in range(12):  # the numbers arrive in parts
        d = json.loads(get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({**ask, **more})))
        if "error" in d:
            raise ValueError(d["error"].get("code"))
        for r in d["query"].get("normalized", []) + d["query"].get("redirects", []):
            goes[r["from"]] = r["to"]
        for p in d["query"]["pages"]:
            views.setdefault(p["title"], {}).update(p.get("pageviews") or {})
        more = d.get("continue")
        if not more:
            break
        time.sleep(2)
    out, seen = [], set()
    for name in names:
        page = goes.get(name, name)
        page = goes.get(page, page)
        v = [n for day, n in sorted(views.get(page, {}).items()) if day < today and n is not None][-14:]
        if page in seen or len(v) < 14:
            bad.append(f"{name}: {'same page as another' if page in seen else 'no numbers'} ({page})")
            continue
        if page != name:
            print("DIGITAL redirect", name, "->", page)
        seen.add(page)
        a, b = sum(v[:7]), sum(v[7:])
        out.append(item(name, re.sub(r" \(.*\)$", "", name), "https://en.wikipedia.org/wiki/" + urllib.parse.quote(page.replace(" ", "_")),
                        views=b, change=round((b - a) / a * 100) if a else 0))
    if not out:
        raise ValueError("no pages")
    return sorted(out, key=lambda i: -i["views"])


def collect(old, now=None, pause=.3):
    now = now or time.time()
    if old and old.get("v") == 3 and now - old["at"] < steam.EVERY:
        return old
    old = old or {}
    rates = steam.exchange()
    last_steam = old.get("steam") or ({k: old[k] for k in ("at", "countries", "failed")} if "countries" in old else None)
    if last_steam:
        last_steam = {**last_steam, "at": 0}
    data = {"v": 3, "at": now, "steam": steam.collect(last_steam, rates, now=now), "lists": {}, "late": [], "bad": []}
    before, past = old.get("lists", {}), old.get("past", [])

    def add(names, job, may_be_empty=False):
        try:
            got = job()
            for name, rows in zip(names, got if isinstance(got, tuple) else (got,)):
                if not rows and may_be_empty:  # Apple sells no books in some countries
                    continue
                if not rows:
                    raise ValueError("empty")
                data["lists"][name] = rows
        except Exception as e:  # one source failing must never stop the rest
            data["bad"].append(f"{names[0]}: {type(e).__name__} {e}")
            for name in names:
                data["late"].append(name)
                if name in before:
                    data["lists"][name] = before[name]
        time.sleep(pause)

    for code in COUNTRIES:
        for title, path in APPLE.items():
            add([f"{title}|{code}"], lambda: apple(path, code), "book" in path)
        add([f"GOG games|{code}"], lambda: gog(code, "bestselling"))
        add([f"GOG trending|{code}"], lambda: gog(code, "trending"))
    add(["Independent e-books|"], lambda: itch("books"))
    add(["Independent soundtracks|"], lambda: itch("soundtracks"))
    add(["Online courses|", "Cyber security courses|"], learn)
    for title, names in WIKI.items():
        add([title + "|"], lambda: wiki(names, now, data["bad"]))

    # Places climbed since the oldest saved look within about a day.
    past = [p for p in past if now - p["at"] < 1.2 * DAY]
    then = past[0]["ranks"] if past else {}
    for name, rows in data["lists"].items():
        for n, i in enumerate(rows):
            if name in then:
                i["move"] = then[name].index(i["id"]) - n if i["id"] in then[name] else "new"
            else:
                i.pop("move", None)
    data["past"] = past + [{"at": now, "ranks": {k: [i["id"] for i in v] for k, v in data["lists"].items()}}]
    for code, c in data["steam"]["countries"].items():  # GOG deals join the largest discounts
        c["gog"] = []
        for i in data["lists"].get("GOG games|" + code, []) + data["lists"].get("GOG trending|" + code, []):
            rate = rates.get(i["currency"])
            c["gog"].append({"id": "gog" + i["id"], "name": i["name"], "url": i["url"], "country": code, "currency": i["currency"],
                             "was": i["was"], "price": i["price"], "percent": i["percent"], "saved": round(i["was"] - i["price"], 2),
                             "saved_aud": round((i["was"] - i["price"]) / rate, 2) if rate else None, "ends": None})
    return data


def link(name, url):
    return f'<a href="{escape(url, True)}" target="_blank" rel="noopener">{escape(name)}</a>' if url else escape(name)


def cost(r):
    if "price" not in r:
        return ""
    if not r["price"]:
        return "Free"
    off = f' <b>{r["percent"]}% off</b>' if r["percent"] else ""
    return steam.money(r["price"], r["currency"]) + off


def moved(r):
    if "change" in r:
        return f'{"▲" if r["change"] > 0 else "▼" if r["change"] < 0 else ""} {abs(r["change"])}%'
    m = r.get("move")
    return "New" if m == "new" else "" if not m else ("▲" if m > 0 else "▼") + f" {abs(m)}"


def table(rows):
    body = ""
    for n, r in enumerate(rows, 1):
        side = "<br>".join(x for x in (cost(r), f'{r["views"]:,} readers' if "views" in r else "", moved(r)) if x)
        note = f'<br><small>{escape(r["note"])}</small>' if r.get("note") else ""
        body += f'<tr><td>{n}</td><td>{link(r["name"], r["url"])}{note}</td><td>{side}</td></tr>'
    return f"<table>{body}</table>"


def rising(rows):
    """The five biggest climbers, or nothing if there is no earlier look to compare with."""
    if rows and "change" in rows[0]:
        return sorted([r for r in rows if r["change"] > 0], key=lambda r: -r["change"])[:5]
    up = [r for r in rows if r.get("move") == "new" or (r.get("move") or 0) > 0]
    return sorted(up, key=lambda r: -(99 if r["move"] == "new" else r["move"]))[:5]


def page(data, now=None):
    lists, st = data["lists"], data["steam"]
    for code, c in st["countries"].items():
        lists["Steam games|" + code] = [{**r, "id": str(r["id"]), "note": "", "url": f'https://store.steampowered.com/app/{int(r["id"])}/?cc={code.lower()}'}
                                         for r in c["top"]]
    late = set(data["late"]) | {"Steam games|" + c for c in st["failed"]}
    order = sorted(COUNTRIES, key=lambda c: (c != FIRST, COUNTRIES[c]))
    cats = [("Cyber security products", "Wikipedia readers in the last 7 days, and the change from the week before. Shows interest, not sales."),
            ("Cyber security courses", "Microsoft Learn, most popular first."),
            ("AI tools", "Wikipedia readers in the last 7 days. Shows interest, not sales."),
            ("Online courses", "Microsoft Learn, most popular first. Other course sites do not share their rankings."),
            ("Certifications", "Wikipedia readers in the last 7 days. Shows interest, not enrolments."),
            ("Steam games", "Steam best sellers."), ("GOG games", "GOG best sellers."),
            ("Paid apps", "Apple App Store."), ("Free apps", "Apple App Store."),
            ("E-books", "Apple Books, top paid."), ("Independent e-books", "itch.io best sellers."),
            ("Audiobooks", "Apple Books."), ("Songs", "Apple Music, most played."), ("Albums", "Apple Music, most played."),
            ("Independent soundtracks", "itch.io best sellers."), ("Podcasts", "Apple Podcasts."),
            ("Software and online services", "Wikipedia readers in the last 7 days. Shows interest, not sales.")]
    trend = body = ""
    for title, about in cats:
        places = [c for c in [""] + order if lists.get(f"{title}|{c}")]
        if not places:
            body += f"<details><summary>{title}</summary><p>No numbers yet.</p></details>"
            continue
        rows = lists[f"{title}|{places[0]}"]
        up = lists.get("GOG trending|" + places[0], [])[:5] if title == "GOG games" else rising(rows)
        where = f" ({COUNTRIES[places[0]]})" if places[0] else ""
        if up:
            trend += f"<h4>{title}{where}</h4><ul>" + "".join(
                f'<li>{link(r["name"], r["url"])} <small>{moved(r) if title != "GOG games" else ""}</small></li>' for r in up) + "</ul>"
        inner = ""
        for c in places:
            old = "<p>Older numbers: the last look failed.</p>" if f"{title}|{c}" in late else ""
            t = old + table(lists[f"{title}|{c}"])
            inner += f'<details class="dp-in"{" open" if c == FIRST else ""}><summary>{COUNTRIES[c]}</summary>{t}</details>' if c else t
        body += f"<details><summary>{title}</summary><p>{about}</p>{inner}</details>"
    deals = ""
    for r in steam.largest(st, now=now):
        url = r.get("url") or f'https://store.steampowered.com/app/{int(r["id"])}/?cc={r["country"].lower()}'
        aud = f' <small>(about AUD {r["saved_aud"]:,.2f})</small>' if r["saved_aud"] is not None and r["currency"] != "AUD" else ""
        deals += (f'<tr><td>{link(r["name"], url)}<br><small>{"GOG" if "url" in r else "Steam"}, {COUNTRIES[r["country"]]}</small></td>'
                  f'<td><b>{r["percent"]}%</b></td><td>Save {steam.money(r["saved"], r["currency"])}{aud}<br>'
                  f'<s>{steam.money(r["was"], r["currency"])}</s> {steam.money(r["price"], r["currency"])}</td></tr>')
    return f"""<section id="digital-products"><style>
#digital-products table{{border-collapse:collapse;width:100%;font-size:14px}}
#digital-products td{{text-align:left;padding:7px 6px;border-bottom:1px solid #8884;vertical-align:top;overflow-wrap:anywhere}}
#digital-products td:last-child{{overflow-wrap:normal}}
#digital-products summary{{padding:10px 0;cursor:pointer;font-weight:600}}#digital-products .dp-in{{padding-left:12px}}
#digital-products h4{{margin:12px 0 4px}}#digital-products ul{{margin:0;padding-left:20px}}</style>
<h2>Digital products</h2><p>Every list has the highest demand first, as its own source ranks it. Stores share ranks, not units sold.</p>
<h3>Trending in each</h3><p>Biggest climbers since about a day ago. Wikipedia lists compare weeks, and GOG uses its own trending order.</p>
{trend}{"" if len(data["past"]) > 1 else "<p>Climbers for the other lists appear after the next look, in about 4 hours.</p>"}
<h3>Highest demand</h3>{body}
<h3>Largest discounts</h3><p>Games on Steam and GOG. Each is shown once, for the country where its discount is largest.</p>
<table>{deals}</table></section>"""


def alone(text, at):
    """The same section as a page of its own, to share. It holds only public store lists."""
    when = time.strftime("%d %B %Y, %H:%M", time.gmtime(at))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><meta name="referrer" content="no-referrer"><title>Digital products: demand, trends and discounts</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui;max-width:760px;margin:auto;padding:16px}}</style></head>
<body><main>{text}</main><p><small>Store lists collected {when} UTC. Refreshed about every 4 hours.</small></p></body></html>"""


if __name__ == "__main__":
    saved, out = sys.argv[1:]
    old = json.load(open(saved)) if os.path.exists(saved) else None
    d = collect(old)
    json.dump(d, open(saved, "w"))
    text = page(d)
    open(out, "w", encoding="utf-8").write(text)
    open(os.path.join(os.path.dirname(out), "products.html"), "w", encoding="utf-8").write(alone(text, d["at"]))
    print("DIGITAL", len(d["lists"]), "lists,", len(d["steam"]["countries"]), "Steam countries,", len(text) // 1000, "KB")
    for b in d["bad"]:
        print("DIGITAL problem", b)
    for k, v in d["lists"].items():
        if k.endswith("|") or k.endswith("|AU"):
            print("DIGITAL", k, len(v), "|", "; ".join(f'{i["name"][:40]} {i.get("views", "")}' for i in v[:40 if "views" in v[0] else 4]))

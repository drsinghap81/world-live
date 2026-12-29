"""Digital products for World Live: Steam best sellers and largest discounts by country.

Standard library only.   collect(old, rates) -> dict to save     html(data) -> section markup
  old    the dict saved last time, or None. Stores are asked again only after EVERY seconds.
  rates  optional {"AUD": 1.0, "INR": 58.0, ...}: units of each currency per 1 AUD.
         With rates, savings can be compared between countries; without, only percent is.
Run:   python digital_products.py SAVED.json OUT.html

Steam shares rank and price, never units sold, so no sales numbers appear here.
The currency is the one Steam charges in that country (some countries are charged in USD).
"""
import json
import os
import re
import sys
import time
import urllib.request
from html import escape

COUNTRIES = {"AU": "Australia", "IN": "India", "US": "United States", "GB": "United Kingdom",
             "CA": "Canada", "DE": "Germany", "FR": "France", "JP": "Japan", "BR": "Brazil",
             "KR": "South Korea", "SG": "Singapore", "NZ": "New Zealand", "ZA": "South Africa",
             "AE": "United Arab Emirates", "MX": "Mexico"}
URL = "https://store.steampowered.com/api/featuredcategories?cc=%s&l=en"
EVERY = 4 * 3600
HARDWARE = ("Steam Frame", "Steam Deck", "Steam Machine", "Steam Controller")  # not digital


def fetch(code):
    req = urllib.request.Request(URL % code.lower(), headers={"User-Agent": "world-live personal"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def exchange():
    """Units of each currency per 1 AUD, from the European Central Bank's daily list."""
    try:
        with urllib.request.urlopen("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml", timeout=20) as r:
            euro = {c: float(n) for c, n in re.findall(r"currency='(\w+)' rate='([\d.]+)'", r.read().decode())}
        return {"EUR": 1 / euro["AUD"], **{c: n / euro["AUD"] for c, n in euro.items()}}
    except Exception:  # savings are then shown in local money only
        return {}


def rows(items, code, rates):
    out, seen = [], set()
    for i in items or []:
        was, now = i.get("original_price"), i.get("final_price")
        if i.get("id") in seen or not i.get("name") or now is None or i["name"].startswith(HARDWARE):
            continue  # Steam also repeats some items
        seen.add(i.get("id"))
        was = was or now
        cur = i.get("currency") or ""
        rate = (rates or {}).get(cur)
        out.append({"rank": len(out) + 1, "id": i.get("id"), "name": i["name"], "country": code,
                    "currency": cur, "was": was / 100, "price": now / 100,  # Steam sends hundredths
                    "percent": i.get("discount_percent") or 0, "saved": (was - now) / 100,
                    "saved_aud": round((was - now) / 100 / rate, 2) if rate else None,
                    "ends": i.get("discount_expiration")})
    return out


def collect(old=None, rates=None, get=fetch, now=None, pause=1.5):
    now = now or time.time()
    if old and now - old["at"] < EVERY:
        return old
    before = (old or {}).get("countries", {})
    data = {"at": now, "countries": {}, "failed": []}
    for code in COUNTRIES:
        try:
            d = get(code)
            top = rows(d["top_sellers"]["items"], code, rates)
            deals = rows(d["specials"]["items"], code, rates)
            if not top and not deals:
                raise ValueError("empty")
            last = {r["id"]: r["rank"] for r in before.get(code, {}).get("top", [])}
            for r in top:  # + is up since the last look; None is new, or the first look
                r["move"] = last[r["id"]] - r["rank"] if r["id"] in last else None
            data["countries"][code] = {"at": now, "top": top, "deals": deals}
        except Exception:  # one store failing must never stop the dashboard
            data["failed"].append(code)
            if code in before:
                data["countries"][code] = before[code]
        time.sleep(pause)
    return data


def largest(data, limit=25, by="percent", now=None):
    """One row per product: the country where its discount is largest."""
    now, best = now or time.time(), {}
    for c in data["countries"].values():
        for r in c["deals"] + c["top"]:
            if r["percent"] <= 0 or (r["ends"] and r["ends"] < now):
                continue
            k = (r[by] or 0, r["saved_aud"] or 0)
            if r["id"] not in best or k > best[r["id"]][0]:
                best[r["id"]] = (k, r)
    return [r for _, r in sorted(best.values(), key=lambda x: x[0], reverse=True)[:limit]]


def money(n, cur):
    return f"{escape(cur)} {n:,.2f}"


def html(data, first="AU", now=None):
    def name(r):
        return (f'<a href="https://store.steampowered.com/app/{int(r["id"])}/?cc={r["country"].lower()}" '
                f'target="_blank" rel="noopener">{escape(r["name"])}</a>')

    def saved(r):
        aud = f' <small>(about AUD {r["saved_aud"]:,.2f})</small>' if r["saved_aud"] is not None and r["currency"] != "AUD" else ""
        return money(r["saved"], r["currency"]) + aud

    deals = "".join(
        f'<tr><td>{name(r)}</td><td>{COUNTRIES[r["country"]]}</td><td><b>{r["percent"]}%</b></td><td>{saved(r)}<br>'
        f'<s>{money(r["was"], r["currency"])}</s><br>{money(r["price"], r["currency"])}</td></tr>'
        for r in largest(data, now=now)) or '<tr><td colspan="4">No discounts right now.</td></tr>'
    tops = ""
    for code in sorted(data["countries"], key=lambda c: (c != first, COUNTRIES[c])):
        c = data["countries"][code]
        old = " (older numbers: the last look failed)" if code in data["failed"] else ""
        body = "".join(
            f'<tr><td>{r["rank"]}</td><td>{name(r)}</td><td>{money(r["price"], r["currency"]) if r["price"] else "Free"}</td>'
            f'<td>{str(r["percent"]) + "% off" if r["percent"] else ""}</td>'
            f'<td>{"" if not r.get("move") else ("▲" if r["move"] > 0 else "▼") + str(abs(r["move"]))}</td></tr>'
            for r in c["top"])
        tops += (f'<details{" open" if code == first else ""}><summary>{COUNTRIES[code]}{old}</summary><div class="dp-x"><table>'
                 f'<tr><th>Rank</th><th>Product</th><th>Price</th><th>Discount</th><th>Move</th></tr>{body}</table></div></details>')
    gone = [COUNTRIES[c] for c in data["failed"] if c not in data["countries"]]
    miss = f'<p>No numbers yet for: {", ".join(gone)}.</p>' if gone else ""
    return f"""<section id="digital-products"><style>
#digital-products .dp-x{{overflow-x:auto}}#digital-products table{{border-collapse:collapse;width:100%;font-size:14px}}
#digital-products th,#digital-products td{{text-align:left;padding:7px 8px;border-bottom:1px solid #8884;vertical-align:top}}
#digital-products summary{{padding:10px 0;cursor:pointer;font-weight:600}}</style>
<h2>Digital products</h2><p>PC games and software on Steam. Steam shares rank and price, not units sold.</p>
<h3>Largest discounts</h3><p>Each product is shown once, for the country where its discount is largest.</p>
<div class="dp-x"><table><tr><th>Product</th><th>Country</th><th>Discount</th><th>You save, old and new price</th></tr>{deals}</table></div>
<h3>Best sellers by country</h3>{tops}{miss}</section>"""


if __name__ == "__main__":
    saved, out = sys.argv[1:]
    old = json.load(open(saved)) if os.path.exists(saved) else None
    d = old if old and time.time() - old["at"] < EVERY else collect(old, exchange())
    if d["countries"]:
        json.dump(d, open(saved, "w"))
        open(out, "w", encoding="utf-8").write(html(d))
    print(len(d["countries"]), "countries,", sum(len(c["top"]) for c in d["countries"].values()), "best sellers,",
          len(largest(d, 999)), "discounts, failed:", d["failed"] or "none")

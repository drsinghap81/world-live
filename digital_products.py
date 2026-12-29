"""Digital products for World Live: Steam best sellers and largest discounts by country.
The other stores and the page itself are in digital_charts.py.

Standard library only.   collect(old, rates) -> dict to save     html(data) -> section markup
  old    the dict saved last time, or None. Stores are asked again only after EVERY seconds.
  rates  optional {"AUD": 1.0, "INR": 58.0, ...}: units of each currency per 1 AUD.
         With rates, savings can be compared between countries; without, only percent is.

Steam shares rank and price, never units sold, so no sales numbers appear here.
The currency is the one Steam charges in that country (some countries are charged in USD).
"""
import json
import re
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
        for r in c["deals"] + c["top"] + c.get("gog", []):
            if r["percent"] <= 0 or (r["ends"] and r["ends"] < now):
                continue
            k = (r[by] or 0, r["saved_aud"] or 0)
            if r["id"] not in best or k > best[r["id"]][0]:
                best[r["id"]] = (k, r)
    return [r for _, r in sorted(best.values(), key=lambda x: x[0], reverse=True)[:limit]]


def money(n, cur):
    return f"{escape(cur)} {n:,.2f}"

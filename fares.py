"""The Cheapest flights page of World Live: Melbourne to Amritsar and back, checked once a day.

    python fares.py STATE.json OUT.html

Fares come from Google Flights through SerpApi, with the key in SERPAPI_KEY. Eight searches a day stay inside its
free 250 a month. The key is never printed. Without a key the page still shows the agents' advertised prices.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime
from html import escape
from zoneinfo import ZoneInfo

FROM, TO, MOST = "MEL", "ATQ", 8
TRIPS = [  # leave, return, why this pair; Victorian school holidays first when there is a choice
    ("2027-02-02", "2027-03-02", ""), ("2027-02-25", "2027-03-18", ""), ("2027-03-26", "2027-04-11", "School holidays"),
    ("2027-04-13", "2027-05-11", ""), ("2027-05-04", "2027-06-01", ""), ("2027-06-26", "2027-07-11", "School holidays"),
    ("2027-08-03", "2027-08-31", "Usually the cheapest month"), ("2027-09-18", "2027-10-03", "School holidays"),
    ("2027-11-02", "2027-11-30", ""), ("2027-12-18", "2028-01-23", "Long school holidays"),
]
USUAL = {8: 1146, 12: 1961}  # Cheapflights' average return fare by month
READ = date(2026, 12, 30)
AGENTS = [  # read by hand on READ
    ("I Want That Flight", "Compares many sites", "$795 return, Scoot, 25 February to 18 March", "https://iwantthatflight.com.au/cheap-flights/MEL/ATQ/melbourne-to-amritsar", ""),
    ("Momondo", "Compares many sites", "$979 return, Scoot, 2 February to 15 March", "https://www.momondo.com.au/flights/melbourne/amritsar", ""),
    ("Gurkhas Travel", "Small agent", "About $1,153 return, Air India, 27 April to 4 May", "https://gurkhastravel.com/", "0393881366"),
    ("Travel Ezy", "Small agent", "$1,849 return, Qantas, 18 January to 6 March", "https://travelezy.net.au/flight/melbourne-amritsar/", "0393666129"),
    ("Gaura Travel", "India specialist", "$529 one way, 1 February", "https://gauratravel.com.au/", "1300359463"),
    ("Mann Travel", "India specialist", "Ask for a price", "https://manntravel.com.au/flights-from-melbourne-to-amritsar/", "1300754002"),
]


def ask(path, **query):
    with urllib.request.urlopen(f"https://serpapi.com/{path}?" + urllib.parse.urlencode(query), timeout=60) as r:
        return json.load(r)


def watched(today):
    """Trips still ahead and already on sale; airlines open seats about 11 months ahead."""
    return [t for t in TRIPS if (date.fromisoformat(t[0]) - today).days > 1 and (date.fromisoformat(t[1]) - today).days <= 330][:MOST]


def cheapest(d):
    rows = [f for f in d.get("best_flights", []) + d.get("other_flights", []) if isinstance(f.get("price"), (int, float)) and f.get("flights")]
    if not rows:
        return None
    f = min(rows, key=lambda f: f["price"])
    return {"price": f["price"], "airline": ", ".join(dict.fromkeys(x.get("airline", "") for x in f["flights"])), "stops": len(f["flights"]) - 1,
            "minutes": f.get("total_duration"), "level": d.get("price_insights", {}).get("price_level")}


def collect(state, key, today, now):
    if not key or state.get("day") == today.isoformat():
        return False
    trips = watched(today)
    if ask("account.json", api_key=key).get("total_searches_left", 0) < len(trips):
        state["note"] = "The free searches for this month are used up, so these are the last prices found."
        return True
    state["day"], state["note"] = today.isoformat(), ""  # set first, so a fault cannot spend searches again today
    for leave, back, _ in trips:
        try:
            d = ask("search.json", engine="google_flights", departure_id=FROM, arrival_id=TO, outbound_date=leave, return_date=back,
                    type=1, adults=1, currency="AUD", gl="au", hl="en", sort_by=2, api_key=key)
            found = cheapest(d)
        except Exception as e:
            print("FARES", leave, type(e).__name__)
            continue
        if found:
            old = state.setdefault("trips", {}).get(leave + back, {})
            state["trips"][leave + back] = {**found, "at": now, "history": (old.get("history", []) + [[today.isoformat(), found["price"]]])[-120:]}
    return True


def when(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%b %Y}"


def live(leave, back):
    return "https://www.google.com/travel/flights?" + urllib.parse.urlencode({"q": f"flights from {FROM} to {TO} on {leave} through {back}", "curr": "AUD", "gl": "au"})


def link(text, url):
    return f'<a href="{escape(url, True)}" target="_blank" rel="noopener">{escape(text)}</a>'


def row(t, x):
    leave, back, why = t
    left = f"{when(leave)} to {when(back)}" + (f"<br><small>{why}</small>" if why else "") + f"<br><small>{link('Check now', live(leave, back))}</small>"
    if not x:
        return f"<tr><td>{left}</td><td>No price yet</td></tr>"
    h, notes = [p for _, p in x["history"]], []
    if len(h) > 1:
        change = h[-1] - h[-2]
        notes.append(f"{'Up' if change > 0 else 'Down'} ${abs(change):,} since the last check" if change else "Same as the last check")
        notes.append("Lowest seen so far" if h[-1] == min(h) and h[-1] < max(h) else f"Lowest seen: ${min(h):,}")
    if x.get("level"):
        notes.append(f"Google calls this price {escape(str(x['level']))}")
    usual = USUAL.get(date.fromisoformat(leave).month)
    if usual and x["price"] < usual:
        notes.append(f"{round(100 - 100 * x['price'] / usual)}% below the usual ${usual:,} for this month")
    hours = f", {round(x['minutes'] / 60)} hours out" if x.get("minutes") else ""
    stops = f"{x['stops']} stop{'s' if x['stops'] != 1 else ''}" if x["stops"] else "direct"
    seen = datetime.fromtimestamp(x["at"], ZoneInfo("Australia/Melbourne"))
    notes.append(f"Checked {seen.day} {seen:%b, %H:%M}")
    return f"<tr><td>{left}</td><td><b>${x['price']:,}</b><br>{escape(x['airline'])}, {stops}{hours}<br><small>{'<br>'.join(notes)}</small></td></tr>"


def page(state, key, today):
    trips, seen = watched(today), state.get("trips", {})
    rows = sorted(((t, seen.get(t[0] + t[1])) for t in trips), key=lambda r: (r[1] or {}).get("price", 1e9))
    best = rows[0] if rows and rows[0][1] else None
    if best:
        t, x = best
        top = f'<p class="top"><b>${x["price"]:,} return</b><br>{escape(x["airline"])}, {when(t[0])} to {when(t[1])}<br>{link("Check now and book", live(t[0], t[1]))}</p>'
    else:
        top = "<p>" + ("The first prices have not arrived yet." if key else "Daily prices start once the price key is added.") + "</p>"
    note = f"<p>{escape(state['note'])}</p>" if state.get("note") else ""
    agents = "".join(f"<tr><td>{link(n, u)}<br><small>{k}</small></td><td>{p}{f'<br><a href=tel:{tel}>Call {tel}</a>' if tel else ''}</td></tr>" for n, k, p, u, tel in AGENTS)
    return f"""<section id="cheapest-flights"><style>#cheapest-flights table{{border-collapse:collapse;width:100%;font-size:14px}}
#cheapest-flights td{{text-align:left;padding:8px 6px;border-bottom:1px solid #8884;vertical-align:top}}#cheapest-flights td:first-child{{width:44%}}
#cheapest-flights .top{{border:2px solid #1b64be;border-radius:12px;padding:12px}}#cheapest-flights .top b{{font-size:22px}}</style>
<h2>Cheapest flights</h2><p>Melbourne to Amritsar and back, one adult, in Australian dollars.</p>{top}{note}
<h3>By date, cheapest first</h3><p>Checked once a day on Google Flights, which compares airlines and booking sites. Check bags before you pay.</p><table>{"".join(row(*r) for r in rows)}</table>
<h3>Agents and other sites</h3><p>Advertised prices read on {READ.day} {READ:%B %Y}. They do not refresh, and the dates differ, so ask for a current price.</p><table>{agents}</table></section>"""


if __name__ == "__main__":
    path, out = sys.argv[1:]
    state = json.load(open(path)) if os.path.exists(path) else {}
    key, today = os.environ.get("SERPAPI_KEY", "").strip(), datetime.now(ZoneInfo("Australia/Melbourne")).date()
    try:
        if collect(state, key, today, time.time()):
            json.dump(state, open(path, "w"))
            open("fares-changed", "w").close()
    except Exception as e:  # never the message, which could hold the address with the key
        print("FARES problem", type(e).__name__)
    open(out, "w", encoding="utf-8").write(page(state, key, today))
    print("FARES key", "found" if key else "missing", "|", len(state.get("trips", {})), "trips with a price")

"""Travel deals (Shops tab) and Parking (Go out tab) of World Live.

    python travel.py TRAVEL.html PARKING.html

Read by hand from the linked pages on CHECKED; the lists do not refresh by themselves. Offers leave
the page after their last day, and fares with no last day leave after two weeks.
Live street parking is filled in on the phone (app/index.html), not here.
"""
import sys
from datetime import date, datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo

CHECKED = date(2026, 12, 30)
PEAK = date(2027, 12, 18)  # first day of the next long Victorian school holidays (Term 4 ends 17 December 2027)
K, CF = "https://www.kayak.com.au/flight-routes/", "https://www.cheapflights.com.au/flights-to-Amritsar/Melbourne/"
PILOT, OZ = "https://iknowthepilot.com.au/", "https://www.ozbargain.com.au/node/"
QF, LE = "https://www.qantas.com/holidays/exclusive-offers", "https://luxuryescapes.com/au/en-US/hotels"
GC = "https://luxuryescapes.com/au/gold-coast,queensland,australia.short-stay.holiday-packages"
S, SG = "https://smallideas.com.au/directory/", "https://smallideas.com.au/blog/summer-school-holidays-guide-melbourne-2026-2027/"
AS = "https://www.aroundschools.com.au/blog/summer-holiday-events-kids-melbourne-2027"

# name, passengers, dearest month, its usual return fare, cheapest month, its usual return fare, weeks ahead, page
ABROAD = [
    ("Amritsar", "", "December", 1961, "August", 1146, 10, CF),
    ("Delhi", "19,914 in December, 9,903 in June", "December", 1953, "February", 1209, 9, K + "Melbourne-ME1/New-Delhi-Indira-Gandhi-Intl-DEL"),
    ("Colombo", "", "December", 2087, "October", 1091, 14, K + "Melbourne-MEL/Colombo-Bandaranaike-Intl-CMB"),
    ("Singapore", "155,987 in December, 142,688 in June", "December", 1412, "February", 630, 26, K + "Melbourne-ME1/Singapore-Changi-SIN"),
    ("Bali", "94,354 in December, 102,151 in September", "December", 953, "February", 423, 23, K + "Melbourne-ME1/Denpasar-Bali-Ngurah-Rai-DPS"),
    ("Auckland", "115,524 in December, 72,664 in June", "December", 833, "May", 571, 11, K + "Melbourne-MEL/Auckland-Intl-AKL"),
    ("Christchurch", "41,567 in December, 21,240 in June", "December", 863, "May", 516, 12, K + "Melbourne-ME1/Christchurch-CHC"),
    ("Queenstown", "29,949 in December, 13,919 in June", "December", 910, "August", 668, 26, K + "Melbourne-ME1/Queenstown-Intl-ZQN"),
    ("Hong Kong", "72,776 in December, 55,342 in June", "December", 1571, "February", 932, 11, K + "Melbourne-ME1/Hong-Kong-Intl-HKG"),
    ("Kuala Lumpur", "68,442 in December, 45,231 in June", "December", 1285, "March", 705, 16, K + "Melbourne-ME1/Kuala-Lumpur-Intl-KUL"),
    ("Bangkok", "47,755 in December, 38,156 in June", "December", 1515, "May", 696, 14, K + "Melbourne-ME1/Bangkok-TH1"),
    ("Ho Chi Minh City", "44,930 in December, 37,667 in June", "December", 1409, "May", 527, 24, K + "Melbourne-ME1/Ho-Chi-Minh-City-SGN"),
    ("Tokyo", "26,406 in December, 18,851 in June", "December", 1700, "May", 1092, 14, K + "Melbourne-ME1/Tokyo-TYO"),
    ("Fiji (Nadi)", "about 26,000 in every month checked", "September", 1000, "February", 635, 23, K + "Melbourne-ME1/Nadi-NAN"),
]
HOME = [
    ("Sydney", "8.08 million a year", "December", 314, "July", 205, 24, K + "Melbourne-ME1/Sydney-Kingsford-Smith-SYD"),
    ("Gold Coast", "2.22 million a year, planes 90% full", "September", 294, "February", 184, 10, K + "Melbourne-ME1/Coolangatta-Gold-Coast-OOL"),
    ("Perth", "2.10 million a year", "April", 597, "May", 392, 5, K + "Melbourne-ME1/Perth-PER"),
    ("Hobart", "1.46 million a year", "October", 303, "January", 181, 14, K + "Melbourne-ME1/Hobart-HBA"),
    ("Cairns", "0.85 million a year", "September", 529, "February", 305, 20, K + "Melbourne-ME1/Cairns-CNS"),
]

# percent (None when no fair one exists), what it is measured against, name, place, price and terms, last day or None, page
FLIGHTS_ABROAD = [
    (44, "airline seller says up to 44% below average fares", "Seoul", "China Southern via Guangzhou", "$697 return. Two 23kg bags. Example dates 24 Feb to 8 Mar", None, PILOT + "seoul-much-to-love-south-korea-flights-from-641-return"),
    (40, "seller says about 40% below usual", "Istanbul", "China Southern via Guangzhou", "$1,039 return. Two 23kg bags. Example dates 2 to 22 Mar", None, PILOT + "bazaar-bargain-flights-to-istanbul-from-as-little-as-973-return"),
    (30, "below the KAYAK average of $983", "Bangkok", "Finnair, direct", "$687 return. 1 Feb to 10 Mar, or 5 to 28 Apr", None, OZ + "984342"),
    (13, "below the KAYAK average of $871", "Singapore", "Singapore Airlines, direct", "$758 return. 25kg bag and meals. Example dates 17 Feb to 19 Mar", None, PILOT + "direct-flights-to-singapore-on-5-star-singapore-airlines-from-just-576-return"),
    (None, "", "Nanjing or Xi'an", "China Eastern", "$594 return", None, OZ + "989548"),
    (None, "", "Osaka", "Shenzhen Airlines via Shenzhen", "$677 return with bags and meals", date(2027, 1, 20), OZ + "989873"),
    (None, "", "Phnom Penh", "Singapore Airlines", "$683 return", date(2027, 1, 6), OZ + "987621"),
    (None, "", "Bali, 7 nights with hotel", "Return flights, breakfast, massage", "$979 each, twin share", None, PILOT + "bali-dream-deal-just-859pp-for-7-nights-with-flights-includes-breakfast-massage-beach-club-more"),
    (None, "", "Zurich", "China Eastern via Shanghai", "$1,083 return. Two 23kg bags. Example dates 18 Jan to 4 Feb", None, PILOT + "swiss-bliss-awaits-flights-to-switzerland-from-just-1083-return"),
    (None, "", "Madrid", "China Southern", "from $1,169 return", None, OZ + "986808"),
    (None, "", "Paris", "Turkish Airlines via Istanbul", "$1,309 return. Example dates 1 to 15 Mar", None, PILOT + "say-bonjour-to-paris-with-1309-return-flights-on-the-world-5-airline"),
    (None, "", "Milan", "Singapore Airlines", "$1,385 return", date(2027, 1, 6), OZ + "987864"),
]
FLIGHTS_HOME = [
    (25, "up to 25%, chosen fares, in the Virgin app only", "Virgin Australia app sale", "Routes not listed, so check Melbourne", "One-way economy", None, "https://www.virginaustralia.com/au/en/specials/"),
]


def q(name, place, nights, price, value, last):
    return (round(100 * (value - price) / value), "off the value Qantas states", name, place, f"${price:,} for {nights} nights, two people. Stated value ${value:,}", last, QF)


def d(day, month=1):
    return date(2027, month, day)


VALUE = "off the value Luxury Escapes states"
HOTELS_ABROAD = [
    (75, VALUE, "Pullman Khao Lak", "Khao Lak, Thailand", "$1,299 for 7 nights", None, LE),
    (70, VALUE, "Siam Kempinski", "Bangkok, Thailand", "$999 for 2 nights", date(2026, 12, 31), LE),
    (54, VALUE, "Amilla Maldives", "Maldives", "$8,199 for 5 nights", None, LE),
    (53, VALUE, "Coco Bodu Hithi", "Maldives", "$5,199 for 5 nights", None, LE),
    q("Hilton Singapore Orchard", "Singapore", 3, 1399, 2617, d(15)),
    q("The Capitol Kempinski", "Singapore", 3, 1799, 2873, d(2, 2)),
    q("Mövenpick Jimbaran", "Bali, Indonesia", 5, 1459, 2128, d(28, 2)),
    q("The Stones Hotel, Legian", "Bali, Indonesia", 7, 1539, 1915, date(2026, 12, 31)),
    q("Outrigger Waikiki Beach", "Honolulu, Hawaii", 5, 3499, 3964, d(2, 2)),
]
HOTELS_HOME = [
    q("QT Melbourne", "Melbourne", 2, 549, 1193, d(15)), q("Novotel Alice Springs", "Alice Springs", 3, 687, 1320, d(12)),
    q("Holiday Inn Perth City Centre", "Perth", 2, 399, 731, d(8)), q("Ovolo Canberra", "Canberra", 2, 499, 897, d(8)),
    q("Hotel Indigo Adelaide Markets", "Adelaide", 2, 559, 994, d(10)), q("QT Perth", "Perth", 2, 599, 1042, d(8)),
    q("Lanson Place Parliament Gardens", "East Melbourne", 2, 499, 849, d(8)), q("Adelphi Hotel", "Melbourne", 2, 499, 842, date(2026, 12, 31)),
    q("Amora Hotel Brisbane", "Brisbane", 2, 549, 925, d(2, 2)), q("InterContinental Sanctuary Cove", "Gold Coast", 3, 1049, 1762, d(9)),
    q("Silky Oaks Lodge", "Mossman, near Cairns", 3, 3360, 4721, d(8)), q("Imperial Hotel", "Gold Coast", 3, 1299, 1781, d(8)),
    (22, VALUE, "Sheraton Grand Mirage", "Gold Coast", "$576 a night", None, GC), (19, VALUE, "RACV Royal Pines", "Gold Coast", "$246 a night", None, GC),
]
FREE, MEMBER = "free", "with Small Ideas membership"
KIDS = [
    (100, "kids free with a paying adult", "Port Phillip Ferries summer cruise", "Geelong and Portarlington", "Up to six kids free per $25 adult. Book online. Not the New Year's Eve cruise", d(26), "https://www.portphillipferries.com.au/packages/summer-discovery-cruises/"),
    (100, FREE, "New Year's Eve family fireworks, 9.30pm", "Kings Domain, Docklands, Flagstaff Gardens", "No booking", date(2026, 12, 31), AS),
    (100, "kids under 16 free, adults pay", "Melbourne Zoo, Moana trails", "Parkville", "Weekends, public holidays and school holidays", d(26), AS),
    (100, "kids under 16 free, adults pay", "Werribee Open Range Zoo, Bluey Dance Mode", "Werribee", "9 to 31 January. Free days are weekends, public holidays and school holidays", d(31), AS),
    (100, FREE, "NGV Kids Summer Festival", "NGV and Fed Square", "11 to 17 January", d(17), AS),
    (100, FREE, "Movies by the Bay: Minions and Monsters", "Altona", "Friday 15 January, no booking", d(15), AS),
    (100, FREE, "Midsumma Carnival family precinct", "Alexandra Gardens", "Sunday 17 January, 11.30am to 3pm", d(17), AS),
    (50, MEMBER, "Family swims", "Reservoir, Craigieburn, Northcote, Broadmeadows, Coburg and more", "One family swim at half price", None, SG),
    (50, MEMBER, "Myuna Farm", "South-east", "Family entry. Not public holidays", None, SG),
    (50, MEMBER, "The Funky Farm", "", "Children's entry with a paying adult", None, SG),
    (50, MEMBER, "Mr Slotcar", "Hallam", "", None, S + "mr-slotcar/"),
    (50, MEMBER, "OZ Tenpin Bowling", "Epping, Greensborough and others", "Two for one", None, "https://smallideas.com.au/discounts/school-holidays/"),
    (50, MEMBER, "Lollipops Knox", "Wantirna South", "Two for one, or half price for one child", None, S + "lollipops-knox/"),
    (50, MEMBER, "Inflatable Land", "Mornington", "Two for one, or half price for one child, each month", None, S + "inflatable-land-mornington/"),
    (46, MEMBER, "Kryal Castle", "near Ballarat", "$70 for two adults and two children, $130 at the gate", None, S + "kryal-castle/"),
    (25, MEMBER, "Luna Park", "St Kilda", "Unlimited rides. Not the family pass", None, S + "luna-park/"),
    (25, MEMBER, "Scienceworks", "Spotswood", "", None, SG), (25, MEMBER, "Melbourne Museum", "Carlton", "", None, SG),
    (20, MEMBER, "Bluey's Big Play", "Arts Centre Melbourne", "Tickets from $69.90. No shows on 1 January", d(3), "https://smallideas.com.au/blueys-big-play-discount-tickets/"),
    (20, MEMBER, "Ice HQ", "Reservoir", "", None, S + "ice-hq/"), (20, MEMBER, "Ark Play Cafe", "Epping", "Up to four kids. Book online", None, S + "ark-play-cafe/"),
    (15, MEMBER, "Zero Latency", "South Morang", "", None, S + "zero-latency-south-morang/"),
    (15, MEMBER, "Little Farm Plays", "South Morang", "", None, S + "little-farm-play/"),
    (10, MEMBER, "SEA LIFE Aquarium", "Melbourne", "", None, SG), (10, MEMBER, "Puffing Billy", "Belgrave", "", None, SG),
]
FLARE = "https://flareflights.com/flight-sales/"
SALES = [
    ("Qantas", "A named sale about every one to two weeks. In 2026: late January, 3-16 February, 27 July to 4 August, 18-25 August.", "https://rewardsthatfly.com.au/guides/when-to-book-flights-from-australia"),
    ("Jetstar", "In 2026: 9-12 January, 23-27 February, 4-11 May, 19-24 August, and after Christmas.", FLARE),
    ("Virgin Australia", "Boxing Day sale, 26-29 December. It sold seats 4 to 9 months ahead, and only some were cheaper than usual: of 65 fares checked, 20 were lower and 36 were higher.", FLARE),
    ("Singapore Airlines", "New Year sale, 2-26 January 2026. None announced for 2027 when checked.", FLARE),
    ("Air New Zealand", "New Year sale, 7-19 January 2026. None announced for 2027 when checked.", FLARE),
]

WILSON = "https://www.wilsonparking.com.au/parking-locations/victoria/melbourne-cbd/"
QVM, PEDIA = "https://qvm.com.au/parking/car-park-rates/", "https://www.melbournepedia.com.au/visit/free-parking-melbourne-cbd/"
PAID = [
    (75, "off the $75 day rate", "Melbourne Central", "300 Lonsdale St", "Early bird $19. Enter before 10am, leave after 3pm, any day", None, WILSON + "melbourne-central-car-park/"),
    (54, "off the $52 day rate", "500 La Trobe St", "West Melbourne", "Early bird $24. Monday to Friday, enter 5-9am, leave after 2pm", None, WILSON + "500-la-trobe-st-car-park/"),
    (25, "off the first two hours", "Queen Victoria Market", "Queen St", "$2 off $8. Market days after 9am, with the QVM Parking app and a code inside the market", None, QVM),
    (25, "off the $20 day rate", "The District Docklands", "Waterfront Way", "Weekday early bird $15. Enter 6-10am, leave after 3pm", None, PEDIA),
    (19, "off the drive-up price", "200 Queen St", "City", "Weekend $13 online, $16 at the gate", None, WILSON + "200-queen-st-car-park/"),
    (13, "off the drive-up price", "200 Queen St", "City", "Weeknight $13 online, $15 at the gate. Enter after 4pm, leave before 6am", None, WILSON + "200-queen-st-car-park/"),
    (8, "off the drive-up price", "500 La Trobe St", "West Melbourne", "Weeknight $12 online, $13 at the gate", None, WILSON + "500-la-trobe-st-car-park/"),
    (None, "", "Wilson, chosen car parks", "Melbourne", "$9 all day with code VALUE. Weekdays, prepay in the Wilson app. Until 5pm on New Year's Eve, not on public holidays", d(8), "https://www.wilsonparking.com.au/whats-on/melbourne-summer-parking-deals"),
]
FREEPARK = [
    ("Queen Victoria Market", "Queen St", "6-9am on market days: Tuesday, Thursday to Sunday", PEDIA),
    ("South Melbourne Market", "187 York St", "First 2 hours, every day", PEDIA),
    ("The District Docklands", "90 Waterfront Way and 88 Pearl River Rd", "First 90 minutes, any time", PEDIA),
    ("Green-signed street bays", "City of Melbourne", "Up to 15 minutes with the EasyPark app", "https://www.melbourne.vic.gov.au/parking-signs-and-rules"),
    ("Chetwynd St", "West Melbourne, Victoria St to Rosslyn St", "Some 1-hour bays with no fee", PEDIA),
    ("Arden and Laurens streets", "North Melbourne", "Some 4-hour bays with no fee", PEDIA),
    ("River Esplanade", "Yarra's Edge, Docklands", "Some 2-hour bays with no fee", PEDIA),
]


def link(name, url):
    return f'<a href="{escape(url, True)}" target="_blank" rel="noopener">{escape(name)}</a>'


def day(x):
    return f"{x.day} {x:%B}"


def live(rows, today, undated=None):
    """Offers still on, largest discount first; those with no percent go last in their own order."""
    keep = [r for r in rows if (today <= r[5] if r[5] else undated is None or (today - CHECKED).days <= undated)]
    return sorted(keep, key=lambda r: -(r[0] or 0))


def table(rows, today):
    if not rows:
        return "<p>Nothing current. The offers read last time have ended.</p>"
    out = ""
    for pc, basis, name, place, terms, last, url in rows:
        until = ("Last day today" if last == today else f"Until {day(last)}") if last else ""
        off = "<b>Free</b>" if pc == 100 and basis == FREE else f"<b>{'Up to ' if 'up to' in basis else ''}{pc}% off</b><br><small>{escape(basis.removeprefix('off '))}</small>" if pc and pc < 100 else f"<b>Kids free</b><br><small>{escape(basis)}</small>" if pc else ""
        notes = "<br>".join(x for x in (off, escape(terms), f"<small>{until}</small>" if until else "") if x)
        out += f'<tr><td>{link(name, url)}{f"<br><small>{escape(place)}</small>" if place else ""}</td><td>{notes}</td></tr>'
    return f"<table>{out}</table>"


def routes(rows, today):
    out = ""
    for name, people, dear, high, cheap, low, weeks, url in sorted(rows, key=lambda r: r[5] / r[3]):
        by = PEAK - timedelta(weeks=weeks)
        plan = f"<br>For {day(PEAK)} {PEAK.year}: compare fares by {day(by)}" if dear == "December" and today <= by else ""
        out += (f"<tr><td>{link(name, url)}{f'<br><small>{people}</small>' if people else ''}</td>"
                f"<td><b>{round(100 - 100 * low / high)}% less</b> in {cheap}<br>{dear} ${high:,}, {cheap} ${low:,}"
                f"<br><small>Usually cheapest about {weeks} weeks ahead{plan}</small></td></tr>")
    return f"<table>{out}</table>"


def fold(title, body, open_=False):
    return f'<details{" open" if open_ else ""}><summary>{title}</summary>{body}</details>'


def style(i):
    return f"""<style>#{i} table{{border-collapse:collapse;width:100%;font-size:14px}}
#{i} td{{text-align:left;padding:8px 6px;border-bottom:1px solid #8884;vertical-align:top;overflow-wrap:anywhere}}#{i} td:first-child{{width:40%}}
#{i} summary{{padding:10px 0;cursor:pointer;font-weight:600}}#{i} h4{{margin:14px 0 4px}}</style>"""


def read_on(today):
    age = (today - CHECKED).days
    return f"Checked {day(CHECKED)} {CHECKED.year}." + (f" That was {age} days ago, so many may have changed." if age > 14 else "")


def travel(today):
    fa, fh = live(FLIGHTS_ABROAD, today, 14), live(FLIGHTS_HOME, today, 14)
    ha, hh, kids = live(HOTELS_ABROAD, today, 30), live(HOTELS_HOME, today, 30), live(KIDS, today)
    best = sorted([r for group in (fa + fh, ha + hh, kids) for r in sorted(group, key=lambda r: -(r[0] or 0))[:4] if r[0]], key=lambda r: -r[0])
    return f"""<section id="travel-deals">{style("travel-deals")}
<h2>Travel and kids deals</h2><p>{read_on(today)} Prices are Australian dollars, and flights leave from Melbourne.</p>
<h3>Best discounts</h3><p>The top four each from flights, hotels and kids activities. Each row says what its discount is measured against. Hotel sites set their own "value", so those percentages can look larger than the real saving.</p>{table(best, today)}
<h3>Busy routes: when to fly and book</h3><p>Usual return fares by month, largest gap first. Passenger counts cover both directions.</p>
{fold("International routes", "<p>Most are dearest in December, when the long school holidays start on 18 December.</p>" + routes(ABROAD, today), True)}
{fold("National routes", "<p>Sydney peaks in December. Gold Coast and Cairns are dearest in September, which has school holidays from the 18th.</p>" + routes(HOME, today))}
{fold("How many days before to book", '''<ul><li><b>Four to six weeks</b> ahead was cheapest on average in Expedia's Australian bookings. It saved about $40 on national and $140 on international flights, compared with six months ahead.</li>
<li>KAYAK's figure is different for each route, from 5 to 26 weeks. For busy December trips, use the earlier of the two.</li>
<li><b>Do not wait for the last weeks.</b> On Melbourne to Amritsar, Jetcost found three weeks ahead dearest, and Cheapflights saw fares climb sharply in the last two weeks.</li>
<li>February fares were up to 74% below December. Flying on Friday was up to 12% cheaper than on Sunday.</li></ul>
<p>Sources: <a href="https://www.expedia.com/newsroom/expedia-au-2026-air-hacks/" target="_blank" rel="noopener">Expedia</a>, <a href="https://www.jetcost.com.au/flights/melbourne-tullamarine/amritsar-sri-guru-ram-dass-jee-international/MEL-ATQ" target="_blank" rel="noopener">Jetcost</a>, ''' + link("Cheapflights", CF) + ".</p>")}
{fold("When each airline has sales", "<p>No source found shows how each airline's price changes by days before travel. These are the sale dates seen.</p><table>" + "".join(f"<tr><td>{link(a, u)}</td><td>{t}</td></tr>" for a, t, u in SALES) + "</table>")}
<h3>Flights</h3>{fold("International", table(fa, today))}{fold("National", "<p>No dated Melbourne sale fares were on when checked. Virgin's Boxing Day sale ended on 29 December.</p>" + table(fh, today))}
<h3>Hotels</h3>{fold("International", table(ha, today))}{fold("National", table(hh, today))}
<h3>Kids activities</h3>{fold("In and near Melbourne", "<p>Small Ideas membership is $42.95 a year for the family. Its offers show no end dates, so check before you go.</p>" + table(kids, today))}
<p><small>Passenger counts: <a href="https://www.bitre.gov.au/sites/default/files/documents/International_airline_activity_1225.pdf" target="_blank" rel="noopener">BITRE international</a> (2025) and <a href="https://www.bitre.gov.au/sites/default/files/documents/Domestic%20Aviation%20Activity%202025-26.pdf" target="_blank" rel="noopener">national</a> (year to June 2026). Fares: KAYAK, and Cheapflights for Amritsar.</small></p></section>"""


def parking(today):
    free = "".join(f"<tr><td>{link(n, u)}<br><small>{escape(p)}</small></td><td>{escape(t)}</td></tr>" for n, p, t, u in FREEPARK)
    return f"""<section id="parking">{style("parking")}
<h2>Parking</h2><p>{read_on(today)} The sign at the bay always decides.</p>
<details id="parking-live"><summary>Street parking now: free, paid and how full</summary><div>Loading…</div></details>
<h3>Free parking</h3><table>{free}</table>
<h3>Paid parking discounts</h3><p>Largest discount first. These car parks do not publish how full they are.</p>{table(live(PAID, today), today)}
<p><small>City street meters are listed at $7.30 an hour on weekdays before 7pm, and $4.20 at night and on weekends. Sunday is not automatically free.</small></p></section>"""


if __name__ == "__main__":
    now = datetime.now(ZoneInfo("Australia/Melbourne")).date()
    for path, make in zip(sys.argv[1:], (travel, parking)):
        open(path, "w", encoding="utf-8").write(make(now))
    print("TRAVEL", len(ABROAD) + len(HOME), "routes")

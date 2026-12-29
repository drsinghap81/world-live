"""The Entertainment tab of World Live: happy hours, drinks, food, spa and movie offers around Melbourne.

    python entertainment.py OUT.html

These offers were read by hand from the linked pages on CHECKED; they do not refresh by themselves.
Only the "On today" list changes, by the day in Melbourne.
Each row: days (Mon=0; "" when the page gives none), place, area, time, offer, source page, [last day].
"""
import sys
from datetime import date, datetime
from html import escape
from zoneinfo import ZoneInfo

CHECKED = date(2026, 12, 29)
ALL, WEEK = "0123456", "01234"
EDC = "https://eatdrinkcheap.com.au/melbourne/"
SM, EP, BU, CBD = EDC + "south+morang-specials", EDC + "epping-specials", EDC + "parma-specials-bundoora", EDC + "melbourne+cbd-happy+hour-specials"
MARTINI, TIGHT = "https://martiniandco.com.au/express-lunch/", "https://www.tightarses.au/melbourne-cbd/drinks"
BASE, MATES = "https://baseplentyvalley.com.au/specials-3", "https://moviemates.social/deals"
SMALL = "https://smallideas.com.au/discounted-movie-tickets-melbourne/"
H = "https://saunahound.com.au/venue/"
CITY = "https://whatson.melbourne.vic.gov.au/article/ten-things-for-10-or-less"
RACV = "https://www.racv.com.au/membership/member-discounts/movies-events/movie-tickets.html"

OFFERS = {
    "Happy hours and drink prices: northern suburbs": [
        (WEEK, "Martini + Co", "Plenty Valley", "11am-4pm", "Cocktails $10.90, house wine $7.90. Not on public holidays", MARTINI),
        ("", "Commercial Hotel", "South Morang", "4-6pm", "Schooners $7, house wine $8, selected spirits $8. Listed as until 7 March, no year given", SM),
        ("1", "Sporting Globe", "Plenty Valley", "12-9pm", "Half-price Little Bull pints and house wines", SM),
        (ALL, "TGI Fridays", "Epping", "12-9pm", "Coors pints $9.90", SM),
        (WEEK, "TGI Fridays", "Epping", "4-5pm", "Margaritas and Long Island iced teas $12.90. Schooners, house wine and house spirits $6.90", SM),
        (ALL, "Republic Tavern", "Epping", "3-6pm", "House pints $10, wines and basic spirits $10, tap cocktails $16", SM),
        ("1", "Infuse", "Greensborough", "5-10pm", "Beer and wine $7, spritz $10, cocktails $14 (ladies night)", SM),
        ("123456", "Eltham Social", "Eltham", "3-6pm", "House wines $8, pints $10, cocktails from $12", SM),
        ("", "Lower Plenty Hotel", "Lower Plenty", "4-6pm", "House wine $5, sparkling $5, schooners $7", SM),
        ("", "Edwardes Lake Hotel", "Reservoir", "5-6pm", "Schooners and wines from $7, selected spirits from $8", SM),
    ],
    "Happy hours and drink prices: city": [
        (ALL, "Thailand on Bourke", "108 Bourke St", "4-7pm", "Wine $5, pints $6, jugs $10, bottles $15", CBD),
        (WEEK, "Melbourne Winery", "247 Flinders Lane", "3-7pm", "Wine and beer $6, cocktails $14", CBD),
        (WEEK, "Lion Hotel", "Melbourne Central", "4-7pm", "Pots $5, house wine $7, spirits $8, pints $10, jugs $20", CBD),
        ("1234", "Hofbräuhaus", "18-28 Market Lane", "4-6pm", "German beer: 300ml $6, 500ml $9, 1 litre $16. Bar areas only", TIGHT),
        (ALL, "Father's Office", "249 Little Lonsdale St", "5-8pm", "Wine $8, spirits $10, pints from $10, Aperol Spritz $12, cocktails $15", CBD),
        (WEEK, "Henry & the Fox", "525 Little Collins St", "3-6pm", "House wine $8, Great Northern pints $10, spritz from $10", CBD),
        (WEEK, "Cha Ching", "348 Flinders Lane", "4-6pm", "Oysters $2, beer $8, cocktails $15", CBD),
        (ALL, "HER Bar", "270 Lonsdale St", "4-6pm", "Selected beers $8, wine $10, Aperol Spritz $12, cocktails from $14", TIGHT),
        ("0123", "JUNI", "136 Exhibition St", "4-6pm", "Beer and wine $9", CBD),
        (ALL, "The Last Jar", "616 Elizabeth St", "4-7pm", "Wine and house spirits $9, pints $10, Aperol Spritz $14", CBD),
        (WEEK, "Riverland Bar", "Federation Wharf", "4-6pm", "Selected pints, wine, spirits and spritz $10", CBD),
        (ALL, "Asian Beer Cafe", "Melbourne Central", "12-4pm", "Aperol Spritz $12, beer jugs $15, cocktail jugs $25", "https://asianbeercafe.com.au/happy-hour/"),
    ],
    "Food offers": [
        ("0", "Base", "Plenty Valley", "", "Parma night: most parmas $17. Sides $4 extra", BASE),
        ("1", "Base", "Plenty Valley", "", "Burger day: most burgers $18, standard burger $16. Chips $4 extra", BASE),
        (WEEK, "Martini + Co", "Plenty Valley", "11am-4pm", "Express lunch: every dish under $20, from $9.90. Chicken parma $19.90", MARTINI),
        ("1", "Sporting Globe", "Plenty Valley", "12-9pm", "Half-price porterhouse steak. Conditions apply", SM),
        ("1", "TGI Fridays", "Epping", "12-9pm", "Wings $1 each", SM),
        ("2", "TGI Fridays", "Epping", "12-9pm", "Half-price full rack of ribs", EP),
        ("3", "TGI Fridays", "Epping", "12-9pm", "Steak night. Price not listed", EP),
        ("3", "Republic Tavern", "Epping", "5-9pm", "Parma night. Price not listed", EP),
        ("6", "Republic Tavern", "Epping", "", "Kids eat free", EP),
        ("2", "Fat Chef", "Mernda", "11am-9pm", "Steak night. Price not listed", EDC + "mernda-specials"),
        ("", "Summerhill Hotel", "Reservoir", "5-8pm", "Parma night $17. Ask which day", SM),
        ("", "Edwardes Lake Hotel", "Reservoir", "", "Parma night $19. Ask which day", SM),
        ("", "Lower Plenty Hotel", "Lower Plenty", "Lunch and dinner", "250g porterhouse with a pot or house wine $28", SM),
        ("1", "Craftsman's Corner Bar", "Brunswick East", "5-9pm", "Parma $15", BU),
        ("1", "Goldy's Tavern", "Collingwood", "from 3pm", "Parma $20", BU),
    ],
    "Movie discounts": [
        ("1", "Village Cinemas", "Check your cinema", "", "Half-price standard adult tickets with free Vrewards membership", MATES),
        ("0", "Village Cinemas", "RACV members", "", "Movie Monday voucher $11. Not on public holidays; extra for special screens", RACV),
        (ALL, "Village Cinemas", "RACV members", "", "Adult tickets from $18", RACV),
        (ALL, "Village Cinemas", "Small Ideas members ($42.95 a year)", "", "Adult $13.20, child $11.30. Not after 5pm Friday or Saturday", SMALL),
        ("1", "Hoyts", "Check your cinema", "", "Standard tickets from $13.50, no membership", MATES),
        ("01", "Palace Cinemas", "Inner Melbourne", "", "From $12, no membership", MATES),
        (ALL, "Reading Cinemas", "Selected Victorian cinemas", "", "Tickets from $10. Check the Epping price", MATES),
        ("0", "Cinema Nova", "Carlton", "", "$8 before 4pm, $11 in the evening", CITY),
    ],
    "Spas, saunas and bathhouses": [
        (ALL, "Mill Park Leisure", "Mill Park", "closes 10pm Mon-Thu, 9.30pm Fri, 8pm weekends", "Swim, spa and sauna $13.75", "https://www.millparkleisure.com.au/venue/entry-fees/"),
        (ALL, "WaterMarc", "Greensborough", "closes 9.30pm Mon-Fri, 7.30pm weekends", "Swim, spa, sauna and steam $16.70, ages 16 and over", "https://www.watermarcbanyule.com.au/venue/entry-fees/"),
        ("", "Ultimate Recovery Studio", "South Morang", "book first", "Infrared sauna and ice bath. Price not listed", "https://ultimaterecoverystudio.com.au/"),
        ("", "Loving Miracles", "South Morang", "book first", "Float tank and infrared sauna, from $79", "https://recoverymap.com.au/infrared-sauna/"),
        ("", "Wildsoul Wellness", "Coburg", "book first", "Sauna sessions from $38", H + "wildsoul-wellness-coburg"),
        ("", "Wellness Social Club", "Preston", "50 min", "Sessions from $57", H + "wellness-social-club-preston"),
        ("", "Sauna Goose", "Northcote", "60 min", "Sessions from $27", H + "sauna-goose-northcote"),
        ("", "Sense of Self", "Collingwood", "2 hours", "Bathhouse from $65", H + "sense-of-self-collingwood"),
        ("", "AUN Bathhouse", "North Melbourne", "70 min", "From $46.50, conditions apply", H + "aun-bathhouse-north-melbourne"),
        ("", "Sauna Boat", "Docklands", "60 min", "Floating sauna, $55 each", H + "sauna-boat-melbourne-docklands"),
        ("", "Soak Bathhouse", "South Melbourne, South Yarra", "60 min", "Early sessions from $39.95", H + "soak-south-melbourne"),
    ],
    "Shows and activities": [
        ("", "Halftix", "208 Little Collins St", "", "Discounted theatre, comedy and tour tickets", "https://seniorsinmelbourne.com.au/halftix/"),
        ("1", "Arts Centre Melbourne", "Southbank", "from 12pm", "Discounted tickets released for 12 hours", CITY),
        ("1", "O'Brien Icehouse", "Docklands", "", "Ice skating under $20 with skate hire, booked online", CITY),
    ],
}
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def days(d):
    if not d:
        return "Check day"
    if d == ALL:
        return "Every day"
    n = [int(c) for c in d]
    return f"{DAYS[n[0]]}-{DAYS[n[-1]]}" if len(n) > 2 and n[-1] - n[0] == len(n) - 1 else ", ".join(DAYS[i] for i in n)


def table(rows):
    return "<table>" + "".join(
        f'<tr><td><a href="{escape(r[5], True)}" target="_blank" rel="noopener">{escape(r[1])}</a><br><small>{escape(r[2])}</small></td>'
        f'<td>{escape(r[4])}<br><small>{", ".join(x for x in (days(r[0]), escape(r[3])) if x)}</small></td></tr>' for r in rows) + "</table>"


def page(today=None):
    today = today or datetime.now(ZoneInfo("Australia/Melbourne")).date()
    live = {k: [r for r in v if len(r) < 7 or today <= r[6]] for k, v in OFFERS.items()}
    now = "".join(f"<h4>{k}</h4>{table(t)}" for k, v in live.items() if (t := [r for r in v if str(today.weekday()) in r[0]]))
    age = (today - CHECKED).days
    old = f" That was {age} days ago, so many may have changed." if age > 30 else ""
    return f"""<section id="entertainment"><style>
#entertainment table{{border-collapse:collapse;width:100%;font-size:14px}}
#entertainment td{{text-align:left;padding:8px 6px;border-bottom:1px solid #8884;vertical-align:top}}#entertainment td:first-child{{width:38%}}
#entertainment summary{{padding:10px 0;cursor:pointer;font-weight:600}}#entertainment h4{{margin:14px 0 4px}}</style>
<h2>Entertainment</h2><p>Melbourne: northern suburbs and city. Offers were read on {CHECKED.day} {CHECKED:%B %Y} and do not update by themselves.{old}
Venues change them often, mostly around public holidays, so call before you go. Tap a name for the page it came from.</p>
<h3>On today ({today:%A})</h3>{now}
<h3>All offers</h3>{"".join(f"<details><summary>{k}</summary>{table(v)}</details>" for k, v in live.items())}</section>"""


if __name__ == "__main__":
    open(sys.argv[1], "w", encoding="utf-8").write(page())
    print("ENTERTAINMENT", sum(map(len, OFFERS.values())), "offers")

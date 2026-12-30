"""Travel deals and the trip planner (Shops tab), and Parking (Go out tab) of World Live.

    python travel.py TRAVEL.html PARKING.html PLANNER.html PLANNER.json

Read by hand from the linked pages on CHECKED; the lists do not refresh by themselves. Offers leave
the page after their last day, and fares with no last day leave after two weeks.
Live street parking is filled in on the phone (app/index.html), not here.
"""
import json
import re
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


# What the planner (app/planner.js) knows. Daily costs come from budgetyourtrip.com country pages: a double room for
# two, then food and local transport for one person, in US dollars, and the year of the page. None: no usable figure.
BYT = "https://www.budgetyourtrip.com/"
DAILY = {
    "AU": (140, 57, 30, 2026, BYT + "australia"), "IN": (31, 15, 5.84, 2026, BYT + "india"), "SG": (203, 47, 11, 2024, BYT + "singapore"),
    "LK": (49, 16, 4.98, 2024, BYT + "sri-lanka"), "TH": (65, 15, 12, 2020, BYT + "thailand"), "MY": (76, 15, 10, 2020, BYT + "malaysia"),
    "ID": (47, 13, None, 2019, BYT + "indonesia"), "KR": (147, 24, 12, 2020, BYT + "south-korea"), "FJ": (171, 31, 7.18, None, BYT + "fiji"),
    "KH": (25, 12, 5.24, 2020, BYT + "cambodia"), "CN": (59, 18, 15, 2020, BYT + "china"), "ES": (134, 32, 13, 2020, BYT + "spain"),
    "FR": (166, 31, None, 2017, BYT + "france"),
}
# No usable page for these, so a country with roughly similar prices stands in, and the planner says so.
STAND_IN = {"NZ": "AU", "JP": "KR", "HK": "SG", "IT": "FR", "CH": "SG", "VN": "TH", "TR": "TH"}
NAMES = {"AU": "Australia", "KR": "South Korea", "SG": "Singapore", "FR": "France", "TH": "Thailand"}
USD = 1.5  # Australian dollars for one US dollar, as those pages convert it in December 2026
# average return fare on the same KAYAK pages; Amritsar has none, so the middle of its two months is used
AVERAGE = {"Delhi": 1425, "Colombo": 1394, "Singapore": 871, "Bali": 660, "Auckland": 654, "Christchurch": 631, "Queenstown": 724, "Hong Kong": 1135,
           "Kuala Lumpur": 880, "Bangkok": 983, "Ho Chi Minh City": 774, "Tokyo": 1241, "Fiji (Nadi)": 797, "Sydney": 242, "Gold Coast": 239, "Cairns": 416, "Hobart": 231}
PLACES = {  # country, latitude, longitude, other names
    "Amritsar": ("IN", 31.63, 74.87, "punjab"), "Delhi": ("IN", 28.61, 77.21, "new delhi"), "Colombo": ("LK", 6.93, 79.85, "sri lanka"),
    "Singapore": ("SG", 1.35, 103.82, ""), "Bali": ("ID", -8.65, 115.22, "denpasar"), "Auckland": ("NZ", -36.85, 174.76, ""),
    "Christchurch": ("NZ", -43.53, 172.64, ""), "Queenstown": ("NZ", -45.03, 168.66, ""), "Hong Kong": ("HK", 22.32, 114.17, ""),
    "Kuala Lumpur": ("MY", 3.14, 101.69, "kl"), "Bangkok": ("TH", 13.76, 100.5, ""), "Ho Chi Minh City": ("VN", 10.78, 106.7, "saigon"),
    "Tokyo": ("JP", 35.68, 139.69, ""), "Fiji (Nadi)": ("FJ", -17.8, 177.42, "fiji|nadi"), "Seoul": ("KR", 37.57, 126.98, ""),
    "Istanbul": ("TR", 41.01, 28.98, ""), "Osaka": ("JP", 34.69, 135.5, ""), "Phnom Penh": ("KH", 11.56, 104.92, ""), "Zurich": ("CH", 47.38, 8.54, ""),
    "Madrid": ("ES", 40.42, -3.7, ""), "Paris": ("FR", 48.86, 2.35, ""), "Milan": ("IT", 45.46, 9.19, ""), "Maldives": ("MV", 4.18, 73.51, "male"),
    "Sydney": ("AU", -33.87, 151.21, ""), "Gold Coast": ("AU", -28.0, 153.43, "surfers paradise"), "Perth": ("AU", -31.95, 115.86, ""),
    "Hobart": ("AU", -42.88, 147.33, "tasmania"), "Cairns": ("AU", -16.92, 145.77, ""), "Adelaide": ("AU", -34.93, 138.6, ""),
    "Brisbane": ("AU", -27.47, 153.03, ""), "Canberra": ("AU", -35.28, 149.13, ""), "Alice Springs": ("AU", -23.7, 133.88, "uluru"),
}
FARE_MONTHS = {"Seoul": [2, 3], "Istanbul": [3], "Bangkok": [2, 3, 4], "Singapore": [2, 3], "Zurich": [1, 2], "Paris": [3]}  # months each deal fare is shown for
STOPS = [  # town, latitude, longitude, why stop
    ("Ballarat", -37.56, 143.86, "Sovereign Hill and the lake playground"), ("Ararat", -37.28, 142.93, "Gum San Chinese museum"),
    ("Horsham", -36.71, 142.2, "River playground and cafes"), ("Nhill", -36.33, 141.65, "Aviation museum and a silo stop"), ("Bordertown", -36.31, 140.77, "Free wildlife park with white kangaroos"),
    ("Keith", -36.1, 140.35, "Early Settlers Cottage"), ("Tailem Bend", -35.25, 139.46, "River Murray lookout and playground"), ("Hahndorf", -35.03, 138.81, "German village and bakeries"),
    ("Seymour", -37.03, 145.13, "Vietnam Veterans walk"), ("Euroa", -36.75, 145.57, "Shady creek park"), ("Glenrowan", -36.46, 146.22, "Giant Ned Kelly statue"),
    ("Wangaratta", -36.36, 146.32, "Large riverside playground"), ("Albury", -36.08, 146.92, "Murray River swimming and Noreuil Park"), ("Holbrook", -35.73, 147.31, "A full-size submarine in the park"),
    ("Tarcutta", -35.28, 147.74, "Halfway rest stop"), ("Gundagai", -35.07, 148.11, "Dog on the Tuckerbox"), ("Yass", -34.84, 148.91, "Riverside park and cafes"),
    ("Goulburn", -34.75, 149.72, "The Big Merino"), ("Berrima", -34.49, 150.34, "Historic village and lolly shop"),
    ("Shepparton", -36.38, 145.4, "Lake playground and painted cows"), ("Tocumwal", -35.81, 145.57, "River beach"), ("Jerilderie", -35.36, 145.73, "Lake and Ned Kelly history"),
    ("Narrandera", -34.75, 146.55, "Koala reserve"), ("West Wyalong", -33.92, 147.21, "Main street cafes"), ("Forbes", -33.38, 148.01, "Lake walk"), ("Parkes", -33.13, 148.17, "Radio telescope with a free visitor centre"),
    ("Dubbo", -32.25, 148.6, "Taronga Western Plains Zoo"), ("Coonabarabran", -31.27, 149.28, "Stargazing and Warrumbungle views"), ("Narrabri", -30.33, 149.78, "Telescope array visitor centre"),
    ("Moree", -29.46, 149.84, "Hot artesian pools"), ("Goondiwindi", -28.55, 150.31, "River walk"), ("Warwick", -28.21, 152.03, "Rose gardens"), ("Toowoomba", -27.56, 151.95, "Picnic Point lookout"),
    ("Tamworth", -31.09, 150.93, "Golden Guitar"), ("Armidale", -30.51, 151.67, "Waterfalls nearby"), ("Newcastle", -32.93, 151.78, "Beach and ocean baths"), ("Port Macquarie", -31.43, 152.91, "Koala Hospital"),
    ("Coffs Harbour", -30.3, 153.11, "The Big Banana"), ("Ballina", -28.86, 153.56, "The Big Prawn"),
    ("Traralgon", -38.2, 146.54, "Park and cafes"), ("Sale", -38.11, 147.06, "Lake Guthridge playground"), ("Lakes Entrance", -37.88, 147.98, "Beach and lakes"), ("Eden", -37.06, 149.9, "Whale museum"),
    ("Narooma", -36.22, 150.13, "Seals at the inlet"), ("Batemans Bay", -35.71, 150.18, "Beaches"),
    ("Geelong", -38.15, 144.36, "Eastern Beach playground"), ("Colac", -38.34, 143.59, "Lake and botanic gardens"), ("Lorne", -38.54, 143.98, "Beach and swing bridge"), ("Apollo Bay", -38.76, 143.67, "Beach and bakery"),
    ("Port Campbell", -38.62, 142.99, "Near the Twelve Apostles"), ("Warrnambool", -38.38, 142.48, "Lake Pertobe adventure playground"), ("Hamilton", -37.74, 142.02, "Lake playground"), ("Mount Gambier", -37.83, 140.78, "Blue Lake"),
    ("Castlemaine", -37.06, 144.22, "Botanic gardens playground"), ("Bendigo", -36.76, 144.28, "Trams and Rosalind Park"), ("Echuca", -36.14, 144.75, "Paddle steamers"), ("Swan Hill", -35.34, 143.55, "Pioneer Settlement"),
    ("Ouyen", -35.07, 142.32, "Bakery and playground"), ("Mildura", -34.19, 142.16, "Murray River cruises"), ("Renmark", -34.17, 140.75, "Riverfront park"),
    ("Koo Wee Rup", -38.2, 145.49, "Bakery stop"), ("Leongatha", -38.48, 145.95, "Cafes and park"), ("Yea", -37.21, 145.43, "Wetlands walk"), ("Mansfield", -37.05, 146.09, "Playground and cafes"), ("Myrtleford", -36.56, 146.72, "Adventure playground"),
    ("Port Augusta", -32.49, 137.77, "Arid Lands Botanic Garden"), ("Coober Pedy", -29.01, 134.76, "Underground homes"), ("Ceduna", -32.13, 133.67, "Oysters by the bay"), ("Eucla", -31.68, 128.88, "Sand dunes and telegraph ruins"),
    ("Norseman", -32.2, 121.78, "Rest stop after the Nullarbor"), ("Kalgoorlie", -30.75, 121.47, "Super Pit lookout"), ("Rockhampton", -23.38, 150.51, "Free zoo"), ("Mackay", -21.14, 149.19, "Free lagoon pool"), ("Townsville", -19.26, 146.82, "The Strand water park"),
]
HOLIDAYS = [("2026-12-18", "2027-01-27"), ("2027-03-26", "2027-04-11"), ("2027-06-26", "2027-07-11"), ("2027-09-18", "2027-10-03"), ("2027-12-18", "2028-01-27")]


def known(today):
    """Everything the planner reads, with today's live deals."""
    fares = {n: {"dear": [m, h], "cheap": [c, lo], "usual": AVERAGE.get(n, round((h + lo) / 2)), "weeks": w, "url": u} for n, _, m, h, c, lo, w, u in ABROAD + HOME}
    deals = []
    for kind, rows in (("Flight", live(FLIGHTS_ABROAD, today, 14)), ("Hotel", live(HOTELS_ABROAD + HOTELS_HOME, today, 30)), ("Kids", live(KIDS, today))):
        for pc, basis, name, place, terms, last, url in rows:
            x = {"kind": kind, "percent": pc, "basis": basis, "name": name, "place": place, "terms": terms, "last": last and last.isoformat(), "url": url}
            if kind == "Hotel":
                price, nights = re.match(r"\$([\d,]+) (?:for (\d+) nights|a night)", terms).groups()
                x |= {"price": int(price.replace(",", "")), "nights": int(nights or 1)}
            elif kind == "Flight" and "return" in terms:
                x |= {"fare": int(re.search(r"\$([\d,]+)", terms)[1].replace(",", "")), "months": FARE_MONTHS.get(name, [])}
            deals.append(x)
    return {"fares": fares, "deals": deals, "daily": DAILY, "standIn": {k: [v, NAMES[v]] for k, v in STAND_IN.items()}, "usd": USD, "places": PLACES, "stops": STOPS, "holidays": HOLIDAYS, "checked": CHECKED.isoformat(), "petrol": 2.02}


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
    planner = lambda today: f'''<section id="trip-planner">{style("trip-planner")}<h2>Trip planner</h2><div>Loading…</div></section>'''
    for path, make in zip(sys.argv[1:], (travel, parking, planner, lambda today: json.dumps(known(today)))):
        open(path, "w", encoding="utf-8").write(make(now))
    print("TRAVEL", len(ABROAD) + len(HOME), "routes")

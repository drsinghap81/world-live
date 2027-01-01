"""Check one shop's deals list, lock it, and note its dates in deals/index.json.

python send_deals.py list.json     (see SHAPE below; needs inbox.pub, never a key)
"""
import json
import pathlib
import re
import subprocess
import sys
from datetime import date

SHAPE = '''{"store": "Coles", "kind": "grocery", "from": "2026-12-30", "to": "2027-01-05", "checked": "2026-12-31", "page": "https://...", "rows": [...]}
grocery, desi: rows are [name with size, old price, new price, flag], flag is "f" for meat or seafood, "h" for home, baby or body care, "" for the rest
liquor:        rows are [name with size, old price, new price, "YYYY-MM-DD" end date, or "" if the shop gives none]
price:         rows are [name, "$9.99 a kg", "About $13 a pack"], for shops that show no old price
food, delivery: rows are [who it is for, offer in a few words, "YYYY-MM-DD" end date or "", "https:// source page"]
rate:          rows are [bank and account, yearly rate as a number such as 5.85, the catch in a few words or "", group, "https:// source page"]
               groups: Savings accounts open (no conditions), bonus (monthly conditions), intro (starter rate); Term deposits "3", "6", "12", "24", "36", "60" (months);
               Safe investments annuity, fund, bond, usbill, cpi (inflation), cash (Reserve Bank rate); India deposits big, small'''
STORES = {"Coles": "grocery", "Woolworths": "grocery", "IGA": "grocery", "FoodWorks": "grocery", "Aldi": "price", "MKS Spices, Epping": "desi", "Liquorland": "liquor", "Dan Murphy’s": "liquor", "BWS": "liquor", "Bottlemart": "liquor", "Liquor Legends": "liquor", "Costco": "grocery",
          "Savings accounts": "rate", "Term deposits": "rate", "Safe investments": "rate", "India deposits": "rate", "Restaurants": "food", "Delivery apps": "delivery"}


def check(d):
    days = [date.fromisoformat(d[k]) for k in ("from", "to", "checked")]
    assert STORES.get(d["store"]) == d["kind"], "store and kind must be one of %s" % STORES
    assert days[0] <= days[1] and (days[1] - days[0]).days <= 92, "dates look wrong"
    assert d["page"] == "" or d["page"].startswith("https://"), "page must start https://"
    assert 1 <= len(d["rows"]) <= 200, "1 to 200 rows"
    for r in d["rows"]:
        assert isinstance(r[0], str) and 2 < len(r[0]) < 120, r
        if d["kind"] in ("grocery", "desi", "liquor"):
            assert len(r) == 4 and .15 <= r[2] / r[1] < 1 and r[1] < 2000, r
            assert r[3] in ("", "f", "h") if d["kind"] != "liquor" else r[3] == "" or date.fromisoformat(r[3]), r
        elif d["kind"] == "rate":
            groups = {"Savings accounts": "open bonus intro", "Term deposits": "3 6 12 24 36 60", "Safe investments": "annuity fund bond usbill cpi cash", "India deposits": "big small"}[d["store"]].split()
            assert len(r) == 5 and .5 < r[1] < 12 and isinstance(r[2], str) and r[3] in groups and r[4].startswith("https://"), r
        else:
            assert len(r) == (3 if d["kind"] == "price" else 4) and all(isinstance(x, str) for x in r), r
            assert d["kind"] == "price" or r[3].startswith("https://") and (r[2] == "" or date.fromisoformat(r[2])), r


if __name__ == "__main__":
    here = pathlib.Path(__file__).resolve().parent
    try:
        d = json.load(open(sys.argv[1], encoding="utf-8"))
        d["store"] = d["store"].replace("'", "’")
        check(d)
        json.dump(d, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
    except (AssertionError, KeyError, TypeError, ValueError, IndexError, ZeroDivisionError) as e:
        sys.exit("NOT SAVED: %r\n%s" % (e, SHAPE))
    slug = re.sub(r"[^a-z]+", "-", d["store"].lower()).strip("-")
    (here / "deals").mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(here / "drop.py"), "lock", sys.argv[1], str(here / "deals" / (slug + ".bin"))], check=True)
    f = here / "deals" / "index.json"
    index = json.loads(f.read_text()) if f.exists() else {}
    index[d["store"]] = {"until": d["to"], "checked": d["checked"]}
    f.write_text(json.dumps(index, indent=1, sort_keys=True) + "\n")
    print("saved", d["store"], len(d["rows"]))

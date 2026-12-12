"""Private Awin CSV intake. No publishing or network access.
Use only owner-approved regional feeds. Directory and feed must be
from the same authenticated Awin export; never persist directory URLs.
"""
from urllib.parse import urlsplit, parse_qs
from datetime import datetime, timezone, timedelta
import csv
from server import cents, gtin_ok

CURRENCY = dict.fromkeys("DE AT BE FR NL ES IT PT IE FI LU GR SK SI EE LV LT HR CY MT BG".split(), "EUR")
CURRENCY.update(US="USD", CA="CAD", MX="MXN", GB="GBP", CH="CHF",
                PL="PLN", CZ="CZK", DK="DKK", SE="SEK", NO="NOK",
                RO="RON", HU="HUF", IS="ISK")
# No approvals inferred from listing in the programme directory.
APPROVED = {("DE", "17430")}
CANDIDATES = {"123894":"Goodwheel FR", "121302":"Noir Padel NL",
              "124258":"On.com (CH)", "131398":"Simmi London (USA)",
              "129629":"Cuma Skincare", "129775":"Evita Peroni Official"}

def import_csv(directory_row, stream, delimiter=","):
    region = directory_row["Primary Region"]
    mid = str(directory_row["Advertiser ID"])
    if ((region, mid) not in APPROVED or region not in CURRENCY
        or directory_row["Membership Status"].lower() != "active"
        or directory_row["Datafeed Format"].lower() not in ("awin","legacy")):
        raise PermissionError("Market or feed not approved")
    now = datetime.now(timezone.utc)
    result = {}
    for i, row in enumerate(csv.DictReader(stream, delimiter=delimiter)):
        if i >= 750000:
            raise ValueError("Feed limit")
        if (row.get("merchant_id") != mid or row.get("currency") != CURRENCY[region]
            or row.get("in_stock") != "1" or row.get("is_for_sale") == "0"
            or (row.get("product_condition") or "").lower() not in ("new","neu")):
            continue
        gtin = row.get("product_GTIN") or row.get("product_gtin") or row.get("ean")
        price = cents(row.get("search_price"))
        title = (row.get("product_name") or "").strip()
        if not (gtin_ok(gtin) and price and title):
            continue
        link = row.get("aw_deep_link") or ""
        try:
            u = urlsplit(link)
            q = parse_qs(u.query, keep_blank_values=True, max_num_fields=24)
            stamp = datetime.fromisoformat((row.get("last_updated") or "").replace("Z","+00:00"))
        except ValueError:
            continue
        if not stamp.tzinfo or not now-timedelta(hours=24) <= stamp <= now:
            continue
        if (u.scheme != "https" or u.netloc not in ("www.awin1.com","awin1.com")
            or u.path != "/pclick.php" or u.fragment or set(q) != {"a","m","p"}
            or q["a"] != ["3184717"] or q["m"] != [mid]
            or len(q["p"]) != 1 or not q["p"][0].isdigit()):
            continue
        key = (region, gtin, mid)
        if key in result and result[key]["checked_at"] >= stamp:
            continue
        if len(result) >= 500 and key not in result:
            continue
        result[key] = dict(market=region, currency=CURRENCY[region], gtin=gtin,
            merchant_id=mid, title=title, price_cents=price, checked_at=stamp,
            shipping_cents=cents(row.get("delivery_cost")), url=link)
    return list(result.values())

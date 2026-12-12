"""Private Juskys DE preview only. No persistence or public routes."""
import http.client
import json
import os
import re
from decimal import Decimal
from urllib.parse import urlencode, unquote


def normalize(data, feed, site):
    for product in data["products"]:
        title = product.get("name")
        if not isinstance(title, str) or not title.strip():
            continue
        for offer in product.get("offers", []):
            if str(offer.get("feedId")) != feed:
                continue
            if str(offer.get("availability")).lower() not in ("in stock", "in_stock"):
                continue
            if "inStock" in offer and not re.fullmatch("[1-9][0-9]*", str(offer["inStock"])):
                continue
            price = offer.get("price")
            if not isinstance(price, dict) or price.get("currency") != "EUR":
                continue
            value = str(price.get("value"))
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,2})?", value) or Decimal(value) <= 0:
                continue
            url = str(offer.get("productUrl"))
            match = re.fullmatch(
                r"https://pdt\.tradedoubler\.com/click\?a\(([0-9]+)\)p\(353040\)product\([\w-]+\)ttid\([0-9]+\)url\(([^()&#\s]+)\)", url)
            if not match or match[1] != site:
                continue
            destination = unquote(match[2])
            if not re.fullmatch(r"https://(?:www\.)?juskys\.de/[^\s\\]*", destination):
                continue
            if destination != offer.get("sourceProductUrl"):
                continue
            yield dict(name=title.strip(), cents=int(Decimal(value)*100),
                       currency="EUR", shipping_cents=None, affiliate_url=url,
                       merchant="Juskys DE", available=True)


def preview():
    """Fetch up to 25 candidates from the approved German feed. Never log tokens."""
    feed = os.getenv("TD_JUSKYS_DE_FEED_ID", "")
    site = os.getenv("TD_SITE_ID", "")
    token = os.getenv("TD_PRODUCTS_TOKEN")
    if os.getenv("TD_JUSKYS_DE_APPROVED") != "1" or not token or not all(
            re.fullmatch("[1-9][0-9]*", v) for v in (feed, site)):
        raise RuntimeError("Approval or configuration missing")
    conn = http.client.HTTPSConnection("api.tradedoubler.com", timeout=12)
    try:
        path = f"/1.0/products.json;fid={feed};currency=EUR;sourceproducturl=true;limit=25"
        conn.request("GET", path + "?" + urlencode({"token": token}))
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError()
        body = response.read(2000001)
        if len(body) > 2000000:
            raise ValueError()
        return list(normalize(json.loads(body, parse_float=Decimal), feed, site))
    except Exception:
        raise RuntimeError("Product preview unavailable") from None
    finally:
        conn.close()

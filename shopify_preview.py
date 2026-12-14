"""Read-only German storefront sample for the authenticated owner only."""
import json
import os
import re
import threading
import time
from decimal import Decimal
from html import escape
from urllib.request import HTTPRedirectHandler, Request, build_opener

QUERY = """query Sample @inContext(country: DE, language: DE) {
  products(first: 12) {
    nodes { title variants(first: 5) {
      nodes { id title availableForSale price { amount currencyCode } }
    } }
  }
}"""
LIMIT = 512000
_lock = threading.Lock()
_cache = ("", 0, "")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(shop):
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.myshopify\.com", shop):
        raise ValueError
    req = Request(f"https://{shop}/api/2026-10/graphql.json",
                  json.dumps({"query": QUERY}).encode(),
                  {"Content-Type": "application/json", "Accept": "application/json"})
    with build_opener(NoRedirect()).open(req, timeout=4) as response:
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError
        return json.loads(raw)


def sample(data):
    if data.get("errors") or data["extensions"]["context"]["country"] != "DE":
        raise ValueError
    rows = {}
    for p in data["data"]["products"]["nodes"]:
        for v in p["variants"]["nodes"]:
            if v["availableForSale"] is not True or v["price"]["currencyCode"] != "EUR":
                continue
            amount = str(v["price"]["amount"])
            if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,2})?", amount) or Decimal(amount) <= 0:
                continue
            if not p["title"].strip() or not re.fullmatch(r"gid://shopify/ProductVariant/[0-9]+", v["id"]):
                continue
            title = p["title"] + (" · " + v["title"] if v["title"] != "Default Title" else "")
            price = format(Decimal(amount), ".2f").replace(".", ",")
            rows[v["id"]] = f"<li><bdi>{escape(title)}</bdi> — <bdi>{price} €</bdi></li>"
    if not rows:
        return "لم تظهر خيارات متاحة باليورو في العينة."
    return (f"خيارات متاحة في العينة ضمن السوق الألمانية ({len(rows)})، دون احتساب الشحن."
            + "<ul>" + "".join(rows.values()) + "</ul>")


def preview():
    global _cache
    shop = os.getenv("AC_SHOPIFY_PREVIEW_DOMAIN", "").strip().lower()
    if not shop:
        return "لم يُربط متجر Shopify بعد."
    with _lock:
        key, expiry, html = _cache
        if key == shop and expiry > time.monotonic():
            return html
        try:
            html = sample(fetch(shop))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
            html = "تعذر التحقق من كتالوج Shopify. تحقق من نطاق المتجر وإتاحة المنتجات لألمانيا."
        _cache = shop, time.monotonic() + 60, html
        return html

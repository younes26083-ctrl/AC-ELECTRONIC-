"""Private DE discovery only. Run python hertwill_de.py. No credentials or orders."""
import json
from urllib.request import urlopen
from datetime import datetime, timezone

IDS = (2997, 10463, 10464, 10467, 8156)


def inspect_product(item, expected):
    if (item.get("id") != expected or expected not in IDS
            or "DE" not in (item.get("sellable_countries") or [])
            or item.get("stock_status") != "instock"
            or item.get("ships_from_country") != "EE"
            or item["brand"].get("requires_approval") is not False
            or item["brand"].get("slug") != "kolm-papillon"):
        return None
    variants = item.get("variations") or []
    active = [v["id"] for v in variants if v.get("stock_status") == "instock"]
    if variants and not active:
        return None
    image = item["images"]["featured"]
    if not image.startswith("https://assets.hertwill.com/"):
        return None
    return dict(id=expected, name=item["name"], image=image, variants=active,
                from_country="EE", destination="DE", sell_enabled=False,
                wholesale_visible=item.get("price") is not None,
                sale_price=None, shipping_cost=None)


def fetch(i):
    with urlopen(f"https://api.hertwill.com/v1/products/{i}", timeout=18) as r:
        return inspect_product(json.loads(r.read(2000000))["data"], i)


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(filter(None, pool.map(fetch, IDS)))
    print(json.dumps(dict(checked=datetime.now(timezone.utc).isoformat(), items=rows)))

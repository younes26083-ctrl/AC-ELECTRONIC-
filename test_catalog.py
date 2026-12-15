import csv
import io
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
import server
cases = [
("Shipping Protection","Monsgeek EU","other",None),
(" Shipping  Protection ","","other",None),
("Shipping Protection Case","","other","other"),
("LOLA CASADEMUNT - Abito Donna Kaki","","home","fashion"),
("THE SELLER - Décolleté Nero","","home","fashion"),
("MC2020 - Decolletè Donna Fuxia","","home","fashion"),
("EFFEK - Costume Triangolo White","","other","fashion"),
("Tondeuse Elegant™","Wellshave","garden","beauty"),
("Tondeuse à gazon","","garden","garden"),
("Bayerwald Schlangenbohrer","","other","tools"),
("Sicily by Mancera","","beauty","beauty")]

class CatalogTests(unittest.TestCase):
    def test_commercial_metadata(self):
        import json
        product = dict(title="Test", shop="Example", category="fashion", gtin="",
                       currency="EUR", price_cents=531, url="https://example.org/item")
        with patch.object(server, "commercial_ready", return_value=True):
            markup = server.product_search_metadata(product)
            data = json.loads(markup.split('application/ld+json">')[1].split("</script>")[0])
            self.assertEqual(data["offers"]["price"], "5.31")
            self.assertEqual(data["offers"]["seller"]["name"], "Example")
            self.assertNotIn("availability", data["offers"])
            self.assertNotIn(product["url"], markup)
        with patch.object(server, "commercial_ready", return_value=False):
            self.assertNotIn('"offers"', server.product_search_metadata(product))

    def test_categories(self):
        for title, shop, old, expected in cases:
            with self.subTest(title=title):
                self.assertEqual(server.catalog_category(title, shop, old), expected)

    def test_filtered_import(self):
        feed = dict(approved=True, merchant_id="123", region="DE",
                    download_url="https://productdata.awin.com/datafeed/download/test")
        row = dict(merchant_id="123", merchant_name="Test", currency="EUR", in_stock="1",
                   product_condition="new", product_name="Abito Donna Kaki", category="home",
                   search_price="12.34", merchant_image_url="https://example.org/image.jpg",
                   last_updated=datetime.now(timezone.utc).isoformat(),
                   aw_deep_link="https://www.awin1.com/pclick.php?a=3184717&m=123&p=1")
        data = io.StringIO()
        writer = csv.DictWriter(data, fieldnames=list(row))
        writer.writeheader()
        for change in [dict(product_name="Shipping Protection"), dict(currency="USD"),
                       dict(in_stock="0"), dict(aw_deep_link="https://example.org/"), {}]:
            writer.writerow({**row, **change})
        with patch.object(server, "awin_feed_config", return_value=[feed]), \
             patch.object(server, "awin_merchant", return_value="auto"), \
             patch.object(server, "targets", return_value={}), \
             patch.object(server, "download", return_value=data.getvalue().encode()):
            result = server.awin_refresh()
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], row["product_name"])
        self.assertEqual(result[0]["category"], "fashion")
        self.assertEqual(result[0]["price_cents"], 1234)

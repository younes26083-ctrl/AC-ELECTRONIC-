import unittest, io
from unittest.mock import patch
from datetime import datetime, timezone
import regional_import as r

class Regional(unittest.TestCase):
    def feed(self, market, currency, mid="17430", publisher="3184717", stock="1"):
        meta={"Primary Region":market,"Advertiser ID":mid,"Membership Status":"active","Datafeed Format":"Awin"}
        source="merchant_id,currency,in_stock,product_condition,ean,product_name,search_price,last_updated,aw_deep_link\n"
        source+=f"{mid},{currency},{stock},new,4006381333931,Fixture,1.00,{datetime.now(timezone.utc).isoformat()},https://www.awin1.com/pclick.php?a={publisher}&m={mid}&p=1"
        return r.import_csv(meta, io.StringIO(source))
    def test_denied(self):
        for market in ("US","FR","CA","MX"):
            with self.assertRaises(PermissionError):
                self.feed(market,r.CURRENCY[market])
        with self.assertRaises(PermissionError):
            self.feed("DE","EUR","123894")
    def test_region(self):
        for region, money in r.CURRENCY.items():
            with patch.object(r,"APPROVED",{(region,"17430")}):
                self.assertEqual(self.feed(region,money)[0]["market"],region)
                self.assertFalse(self.feed(region,"USD" if money!="USD" else "EUR"))
    def test_stock_publisher(self):
        self.assertFalse(self.feed("DE","EUR",stock="0"))
        self.assertFalse(self.feed("DE","EUR",publisher="0"))

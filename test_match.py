from test_server import offer,env,G
import unittest,server as s,os
from unittest.mock import patch
class Comparison(unittest.TestCase):
 def compare(self,*rows):
  with patch.dict(os.environ,env(list(rows)),clear=True):
   return s.compare_offers(s.approved_offers())
 def test_same_item(self):
  r=self.compare(offer(shop="A"),offer(shop="B",gtin="0"+G,price_cents=1100,shipping_cents=0))[0]
  self.assertEqual((r["state"],r["gap_cents"],r["offers"][0]["shop"]),("ranked",100,"B"))
 def test_unknown(self):
  self.assertEqual(self.compare(offer(),offer(shop="B",shipping_cents=None))[0]["state"],"incomplete")
 def test_tie(self):
  self.assertEqual(self.compare(offer(),offer(shop="B"))[0]["state"],"tie")
 def test_duplicate(self):
  self.assertEqual(self.compare(offer(),offer(shop=" TEST   SELLER "))[0]["state"],"single")
 def test_bad_currency(self):
  self.assertFalse(self.compare(offer(currency="USD")))
 def test_empty(self):
  self.assertIn("لا تتوفر",s.comparison_panel([]))
 def test_escape(self):
  self.assertNotIn("<script>",s.comparison_panel([offer(title="<script>")]))

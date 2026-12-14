import unittest
from hertwill_costs import cost, shipping_rate, eur, StopRedirect
class CostTests(unittest.TestCase):
    def test_hidden(self):
        self.assertIsNone(cost(dict(price=None,sale_price=3)))
    def test_zero(self):
        self.assertEqual(eur(0,True),0)
        self.assertIsNone(eur(0))
    def test_discount(self):
        self.assertEqual(cost(dict(price=10,sale_price=12)),10)
        self.assertEqual(cost(dict(price=10,sale_price=8)),8)
    def test_duplicate(self):
        row=dict(origin_iso_code='EE',dest_iso_code='DE',price=1,id=1)
        self.assertIsNone(shipping_rate([dict(shipping_prices=[row,row])]))
    def test_redirect(self):
        self.assertIsNone(StopRedirect().redirect_request())

import unittest
from unittest.mock import patch
import hertwill_panel as h
from hertwill_de import inspect_product

class Discovery(unittest.TestCase):
    def setUp(self):
        self.item=dict(id=2997,name='test',sellable_countries=['DE'],stock_status='instock',
                       ships_from_country='EE',brand=dict(slug='kolm-papillon',requires_approval=False),
                       images=dict(featured='https://assets.hertwill.com/test.jpg'))

    def test_no_sale(self):
        row=inspect_product(self.item,2997)
        self.assertFalse(row['sell_enabled'])
        self.assertIsNone(row['sale_price'])

    def test_exclusions(self):
        for key,value in [('id',3),('stock_status','outofstock'),('sellable_countries',['MA']),
                          ('brand',{}),('images',{'featured':'https://invalid.test/x'}),
                          ('variations',[{'stock_status':'outofstock'}])]:
            self.assertIsNone(inspect_product(dict(self.item,**{key:value}),2997))

    def test_offline(self):
        with patch.object(h,'fetch',side_effect=TimeoutError):
            self.assertNotIn('<article',h.snapshot())

    def test_cached(self):
        with patch.object(h,'_until',float('inf')),patch.object(h,'_cached','cached'):
            self.assertEqual(h.panel(),'cached')

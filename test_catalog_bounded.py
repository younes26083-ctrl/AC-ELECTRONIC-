import os
import unittest
from unittest.mock import patch
import server as s
from test_server import offer,env

class BoundedPreviewTests(unittest.TestCase):
    def test_home_is_bounded_but_full_catalog_is_accessible(self):
        # Distinct titles; matching fixture GTIN is sufficient for rendering test.
        rows=[offer(title=f"Fixture Tool {n:04d}",price_cents=1000+n,category="tools",brand="Fixture",image_url="https://example.com/a.jpg") for n in range(1000)]
        cfg=env(AC_STUDY_MODE="yes")
        with patch.dict(os.environ,cfg,clear=True),patch.object(s,"approved_offers",return_value=rows):
            page=s.public_catalog()
            self.assertIn("1000 Produkte",page)
            self.assertIn('href="/produkte"',page)
            self.assertLessEqual(page.count('<article class="live-product"'),s.PUBLIC_HOME_PRODUCTS_PER_CATEGORY)
            self.assertNotIn('rel="sponsored',page)
            result=s.international_catalog_page({"q":["Fixture Tool 0999"],"currency":["EUR"]},full=True).decode()
            self.assertIn("Fixture Tool 0999",result)
            self.assertIn('action="/produkte"',result)
            self.assertIn(s.PUBLIC_URL+"produkte",result)
            self.assertIn("Alle Produkte",result)
            self.assertNotIn('rel="sponsored',result)
            page2=s.international_catalog_page({"page":["2"]},full=True).decode()
            self.assertEqual(page2.count('<article class="product"'),48)
            self.assertIn("/produkte?page=3",page2)
if __name__=="__main__": unittest.main()

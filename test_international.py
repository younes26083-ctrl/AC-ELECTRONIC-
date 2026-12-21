import csv,io,json,os,unittest,threading,http.client
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from xml.etree import ElementTree as ET
import server as s
from test_server import env,offer,G

class InternationalCatalogTests(unittest.TestCase):
    def setUp(self):
        self.config=env(AC_AWIN_MERCHANT_ID="auto", AC_AWIN_ENABLED="yes", AC_AWIN_FEED_URL="https://productdata.awin.com/datafeed/list/apikey/fake")
    def test_import_real_currencies_and_reject_unknown_currency_stale_rows(self):
        now=datetime.now(timezone.utc)
        f=io.StringIO()
        fields=["merchant_id","currency","in_stock","product_condition","ean","search_price","aw_deep_link","last_updated","product_name","merchant_name","delivery_cost","merchant_image_url"]
        w=csv.writer(f); w.writerow(fields)
        for idx,currency,stamp,stock in [(1,"EUR",now,"1"),(2,"USD",now,"1"),(3,"GBP",now,"1"),(4,"",now,"1"),(5,"JPY",now,"1"),(6,"CHF",now-timedelta(days=2),"1"),(7,"PLN",now,"0")]:
            w.writerow(["131974",currency,stock,"new",G,"15.00","https://www.awin1.com/pclick.php?a=3184717&m=131974&p="+str(idx),stamp.isoformat(),"Test product "+currency,"Test seller","3.00","https://cdn.example.com/item.jpg"])
        feed=dict(approved=True,merchant_id="131974",download_url="https://productdata.awin.com/datafeed/download/example",region="US",membership="notjoined",last_imported=now.isoformat())
        with patch.dict(os.environ,self.config,clear=True),patch.object(s,"awin_feed_config",return_value=[feed]),patch.object(s,"download",return_value=f.getvalue().encode()),patch.object(s,"_last_directory",None):
            rows=s.awin_refresh()
            self.assertEqual([r["currency"] for r in rows],["EUR","USD","GBP"])
            self.assertEqual(len({s.product_path(r) for r in rows}),3)
            with patch.dict(s._sync_rows,{"awin":rows}):
                self.assertEqual([r["currency"] for r in s.approved_offers()],["EUR"])
                self.assertEqual({r["currency"] for r in s.international_offers()},{"GBP","USD"})
                self.assertEqual(len(s.approved_offers(scope="all")),3)
                self.assertEqual(len(s.compare_offers(s.approved_offers(scope="all"))),1)

    def test_catalog_filter_pagination_original_currency_metadata_and_sitemap(self):
        sample=offer(currency="USD",market="US",offer_id="131974:123",merchant_id="131974",image_url="https://cdn.example.com/item.jpg",brand="Test Brand")
        gbp=dict(sample,currency="GBP",market="GB")
        eur=dict(sample,currency="EUR",market="DE")
        with patch.dict(os.environ,self.config,clear=True),patch.dict(s._sync_rows,{"awin":[sample,gbp,eur]}),patch.object(s,"_first_sync_complete",threading.Event()) as event:
            event.set()
            page=s.international_catalog_page({"currency":["USD"]}).decode()
            self.assertIn("2 Produkte in Originalwährungen",page)
            self.assertIn('data-currency="USD"',page)
            self.assertNotIn('data-currency="GBP"',page)
            self.assertIn("10,00 USD",page)
            self.assertNotIn(sample["url"],page)
            self.assertIn('"priceCurrency": "USD"',s.public_product_page(sample).decode())
            self.assertNotIn('"priceCurrency": "EUR"',s.public_product_page(sample).decode())
            tree=ET.fromstring(s.public_sitemap())
            urls={x.text for x in tree.iterfind(".//{*}url/{*}loc")}
            self.assertIn(s.PUBLIC_URL+"international",urls)
            for r in [sample,gbp,eur]: self.assertIn(s.PUBLIC_URL.rstrip("/")+s.product_path(r),urls)
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection(*httpd.server_address,timeout=4)
                try:
                    for route in ["/international","/international?currency=USD",s.product_path(sample)]:
                        c.request("GET",route);r=c.getresponse();body=r.read()
                        self.assertEqual(r.status,200)
                        self.assertIn(b"USD",body)
                        if "?" in route: self.assertEqual(r.getheader("X-Robots-Tag"),"noindex, follow")
                finally: c.close();httpd.shutdown()
    def test_paging_48_items(self):
        results=[dict(offer(currency="USD",market="US",title=f"Product {i:03}",gtin="",offer_id=f"131974:{i}"),brand="") for i in range(100)]
        with patch.object(s,"international_offers",return_value=results):
            html=s.international_catalog_page({"page":["2"]}).decode()
            self.assertEqual(html.count('data-currency="USD"'),48)
            self.assertIn("Seite 2 von 3",html)
            self.assertIn("Product 048",html)
            self.assertNotIn("Product 000",html)
            self.assertIn("page=3",html)

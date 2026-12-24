import csv,io,json,os,unittest,threading,http.client
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from xml.etree import ElementTree as ET
import server as s
from test_server import env,offer,G
import test_server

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


class DeliveryDestinationTests(unittest.TestCase):
    def test_real_http_route_keeps_merchant_market_separate_from_delivery(self):
        fx=test_server.StartupPartnerTests()
        config=fx.config()
        def member(i,title,merchant="122456",market="DE",currency="EUR",**kwargs):
            return fx.member(gtin="",title=title,merchant_id=merchant,offer_id=merchant+":"+str(i),
                url="https://www.awin1.com/pclick.php?a=3184717&m="+merchant+"&p="+str(i),
                market=market,currency=currency,category="tools",**kwargs)
        rows=[
            member(501,"Confirmed German drill",shipping_country="DE"),
            member(502,"Unscoped German drill",shipping_cents=0),
            member(503,"Confirmed Austrian drill",merchant="17430",market="AT",shipping_country="AT"),
            member(504,"US preview drill",merchant="131974",market="US",currency="USD",shipping_country="DE",_member=False),
            member(505,"French preview drill",merchant="131974",market="FR",shipping_country="DE"),
        ]
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,config,clear=True),patch.dict(s._sync_rows,{"awin":rows}),patch.dict(s._sync_state,{"awin":{"state":"ready"}}),patch.object(s,"_first_sync_complete",ready):
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    def get(route):
                        c.request("GET",route);r=c.getresponse();body=r.read().decode()
                        self.assertEqual(r.status,200,route)
                        self.assertEqual(r.getheader("X-Robots-Tag"),"noindex, follow",route)
                        return body
                    de=get("/produkte?buy=1&delivery=DE")
                    self.assertIn('id="international-results">1 Treffer',de)
                    self.assertIn('data-market="DE" data-delivery="DE"',de)
                    self.assertIn("Confirmed German drill",de)
                    self.assertNotIn("Unscoped German drill",de)
                    self.assertNotIn("French preview drill",de)
                    self.assertIn('delivery=DE&amp;buy=0',de)
                    self.assertIn('id="international-delivery" name="delivery"',de)
                    self.assertIn('value="US">US · USA / United States · nicht bestätigt / unconfirmed',de)
                    self.assertIn('value="DE" selected>DE · Deutschland / Germany',de)
                    c.request("GET",s.product_path(rows[0]));reply=c.getresponse();detail=reply.read().decode()
                    self.assertEqual(reply.status,200)
                    self.assertEqual(detail.count('id="affiliate-offer-link"'),1)
                    self.assertIn('cons=0',detail)
                    self.assertIn('data-opt-in-url=',detail)
                    fail=get("/produkte?buy=1&market=US")
                    self.assertIn('id="international-results">0 Treffer',fail)
                    self.assertIn('value="US" selected>',fail)
                    fail=get("/produkte?buy=1&delivery=US")
                    self.assertIn('id="international-results">0 Treffer',fail)
                    self.assertIn('id="delivery-no-match"',fail)
                    self.assertIn('value="US" selected>',fail)
                    self.assertNotIn('>Jetzt kaufen</a>',fail)
                    fail=get("/produkte?buy=1&currency=JPY")
                    self.assertIn('id="international-results">0 Treffer',fail)
                    self.assertIn('value="JPY" selected>',fail)
                    at=get("/produkte?buy=1&market=AT&delivery=AT")
                    self.assertIn('id="international-results">1 Treffer',at)
                    self.assertIn("Confirmed Austrian drill",at)
                    self.assertNotIn("Confirmed German drill",at)
                    preview=get("/produkte?buy=0&market=FR&delivery=DE")
                    self.assertIn('id="international-results">1 Treffer',preview)
                    self.assertIn('data-market="FR" data-delivery="DE"',preview)
                    self.assertIn("French preview drill",preview)
                    self.assertIn("Produktvorschau · kein Kauflink verfügbar",preview)
                    self.assertNotIn('>Jetzt kaufen</a>',preview)
                    us=get("/international?market=US&currency=USD")
                    self.assertIn('data-market="US" data-delivery=""',us)
                    self.assertIn("US preview drill",us)
                    self.assertIn("Lieferziel / Delivery: <bdi>nicht bestätigt / unconfirmed</bdi>",us)
                    self.assertIn("10,00 USD",us)
                    self.assertNotIn(rows[3]["url"],us)
                    self.assertIn('id="international-results">0 Treffer',get("/international?market=US&delivery=US&currency=USD"))
                finally:c.close();httpd.shutdown()

    def test_pagination_preserves_all_seven_query_fields_without_widening(self):
        fx=test_server.StartupPartnerTests()
        rows=[fx.member(gtin="",title="Drill "+str(i),category="tools",shipping_country="DE",
                        offer_id="122456:"+str(6000+i),
                        url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(6000+i))
              for i in range(50)]
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(),clear=True),patch.dict(s._sync_rows,{"awin":rows}),patch.dict(s._sync_state,{"awin":{"state":"ready"}}),patch.object(s,"_first_sync_complete",ready):
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    path="/produkte?q=Drill&group=tools&buy=1&market=DE&delivery=DE&currency=EUR&page=2"
                    c.request("GET",path);reply=c.getresponse();body=reply.read().decode()
                    self.assertEqual(reply.status,200)
                    self.assertEqual(reply.getheader("X-Robots-Tag"),"noindex, follow")
                    self.assertIn('50 Treffer · Seite 2 von 2',body)
                    self.assertEqual(body.count('class="product" data-currency="EUR"'),2)
                    self.assertIn('delivery=DE&amp;currency=EUR&amp;group=tools&amp;buy=1',body)
                    self.assertIn('name="delivery"',body)
                finally:c.close();httpd.shutdown()


    def test_catalog_labels_and_rtl_all_ten_from_localized_entrypoint(self):
        fx=test_server.StartupPartnerTests()
        row=fx.member(shipping_country="DE")
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(),clear=True),patch.dict(s._sync_rows,{"awin":[row]}),patch.dict(s._sync_state,{"awin":{"state":"ready"}}),patch.object(s,"_first_sync_complete",ready):
            self.assertEqual(set(s.MARKET_FILTER_I18N),set(s.europe.LANGS))
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    for lang in s.europe.LANGS:
                        c.request("GET","/"+lang);reply=c.getresponse();landing=reply.read().decode()
                        self.assertEqual(reply.status,200)
                        suffix="" if lang=="de" else "&amp;lang="+lang
                        self.assertIn('href="/produkte?buy=1'+suffix+'"',landing)
                        if lang!="de":self.assertIn('name="lang" value="'+lang+'"',landing)
                        c.request("GET","/produkte?buy=1&delivery=US&lang="+lang);reply=c.getresponse();body=reply.read().decode()
                        self.assertEqual(reply.status,200)
                        self.assertEqual(reply.getheader("X-Robots-Tag"),"noindex, follow")
                        self.assertIn('<html lang="'+lang+'" dir="'+("rtl" if lang=="ar" else "ltr")+'"',body)
                        for key in ("market","delivery","currency","all_markets","all_offers","all_currencies","unconfirmed","notice"):
                            from html import escape
                            self.assertIn(escape(s.MARKET_FILTER_I18N[lang][key]),body,(lang,key))
                        self.assertIn('id="delivery-no-match"',body)
                        self.assertIn('value="US" selected>',body)
                        self.assertIn('id="ac-awin-panel" class="ac-awin-panel" lang="'+lang+'"',body)
                        self.assertIn(s.awin_consent.COPY[lang][3],body)
                finally:c.close();httpd.shutdown()

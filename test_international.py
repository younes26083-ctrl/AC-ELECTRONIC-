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
    def test_delivery_filter_requires_explicit_scoped_price_and_preserves_current_count_all_languages(self):
        fx=test_server.StartupPartnerTests()
        def member(i, **kw):
            return fx.member(gtin="",title="Synthetic fixture item "+str(i),offer_id="122456:"+str(i),
                url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(i),**kw)
        rows=[member(i,shipping_country="",shipping_cents=None) for i in range(1,2995)]
        rows.extend([member(2995,shipping_country="DE",shipping_cents=0), 
                     member(2996,shipping_country="AT",shipping_cents=1500),
                     member(2997,shipping_country="DE",shipping_cents=None)])
        # Test-only synthetic count matching the last observed live eligible count;
        # never infer destination from that count or fixture data.
        self.assertEqual(len(rows),2997)
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(),clear=True),patch.dict(s._sync_rows,{"awin":rows}),patch.object(s,"_first_sync_complete",ready):
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection(*httpd.server_address,timeout=10)
                try:
                    for lang in s.europe.LANGS:
                        for delivery,expected in (("",2997),("DE",1),("AT",1),("US",0)):
                            with self.subTest(lang=lang,delivery=delivery):
                                route="/produkte?buy=1&market=DE&currency=EUR&lang="+lang
                                if delivery:route+="&delivery="+delivery
                                c.request("GET",route);r=c.getresponse();body=r.read().decode()
                                self.assertEqual(r.status,200)
                                self.assertEqual(r.getheader("X-Robots-Tag"),"noindex, follow")
                                results=s.CATALOG_PAGE_I18N[lang]["results"].format(n=expected,page=1,pages=63 if not delivery else 1)
                                self.assertIn('id="international-results">'+results,body)
                                self.assertEqual(body.count('class="product" data-currency='),min(expected,48))
                                if expected==1:
                                    self.assertIn('data-market="DE" data-delivery="'+delivery+'"',body)
                                    self.assertNotIn("Synthetic fixture item 2997",body)
                                if delivery=="US":self.assertIn('id="delivery-no-match"',body)
                                self.assertIn('id="ac-awin-panel"',body)
                finally:c.close();httpd.shutdown()

    @patch.object(s, "_GETGOODS_ACCESS_HOLD", False)  # healthy merchant fixture; production hold covered independently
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

    def test_source_currency_and_all_catalog_visible_copy_in_every_locale(self):
        from html import escape
        from html.parser import HTMLParser
        from urllib.parse import urlencode
        import re
        fx=test_server.StartupPartnerTests()
        usd=fx.member(gtin="",title="Fixture USD drill",merchant_id="131974",offer_id="131974:801",
                      market="US",currency="USD",price_cents=12345,_member=False,
                      url="https://www.awin1.com/pclick.php?a=3184717&m=131974&p=801")
        gbp=dict(usd,title="Fixture GBP drill",market="GB",currency="GBP",price_cents=987,offer_id="131974:802",
                 url="https://www.awin1.com/pclick.php?a=3184717&m=131974&p=802")
        eur=fx.member(gtin="",title="Fixture EUR drill",offer_id="122456:803",shipping_country="DE",price_cents=2150,
                      url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p=803")
        ready=threading.Event();ready.set()
        self.assertEqual(set(s.CATALOG_PAGE_I18N),set(s.europe.LANGS))
        # JPY is currently rejected by the approved source importer (unchanged).
        # Exercise the direct formatting boundary with integer minor-unit test
        # inputs, not a fictional production JPY product or altered currency gate.
        test_amounts={"USD":12345,"GBP":987,"JPY":123400,"EUR":2150}
        class PriceParser(HTMLParser):
            def __init__(self):super().__init__();self.currency=None;self.inprice=False;self.prices={}
            def handle_starttag(self,t,a):
                a=dict(a)
                if t=="article" and a.get("class")=="product":self.currency=a["data-currency"]
                if t=="strong" and a.get("class")=="price":self.inprice=True
            def handle_data(self,text):
                if self.inprice:self.prices[self.currency]=self.prices.get(self.currency,"")+text
            def handle_endtag(self,t):
                if t=="strong":self.inprice=False
        with patch.dict(os.environ,fx.config(),clear=True),patch.dict(s._sync_rows,{"awin":[usd,gbp,eur]}),patch.dict(s._sync_state,{"awin":{"state":"ready"}}),patch.object(s,"_first_sync_complete",ready):
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    def get(base,lang,**params):
                        url=base+"?"+urlencode(dict(lang=lang,**params))
                        c.request("GET",url);reply=c.getresponse();body=reply.read().decode()
                        self.assertEqual(reply.status,200,url)
                        self.assertEqual(reply.getheader("X-Robots-Tag"),"noindex, follow")
                        return body
                    for lang in s.europe.LANGS:
                        decimal="." if lang in ("en","hi") else ("٫" if lang=="ar" else ",")
                        exact={code:str(n//100)+decimal+f"{n%100:02d} "+code for code,n in test_amounts.items()}
                        for code,n in test_amounts.items():
                            self.assertEqual(s.catalog_source_price(n,code,lang),exact[code],(lang,code))
                        copy=s.CATALOG_PAGE_I18N[lang]
                        page=get("/international",lang)
                        parser=PriceParser();parser.feed(page)
                        self.assertEqual(parser.prices,{c:exact[c] for c in ("USD","GBP")},lang)
                        self.assertIn("<title>"+escape(copy["global_title"])+" | AC GlobalShop</title>",page)
                        self.assertIn("<h1>"+escape(copy["global_heading"])+"</h1>",page)
                        self.assertIn(escape(copy["results"].format(n=2,page=1,pages=1)),page)
                        for key in ("pilot_disclosure","preview_badge","preview_cta","grid_aria","pagination","footer","imprint","privacy"):
                            self.assertIn(escape(copy[key]),page,(lang,key))
                        self.assertNotIn('id="affiliate-offer-link"',page)
                        self.assertNotIn(usd["url"],page);self.assertNotIn(gbp["url"],page)
                        self.assertIn(s.awin_consent.COPY[lang][3],page)
                        full=get("/produkte",lang,buy="0",q="Fixture")
                        parser=PriceParser();parser.feed(full)
                        self.assertEqual(parser.prices,{c:exact[c] for c in ("USD","GBP","EUR")},lang)
                        self.assertIn("<h1>"+escape(copy["full_heading"])+"</h1>",full)
                        for key in ("buy_only","all_catalog","show_eligible","preview_badge","ad_badge","purchase","preview_cta"):
                            self.assertIn(escape(copy[key]),full,(lang,key))
                        self.assertIn(escape(copy["eligible_count"].format(n=1)),full)
                        paid=get("/produkte",lang,buy="1",q="Fixture")
                        self.assertIn("<h1>"+escape(copy["partner_heading"])+"</h1>",paid)
                        for key in ("partner_only","partner_payment","purchase","ad_badge"):
                            self.assertIn(escape(copy[key]),paid,(lang,key))
                        self.assertNotIn("Fixture USD drill",paid)
                        self.assertNotIn("Fixture GBP drill",paid)
                        jpy=get("/international",lang,currency="JPY")
                        self.assertIn(escape(copy["results"].format(n=0,page=1,pages=1)),jpy)
                        self.assertNotIn('article class="product"',jpy)
                finally:c.close();httpd.shutdown()

    def test_all_catalog_pagination_labels_keep_locale(self):
        fx=test_server.StartupPartnerTests()
        rows=[fx.member(title="Fixture item "+str(i),gtin="",offer_id="122456:"+str(9000+i),
                        shipping_country="DE",url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(9000+i))
              for i in range(100)]
        from html import escape
        with patch.dict(os.environ,fx.config(),clear=True),patch.object(s,"approved_offers",return_value=rows):
            for lang in s.europe.LANGS:
                copy=s.CATALOG_PAGE_I18N[lang]
                body=s.international_catalog_page({"buy":["1"],"page":["2"],"delivery":["DE"],"lang":[lang]},full=True).decode()
                self.assertIn(escape(copy["results"].format(n=100,page=2,pages=3)),body)
                for key in ("previous","next"):
                    self.assertIn(">"+escape(copy[key])+"</a>",body)
                if lang!="de":self.assertIn("&amp;lang="+lang,body)

class WeraAustriaExactTitleTests(unittest.TestCase):
    def test_twenty_reviewed_titles_and_unknown_variants(self):
        from europe import CARD_LABEL_MATCHES, CARD_LABEL_LANGS, localized_product_title
        rows = [(title, family) for title, (family, _) in CARD_LABEL_MATCHES.items()
                if family.startswith("wera-at-verified20-")]
        self.assertEqual(len(rows), 20)
        for title, family in rows:
            part = family.rsplit("-", 1)[-1]
            self.assertEqual(localized_product_title(title, "de"), title)
            for lang in CARD_LABEL_LANGS[1:]:
                localized = localized_product_title(title, lang)
                self.assertNotEqual(localized, title, (part, lang))
                self.assertIn(part, localized)
                self.assertIn("Wera", localized)
                if "Steckschlüsseleinsatz" in title:
                    self.assertIn(title.rsplit(" ", 1)[-1], localized)
            self.assertEqual(localized_product_title(title + " X", "en"), title + " X")
        # Feed identifiers and manufacturer EAN differ for these bits; no fuzzy registry entry.
        for part in ("05066102001", "05066108001", "05066110001"):
            self.assertFalse(any(part in title for title, _ in rows))

    def test_exact_wrench_and_socket(self):
        from europe import localized_product_title
        wrench = "Wera 05003760001 6002 Joker Double Doppel-Maulschlüssel Schlüsselweite (Metrisch) 10 - 13 mm"
        socket = "Wera 05004502001 Steckschlüsseleinsatz 5.5 mm 1 Stück 1/4"
        self.assertEqual(localized_product_title(wrench, "en"),
            "Wera 05003760001 6002 Joker Double – metric double open-end wrench, jaw sizes 10 and 13 mm")
        self.assertEqual(localized_product_title(socket, "fr"),
            "Wera 05004502001 douille de 5,5 mm, 1 pièce, entraînement 1/4″")

class GetgoodsAccessHoldTests(unittest.TestCase):
    def test_hold_preserves_identity_and_excludes_purchase_routes_all_languages(self):
        import re
        from html.parser import HTMLParser
        from html import unescape
        class Anchors(HTMLParser):
            def __init__(self):
                super().__init__(); self.links=[]
            def handle_starttag(self,tag,attrs):
                if tag=="a": self.links.append(dict(attrs))
        fx=test_server.StartupPartnerTests()
        row=fx.member(merchant_id="17430",market="AT",shop="getgoods DE",gtin="4013288173010",
            title="Wera 05003760001 6002 Joker Double Doppel-Maulschlüssel Schlüsselweite (Metrisch) 10 - 13 mm",
            shipping_country="AT",shipping_cents=695,stock_status="in_stock",
            offer_id="17430:123",url="https://www.awin1.com/pclick.php?a=3184717&m=17430&p=123")
        other=fx.member(gtin="709688666897",shipping_country="DE",
            offer_id="122456:777",url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p=777")
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(),clear=True),patch.dict(s._sync_rows,{"awin":[row,other]}),patch.object(s,"_first_sync_complete",ready),patch.object(s,"_product_index",None):
            self.assertTrue(s.getgoods_access_blocked(row))
            self.assertFalse(s.affiliate_purchase_allowed(row))
            self.assertTrue(s.affiliate_purchase_allowed(other))
            self.assertNotIn(s.product_path(row),{s.product_path(o) for o in s.eligible_catalog_offers(s.approved_offers(scope="all"))})
            for lang in s.europe.CARD_LABEL_LANGS:
                page=s.public_product_page(row,[row,other],lang=lang).decode()
                # Match actual anchor elements, not shared consent JavaScript.
                parser=Anchors();parser.feed(page)
                self.assertFalse(any("data-ac-awin-offer" in a or "m=17430" in a.get("href","") for a in parser.links))
                self.assertIn(s.offer_access_notice(row,lang),unescape(page))
                self.assertIn(s.PUBLIC_URL.rstrip("/")+s.product_path(row),page)
                product=json.loads(re.findall(r'<script type="application/ld\+json">(.*?)</script>',page,re.S)[0])
                self.assertEqual(product["gtin"],row["gtin"])
                self.assertNotIn("offers",product)
                listing=s.international_catalog_page({"buy":["1"],"market":["AT"],"delivery":["AT"],"lang":[lang]},full=True).decode()
                self.assertNotIn(s.product_path(row),listing)
                preview=s.international_catalog_page({"buy":["0"],"market":["AT"],"delivery":["AT"],"lang":[lang]},full=True).decode()
                self.assertIn(s.product_path(row),preview)
                self.assertIn(s.offer_access_notice(row,lang),unescape(preview))

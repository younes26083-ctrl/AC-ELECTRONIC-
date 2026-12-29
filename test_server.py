import os, unittest, json
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit
import server as s
G="4006381333931"
def offer(**kw):
    d=dict(network="awin",market="DE",gtin=G,title="Pilot item",shop="Test seller",category="tools",price_cents=1000,shipping_cents=200,currency="EUR",url="https://www.awin1.com/pclick.php?a=3184717&m=131974&p=123",checked_at=datetime.now(timezone.utc).isoformat())
    d.update(kw); return d
def env(rows=None,**kw):
    return {"AC_CATALOG_APPROVED":"yes","AC_APPROVED_LINK_HOSTS":"www.ebay.de,www.awin1.com","AC_APPROVED_OFFERS_JSON":json.dumps(rows or []),"AC_TARGET_GTINS_JSON":json.dumps({G:"tools"}),**kw}
class Tests(unittest.TestCase):
    def setUp(self):
        for k in s._sync_rows: s._sync_rows[k]=[]
    def test_cj_api_envelopes_fail_closed(self):
        self.assertEqual(s.cj_success_payload({"code":200,"result":True,"data":[1]}),[1])
        self.assertEqual(s.cj_success_payload({"code":0,"success":True,"data":{"list":[]}}),{"list":[]})
        self.assertIsNone(s.cj_success_payload({"code":0,"result":False,"success":True,"data":[1]}))
        self.assertIsNone(s.cj_success_payload({"code":0,"data":[1]}))
        self.assertNotIn("secret-token",str(s.cj_shape({"code":0,"message":"secret-token","data":{"token":"secret-token"}})))
    def test_cj_screening_is_not_import_or_profit(self):
        row={"id":"pid123","spu":"CJ123","nameEn":"Drawer organizer","saleStatus":"3","authorityStatus":"1","verifiedWarehouse":1,"totalVerifiedInventory":55,"listedNum":12,"sellPrice":"4.12","myProduct":False}
        c=s.cj_candidate(row,"DE")
        self.assertEqual(c["supplier_price_usd"],"4.12")
        self.assertEqual(c["warehouse_filter"],"DE")
        self.assertEqual(c["listed_count"],12)
        for update in ({"myProduct":True},{"isList":1},{"totalVerifiedInventory":0},{"authorityStatus":"0"},{"saleStatus":"2"},{"verifiedWarehouse":2},{"sellPrice":"NaN"},{"nameEn":"Nicotine vape"}):
            self.assertIsNone(s.cj_candidate(dict(row,**update),"DE"))
        with self.assertRaises(ValueError): s.cj_read("/listed/publishAsync",token="fixture")
        with self.assertRaises(ValueError): s.cj_read("/product/listV2",api_key="private")
    def test_cj_freight_exact_variant_and_verified_inventory(self):
        c={"pid":"PID","title":"Canvas tote bag","category":"Bags","warehouse_filter":"CN"}
        self.assertTrue(s.cj_quote_eligible(c))
        self.assertFalse(s.cj_quote_eligible(dict(c,title="Electric heated canvas bag")))
        self.assertFalse(s.cj_quote_eligible(dict(c,title="Baby storage bag")))
        def fixture(path,token,**kwargs):
            params=kwargs.get("params",{})
            if path.endswith("/query"):
                self.assertEqual(params,{"pid":"PID","countryCode":"CN"})
                return {"code":200,"result":True,"data":[{"pid":"PID","vid":"VID","variantSku":"SKU","variantSellPrice":2}]}
            if path.endswith("/queryByVid"):
                return {"code":200,"result":True,"data":{"pid":"PID","vid":"VID","variantSellPrice":2.5,"inventories":[{"countryCode":"CN","verifiedWarehouse":1,"cjInventory":21},{"countryCode":"CN","verifiedWarehouse":2,"cjInventory":500}]}}
            self.assertEqual(path,"/logistic/freightCalculate")
            self.assertEqual(kwargs["body"]["products"],[{"quantity":1,"vid":"VID"}])
            return {"code":200,"result":True,"data":[{"logisticName":"Test","logisticPrice":3,"taxesFee":1,"clearanceOperationFee":0.5,"logisticAging":"5-8"},{"logisticName":"Other","totalPostageFee":6}]}
        with patch.object(s,"cj_paced",side_effect=fixture):
            result=s.cj_quote_candidate(c,"fixture")
            self.assertEqual(result["verified_cj_stock"],21)
            self.assertEqual(result["variant_cost_usd"],"2.5")
            self.assertEqual(len(result["quotes"]),6)
            self.assertEqual(result["quotes"][0]["supplier_plus_shipping_usd"],"7.0")
            self.assertFalse(result["quotes"][0]["duties_and_local_tax_verified"])
            self.assertFalse(result["profit_verified"])
            self.assertFalse(result["imported"])
        with patch.object(s,"cj_read",return_value={"code":429}),patch.object(s.time,"sleep"):
            with self.assertRaises(RuntimeError): s.cj_paced("/product/listV2","fixture")
        with self.assertRaises(ValueError): s.cj_read("/product/listV2",token="fixture",body={})
        with self.assertRaises(ValueError): s.cj_read("/logistic/freightCalculate",token="fixture")
    def test_owner_dashboard_counts_and_local_time(self):
        from owner_dashboard import render
        data={"networks":{"awin":{"state":"error","http_status":403}},"last_cycle":"2026-12-11T12:30:00+00:00"}
        html=render(data,[offer(),offer(shipping_cents=None)],{"offer_drafts":[{"caption_de":"<Test>"}]}).decode()
        self.assertIn("13:30 CET",html)
        self.assertIn("&lt;Test&gt;",html)
        self.assertIn("المنتجات المتاحة</span><strong>1",html)
        self.assertIn("العروض الصالحة</span><strong>2",html)
        self.assertIn("رفض المصدر",html)
    def test_owner_http_session(self):
        import http.client, threading
        from urllib.parse import urlencode
        with patch.dict(os.environ,{"PREVIEW_USER":"owner","PREVIEW_PASSWORD":"fixture"},clear=True), s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            client=http.client.HTTPConnection(*httpd.server_address)
            try:
                client.request("GET","/owner")
                self.assertIn(b'<form',client.getresponse().read())
                client.request("POST","/login",urlencode({"user":"owner","password":"fixture"}))
                login=client.getresponse()
                self.assertEqual(login.status,303)
                self.assertEqual(login.getheader("Location"),"/owner")
                cookie=login.getheader("Set-Cookie").split(";")[0]
                login.read()
                client.request("GET","/owner",headers={"Cookie":cookie})
                page=client.getresponse()
                self.assertEqual(page.status,200)
                html = page.read().decode()
                self.assertIn("لوحة المالك", html)
                self.assertEqual(html.count("<details>"), 7)
                client.request("POST", "/logout", headers={"Cookie": cookie})
                logout = client.getresponse()
                self.assertEqual(logout.status, 303)
                self.assertIn("Max-Age=0", logout.getheader("Set-Cookie"))
                logout.read()
            finally:
                client.close()
                httpd.shutdown()

    def test_gtin(self):
        self.assertTrue(s.gtin_ok(G))
        self.assertFalse(s.gtin_ok("0000000000000"))
        self.assertFalse(s.gtin_ok(G[:-1]+"2"))
    def test_cents(self):
        self.assertEqual(s.cents("1.29"),129)
        for v in ("NaN","-1","1.234","Infinity","foo",None):
            self.assertIsNone(s.cents(v))
    def test_approval_default(self):
        with patch.dict(os.environ,{},clear=True): self.assertEqual(s.approved_offers(),[])
    def test_total_and_unknown(self):
        with patch.dict(os.environ,env([offer(price_cents=900,shipping_cents=None),offer(price_cents=1100,shipping_cents=0),offer()]),clear=True):
            self.assertEqual([x["price_cents"] for x in s.approved_offers()],[1100,1000,900])
    def test_stale(self):
        stamp=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat()
        with patch.dict(os.environ,env([offer(checked_at=stamp)]),clear=True): self.assertEqual(s.approved_offers(),[])
    def test_host(self):
        with patch.dict(os.environ,env([offer(url="https://evil.example/"),offer(url="https://evil.example@www.ebay.de/")]),clear=True): self.assertEqual(s.approved_offers(),[])
    def test_query(self):
        with patch.dict(os.environ,env([offer()]),clear=True):
            self.assertEqual(len(s.approved_offers("pilot tools")),1)
            self.assertEqual(s.approved_offers("unknown"),[])
    def test_target_limit(self):
        with patch.dict(os.environ,env(AC_TARGET_GTINS_JSON=json.dumps({G:"tools","0000000000000":"tools"})),clear=True): self.assertEqual(s.targets(),{G:"tools"})
    def test_disabled_no_requests(self):
        with patch.dict(os.environ,{},clear=True),patch.object(s,"download") as fetch:
            s.refresh_cycle()
            fetch.assert_not_called()
            self.assertEqual(s.sync_status()["networks"]["awin"]["state"],"not_configured")
    def test_excluded_network(self):
        with patch.dict(os.environ,env([offer(network="ebay")],AC_EBAY_ENABLED="yes"),clear=True),patch.object(s,"download") as fetch:
            s.refresh_cycle()
            fetch.assert_not_called()
            self.assertEqual(s.approved_offers(),[])
    def test_wrong_publisher_and_advertiser(self):
        url=offer()["url"]
        for wrong in (url.replace("3184717","123"),url.replace("131974","123"),url.replace("https:","http:")):
            self.assertFalse(s.valid_product_link(wrong))
    def test_awin_mock(self):
        cfg=[dict(approved=True,merchant_id="131974",download_url="https://productdata.awin.com/datafeed/download/example")]
        payload=("merchant_id,currency,in_stock,product_condition,ean,search_price,aw_deep_link,last_updated,product_name,merchant_name,delivery_cost,description\n131974,EUR,1,new,"+G+",15.00,https://www.awin1.com/pclick.php?a=3184717&m=131974&p=123,"+datetime.now(timezone.utc).isoformat()+",Pilot,Test seller,3.00,Original product dimensions 20 cm with aluminium cover.\n").encode()
        with patch.dict(os.environ,env(AC_AWIN_ENABLED="yes",AC_AWIN_FEEDS_JSON=json.dumps(cfg)),clear=True),patch.object(s,"awin_feed_config",return_value=cfg),patch.object(s,"download",return_value=payload):
            r=s.awin_refresh(); self.assertEqual(len(r),1); self.assertEqual(r[0]["price_cents"],1500); self.assertIn("aluminium cover",r[0]["supplier_description"])
    def test_supplier_description_and_crawlable_breadcrumbs(self):
        raw="<p>Technische Daten: Aluminiumrahmen, Maße 20 x 50 cm. <a href='https://example.com'>Abmessungen</a></p><script>hiddenPayload()</script><style>hiddenStyle</style>"
        cleaned=s.supplier_description({"description":raw})
        self.assertIn("Aluminiumrahmen",cleaned)
        self.assertNotIn("hiddenPayload",cleaned)
        self.assertNotIn("https://",cleaned)
        self.assertNotIn("<",cleaned)
        self.assertEqual(s.supplier_description({"description":"short"}),"")
        self.assertLessEqual(len(s.supplier_description({"description":"dimension "*5000})),1201)
        row=offer(title="Tastatur <test>",supplier_description=cleaned)
        with patch.dict(os.environ,{},clear=True):
            page=s.public_product_page(row,[row]).decode()
            import re
            schemas=[json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',page)]
            self.assertEqual(schemas[0]["description"],cleaned)
            self.assertEqual(schemas[1]["@type"],"BreadcrumbList")
            self.assertEqual(schemas[1]["itemListElement"][1]["item"],s.PUBLIC_URL+"produkte")
            self.assertIn('href="/produkte">Produktkatalog',page)
            self.assertIn('href="/tasten">Tastaturlayout prüfen',page)
            self.assertIn("Produktbeschreibung laut Händler",page)
            self.assertIn("Aluminiumrahmen",page)
            self.assertNotIn('class="buy"',page)
            self.assertNotIn(row["url"],page)
            foreign=dict(row,currency="USD",market="US")
            foreign_page=s.public_product_page(foreign,[foreign]).decode()
            self.assertIn('href="/international">Internationale Angebote',foreign_page)
            empty=s.public_product_page(offer(),[]).decode()
            self.assertNotIn("Produktbeschreibung laut Händler",empty)
        with patch.dict(os.environ,env([row]),clear=True),patch.dict(s._sync_rows,{"awin":[]}):
            approved=s.approved_offers()
            self.assertEqual(approved[0]["supplier_description"],"")
        with patch.dict(os.environ,env([]),clear=True),patch.dict(s._sync_rows,{"awin":[row]}):
            approved=s.approved_offers()
            self.assertEqual(approved[0]["supplier_description"],cleaned)

    def test_worker_error_safe(self):
        with patch.dict(os.environ,env(AC_AWIN_ENABLED="yes",AC_AWIN_FEEDS_JSON="[]"),clear=True),patch.object(s,"awin_refresh",side_effect=RuntimeError("secret not logged")):
            s.refresh_cycle(); self.assertEqual(s.sync_status()["networks"]["awin"]["error_type"],"RuntimeError")
    def test_no_fake_catalog(self):
        h=s.storefront(True).decode()
        self.assertIn("const local=false;",h)
        self.assertIn("ac-live-watch-v1",h)
        self.assertIn("if(local&&productImages[g])",h)
    def test_blocked_api_host(self):
        with self.assertRaises(ValueError): s.download("https://evil.example/")
    def test_public_indexing(self):
        import http.client, threading
        import xml.etree.ElementTree as ET
        with patch.dict(os.environ, {"PREVIEW_USER":"local","PREVIEW_PASSWORD":"test"}, clear=True), s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            client = http.client.HTTPConnection(*httpd.server_address)
            try:
                for path in ["/","/robots.txt","/sitemap.xml","/owner","/demo","/api/offers","/login","/catalog","/ops","/marketing"]:
                    client.request("GET",path)
                    response = client.getresponse()
                    body = response.read().decode()
                    if path == "/":
                        self.assertEqual(response.getheader("X-Robots-Tag"), "index, follow")
                        self.assertNotIn("noindex",body)
                        self.assertIn(f'rel="canonical" href="{s.PUBLIC_URL}"',body)
                    elif path == "/robots.txt":
                        self.assertIn("Sitemap: "+s.PUBLIC_URL+"sitemap-urls.xml",body)
                    elif path == "/sitemap.xml":
                        self.assertEqual([x.text for x in ET.fromstring(body).iterfind(".//{*}loc")],[s.PUBLIC_URL])
                    else:
                        self.assertIn("noindex",response.getheader("X-Robots-Tag"))
            finally:
                client.close()
                httpd.shutdown()

    def test_public_landing(self):
        text=s.public_landing().decode()
        self.assertIn("AC GlobalShop",text)
        self.assertIn("In Vorbereitung",text)
        self.assertNotIn("Demo Shop",text)
        self.assertNotIn("localStorage",text)
    def test_marketing_no_unapproved_claims(self):
        with patch.dict(os.environ,{},clear=True):
            self.assertFalse(s.commercial_ready())
            d=s.marketing_drafts()
            self.assertEqual(d["offer_drafts"],[])
            self.assertEqual(d["publication"],"not_connected")
    def test_commercial_gate_legal(self):
        with patch.dict(os.environ,{"AC_PUBLIC_COMMERCIAL_APPROVED":"yes","AC_CATALOG_APPROVED":"yes"},clear=True):
            self.assertFalse(s.commercial_ready())
    def test_owner_awin_feed_directory(self):
        u="https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/delimiter/%7C/"
        payload=("Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL\n"
                 "11,DE,inactive,Awin,42,"+u+"\n131974,DE,active,Awin,42,"+u+"\n").encode()
        with patch.dict(os.environ,env(AC_AWIN_ENABLED="yes",**{"Awin Product Feed":u}),clear=True),patch.object(s,"download",return_value=payload):
            self.assertTrue(s.awin_configured())
            self.assertEqual(s.awin_feed_config(),[{"approved":True,"merchant_id":"131974","download_url":u,"delimiter":"|"}])
    def test_revoked_feed_removes_cached_offers(self):
        s._sync_rows["awin"]=[offer()]
        with patch.dict(os.environ,env(AC_AWIN_ENABLED="yes",AC_AWIN_FEEDS_JSON="[]"),clear=True),patch.object(s,"awin_refresh",side_effect=s.NoApprovedFeed()):
            s.refresh_cycle()
            self.assertEqual(s.approved_offers(),[])

    def test_other_active_merchant_excluded(self):
        u="https://productdata.awin.com/datafeed/list/apikey/fake"
        body=b"Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL\n999,DE,active,Awin,42,https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/\n"
        with patch.dict(os.environ,{"Awin Product Feed":u},clear=True),patch.object(s,"download",return_value=body):
            with self.assertRaises(s.NoApprovedFeed): s.awin_feed_config()

    def test_owner_awin_blocks_external_host(self):
        with patch.dict(os.environ,env(**{"Awin Product Feed":"https://evil.example/secret"}),clear=True),patch.object(s,"download") as fetch:
            with self.assertRaises(ValueError): s.awin_feed_config()
            fetch.assert_not_called()
    def test_owner_awin_requires_active_de(self):
        u="https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/"
        payload=("Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL\n"
                 "12,AT,active,Awin,42,"+u+"\n").encode()
        with patch.dict(os.environ,env(**{"Awin Product Feed":u}),clear=True),patch.object(s,"download",return_value=payload):
            with self.assertRaises(ValueError): s.awin_feed_config()
    def test_public_approved_films(self):
        h=s.public_landing().decode()
        self.assertIn("https://static.metricool.com/planner/202612/8755326-file-11395565247585051582.mp4",h)
        self.assertIn("https://static.metricool.com/planner/202612/8755326-file-4693082320010571927.mp4",h)
        self.assertIn("rel=\"noopener noreferrer\"",h)
        self.assertNotIn("<video",h)
        self.assertNotIn("GlobalShop AI",h)
    def test_getgoods_validation_diagnostics_keep_existing_gates(self):
        import csv,gzip,io
        now=datetime.now(timezone.utc)
        base={"data_feed_id":"40071","merchant_id":"17430","merchant_name":"getgoods DE",
              "brand_name":"Wera","condition":"neu","in_stock":"1","is_for_sale":"1",
              "currency":"EUR","delivery_time":"Auf Lager, Lieferzeit 3-4 Werktage",
              "ean":G,"merchant_deep_link":"https://www.getgoods.com/index.php?dciso=AT",
              "aw_deep_link":"https://www.awin1.com/pclick.php?a=3184717&m=17430&p=123",
              "merchant_image_url":"https://asset.re-in.de/sample.jpg","search_price":"15.00",
              "delivery_cost":"2.95","product_name":"Fixture private row data","last_updated":now.isoformat()}
        feed={"pilot":"getgoods_at_wera","merchant_id":"17430","region":"AT","membership":"active","last_imported":now.isoformat()}
        stale=dict(base,last_updated=(now-timedelta(hours=25)).isoformat())
        invalid_delivery=dict(base,delivery_time="unverified delivery")
        bad_market=dict(base,merchant_deep_link="https://www.getgoods.com/index.php?dciso=DE")
        stream=io.StringIO();w=csv.DictWriter(stream,fieldnames=list(base));w.writeheader()
        w.writerows([stale,invalid_delivery,bad_market,base])
        payload=gzip.compress(stream.getvalue().encode())
        with patch("builtins.print") as log:
            result=s.getgoods_at_offers(feed,payload)
        self.assertEqual(len(result),1)
        self.assertTrue(result[0]["_member"])
        line=log.call_args.args[0]
        self.assertTrue(line.startswith("getgoods_validation_summary "))
        self.assertNotIn("https://",line);self.assertNotIn("Fixture private row data",line)
        summary=json.loads(line.split(" ",1)[1])
        self.assertEqual(summary,{"rows":4,"accepted":1,"rejected":{"row_timestamp_stale_or_future":1,"row_delivery_time":1,"merchant_url_or_market_invalid":1}})
        with patch("builtins.print") as log:
            self.assertEqual(s.getgoods_at_offers(dict(feed,last_imported=(now-timedelta(hours=25)).isoformat()),payload),[])
        self.assertEqual(json.loads(log.call_args.args[0].split(" ",1)[1])["rejected"],{"directory_timestamp_invalid_or_stale":1})

    def test_getgoods_config_and_links(self):
        u="https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/"
        payload=("Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL\n"
                 "17430,DE,active,Awin,42,"+u+"\n").encode()
        with patch.dict(os.environ,env(AC_AWIN_ENABLED="yes",AC_AWIN_MERCHANT_ID="17430",AC_AWIN_FEED_URL=u),clear=True),patch.object(s,"download",return_value=payload):
            self.assertTrue(s.awin_configured())
            self.assertEqual(s.awin_feed_config()[0]["merchant_id"],"17430")
            self.assertTrue(s.valid_product_link("https://www.awin1.com/pclick.php?a=3184717&m=17430&p=123"))
            self.assertFalse(s.valid_product_link("https://www.awin1.com/pclick.php?a=3184717&m=131974&p=123"))
            self.assertFalse(s.valid_product_link("https://www.awin1.com/pclick.php?a=999&m=17430&p=123"))
        with patch.dict(os.environ,env(AC_AWIN_ENABLED="yes",AC_AWIN_MERCHANT_ID="999",AC_AWIN_FEED_URL=u),clear=True):
            self.assertFalse(s.awin_configured())
            self.assertFalse(s.valid_product_link("https://www.awin1.com/pclick.php?a=3184717&m=999&p=123"))
    def test_getgoods_inactive_rejected(self):
        u="https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/"
        payload=("Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL\n"
                 "17430,DE,inactive,Awin,42,"+u+"\n").encode()
        with patch.dict(os.environ,env(AC_AWIN_MERCHANT_ID="17430",AC_AWIN_FEED_URL=u),clear=True),patch.object(s,"download",return_value=payload):
            with self.assertRaises(s.NoApprovedFeed): s.awin_feed_config()
    def test_official_awin_directory_url(self):
        listing="https://ui.awin.com/productdata-darwin-download/publisher/3184717/fake/1/feedList"
        u="https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/"
        payload=("Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL\n"
                 "17430,DE,active,Awin,42,"+u+"\n").encode()
        with patch.dict(os.environ,env(AC_AWIN_MERCHANT_ID="17430",AC_AWIN_FEED_URL=listing),clear=True),patch.object(s,"download",return_value=payload) as fetch:
            self.assertEqual(s.awin_feed_config()[0]["download_url"],u)
            fetch.assert_called_once_with(listing,limit=4000000)
        with patch.dict(os.environ,env(AC_AWIN_MERCHANT_ID="17430",AC_AWIN_FEED_URL=listing.replace("3184717","999")),clear=True),patch.object(s,"download") as fetch:
            with self.assertRaises(ValueError): s.awin_feed_config()
            fetch.assert_not_called()
        with patch.dict(os.environ,env(AC_AWIN_FEED_URL="https://ui.awin.com/"),clear=True),patch.object(s,"download") as fetch:
            with self.assertRaises(ValueError): s.awin_feed_config()
            fetch.assert_not_called()
    def test_auto_international_authorized_feed(self):
        u="https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/"
        payload=("Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL,Vertical,No of products\n"
                 "17430,FR,active,Awin,42,"+u+",Electronics,100\n"
                 "999,FR,suspended,Awin,42,"+u+",Electronics,10\n").encode()
        with patch.dict(os.environ,env(AC_AWIN_MERCHANT_ID="auto",AC_AWIN_FEED_URL=u.replace("/download/","/list/").split("/fid/")[0]),clear=True),patch.object(s,"download",return_value=payload):
            selected=s.awin_feed_config()
            self.assertEqual(len(selected),1)
            self.assertEqual(selected[0]["region"],"FR")
            self.assertEqual(selected[0]["merchant_id"],"17430")
            self.assertFalse(s.valid_product_link("https://www.awin1.com/pclick.php?a=3184717&m=999&p=123","17430"))
    def test_public_catalog_preview_no_purchase_link(self):
        sample=offer(title="<Real product>",market="DE")
        with patch.object(s,"approved_offers",return_value=[sample]),patch.dict(os.environ,{},clear=True):
            page=s.public_landing().decode()
            self.assertIn('id="produkte"',page)
            self.assertIn("&lt;Real product&gt;",page)
            self.assertNotIn('href="'+sample["url"],page)
            self.assertIn("Produktvorschau",page)
    def test_public_catalog_purchase_links_require_legal_gate(self):
        sample=offer(market="DE")
        settings={"AC_PUBLIC_COMMERCIAL_APPROVED":"yes","AC_CATALOG_APPROVED":"yes","AC_IMPRINT_TEXT":"Imprint fixture","AC_PRIVACY_TEXT":"Privacy fixture"}
        with patch.object(s,"approved_offers",return_value=[sample]),patch.dict(os.environ,settings,clear=True):
            page=s.public_catalog()
            self.assertIn('rel="sponsored noopener noreferrer"',page)
            self.assertIn("Imprint fixture",page)
            self.assertIn("Privacy fixture",page)
    def test_feed_photo_display(self):
        image="https://cdn.example.com/product.jpg"
        self.assertEqual(s.feed_product_image({"merchant_image_url":image}),image)
        for bad in ("javascript:alert(1)","http://cdn.example.com/x.jpg","https://127.0.0.1/img","https://productdata.awin.com/apikey/private","https://user:password@cdn.example.com/a.jpg"):
            self.assertEqual(s.product_image_url(bad),"")
        sample=offer(title="Real photo",image_url=image)
        with patch.object(s,"approved_offers",return_value=[sample]),patch.dict(os.environ,{},clear=True):
            page=s.public_catalog()
            self.assertIn('src="'+image+'"',page)
            self.assertIn('referrerpolicy="no-referrer"',page)
        with patch.object(s,"approved_offers",return_value=[offer()]),patch.dict(os.environ,{},clear=True):
            self.assertIn("Produktbild nicht verfügbar",s.public_catalog())
    def test_public_page_waits_for_first_refresh(self):
        import http.client, threading
        settings={"AC_CATALOG_APPROVED":"yes","AC_AWIN_ENABLED":"yes","AC_AWIN_MERCHANT_ID":"auto","AC_AWIN_FEED_URL":"fixture"}
        with patch.dict(os.environ,settings,clear=True),patch.object(s._first_sync_complete,"wait",return_value=False) as wait,patch.object(s,"public_landing",return_value=b"<html><head></head><body>Catalog</body></html>"),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            worker=threading.Thread(target=httpd.serve_forever,daemon=True); worker.start()
            conn=http.client.HTTPConnection(*httpd.server_address,timeout=3)
            try:
                conn.request("GET","/")
                resp=conn.getresponse()
                self.assertEqual(resp.status,200)
                self.assertIn(b'http-equiv="refresh"',resp.read())
                wait.assert_called_once_with(timeout=8)
            finally:
                conn.close()
                httpd.shutdown()
    def test_multicategory_public_catalog(self):
        self.assertEqual(s.classify_category("Fashion & Clothing"),"fashion")
        self.assertEqual(s.classify_category("Garden"),"garden")
        self.assertEqual(s.classify_category("Pet Supplies"),"pets")
        self.assertEqual(s.classify_category("Unmapped category"),"other")
        photo="https://cdn.example.com/full.jpg"
        self.assertEqual(s.feed_product_image({"large_image":photo,"merchant_thumb_url":"https://cdn.example.com/thumb.jpg"}),photo)
        sample=offer(title="Real product",category="fashion",image_url=photo)
        with patch.object(s,"approved_offers",return_value=[sample]),patch.dict(os.environ,{},clear=True):
            page=s.public_landing().decode()
            self.assertIn('id="product-search"',page)
            self.assertIn('id="product-category"',page)
            self.assertIn('id="product-sort"',page)
            self.assertIn('data-category="fashion"',page)
            self.assertIn("Mode &amp; Accessoires",page)
            self.assertLess(page.index('id="kategorien"'),page.index('id="produkte"'))
            self.assertIn('src="'+photo+'"',page)
    def test_premium_product_detail_and_gallery(self):
        photo="https://cdn.example.com/full.jpg"
        alt="https://cdn.example.com/side.jpg"
        sample=offer(title="Real <product>",image_url=photo,image_urls=[photo,alt,"http://invalid.example/x"],brand="Brand")
        self.assertEqual(s.image_list(sample),[photo,alt])
        self.assertRegex(s.product_path(sample),r"^/product/[a-f0-9]{24}$")
        self.assertNotEqual(s.product_path(sample),s.product_path(dict(sample,market="FR")))
        with patch.dict(os.environ,{},clear=True),patch.object(s,"approved_offers",return_value=[sample]):
            page=s.public_product_page(sample).decode()
            self.assertIn("Real &lt;product&gt;",page)
            self.assertIn(alt,page)
            self.assertIn("photo-dialog",page)
            self.assertIn("index,follow,max-image-preview:large",page)
            self.assertIn('"@type": "Product"',page)
            metadata=json.loads(page.split('<script type="application/ld+json">',1)[1].split('</script>',1)[0])
            self.assertEqual(metadata["offers"],{"@type":"Offer","priceCurrency":"EUR","price":"10.00","seller":{"@type":"Organization","name":"Test seller"}})
            self.assertNotIn(sample["url"],page)
            self.assertNotIn('class="buy"',page)
            self.assertFalse(s.commercial_ready())
            with patch.dict(os.environ,{"AC_STUDY_MODE":"yes","AC_PUBLIC_COMMERCIAL_APPROVED":"yes","AC_IMPRINT_TEXT":"fixture","AC_PRIVACY_TEXT":"fixture","AC_CATALOG_APPROVED":"yes"}):
                study_page=s.public_product_page(sample).decode()
                study_meta=json.loads(study_page.split('<script type="application/ld+json">',1)[1].split('</script>',1)[0])
                self.assertEqual(study_meta["offers"],metadata["offers"])
                self.assertNotIn(sample["url"],study_page)
                self.assertNotIn('class="buy"',study_page)
                self.assertFalse(s.commercial_ready())
                stale=dict(sample,checked_at=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat())
                stale_meta=json.loads(s.product_search_metadata(stale).split('<script type="application/ld+json">',1)[1].split('</script>',1)[0])
                self.assertNotIn("offers",stale_meta)
            catalog=s.public_catalog()
            self.assertIn(s.product_path(sample),catalog)
            self.assertIn('class="compare-check"',catalog)
            self.assertIn('class="save-product"',catalog)

    def test_public_product_route_without_login(self):
        import http.client, threading
        sample=offer()
        with patch.dict(os.environ,{},clear=True),patch.object(s,"approved_offers",return_value=[sample]),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            conn=http.client.HTTPConnection(*httpd.server_address,timeout=3)
            try:
                conn.request("GET",s.product_path(sample))
                response=conn.getresponse()
                self.assertEqual(response.status,200)
                self.assertIn(b"Pilot item",response.read())
                conn.request("GET","/product/"+"0"*24)
                response=conn.getresponse()
                self.assertEqual(response.status,404)
                response.read()
            finally:
                conn.close()
                httpd.shutdown()
    def test_editorial_home_separates_illustration_and_real_merchant_images(self):
        image="https://cdn.example.com/full.jpg"
        alternate="https://cdn.example.com/alternate.jpg"
        sample=offer(title="Editorial item",category="fashion",image_url=image,image_urls=[image,alternate])
        with patch.object(s,"approved_offers",return_value=[sample]),patch.dict(os.environ,{},clear=True):
            page=s.public_landing().decode()
            self.assertIn('class="hero-market"',page)
            self.assertIn('id="mast-search"',page)
            self.assertIn('class="department-card"',page)
            hero=page.split('<section class="hero-market">',1)[1].split('</section>',1)[0]
            self.assertIn('src="/ratgeber/hero-shopping.webp"',hero)
            self.assertIn("keine Produktdarstellung",hero)
            self.assertNotIn("<figcaption",hero)
            self.assertNotIn('class="hero-tile"',hero)
            self.assertNotIn(s.product_path(sample),hero)
            self.assertNotIn(image,hero)
            self.assertIn(s.product_path(sample),page)
            self.assertIn('data-fallbacks=',page)
            self.assertIn(alternate,page)
            self.assertIn('src="'+image+'"',page)
            self.assertNotIn('data:image/webp;base64,',page)
            self.assertNotIn(sample["url"],page)
    def test_homepage_illustration_asset_public_get_and_head(self):
        import http.client, threading
        with patch.dict(os.environ,{},clear=True),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            conn=http.client.HTTPConnection(*httpd.server_address,timeout=3)
            try:
                conn.request("GET","/ratgeber/hero-shopping.webp")
                response=conn.getresponse()
                self.assertEqual(response.status,200)
                self.assertEqual(response.getheader("Content-Type"),"image/webp")
                body=response.read()
                self.assertEqual(body[:4],b"RIFF")
                self.assertEqual(body[8:12],b"WEBP")
                self.assertLess(len(body),250000)
                conn.request("HEAD","/ratgeber/hero-shopping.webp")
                response=conn.getresponse()
                self.assertEqual(response.status,200)
                self.assertEqual(int(response.getheader("Content-Length")),len(body))
                self.assertEqual(response.read(),b"")
            finally:
                conn.close()
                httpd.shutdown()
    def test_category_illustrations_asset_and_responsive_geometry(self):
        import hashlib, http.client, threading
        expected={
            "sport-clothing":"0% 0%", "sport-other":"33.333333% 0%",
            "sport-bags":"66.666667% 0%", "sport-parts":"100% 0%",
            "sport-protection":"0% 100%", "sport-bikes":"33.333333% 100%",
            "sport-tools":"66.666667% 100%", "sport-tech":"100% 100%",
        }
        self.assertEqual({key:crop[0] for key,crop in s.CATEGORY_PHOTO_CROPS.items()},expected)
        one=s.department_cards([],pilot=True,groups={"sport-bikes":1})
        self.assertEqual(len(one),1)
        self.assertIn('class="department-photo"',one[0])
        self.assertNotIn('department-icon',one[0])
        self.assertIn('width:min(100%,112px);aspect-ratio:85/96',s.EDITORIAL_STYLE)
        self.assertIn('background-size:400% 200%',s.EDITORIAL_STYLE)
        self.assertEqual(s.department_cards([],pilot=True,groups={}),[])
        self.assertNotIn('department-photo',s.department_cards([],pilot=False,groups={"sports":1})[0])
        with patch.dict(os.environ,{"PREVIEW_USER":"fixture","PREVIEW_PASSWORD":"fixture"},clear=True),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            conn=http.client.HTTPConnection(*httpd.server_address,timeout=3)
            try:
                path="/ratgeber/"+s.CATEGORY_PHOTO_ASSET
                conn.request("GET",path)
                response=conn.getresponse()
                self.assertEqual(response.status,200)
                self.assertEqual(response.getheader("Content-Type"),"image/webp")
                body=response.read()
                self.assertEqual(body[:4],b"RIFF")
                self.assertEqual(body[8:12],b"WEBP")
                self.assertEqual(len(body),140334)
                self.assertEqual(hashlib.sha256(body).hexdigest(),"3a52d32fde89d02490c19575a303b8ed78fd3b3c1a10f9f1bfbf3d8bfe41265f")
                conn.request("HEAD",path)
                response=conn.getresponse()
                self.assertEqual(response.status,200)
                self.assertEqual(int(response.getheader("Content-Length")),len(body))
                self.assertEqual(response.read(),b"")
                conn.request("GET","/ratgeber/unknown-art.webp")
                response=conn.getresponse()
                self.assertEqual(response.status,404)
                response.read()
            finally:
                conn.close()
                httpd.shutdown()
    def test_expanded_catalog_category_order_and_language(self):
        self.assertGreaterEqual(s.CATALOG_LIMIT,400)
        self.assertEqual(s.classify_category("Automotive accessories"),"auto")
        self.assertEqual(s.classify_category("Beauty and health"),"beauty")
        photo="https://cdn.example.com/full.jpg"
        samples=[offer(title="Fashion example",category="fashion",image_url=photo),offer(title="Electronics example",category="electronics",image_url=photo)]
        with patch.object(s,"approved_offers",return_value=samples),patch.dict(os.environ,{},clear=True):
            page=s.public_landing().decode()
            self.assertNotIn("المنتجات المستوردة من المتاجر عبر AWIN",page)
            self.assertIn('id="more-products"',page)
            self.assertIn("catalog-category-heading",page)
            self.assertIn("naturalWidth",page)
            self.assertLess(page.index('data-category="electronics"'),page.index('data-category="fashion"'))
    def test_large_catalog_offer_identity_without_gtin(self):
        self.assertGreater(s.CATALOG_LIMIT,1000)
        sample=offer(gtin="",merchant_id="131974",offer_id="131974:123")
        self.assertEqual(s.awin_offer_id(sample["url"],"131974"),"131974:123")
        self.assertEqual(s.awin_offer_id(sample["url"],"999"),"")
        self.assertEqual(s.compare_offers([sample]),[])
        with patch.dict(os.environ,env(AC_AWIN_MERCHANT_ID="auto"),clear=True):
            s._sync_rows["awin"]=[sample]
            self.assertEqual(len(s.approved_offers()),1)
            self.assertEqual(s.approved_offers()[0]["gtin"],"")
            self.assertNotEqual(s.product_path(sample),s.product_path(dict(sample,offer_id="131974:124")))
            s._sync_rows["awin"]=[dict(sample,offer_id="131974:999")]
            self.assertEqual(s.approved_offers(),[])
    def test_sitemap_cold_start_never_waits_for_feed(self):
        import http.client, threading, tempfile, xml.etree.ElementTree as ET
        from pathlib import Path
        cfg={"AC_STUDY_MODE":"yes","AC_CATALOG_APPROVED":"yes","AC_AWIN_ENABLED":"yes","AC_AWIN_MERCHANT_ID":"auto","AC_AWIN_FEED_URL":"fixture"}
        with tempfile.TemporaryDirectory() as folder:
            seed=Path(folder)/"seed.txt"
            snapshot=Path(folder)/"snapshot.txt"
            known="a"*24
            seed.write_text(datetime.now(timezone.utc).isoformat()+"\n"+known+"\n../../owner\n")
            with patch.dict(os.environ,cfg,clear=True), patch.object(s,"_SITEMAP_SEED",seed), patch.object(s,"_SITEMAP_SNAPSHOT",snapshot), patch.object(s,"_first_sync_complete",threading.Event()), patch.object(s._first_sync_complete,"wait",side_effect=AssertionError("sitemap must never wait")), s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                conn=http.client.HTTPConnection(*httpd.server_address,timeout=2)
                try:
                    conn.request("GET","/sitemap.xml")
                    response=conn.getresponse(); self.assertEqual(response.status,200)
                    xml=ET.fromstring(response.read()); urls=[n.text for n in xml.findall("{*}url/{*}loc")]
                    self.assertIn(s.PUBLIC_URL+"product/"+known,urls)
                    self.assertNotIn(s.PUBLIC_URL+"owner",urls)
                    conn.request("HEAD","/sitemap.xml"); head=conn.getresponse()
                    self.assertEqual(head.status,200); self.assertEqual(head.read(),b"")
                    # A newly confirmed catalogue is authoritative, not the old seed.
                    s._first_sync_complete.set()
                    conn.request("GET","/sitemap.xml"); response=conn.getresponse()
                    self.assertEqual(response.status,200)
                    self.assertNotIn(known,response.read().decode())
                finally:
                    conn.close(); httpd.shutdown()

    def test_snapshot_expiry_and_authorization(self):
        import tempfile, threading
        from pathlib import Path
        cfg={"AC_STUDY_MODE":"yes","AC_CATALOG_APPROVED":"yes","AC_AWIN_ENABLED":"yes","AC_AWIN_MERCHANT_ID":"auto","AC_AWIN_FEED_URL":"fixture"}
        with tempfile.TemporaryDirectory() as folder:
            seed=Path(folder)/"seed.txt"; snap=Path(folder)/"snapshot.txt"
            seed.write_text((datetime.now(timezone.utc)-timedelta(hours=25)).isoformat()+"\n"+"a"*24+"\n")
            with patch.dict(os.environ,cfg,clear=True), patch.object(s,"_SITEMAP_SEED",seed), patch.object(s,"_SITEMAP_SNAPSHOT",snap), patch.object(s,"_first_sync_complete",threading.Event()):
                self.assertEqual(s.startup_sitemap_ids(),[])
                with patch.object(s,"sync_status",return_value={"networks":{"awin":{"state":"ok"}}}),patch.object(s,"approved_offers",return_value=[offer()]):
                    s.save_sitemap_snapshot()
                self.assertEqual(s.startup_sitemap_ids(),[s.product_path(offer()).rsplit("/",1)[-1]])
                with patch.dict(os.environ,{"AC_CATALOG_APPROVED":"no"}):
                    self.assertEqual(s.startup_sitemap_ids(),[])

    def test_public_product_sitemap_and_metadata(self):
        import xml.etree.ElementTree as ET
        sample=offer(title="Test </script> item",image_url="https://cdn.example.com/photo.jpg",brand="Real brand")
        with patch.object(s,"approved_offers",return_value=[sample,sample]),patch.dict(os.environ,{},clear=True):
            root=ET.fromstring(s.public_sitemap())
            ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9","i":"http://www.google.com/schemas/sitemap-image/1.1"}
            urls=[n.text for n in root.findall("s:url/s:loc",ns)]
            self.assertEqual(urls,[s.PUBLIC_URL,s.PUBLIC_URL.rstrip("/")+s.product_path(sample)])
            self.assertEqual(root.find("s:url/i:image/i:loc",ns).text,sample["image_url"])
            page=s.public_product_page(sample).decode()
            self.assertIn("index,follow,max-image-preview:large",page)
            self.assertIn('"brand"',page)
            self.assertIn('application/ld+json',page)
            self.assertNotIn('Test </script> item',page)
            self.assertNotIn(sample["url"],page)
    def test_indexnow_opt_in_and_payload(self):
        sample=offer()
        with patch.dict(os.environ,{},clear=True),patch.object(s,"_indexnow_attempted",False),patch.object(s._opener,"open") as request:
            s.notify_indexnow()
            request.assert_not_called()
        with patch.dict(os.environ,{"AC_INDEXNOW_ONCE":"yes"},clear=True),patch.object(s,"_indexnow_attempted",False),patch.object(s,"sync_status",return_value={"networks":{"awin":{"state":"ok"}}}),patch.object(s,"approved_offers",return_value=[sample,sample]),patch.object(s._opener,"open") as request:
            request.return_value.__enter__.return_value.status=200
            s.notify_indexnow()
            s.notify_indexnow()
            self.assertEqual(request.call_count,1)
            body=json.loads(request.call_args.args[0].data)
            self.assertEqual(body["urlList"],[s.PUBLIC_URL,s.PUBLIC_URL.rstrip("/")+s.product_path(sample)])
            self.assertEqual(body["keyLocation"],s.PUBLIC_URL+s.INDEXNOW_KEY+".txt")
    def test_noncommercial_study(self):
        import http.client, threading
        settings={"AC_STUDY_MODE":"yes","AC_STUDY_CODE":"fixture-study","AC_STUDY_END":(datetime.now(timezone.utc)+s.timedelta(days=30)).isoformat(),"AC_PUBLIC_COMMERCIAL_APPROVED":"yes","AC_IMPRINT_TEXT":"fixture","AC_PRIVACY_TEXT":"fixture","AC_CATALOG_APPROVED":"yes"}
        with patch.dict(os.environ,settings,clear=True),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            self.assertFalse(s.commercial_ready())
            self.assertEqual(s.marketing_drafts()["offer_drafts"],[])
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            conn=http.client.HTTPConnection(*httpd.server_address,timeout=3)
            try:
                conn.request("GET","/")
                response=conn.getresponse()
                self.assertEqual(response.status,200)
                body=response.read()
                self.assertIn(b"Konzeptstudie",body)
                self.assertNotIn(b"fixture-study",body)
                conn.request("GET","/product/"+"0"*24)
                response=conn.getresponse()
                self.assertEqual(response.status,503)
                response.read()
                conn.request("POST","/study","code=invalid&category=home&intent=yes&budget=25to99",{"Content-Type":"application/x-www-form-urlencoded"})
                response=conn.getresponse()
                self.assertEqual(response.status,400)
                response.read()
                conn.request("POST","/study","code=fixture-study&category=home&intent=yes&budget=25to99",{"Content-Type":"application/x-www-form-urlencoded"})
                response=conn.getresponse()
                self.assertEqual(response.status,200)
                self.assertIn(b"Vielen Dank",response.read())
            finally:
                conn.close()
                httpd.shutdown()
    def test_unfiltered_pagination_self_canonical_and_filter_noindex(self):
        import http.client, threading
        rows=[offer(title=f"Fixture {i:03d}",brand="",image_url="",image_urls=[]) for i in range(100)]
        with patch.dict(os.environ,env(AC_STUDY_MODE="yes"),clear=True),patch.object(s,"approved_offers",return_value=rows),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            conn=http.client.HTTPConnection(*httpd.server_address,timeout=4)
            try:
                for path,indexable,wanted in (("/produkte",True,"produkte"),("/produkte?page=2",True,"produkte?page=2"),("/produkte?page=99",False,"produkte?page=3"),("/produkte?page=1",False,"produkte"),("/produkte?q=Fixture&page=2",False,"produkte"),("/produkte?page=2&junk=1",False,"produkte?page=2")):
                    conn.request("GET",path); r=conn.getresponse();self.assertEqual(r.status,200)
                    self.assertEqual(r.getheader("X-Robots-Tag"),"index, follow" if indexable else "noindex, follow")
                    body=r.read().decode();self.assertIn('rel="canonical" href="'+s.PUBLIC_URL+wanted+'"',body)
                    if path=="/produkte?page=2":self.assertIn('href="/produkte">Zurück</a>',body)
            finally:conn.close();httpd.shutdown()

    def test_real_costs_and_exact_match_only(self):
        row=offer(title="Fixture",price_cents=1000,shipping_cents=200,shipping_country="DE",brand="Fixture")
        other=offer(shop="Second seller",price_cents=1100,shipping_cents=None,brand="Fixture",url="https://www.awin1.com/pclick.php?a=3184717&m=131974&p=777")
        foreign=offer(shop="Foreign seller",market="NL",price_cents=500,shipping_cents=0)
        wrong=offer(shop="Other item",gtin="",price_cents=500,shipping_cents=0)
        body=s.public_product_page(row,[row,other,foreign,wrong]).decode()
        self.assertIn("Preis und Versand im Überblick",body);self.assertIn("12,00 €",body);self.assertIn("Second seller",body);self.assertIn("Gesamtbetrag unbekannt",body)
        self.assertNotIn("Foreign seller",body);self.assertNotIn("Other item",body)
        single=s.verified_offer_costs(dict(row,shipping_cents=None),[foreign,wrong]);self.assertIn("Nicht berechenbar",single);self.assertIn("kein zweiter",single)

class StartupPartnerTests(unittest.TestCase):
    def setUp(self):
        self.oldrows=s._sync_rows["awin"]
        self.oldstate=s._sync_state["awin"]
        self.oldready=s._first_sync_complete.is_set()
        s._sync_rows["awin"]=[]
        s._sync_state["awin"]={"state":"not_configured"}
        s._first_sync_complete.clear()
    def tearDown(self):
        s._sync_rows["awin"]=self.oldrows
        s._sync_state["awin"]=self.oldstate
        if self.oldready: s._first_sync_complete.set()
        else: s._first_sync_complete.clear()
    def config(self, **overrides):
        return env(AC_STUDY_MODE="yes",AC_AWIN_ENABLED="yes",AC_AWIN_MERCHANT_ID="auto",
                   AC_AWIN_FEED_URL="https://productdata.awin.com/fixture",
                   AC_PREVIEW_LEGAL_APPROVED="yes",AC_PREVIEW_IMPRINT_TEXT="fixture",
                   AC_PREVIEW_PRIVACY_TEXT="fixture",AC_AFFILIATE_PILOT_APPROVED="yes",
                   AC_AFFILIATE_PAYOUT_PENDING_ACCEPTED="yes",
                   AC_AFFILIATE_PRIVACY_APPROVED="yes",AC_AFFILIATE_PRIVACY_TEXT="fixture",
                   **overrides)
    def member(self, **overrides):
        data=dict(merchant_id="122456",_member=True,offer_id="122456:123",shop="ROCKBROS",title="Glove",url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p=123")
        data.update(overrides)
        return offer(**data)
    def test_home_pilot_pruning_matches_full_catalogue_and_getgoods_hold(self):
        def member(i,**extra):
            m=extra.get("merchant_id","122456")
            data=dict(gtin="",offer_id=m+":"+str(i),title="Rennrad Lenkertasche "+str(i),
                      url="https://www.awin1.com/pclick.php?a=3184717&m="+m+"&p="+str(i))
            data.update(extra)
            return self.member(**data)
        valid=member(8001)
        held=member(8002,merchant_id="17430",market="AT",shop="getgoods DE")
        rows=[valid,dict(valid),held,member(8003,_member=False),
              member(8004,market="FR"),member(8005,market="US",currency="USD"),
              member(8006,checked_at=(datetime.now(timezone.utc)-timedelta(hours=25)).isoformat()),
              member(8007,url="https://invalid.example/"),member(8008,price_cents=0),
              member(8009,market=["DE"]),member(8010,gtin="8581702384916")]
        with patch.dict(os.environ,self.config(),clear=True),patch.object(s,"_GETGOODS_ACCESS_HOLD",True):
            s._sync_rows["awin"]=rows;s._first_sync_complete.set()
            full=s.approved_offers();all_currencies=s.approved_offers(scope="all")
            fast=s.approved_offers(pilot_home=True)
            expected=s.eligible_catalog_offers(all_currencies)
            self.assertEqual(fast[:1],full[:1])
            self.assertEqual(s.eligible_catalog_offers(fast),expected)
            self.assertEqual(s.eligible_department_counts(fast),s.eligible_department_counts(all_currencies))
            self.assertEqual(len(expected),1)
            self.assertFalse(any(o["merchant_id"]=="17430" for o in fast))
            with patch.dict(os.environ,{"AC_AFFILIATE_PILOT_APPROVED":""}):
                self.assertEqual(s.approved_offers(pilot_home=True),s.approved_offers())
                self.assertFalse(s.eligible_catalog_offers(s.approved_offers(pilot_home=True)))

    def test_home_pilot_above_display_bound_retains_first_n_and_all_counts(self):
        # The production bound is 10,000; a reduced bound keeps CI inexpensive
        # while exercising exactly the same branch and pre-filter slice.
        rows=[self.member(merchant_id="17430",market="AT",shop="getgoods DE",
                    gtin="",offer_id="17430:"+str(i),price_cents=100+i,
                    url="https://www.awin1.com/pclick.php?a=3184717&m=17430&p="+str(i))
              for i in range(1,6)]
        rows.append(self.member(gtin="",offer_id="122456:999",price_cents=2000,
                    url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p=999"))
        with patch.dict(os.environ,self.config(),clear=True),patch.object(s,"PUBLIC_CATALOG_LIMIT",5),patch.object(s,"_GETGOODS_ACCESS_HOLD",True):
            s._sync_rows["awin"]=rows;s._first_sync_complete.set()
            full=s.approved_offers()
            fast=s.approved_offers(pilot_home=True)
            self.assertEqual(fast,full)
            self.assertFalse(s.eligible_catalog_offers(fast[:5]))
            self.assertEqual(len(s.eligible_catalog_offers(fast)),1)
            home=s.study_catalog_landing().decode()
            self.assertIn('0 Produkte',home)
            self.assertIn('1 Angebote',home)

    def test_getgoods_wera_exact_missing_archive_http_all_locales(self):
        import http.client,threading,re
        from html import escape
        from urllib.parse import urlencode
        unchanged=self.member(gtin="8581708543577",title="ROCKBROS AS-160",price_cents=3399)
        known="/product/20e4924317a234049dd92f79"
        unknown="/product/"+"f"*24
        # Prior feed row had a conflicting supplier GTIN: deliberately excluded.
        held_unverified="/product/ca2b843823dc53e1e8873b0f"
        self.assertEqual(len(s._GETGOODS_WERA_ARCHIVE),20)
        self.assertEqual(s._GETGOODS_WERA_ARCHIVE[known],("4013288173010","05003760001"))
        self.assertNotIn(held_unverified,s._GETGOODS_WERA_ARCHIVE)
        with patch.dict(os.environ,self.config(),clear=True),patch.object(s,"_GETGOODS_ACCESS_HOLD",True),patch.object(s,"_product_index",None),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            s._sync_rows["awin"]=[unchanged]
            s._sync_state["awin"]={"state":"ok"}
            s._first_sync_complete.set()
            t=threading.Thread(target=httpd.serve_forever,daemon=True);t.start()
            client=http.client.HTTPConnection(*httpd.server_address,timeout=10)
            def get(path):
                client.request("GET",path);r=client.getresponse();return r.status,r.getheader("X-Robots-Tag"),r.read().decode()
            try:
                for path,(gtin,part) in s._GETGOODS_WERA_ARCHIVE.items():
                    title=s.europe.CARD_LABEL_FAMILIES["wera-at-verified20-"+part][0]
                    self.assertEqual(s.product_path(dict(market="AT",gtin=gtin,shop="getgoods DE",currency="EUR")),path)
                    for lang in s.europe.LANGS:
                        code,robots,body=get(path+"?lang="+lang+"&delivery=AT")
                        self.assertEqual(code,200,(path,lang))
                        self.assertEqual(robots,"index, follow, max-image-preview:large")
                        self.assertIn('<html lang="'+lang+'" dir="'+("rtl" if lang=="ar" else "ltr")+'"',body)
                        self.assertIn('rel="canonical" href="'+s.PUBLIC_URL.rstrip("/")+path+'"',body)
                        self.assertIn(s._GETGOODS_WERA_ARCHIVE_NOTICE[lang],body)
                        self.assertNotIn('id="affiliate-offer-link"',body)
                        self.assertNotIn("awin1.com",body);self.assertNotIn("<img",body)
                        self.assertNotIn('class="price"',body);self.assertNotIn('class="buy"',body)
                        schema=json.loads(re.findall(r'<script type="application/ld\+json">(.*?)</script>',body)[0])
                        self.assertEqual(schema["gtin"],gtin);self.assertEqual(schema["mpn"],part)
                        self.assertEqual(schema["name"],s.europe.localized_product_title(title,lang))
                        self.assertIn("<h1>"+escape(schema["name"],quote=True)+"</h1>",body)
                        self.assertEqual(schema["url"],s.PUBLIC_URL.rstrip("/")+path)
                        self.assertNotIn("offers",schema);self.assertNotIn("price",schema);self.assertNotIn("availability",schema)
                for path in (unknown,held_unverified):
                    self.assertEqual(get(path+"?lang=ar")[0],404)
                for path in ("/produkte?buy=1","/produkte?buy=0","/sitemap-urls.xml","/sitemap.xml"):
                    status,_,body=get(path)
                    self.assertEqual(status,200)
                    for archive_path in s._GETGOODS_WERA_ARCHIVE:self.assertNotIn(archive_path,body)
                self.assertIn('id="affiliate-offer-link"',get(s.product_path(unchanged)+"?lang=ar")[2])
                # Current verified source row takes priority and stays held.
                gtin,part=s._GETGOODS_WERA_ARCHIVE[known]
                current=self.member(gtin=gtin,merchant_id="17430",market="AT",shop="getgoods DE",title=s.europe.CARD_LABEL_FAMILIES["wera-at-verified20-"+part][0],
                    offer_id="17430:123456",url="https://www.awin1.com/pclick.php?a=3184717&m=17430&p=123456",price_cents=2999,brand="Wera")
                with patch.dict(s._sync_rows,{"awin":[unchanged,current]}):
                    code,_,body=get(known+"?lang=ar&delivery=AT")
                    self.assertEqual(code,200)
                    self.assertIn(s._GETGOODS_ACCESS_NOTICE["ar"],body)
                    self.assertNotIn(s._GETGOODS_WERA_ARCHIVE_NOTICE["ar"],body)
                    self.assertNotIn('id="affiliate-offer-link"',body)
                # Successful empty generation can still serve exact archive,
                # while a real cold/error or approval revocation fails closed.
                with patch.dict(s._sync_rows,{"awin":[]}):
                    self.assertEqual(get(known+"?lang=ar")[0],200)
                with patch.dict(s._sync_state,{"awin":{"state":"error"}}):
                    self.assertEqual(get(known+"?lang=ar")[0],503)
                with patch.object(s,"catalog_pending",return_value=True):
                    self.assertEqual(get(known+"?lang=ar")[0],503)
                with patch.dict(os.environ,{"AC_CATALOG_APPROVED":""}):
                    self.assertEqual(get(known+"?lang=ar")[0],503)
            finally:
                client.close();httpd.shutdown();t.join()

    def test_department_groups_are_exact_unique_eligible_and_filterable(self):
        import re
        def member(i,title,category="sports",**extra):
            return self.member(gtin="",offer_id="122456:"+str(i),title=title,category=category,
                url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(i),**extra)
        bags=[member(1000+i,"Rennrad Lenkertasche Modell "+str(i)) for i in range(52)]
        rows=bags+[member(2000,"Fahrradhelm Visier"),member(2001,"Fahrradhandschuhe für Rennrad"),
              member(2002,"MINI Fahrradpumpe"),member(2003,"GPS Fahrradcomputer-Halterung"),
              member(2004,"Rennrad Fahrradpedale"),member(2005,"Darwin Kinderfahrrad"),
              member(2006,"Yoga Matte"),member(2007,"Bohrmaschine",category="tools"),
              dict(bags[0]),member(3000,"Rennrad Lenkertasche Vorschau",_member=False)]
        with patch.dict(os.environ,self.config(),clear=True):
            s._sync_rows["awin"]=rows
            s._sync_state["awin"]={"state":"ready"};s._first_sync_complete.set()
            offers=s.approved_offers(scope="all")
            self.assertEqual(len(s.eligible_catalog_offers(offers)),60)
            for home in (s.public_landing().decode(),s.study_catalog_landing().decode()):
                section=home.split('<section id="kategorien"',1)[1].split('</section>',1)[0]
                cards=re.findall(r'data-group="([^"]+)".*?<small>([0-9]+) Angebote</small>',section)
                self.assertEqual(dict(cards),{"sport-bags":"52","sport-protection":"1","sport-clothing":"1","sport-tools":"1","sport-tech":"1","sport-parts":"1","sport-bikes":"1","sport-other":"1","tools":"1"})
                self.assertNotIn("<img",section)
                self.assertEqual(section.count('class="department-photo"'),8)
                self.assertEqual(section.count('class="department-icon"'),1)
                self.assertEqual(section.count('KI-Illustrationen · keine konkreten Produktabbildungen'),1)
                self.assertLess(home.index('id="products-title"'),home.index('id="kategorien"'))
                self.assertLess(home.index('id="kategorien"'),home.index('id="product-grid"'))
                self.assertIn('background-size:400% 200%',home)
                self.assertIn('aspect-ratio:85/96',home)
                for key,(position,description) in s.CATEGORY_PHOTO_CROPS.items():
                    card=section.split('data-group="'+key+'"',1)[1].split('</a>',1)[0]
                    self.assertIn('class="department-photo"',card)
                    self.assertIn('background-position:'+position,card)
                    self.assertIn('aria-label="KI-Illustration: '+description+'"',card)
                    self.assertNotIn('class="department-icon"',card)
                self.assertIn('/produkte?buy=1&amp;group=sport-bags',section)
                self.assertIn('/produkte?buy=1">Alle ansehen',section)
                nav=home.split('<nav class="department-nav"',1)[1].split('</nav>',1)[0]
                self.assertIn('href="/produkte?buy=1">Alle Produkte',nav)
                for group,count in cards:
                    self.assertIn('href="/produkte?buy=1&amp;group='+group+'"',nav)
                self.assertNotIn('data-department="sports"',nav)
            for group,count in cards:
                page=s.international_catalog_page({"buy":["1"],"group":[group]},full=True).decode()
                self.assertIn('<p id="international-results">'+count+' Treffer',page)
                self.assertIn('name="group" value="'+group+'"',page)
                self.assertNotIn("Vorschau ansehen",page)
            page=s.international_catalog_page({"buy":["1"],"group":["sport-bags"]},full=True).decode()
            self.assertIn("52 Treffer · Seite 1 von 2",page)
            self.assertEqual(page.count('class="product"'),48)
            self.assertIn("group=sport-bags&amp;buy=1&amp;page=2",page)
            self.assertNotIn("Rennrad Fahrradpedale",page)
            second=s.international_catalog_page({"buy":["1"],"group":["sport-bags"],"page":["2"]},full=True).decode()
            self.assertIn("52 Treffer · Seite 2 von 2",second)
            self.assertEqual(second.count('class="product"'),4)
            self.assertNotIn("?page=2",second.split("</head>",1)[0])
            query=s.international_catalog_page({"buy":["1"],"group":["sport-bags"],"q":["Modell 51"]},full=True).decode()
            self.assertIn("1 Treffer · Seite 1 von 1",query)
            self.assertIn("Rennrad Lenkertasche Modell 51",query)
            self.assertNotIn("Rennrad Lenkertasche Vorschau",query)
            invalid=s.international_catalog_page({"buy":["1"],"group":["<script>"]},full=True).decode()
            self.assertNotIn('name="group"',invalid)
            self.assertEqual(s.catalog_group(member(9999,"Rennrad Lenker Griff")),"sport-parts")
            self.assertEqual(s.catalog_group(member(9998,"Rennrad Trikot")),"sport-clothing")
    def test_department_nonpilot_keeps_preview_anchors_and_counts(self):
        row=self.member(title="Fahrradlicht",category="sports")
        with patch.dict(os.environ,{},clear=True),patch.object(s,"approved_offers",return_value=[row]):
            home=s.public_landing().decode()
            section=home.split('<section id="kategorien"',1)[1].split('</section>',1)[0]
            self.assertIn('href="#produkte" data-department="sports"',section)
            self.assertNotIn('buy=1',section)
            self.assertIn("Sport &amp; Freizeit",section)
            self.assertIn("1 Produkte",section)
            self.assertNotIn("<img",section)
    def test_only_validated_startup_member_is_purchasable(self):
        cached=dict(self.member(),_member=False)
        stale=self.member(checked_at=(datetime.now(timezone.utc)-timedelta(hours=25)).isoformat(),offer_id="122456:99")
        unknown=self.member(merchant_id="999",url="https://www.awin1.com/pclick.php?a=3184717&m=999&p=123")
        fresh=self.member()
        nonmember=self.member(_member=False,shop="Other seller")
        old=offer(shop="Other legitimate preview",_member=False,merchant_id="131974")
        with patch.dict(os.environ,self.config(),clear=True):
            s._sync_rows["awin"]=[cached,old]
            s._sync_state["awin"]={"state":"cached"}
            self.assertEqual(s.publish_startup_partner_rows([stale,unknown,nonmember,fresh]),1)
            self.assertEqual(s._sync_state["awin"]["state"],"warming")
            self.assertFalse(s.catalog_pending())
            self.assertEqual(len(s._sync_rows["awin"]),2)
            self.assertTrue(s._sync_rows["awin"][0]["_member"])
            self.assertFalse(s._sync_rows["awin"][1]["_member"])
            page=s.international_catalog_page({"buy":["1"]},full=True).decode()
            self.assertIn("1 Treffer",page);self.assertIn("Jetzt kaufen",page);self.assertIn("Werbung · Kauf beim Händler",page)
            self.assertNotIn("Other legitimate preview",page)
            self.assertEqual(s.lookup_product(s.product_path(fresh))[1]["_member"],True)
            s._first_sync_complete.set()
            self.assertEqual(s.publish_startup_partner_rows([fresh]),0)
    def test_all_catalogue_labels_purchase_state_and_prioritizes_eligible(self):
        preview=self.member(_member=False,title="A Preview Glove",offer_id="122456:124")
        buy=self.member(title="Z Partner Glove")
        with patch.dict(os.environ,self.config(),clear=True):
            s._sync_rows["awin"]=[preview,buy]
            s._sync_state["awin"]={"state":"ready"}
            page=s.international_catalog_page({"q":["Glove"],"buy":["0"]},full=True).decode()
            self.assertIn("1 Angebote mit Kaufvermittlung",page)
            self.assertIn("2 Treffern",page)
            self.assertIn("Produktvorschau · kein Kauflink verfügbar",page)
            self.assertLess(page.index("Z Partner Glove"),page.index("A Preview Glove"))
            self.assertIn('/produkte?q=Glove&amp;buy=1',page)
            default=s.international_catalog_page({"q":["Glove"]},full=True).decode()
            self.assertIn("Jetzt kaufen",default)
            self.assertNotIn("A Preview Glove",default)
            self.assertIn('buy=0',default)
            home=s.public_catalog([preview,buy])
            self.assertIn("Z Partner Glove",home)
            self.assertNotIn("A Preview Glove",home)
            self.assertIn('/produkte?buy=0',home)
            landing=s.public_landing().decode()
            self.assertIn('href="/produkte?buy=1">Kaufbare Angebote ansehen',landing)
            self.assertIn('id="mast-global-search" class="mast-search" method="get" action="/produkte"',landing)
            self.assertIn('name="buy" value="1"',landing)
            self.assertNotIn("A Preview Glove",landing)
            actual=s.study_catalog_landing().decode()
            hero=actual.split('<section class="hero-market">',1)[1].split('</section>',1)[0]
            self.assertIn('src="/ratgeber/hero-shopping.webp"',hero)
            self.assertIn("keine Produktdarstellung",hero)
            self.assertNotIn("<figcaption",hero)
            self.assertNotIn('class="hero-tile"',hero)

            self.assertIn('href="/produkte?buy=1">Kaufbare Angebote ansehen',actual)
            self.assertIn('id="mast-global-search" class="mast-search" method="get" action="/produkte"',actual)
            self.assertIn('name="q"',actual)
            self.assertIn('name="buy" value="1"',actual)
            self.assertIn("Werbung · Bei einem qualifizierten Kauf",actual)
            self.assertNotIn("A Preview Glove",actual)
            self.assertLess(actual.index('id="produkte"'),actual.index('id="vergleich"'))
            only=s.international_catalog_page({"q":["Glove"],"buy":["1"]},full=True).decode()
            self.assertIn("Jetzt kaufen",only);self.assertIn("Werbung · Kauf beim Händler",only)
            self.assertNotIn("A Preview Glove",only)
            detail=s.public_product_page(preview,[preview,buy]).decode()
            self.assertIn("Aktuell kaufbare Partnerangebote ansehen",detail)
            self.assertNotIn('id="affiliate-offer-link"',detail)

    def test_empty_partner_page_indicates_verification_not_zero(self):
        with patch.dict(os.environ,self.config(),clear=True):
            s._sync_rows["awin"]=[dict(self.member(),_member=False)]
            s._sync_state["awin"]={"state":"cached"}
            page=s.international_catalog_page({"buy":["1"]},pending=False,full=True).decode()
            self.assertIn("Partnerangebote werden geprüft",page)
            self.assertIn("Verfügbarkeit wird aktualisiert",page)
            self.assertIn('http-equiv="refresh"',page)
            self.assertNotIn("Keine passenden aktuellen Angebote",page)
            self.assertNotIn(">Jetzt kaufen</a>",page)
            s._first_sync_complete.set()
            page=s.international_catalog_page({"buy":["1"]},full=True).decode()
            self.assertIn("0 Treffer",page)
            self.assertNotIn("Partnerangebote werden geprüft",page)
    def test_partner_copy_keeps_consent_and_disclosure(self):
        from html import unescape
        from urllib.parse import parse_qs
        import re
        row=self.member(shop="ROCKBROS & Partner")
        with patch.dict(os.environ,self.config(),clear=True):
            page=s.awin_consent.decorate(s.public_product_page(row,[row]),"de").decode()
            self.assertIn("Werbung · Partnerangebot",page)
            self.assertIn("Bestelle bei ROCKBROS &amp; Partner.",page)
            self.assertIn("Provision erhalten",page)
            self.assertIn("Kauf, Zahlung, Versand und Rückgabe erfolgen direkt dort.",page)
            self.assertIn("Die Angebote sind auch ohne Tracking erreichbar.",page)
            self.assertIn("Awin-Tracking erlauben",page)
            self.assertIn("Tracking-Cookies",page)
            self.assertIn('href="/datenschutz"',page)
            self.assertIn("Awin-Datenschutz",page)
            links=re.findall(r'<a class="buy" href="([^"]+)" rel="sponsored nofollow noopener noreferrer" target="_blank" data-opt-in-url="([^"]+)" id="affiliate-offer-link" data-ac-awin-offer="" data-opt-out-url="[^"]+">([^<]+)</a>',page)
            self.assertEqual(len(links),1)
            self.assertEqual(page.count('<a class="buy"'),1)
            for href,choice in zip(links[0][:2],("0","1")):
                actual=urlsplit(unescape(href))
                expected=urlsplit(row["url"])
                self.assertEqual((actual.scheme,actual.netloc,actual.path),(expected.scheme,expected.netloc,expected.path))
                q=parse_qs(actual.query)
                self.assertEqual(q.pop("cons"),[choice])
                self.assertEqual(q,parse_qs(expected.query))
            self.assertEqual(links[0][2],"Zum Angebot →")
            self.assertNotIn('id="affiliate-consent"',page)
            self.assertNotIn('id="affiliate-opt-in"',page)
            self.assertEqual(page.count('id="ac-awin-panel"'),1)
            self.assertIn('aria-labelledby="ac-awin-title" hidden',page)
            self.assertIn('id="ac-awin-accept"',page)
            self.assertIn('id="ac-awin-decline"',page)
            self.assertIn('id="ac-awin-settings"',page)
            self.assertIn("Uhr (deutsche Zeit)",page)
            self.assertNotIn("Datenstand:",page)
            blocked=s.public_product_page(dict(row,_member=False),[row]).decode()
            self.assertNotIn('class="affiliate-actions"',blocked)
            self.assertIn("Ein Partnerlink zum Kauf ist noch nicht verfügbar.",blocked)
    def test_sitewide_privacy_notice_preserves_other_legal_text(self):
        text="Fixture Awin responsibility. "+s.awin_consent.OLD_NOTICE+" Art. 6 DSGVO and merchant terms."
        out=s.awin_consent.update_privacy_notice(text)
        self.assertIn("Fixture Awin responsibility.",out)
        self.assertIn("Art. 6 DSGVO and merchant terms.",out)
        self.assertNotIn("Die Wahl gilt für den jeweiligen Weiterleitungsvorgang.",out)
        self.assertIn("ac-awin-preference-v1",out)
        self.assertIn("bis zu 30 Tage",out)
        self.assertIn("jederzeit für künftige Weiterleitungen ändern oder widerrufen",out)
        self.assertEqual(s.awin_consent.update_privacy_notice(out),out)

    def test_sitewide_awin_consent_localized_and_idempotent(self):
        self.assertEqual(set(s.awin_consent.COPY),set(s.europe.LANGS))
        for lang,copy in s.awin_consent.COPY.items():
            original=('<html lang="'+lang+'"><head></head><body><p>original</p></body></html>').encode()
            body=s.awin_consent.decorate(original,lang)
            text=body.decode()
            self.assertIn('id="ac-awin-panel" class="ac-awin-panel" lang="'+lang+'" dir="'+("rtl" if lang=="ar" else "ltr")+'"',text)
            self.assertIn(copy[3],text);self.assertIn(copy[4],text);self.assertIn(copy[5],text)
            self.assertIn('aria-labelledby="ac-awin-title" hidden',text)
            self.assertEqual(s.awin_consent.decorate(body,lang),body)
            self.assertNotIn('https://www.awin1.com',text)
            self.assertIn('<p>original</p>',text)
    @patch.object(s, "_GETGOODS_ACCESS_HOLD", False)  # healthy merchant fixture; production hold covered independently
    def test_shipping_summary_uses_only_verified_shipping_data(self):
        row=self.member(merchant_id="17430",market="AT",shop="getgoods DE",shipping_cents=499,shipping_country="AT",delivery_time="3–4 Werktage",stock_status="in_stock",url="https://www.awin1.com/pclick.php?a=3184717&m=17430&p=123")
        with patch.dict(os.environ,self.config(),clear=True):
            page=s.public_product_page(row,[row]).decode()
            self.assertLess(page.index('class="shipping-summary"'),page.index('class="affiliate-choice"'))
            self.assertEqual(page.count('Preis und Versand im Überblick'),1)
            self.assertIn("4,99 €",page)
            self.assertIn("14,99 €",page)
            self.assertIn("Österreich",page)
            self.assertIn("3–4 Werktage",page)
            self.assertIn("Auf Lager (laut Händlerdaten)",page)
            self.assertIn("Nicht produktbezogen bestätigt",page)
            self.assertIn("Beim Händler wählen",page)
        unknown=s.shipping_summary(offer(shipping_cents=None))
        self.assertIn("Nicht berechenbar",unknown)
        self.assertIn("Noch nicht angegeben",unknown)
        self.assertNotIn("kostenfrei",unknown)
        zero=s.shipping_summary(offer(shipping_cents=0,shipping_country="DE"))
        self.assertIn("0,00 €",zero)
        self.assertIn("10,00 €",zero)
        rock=self.member(gtin="17841898469599",shipping_cents=None,price_cents=990)
        with patch.object(s,"datetime",wraps=datetime) as dt:
            dt.now.return_value=datetime(2026,12,24,10,tzinfo=timezone.utc)
            policy=s.shipping_summary(rock)
            self.assertIn("4,99 €",policy)
            self.assertIn("14,89 €",policy)
            self.assertIn("Gesamtpreis geschätzt",policy)
            self.assertIn("Rechenbeispiel",policy)
            self.assertIn("Sperrgut",policy)
            self.assertIn("14,89 €",s.shipping_summary(dict(rock,gtin=G)))
            self.assertIn("Versand wieder ab 28.12.",policy)
            dt.now.return_value=datetime(2027,1,2,tzinfo=timezone.utc)
            expired=s.shipping_summary(rock)
            self.assertNotIn("4,99 €",expired)
            self.assertNotIn("14,89 €",expired)
            self.assertIn("Versandbedingungen von ROCKBROS",expired)
    def test_shipping_quote_on_catalog_and_product_detail(self):
        rock=self.member(title="ROCKBROS Tasche",shipping_cents=None,price_cents=3699,checked_at="2026-12-24T12:00:00+00:00")
        with patch.object(s,"datetime",wraps=datetime) as dt:
            dt.now.return_value=datetime(2026,12,24,12,tzinfo=timezone.utc)
            q=s.shipping_quote(rock)
            self.assertEqual(q["mode"],"standard");self.assertEqual(q["shipping"],"4,99 €")
            self.assertEqual(q["total"],"41,98 €");self.assertTrue(q["holiday"])
            self.assertEqual(s.shipping_quote(dict(rock,price_cents=5900))["total"],"59,00 €")
            self.assertEqual(s.shipping_quote(dict(rock,price_cents=5899))["total"],"63,98 €")
            self.assertEqual(s.shipping_quote(dict(rock,title="ROCKBROS Komplettrad"))["mode"],"unknown")
            self.assertEqual(s.shipping_quote(dict(rock,_member=False))["mode"],"unknown")
            self.assertEqual(s.shipping_quote(dict(rock,shipping_country="AT"))["mode"],"unknown")
            known=s.shipping_quote(dict(rock,shipping_cents=250,shipping_country="DE"))
            self.assertEqual(known["mode"],"feed");self.assertEqual(known["total"],"Ab 39,49 €")
            with patch.dict(os.environ,self.config(),clear=True):
                s._sync_rows["awin"]=[rock];s._sync_state["awin"]={"state":"ready"}
                listing=s.international_catalog_page({"buy":["1"]},full=True).decode()
                self.assertIn("Versand (Standard, DE): <strong><bdi>4,99 €",listing)
                self.assertIn("Gesamtpreis geschätzt (1 Stück): <bdi>41,98 €",listing)
                self.assertLess(listing.index("41,98 €"),listing.index(">Jetzt kaufen</a>"))
                detail=s.public_product_page(rock,[rock]).decode()
                self.assertIn("41,98 €",detail)
                self.assertIn("Zum Angebot →",detail)
            dt.now.return_value=datetime(2026,12,29,12,tzinfo=timezone.utc)
            self.assertFalse(s.shipping_quote(rock)["holiday"])
            dt.now.return_value=datetime(2027,1,2,12,tzinfo=timezone.utc)
            self.assertEqual(s.shipping_quote(rock)["mode"],"unknown")
    def test_shipping_card_marks_feed_destination_and_unknown(self):
        at=self.member(merchant_id="17430",market="AT",shipping_country="AT",shipping_cents=499,price_cents=1000)
        html=s.shipping_card_html(at)
        self.assertIn("Österreich",html);self.assertIn("14,99 €",html)
        unknown=s.shipping_card_html(offer(shipping_cents=None))
        self.assertIn("Nicht berechenbar",unknown);self.assertNotIn("0,00 €",unknown)

    def test_enhanced_shipping_service_and_country_not_guessed(self):
        import io,rockbros_enhanced as re_feed
        now=datetime.now(timezone.utc)
        data={"meta":{"advertiser_id":"122456"},"product_basic":{"id":"fixture","title":"Fahrrad Handschuhe","link":"https://rockbrosbike.de/products/fixture","condition":"new","availability":"in_stock","price":"10.00 EUR","image_link":"https://rockbrosbike.de/image.png","gtin":G,"aw_deep_link":"https://www.awin1.com/pclick.php?a=3184717&m=122456&p=123","shipping":[{"country":"AT","price":"0.00 EUR","service":"Wrong market"},{"country":"DE","price":"4.99 EUR","service":"Paket"},{"country":"DE","price":"9.00 EUR","service":"Express"}]}}
        rows,_=re_feed.parse_stream(io.BytesIO((json.dumps(data)+"\n").encode()),now=now,directory_updated=now,helpers=s)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["shipping_cents"],499)
        self.assertEqual(rows[0]["shipping_country"],"DE")
        self.assertEqual(rows[0]["shipping_method"],"Paket")
        self.assertEqual(rows[0]["stock_status"],"in_stock")
    def test_enhanced_shipping_evidence_rejects_regional_or_currency_inference(self):
        import io,rockbros_enhanced as re_feed
        now=datetime.now(timezone.utc)
        fixture={"meta":{"advertiser_id":"122456"},"product_basic":{"id":"fixture","title":"Fahrrad Handschuhe","link":"https://rockbrosbike.de/products/fixture","condition":"new","availability":"in_stock","price":"10.00 EUR","image_link":"https://rockbrosbike.de/image.png","gtin":G,"aw_deep_link":"https://www.awin1.com/pclick.php?a=3184717&m=122456&p=123"}}
        cases=[
            (None,("",None,""),"shipping_missing"),
            ("DE:4.99 EUR",("",None,""),"invalid_shape"),
            ([{"country":"DE","price":"0.00 EUR","region":"BE"}],("",None,""),"restricted_area"),
            ([{"country":"DE","price":"0.00 EUR","postal_code":"44627"}],("",None,""),"restricted_area"),
            ([{"country":"DE","price":"0.00 EUR","location_id":0}],("",None,""),"restricted_area"),
            ([{"country":"DE","price":"0.00 EUR","location_group_name":"group"}],("",None,""),"restricted_area"),
            ([{"price":"0.00 EUR","service":"SECRET_SAMPLE"}],("",None,""),"invalid_country"),
            ([{"country":"DE","price":"0.00 GBP"}],("",None,""),"unpriced_or_wrong_currency"),
            ([{"country":"AT","service":"Paket"}],("",None,""),"unpriced_or_wrong_currency"),
            ([{"country":"US","price":"0.00 EUR"}],("",None,""),"unknown_country_scope"),
            ({"country":"AT","price":"4.99 EUR","service":"Paket"},("AT",499,"Paket"),"selected_at"),
            ({"country":"DE","price":"0.00 EUR","service":"Paket"},("DE",0,"Paket"),"selected_de"),
            ([{"country":"DE","price":"0.00 EUR","postal_code":"44627"},{"country":"DE","price":"9.00 EUR","service":"Standard"}],("DE",900,"Standard"),"restricted_area"),
            ([{"country":"DE","price":"0.00 EUR","region":"BE"},{"country":"AT","price":"15.00 EUR","service":"Paket"}],("AT",1500,"Paket"),"selected_at"),
            ([{"country":"DE","price":"4.99 EUR","service":"A"},{"country":"DE","price":"4.99 EUR","service":"B"}],("DE",499,""),"selected_de"),
            ([{"country":"DE","price":"4.99 EUR","service":"A"},{"country":"AT","price":"15.00 EUR","service":"B"}],("DE",499,"A"),"both_supported_countries"),
            ([{"country":"DE","price":"1000001.00 EUR"},{"country":"AT","price":"0.00 EUR"}],("",100000100,""),"out_of_range_cost"),
        ]
        for payload,expected,diagnostic in cases:
            with self.subTest(diagnostic=diagnostic,payload=payload):
                data=dict(fixture,product_basic=dict(fixture["product_basic"],shipping=payload))
                rows,stats=re_feed.parse_stream(io.BytesIO((json.dumps(data)+"\n").encode()),now=now,directory_updated=now,helpers=s)
                self.assertEqual(stats["accepted"],1)
                self.assertEqual(len(rows),1)
                self.assertEqual((rows[0]["shipping_country"],rows[0]["shipping_cents"],rows[0]["shipping_method"]),expected)
                self.assertEqual(stats["shipping_evidence_rows"][diagnostic],1)
                self.assertEqual(stats["shipping_evidence_rows"]["accepted_rows"],1)
                self.assertEqual(sum(stats["shipping_evidence_rows"][k] for k in ("selected_de","selected_at","no_verified_destination")),1)
                self.assertEqual(set(stats["shipping_evidence_rows"]),set(re_feed.SHIPPING_COUNTER_KEYS))
                self.assertNotIn("SECRET_SAMPLE",str(stats))
                self.assertNotIn("fixture",str(stats))
                with patch.dict(os.environ,self.config(),clear=True),patch.dict(s._sync_rows,{"awin":rows}):
                    approved=s.approved_offers(scope="all")
                    self.assertEqual(len(approved),0 if expected[1] is not None and expected[1]>100000000 else 1)
                    if approved:
                        self.assertTrue(s.affiliate_purchase_allowed(approved[0]))
                        self.assertEqual(s.verified_delivery_country(approved[0]),expected[0] or None)

    def test_startup_never_promotes_without_legal_gate(self):
        cfg=self.config();cfg.pop("AC_AFFILIATE_PRIVACY_APPROVED")
        with patch.dict(os.environ,cfg,clear=True):
            self.assertEqual(s.publish_startup_partner_rows([self.member()]),0)
            self.assertEqual(s._sync_rows["awin"],[])


class LocalizedShoppingCardTests(unittest.TestCase):
    def test_all_reviewed_live_title_variants_and_original_fallback(self):
        import europe
        self.assertGreaterEqual(len(europe.TITLE_MATCHES),63)
        original_twelve = [
          "ROCKBROS Fahrradtaschen-Halter",
          "ROCKBROS kurzsichtige Fassungen - 0089JS-Modell",
          "ROCKBROS kurzsichtige Fassungen - SP65JJ-Modell",
          "Kettenstrebenschutz 2er Set, Universal Chain Guard Rahmen Schutzhülle",
          "ROCKBROS Ersatzkrempe Krempe für Kinderhelm BMX MTB Downhill",
          "ROCKBROS Fahrradklingel Elektronisch Glocke IPX4 Wasserdicht - Rot",
          "ROCKBROS Sturmhaube Warm Fahrrad Gesichtsmaske Balaclava 54-62CM Unisex - Grau",
          "ROCKBROS Sturmhaube Warm Fahrrad Gesichtsmaske Balaclava 54-62CM Unisex - Schwarz",
          "ROCKBROS Sommer Fahrrad kappe UV-Schutz Fahrradmütze für Outdoor Sport - Regenbogen Schwarz",
          "ROCKBROS Sommer Fahrrad kappe UV-Schutz Fahrradmütze für Outdoor Sport - Schwarz",
          "ROCKBROS Fahrrad Kappe UV-Schutz Sport Hut für Damen Herren 54-61 cm - Blau Rosa",
          "ROCKBROS Fahrrad Kappe UV-Schutz Sport Hut für Damen Herren 54-61 cm - Schwarz"
        ]
        self.assertTrue(set(original_twelve).issubset(europe.TITLE_MATCHES))
        for original in europe.TITLE_MATCHES:
            self.assertEqual(europe.localized_product_title(original,"de"),original)
            for lang in europe.TITLE_LANGS:
                name=europe.localized_product_title(original,lang)
                self.assertNotEqual(name,original,(lang,original))
                if "ROCKBROS" in original:self.assertIn("ROCKBROS",name)
                for spec in ("0089JS","SP65JJ","IPX4","54–62","54–61"):
                    if spec.replace("–","-") in original:self.assertIn(spec,name,(lang,original))
                self.assertEqual(europe.localized_product_title(original+" NEW",lang),original+" NEW")
        self.assertEqual(europe.short_data_stamp("2026-12-24T17:43:23+00:00"),"2026-12-24 17:43 UTC")

    def test_shipping_modes_localized_and_amounts_not_changed(self):
        import europe
        fixture=StartupPartnerTests()
        with patch.object(s,"datetime",wraps=datetime) as dt:
            dt.now.return_value=datetime(2026,12,24,12,tzinfo=timezone.utc)
            cases=[
                (fixture.member(price_cents=999,shipping_cents=None), "standard","14,98 €"),
                (fixture.member(price_cents=999,shipping_cents=499,shipping_country="DE"),"feed","14,98 €"),
                (offer(shop="BESHAP (FR)",market="FR",currency="EUR",price_cents=1999,shipping_cents=None,title="Prestagie"),"beshap_policy","26,98 € / 28,98 €"),
                (offer(shop="Sinocare",market="ES",price_cents=1799,shipping_cents=0),"unscoped_feed",None),
                (offer(shipping_cents=None),"unknown",None)]
            for row,mode,total in cases:
                q=s.shipping_quote(row)
                self.assertEqual(q["mode"],mode,q)
                for lang in europe.LANGS:
                    card=europe.compact_shipping_html(q,lang)
                    t=europe.SHIP_CARD_I18N[lang]
                    self.assertIn('lang="'+lang+'"',card)
                    self.assertIn('data-quote-mode="'+mode+'"',card)
                    if total:self.assertIn(total,card)
                    if mode=="standard":
                        self.assertIn(t["estimate"],card);self.assertIn(t["holiday"],card)
                    elif mode=="unscoped_feed":self.assertIn(t["not_confirmed"],card)
                    elif mode=="unknown":self.assertIn(t["not_calculable"],card)
                    if lang!="de":
                        self.assertNotIn("Gesamtpreis",card);self.assertNotIn("Lieferland offen",card)
                    if mode in ("unscoped_feed","unknown"):self.assertNotIn("17,99 €",card)

class BeshapShippingTests(unittest.TestCase):
    def test_published_rates_and_preview_remain_separate(self):
        x=offer(shop="BESHAP (FR)", market="FR", currency="EUR", price_cents=1999,
                shipping_cents=None, title="Prestagie – Gaine Culotte Taille Haute", _member=False)
        with patch.object(s,"datetime",wraps=datetime) as dt:
            dt.now.return_value=datetime(2026,12,24,12,tzinfo=timezone.utc)
            self.assertEqual(s.shipping_quote(x)["total"],"26,98 € / 28,98 €")
            self.assertIn("2–3 / 1–2 Werktage",s.shipping_summary(x))
            self.assertIn("Versandbedingungen von BESHAP",s.shipping_summary(x))
            self.assertIn("26,98 € / 28,98 €",s.shipping_card_html(x))
            self.assertEqual(s.shipping_quote(dict(x,shop="Unrelated"))["mode"],"unknown")
            self.assertEqual(s.shipping_quote(dict(x,shipping_country="AT"))["mode"],"unknown")
            self.assertEqual(s.shipping_quote(dict(x,price_cents=10000))["mode"],"unknown")
            self.assertEqual(s.shipping_quote(dict(x,shipping_cents=250,shipping_country="DE"))["mode"],"feed")
            dt.now.return_value=datetime(2027,1,2,12,tzinfo=timezone.utc)
            self.assertEqual(s.shipping_quote(x)["mode"],"unknown")
        self.assertEqual(s.catalog_category(x["title"],x["shop"],"food"),"fashion")

class ShippingScopeTests(unittest.TestCase):
    def test_unknown_destination_zero_not_confirmed(self):
        for price in (0,499):
            row=offer(shop="Sinocare",market="ES",price_cents=1799,shipping_cents=price)
            q=s.shipping_quote(row)
            self.assertEqual(q["mode"],"unscoped_feed")
            self.assertEqual(q["total"],"Nicht bestätigt – Lieferland fehlt")
            self.assertIn("Lieferland offen",q["shipping"])
            self.assertIn("Nicht bestätigt",s.shipping_summary(row))
            self.assertIn("Nicht bestätigt",s.shipping_card_html(row))
            self.assertIsNone(s.scoped_shipping_cents(row))
        self.assertEqual(s.shipping_quote(offer(shipping_country="DE",shipping_cents=0))["total"],"10,00 €")
        self.assertEqual(s.shipping_quote(offer(shipping_country="AT",shipping_cents=499))["total"],"14,99 €")
        with patch.object(s,"datetime",wraps=datetime) as dt:
            dt.now.return_value=datetime(2026,12,24,12,tzinfo=timezone.utc)
            self.assertIn("Versandbedingungen",s.shipping_summary(offer(shop="Sinocare",market="ES",shipping_cents=0)))
    def test_comparison_different_and_unknown_country_never_ranked(self):
        a=offer(shop="A",shipping_country="DE",shipping_cents=0)
        b=offer(shop="B",shipping_country="AT",shipping_cents=0,price_cents=800)
        self.assertEqual(s.compare_offers([a,b])[0]["state"],"incomplete")
        self.assertEqual(s.compare_offers([a,dict(b,shipping_country="")])[0]["state"],"incomplete")
        self.assertEqual(s.compare_offers([a,dict(b,shipping_country="DE")])[0]["state"],"ranked")

if __name__=="__main__": unittest.main()

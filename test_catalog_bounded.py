import os
import unittest
from unittest.mock import patch
import server as s
from test_server import offer,env

class BoundedPreviewTests(unittest.TestCase):
    def test_locale_market_order_is_independent_of_verified_delivery(self):
        rows=[
            offer(title="German fixture",market="DE",shipping_country="DE",shipping_cents=499,_member=True),
            offer(title="Spain fixture",market="ES",shipping_country="",shipping_cents=499,_member=True),
            offer(title="Mexico fixture",market="MX",currency="MXN",shipping_country="",shipping_cents=None,_member=False),
        ]
        with patch.dict(os.environ,env(AC_STUDY_MODE="yes"),clear=True),patch.object(s,"approved_offers",return_value=rows),patch.object(s,"affiliate_purchase_allowed",return_value=False):
            es=s.international_catalog_page({"lang":["es"],"buy":["0"]},full=True).decode()
            self.assertIn('<html lang="es"',es)
            self.assertIn("MX · México",es)
            self.assertIn("ES · España",es)
            self.assertLess(es.index('value="ES"'),es.index('value="DE"'))
            self.assertLess(es.index('value="MX"'),es.index('value="DE"'))
            # Product order requires actual demand evidence, not seller country.
            self.assertLess(es.index('data-market="DE"'),es.index('data-market="ES"'))
            self.assertNotIn('data-delivery="ES"',es)
            de=s.international_catalog_page({"lang":["de"],"buy":["0"]},full=True).decode()
            self.assertLess(de.index('data-market="DE"'),de.index('data-market="ES"'))
            same=s.international_catalog_page({"lang":["es"],"delivery":["DE"],"buy":["0"]},full=True).decode()
            self.assertIn('<html lang="es"',same)
            self.assertIn('data-delivery="DE"',same)
            self.assertNotIn('data-market="ES"',same)
            unavailable=s.international_catalog_page({"lang":["es"],"delivery":["MX"],"buy":["0"]},full=True).decode()
            self.assertIn('id="delivery-no-match"',unavailable)
            self.assertIn('value="MX" selected',unavailable)
            self.assertNotIn('<article class="product"',unavailable)
            # Locale selection must never create a purchasable offer or invent
            # country evidence. All ten language lists remain independent.
            for lang in s.europe.LANGS:
                result=s.international_catalog_page({"lang":[lang],"delivery":["CH"],"buy":["0"]},full=True).decode()
                self.assertIn('id="delivery-no-match"',result)
                self.assertIn('value="CH" selected',result)
                self.assertNotIn('<article class="product"',result)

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
    def test_editorial_art_is_separate_from_real_offer_images(self):
        row=offer(title="Fixture tool",brand="Fixture",image_url="https://example.com/a.jpg")
        with patch.dict(os.environ,env(AC_STUDY_MODE="yes"),clear=True),patch.object(s,"approved_offers",return_value=[row]):
            page=s.international_catalog_page({},full=True).decode()
            self.assertIn("ac-campaign",page)
            self.assertIn("/ratgeber/einkaufswelt.png",page)
            self.assertIn("/ratgeber/audio.jpg",page)
            self.assertIn("/ratgeber/uhren.jpg",page)
            self.assertIn("Symbolbild",page)
            self.assertIn("https://example.com/a.jpg",page)
            home=s.study_catalog_landing().decode()
            self.assertIn("ac-campaign",home)
            self.assertIn("/ratgeber/geschenke.jpg",home)
            detail=s.public_product_page(row,catalogue=[row]).decode()
            self.assertIn("https://example.com/a.jpg",detail)
            self.assertNotIn("/ratgeber/einkaufswelt.png",detail)
            self.assertNotIn('rel="sponsored',detail)
            self.assertIn("@media(max-width:760px)",page)
    def test_preview_cache_restores_cold_product_without_waiting(self):
        import tempfile, threading, http.client, json
        from pathlib import Path
        from datetime import datetime, timezone, timedelta
        cfg=env(AC_STUDY_MODE="yes",AC_AWIN_ENABLED="yes",AC_AWIN_MERCHANT_ID="auto",AC_AWIN_FEED_URL="fixture")
        item=offer(merchant_id="131974",offer_id="131974:123",_member=True)
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,cfg,clear=True),patch.object(s,"_PREVIEW_CACHE",Path(folder)/"cache.json"),patch.object(s,"_sync_rows",{"awin":[item]}),patch.object(s,"_sync_state",{"awin":{"state":"ok"}}),patch.object(s,"_first_sync_complete",threading.Event()):
            s.save_preview_cache()
            self.assertEqual(s._PREVIEW_CACHE.stat().st_mode & 0o777,0o600)
            self.assertNotIn("fixture",s._PREVIEW_CACHE.read_text())
            s._sync_rows["awin"]=[]; s._sync_state["awin"]={"state":"not_configured"}
            self.assertTrue(s.restore_preview_cache())
            self.assertFalse(s._first_sync_complete.is_set())
            self.assertFalse(s._sync_rows["awin"][0]["_member"])
            path=s.product_path(s.approved_offers()[0])
            with patch.object(s._first_sync_complete,"wait",side_effect=AssertionError("cached product must not block")),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                conn=http.client.HTTPConnection(*httpd.server_address,timeout=3)
                try:
                    conn.request("GET",path); r=conn.getresponse()
                    self.assertEqual(r.status,200); self.assertIn("index, follow",r.getheader("X-Robots-Tag"));self.assertIn(b"Pilot item",r.read())
                    conn.request("HEAD",path);r=conn.getresponse();self.assertEqual(r.status,200);self.assertEqual(r.read(),b"")
                    conn.request("GET","/produkte");r=conn.getresponse();self.assertEqual(r.status,200);self.assertIn(b"Pilot item",r.read())
                finally: conn.close();httpd.shutdown()
            with patch.dict(os.environ,{"AC_AWIN_FEED_URL":"different"}): self.assertFalse(s.restore_preview_cache())
            with patch.dict(os.environ,{"AC_CATALOG_APPROVED":"no"}): self.assertFalse(s.restore_preview_cache())
            data=json.loads(s._PREVIEW_CACHE.read_text());data["saved_at"]=(datetime.now(timezone.utc)-timedelta(hours=7)).isoformat();s._PREVIEW_CACHE.write_text(json.dumps(data));self.assertFalse(s.restore_preview_cache())
            s._sync_rows["awin"]=[];s.save_preview_cache();self.assertFalse(s._PREVIEW_CACHE.exists())
    def test_indexed_product_burst_and_generation_invalidation(self):
        import http.client, threading, time
        from concurrent.futures import ThreadPoolExecutor
        from datetime import datetime, timezone, timedelta
        cfg=env(AC_STUDY_MODE="yes",AC_AWIN_ENABLED="yes",AC_AWIN_MERCHANT_ID="auto",AC_AWIN_FEED_URL="fixture")
        rows=[offer(gtin="",merchant_id="131974",offer_id="131974:"+str(i+1),url="https://www.awin1.com/pclick.php?a=3184717&m=131974&p="+str(i+1),title=f"Fixture product {i}",brand="",image_url="",image_urls=[]) for i in range(7860)]
        event=threading.Event();event.set()
        with patch.dict(os.environ,cfg,clear=True),patch.object(s,"_product_index",None),patch.object(s,"_sync_rows",{"awin":rows}),patch.object(s,"_sync_state",{"awin":{"state":"ok"}}),patch.object(s,"_first_sync_complete",event),patch.object(s.kaufhilfe,"event"),patch.object(s,"approved_offers",wraps=s.approved_offers) as validate:
            idx=s.build_product_index();self.assertEqual(len(idx[3]),7860);self.assertEqual(validate.call_count,1)
            paths=list(idx[3])[:36]
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                def get(path):
                    conn=http.client.HTTPConnection(*httpd.server_address,timeout=4)
                    try:
                        conn.request("GET",path);r=conn.getresponse();status=r.status;body=r.read();return status,b"Fixture product" in body
                    finally:conn.close()
                try:
                    t=time.perf_counter()
                    with ThreadPoolExecutor(max_workers=6) as pool: result=list(pool.map(get,paths))
                    self.assertEqual(result,[(200,True)]*36);self.assertEqual(validate.call_count,1)
                    print("local cached 36 product requests elapsed",round(time.perf_counter()-t,3),flush=True)
                    self.assertTrue(s.lookup_product(paths[0])[1])
                    expired=(datetime.now(timezone.utc)-timedelta(hours=25)).isoformat()
                    s._sync_rows["awin"]=[dict(rows[0],checked_at=expired)]
                    self.assertFalse(s.lookup_product(paths[0])[0])
                    s._sync_rows["awin"]=[rows[1]];self.assertTrue(s.lookup_product(paths[1])[1]);self.assertIsNone(s.lookup_product(paths[0])[1])
                    with patch.dict(os.environ,{"AC_CATALOG_APPROVED":"no"}): self.assertFalse(s.lookup_product(paths[1])[0])
                finally: httpd.shutdown()
    def test_simultaneous_sitemaps_reserve_capacity_for_home(self):
        import http.client, threading, time
        from concurrent.futures import ThreadPoolExecutor
        started=threading.Event(); release=threading.Event()
        def slow_sitemap(*args,**kwargs):
            started.set()
            if not release.wait(8): raise AssertionError("fixture timed out")
            return b'<urlset/>'
        cfg=env(AC_STUDY_MODE="yes")
        with patch.dict(os.environ,cfg,clear=True),patch.object(s,"_PUBLIC_HEAVY_REQUESTS",threading.BoundedSemaphore(2)),patch.object(s,"_SITEMAP_REQUESTS",threading.BoundedSemaphore(1),create=True),patch.object(s,"public_sitemap",side_effect=slow_sitemap),patch.object(s,"study_catalog_landing",return_value=b"<html><head></head><body>Preview</body></html>"),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            def get(path):
                conn=http.client.HTTPConnection(*httpd.server_address,timeout=10)
                try:
                    conn.request("GET",path);r=conn.getresponse()
                    return r.status,r.read()
                finally:conn.close()
            try:
                with ThreadPoolExecutor(max_workers=3) as pool:
                    first=pool.submit(get,"/sitemap.xml");self.assertTrue(started.wait(3))
                    second=pool.submit(get,"/sitemap-urls.xml")
                    time.sleep(0.1)  # allow the second handler to request its gate
                    try:
                        # Second sitemap is queued, not consuming the other heavy slot.
                        self.assertEqual(pool.submit(get,"/").result(timeout=3)[0],200)
                        self.assertEqual(pool.submit(get,"/health").result(timeout=3)[0],200)
                    finally:release.set()
                    self.assertEqual(first.result(timeout=3)[0],200)
                    self.assertEqual(second.result(timeout=3)[0],200)
            finally:release.set();httpd.shutdown()
    def test_related_products_do_not_mix_markets_with_same_currency(self):
        active=offer(title="German drill",gtin="",market="DE",currency="EUR",category="tools",offer_id="131974:1",merchant_id="131974")
        other=offer(title="German saw",gtin="",market="DE",currency="EUR",category="tools",offer_id="131974:2",merchant_id="131974")
        unrelated=offer(title="Dutch massage device",gtin="",market="NL",currency="EUR",category="tools",offer_id="131974:3",merchant_id="131974")
        with patch.dict(os.environ,env(AC_STUDY_MODE="yes"),clear=True):
            page=s.public_product_page(active,[active,unrelated,other]).decode()
            self.assertIn("German saw",page)
            self.assertNotIn("Dutch massage device",page)
            self.assertIn("Weitere Angebote dieser Kategorie im selben Markt",page)
        cfg=env(AC_STUDY_MODE="yes",AC_AWIN_ENABLED="yes",AC_AWIN_MERCHANT_ID="auto",AC_AWIN_FEED_URL="fixture")
        rows=[active,other,unrelated]
        with patch.dict(os.environ,cfg,clear=True),patch.object(s,"approved_offers",return_value=rows),patch.object(s,"_product_index",None),patch.object(s,"_sync_rows",{"awin":rows}):
            result=s.lookup_product(s.product_path(active))
            self.assertEqual(result[1],active)
            self.assertEqual(result[2],[active,other])

    def test_verified_buyer_guide_exact_eligible_products_only(self):
        row={"merchant_id":"122456","market":"DE","currency":"EUR","_member":True}
        with patch.object(s,"affiliate_purchase_allowed",side_effect=lambda o:o.get("_member") is True):
            self.assertIn("22210089001",s.verified_buyer_guide(dict(row,gtin="720073146855")))
            self.assertIn("14210004001",s.verified_buyer_guide(dict(row,gtin="720073143120")))
            for gtin,sku in (("17908825","30120141001"),("8581708543577","30110105001"),("6978457616003","30120135001")):
                self.assertIn(sku,s.verified_buyer_guide(dict(row,gtin=gtin)))
                for rejected in ({"merchant_id":"other"},{"market":"AT"},{"currency":"USD"},{"_member":False}):
                    self.assertEqual(s.verified_buyer_guide({**row,"gtin":gtin,**rejected}),"")
            for change in ({"gtin":"unknown"},{"merchant_id":"other"},{"market":"AT"},{"currency":"USD"},{"_member":False}):
                self.assertEqual(s.verified_buyer_guide({**row,"gtin":"720073146855",**change}),"")

if __name__=="__main__": unittest.main()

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
if __name__=="__main__": unittest.main()

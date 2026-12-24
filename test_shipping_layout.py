"""Offline browser layout checks; no merchant visits, tracking clicks or credentials."""
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import server as s
import test_server

class ShippingLayoutTests(unittest.TestCase):
    def test_mobile_and_desktop_shipping_card(self):
        chrome=next((p for name in ("google-chrome","chromium","chromium-browser") if (p:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        fixture=test_server.StartupPartnerTests()
        row=fixture.member(title="ROCKBROS Ersatzkrempe Krempe für Kinderhelm BMX MTB Downhill",gtin="17841898469599",price_cents=990,shipping_cents=None,brand="ROCKBROS",stock_status="in_stock")
        with patch.dict(os.environ,fixture.config(),clear=True):
            page=s.public_product_page(row,[row]).decode()
        page=html.escape(page,quote=True)
        script="""<script>
const results={};
function check(f){
 const d=f.contentDocument,w=f.contentWindow;
 const s=d.querySelector('.shipping-summary'), b=[...d.querySelectorAll('.affiliate-actions .buy')];
 results[f.id]={inner:w.innerWidth, scroll:d.documentElement.scrollWidth, before:s.getBoundingClientRect().bottom<b[0].getBoundingClientRect().top, count:b.length, equal:Math.abs(b[0].getBoundingClientRect().width-b[1].getBoundingClientRect().width)<1};
 document.getElementById('out').textContent=JSON.stringify(results);
}
</script>"""
        # Frames use srcdoc and no images or external APIs. The widths reproduce phone/desktop CSS viewport conditions.
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script+'<iframe id="mobile" style="width:390px;height:844px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe><iframe id="desktop" style="width:1440px;height:960px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe></body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"layout.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1600,1000","--user-data-dir="+str(Path(td)/"profile"),"--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=40,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{"mobile","desktop"})
        self.assertEqual(data["mobile"]["inner"],390)
        self.assertEqual(data["desktop"]["inner"],1440)
        for size, result in data.items():
            self.assertLessEqual(result["scroll"],result["inner"],size)
            self.assertTrue(result["before"],size)
            self.assertEqual(result["count"],2)
            self.assertTrue(result["equal"],size)
    def test_mobile_and_desktop_catalog_shipping_before_purchase(self):
        chrome=next((q for name in ("google-chrome","chromium","chromium-browser") if (q:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        fixture=test_server.StartupPartnerTests()
        row=fixture.member(title="ROCKBROS Fahrrad Oberrohrtasche wasserdicht",price_cents=3699,shipping_cents=499,shipping_country="DE")
        with patch.dict(os.environ,fixture.config(),clear=True), patch.dict(s._sync_rows,{"awin":[row]}):
            page=s.international_catalog_page({"buy":["1"]},full=True).decode()
        self.assertIn("41,98 €",page)
        page=html.escape(page,quote=True)
        script="""<script>
const results={};
function check(f){
 const d=f.contentDocument,w=f.contentWindow;
 const a=d.querySelector('.product .catalog-shipping'),b=d.querySelector('.product .detail');
 results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth, before:!!(a&&b&&a.getBoundingClientRect().bottom<=b.getBoundingClientRect().top), text:!!(a&&a.textContent.includes('41,98 €'))};
 document.getElementById('out').textContent=JSON.stringify(results);
}
</script>"""
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script+'<iframe id="mobile" style="width:390px;height:844px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe><iframe id="desktop" style="width:1440px;height:960px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe></body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"layout.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1600,1000","--user-data-dir="+str(Path(td)/"profile"),"--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=40,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{"mobile","desktop"})
        for size, result in data.items():
            self.assertLessEqual(result["scroll"],result["inner"],size)
            self.assertTrue(result["before"],size)
            self.assertTrue(result["text"],size)
if __name__=="__main__": unittest.main()

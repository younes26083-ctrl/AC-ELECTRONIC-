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
    def test_single_and_multiple_department_cards_do_not_stretch(self):
        chrome=next((q for name in ("google-chrome","chromium","chromium-browser") if (q:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        fixture=test_server.StartupPartnerTests()
        one=[fixture.member(category="sports",title="Fahrradpumpe")]
        many=[fixture.member(category="sports",title=title,gtin="",offer_id="122456:"+str(i),
            url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(i))
            for i,title in enumerate(["Lenkertasche","Krempe für Kinderhelm","Radtrikot","Fahrradpumpe","Fahrradlicht","Fahrradpedale","Mountainbike","Fitnessband"],start=4000)]
        script="""<script>const results={};function check(f){
          const d=f.contentDocument,w=f.contentWindow,b=[...d.querySelectorAll('.department-card')];
          const rects=b.map(x=>x.getBoundingClientRect()), photos=[...d.querySelectorAll('.department-photo')], photoRects=photos.map(x=>x.getBoundingClientRect());
          results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth,cardCount:b.length,
            maxWidth:Math.max(...rects.map(r=>r.width)),maxHeight:Math.max(...rects.map(r=>r.height)),
            images:d.querySelectorAll('.department-card img').length,icons:d.querySelectorAll('.department-icon svg').length,
            photos:photos.length, correctRatios:photoRects.every(r=>r.width>0&&Math.abs(r.width/r.height-85/96)<0.02),
            correctSprite:photos.every(x=>w.getComputedStyle(x).backgroundSize==='400% 200%'&&w.getComputedStyle(x).backgroundImage.includes('sport-category-illustrations.webp')),
            positionCount:new Set(photos.map(x=>w.getComputedStyle(x).backgroundPosition)).size,
            maxPhotoWidth:Math.max(...photoRects.map(r=>r.width))};
          document.getElementById('out').textContent=JSON.stringify(results);
        }</script>"""
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script
        with patch.dict(os.environ,fixture.config(),clear=True):
            for label,rows in (("single",one),("multiple",many)):
                cards=''.join(s.department_cards(rows,pilot=True))
                page=html.escape('<!doctype html><html><head>'+s.PUBLIC_CATALOG_STYLE+s.EDITORIAL_STYLE+'</head><body><div class="wrap"><div class="department-grid">'+cards+'</div></div></body></html>',quote=True)
                for mode,width in (("phone",390),("desktop",1836)):
                    wrapper+='<iframe id="'+label+'-'+mode+'" style="width:'+str(width)+'px;height:500px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe>'
        wrapper+='</body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"layout.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1900,1000","--user-data-dir="+str(Path(td)/"profile"),"--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=40,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{"single-phone","single-desktop","multiple-phone","multiple-desktop"})
        for mode,row in data.items():
            self.assertEqual(row["cardCount"],1 if mode.startswith("single") else 8)
            self.assertEqual(row["photos"],row["cardCount"])
            self.assertEqual(row["icons"],0)
            self.assertEqual(row["images"],0)
            self.assertTrue(row["correctRatios"],mode)
            self.assertTrue(row["correctSprite"],mode)
            self.assertEqual(row["positionCount"],row["cardCount"])
            self.assertLessEqual(row["maxPhotoWidth"],112,mode)
            self.assertLessEqual(row["scroll"],row["inner"],mode)
            self.assertLessEqual(row["maxWidth"],190 if mode.endswith("phone") else 270,mode)
            self.assertLessEqual(row["maxHeight"],210,mode)
    def test_department_cards_are_compact_despite_intrinsic_image_size(self):
        chrome=next((q for name in ("google-chrome","chromium","chromium-browser") if (q:=shutil.which(name))),None)
        self.assertIn("height:clamp(64px,6vw,100px)",s.EDITORIAL_STYLE)
        self.assertIn(".department-card img{height:70px;max-height:70px}",s.EDITORIAL_STYLE)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        svg="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20width='640'%20height='640'%3E%3Crect%20width='640'%20height='640'%20fill='gray'/%3E%3C/svg%3E"
        cards=''.join('<a class="department-card"><img width="640" height="640" src="'+svg+'" alt=""><span>'+name+'</span><small>123 Produkte</small></a>' for name in ["Sport & Freizeit","Mode & Accessoires","Elektronik","Werkzeug & DIY","Weitere Produkte","Garten","Bücher & Medien","Beauty & Pflege"])
        page='<!doctype html><html><head>'+s.PUBLIC_CATALOG_STYLE+s.EDITORIAL_STYLE+'</head><body><div class="wrap"><div class="department-grid">'+cards+'</div></div></body></html>'
        page=html.escape(page,quote=True)
        script="""<script>const result={};function check(f){
        const d=f.contentDocument, boxes=[...d.querySelectorAll('.department-card')], imgs=[...d.querySelectorAll('.department-card img')];
        result[f.id]={width:f.contentWindow.innerWidth,scroll:d.documentElement.scrollWidth,card:Math.max(...boxes.map(x=>x.getBoundingClientRect().height)),image:Math.max(...imgs.map(x=>x.getBoundingClientRect().height)),cards:boxes.length};
        document.getElementById('out').textContent=JSON.stringify(result);
        }</script>"""
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script+'<iframe id="phone" style="width:390px;height:844px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe><iframe id="desktop" style="width:1836px;height:950px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe></body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"layout.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1900,1000","--user-data-dir="+str(Path(td)/"profile"),"--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=40,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{"phone","desktop"})
        for mode,value in data.items():
            self.assertEqual(value["cards"],8)
            self.assertLessEqual(value["scroll"],value["width"],mode)
            self.assertLessEqual(value["card"],220,mode)
            self.assertLessEqual(value["image"],100,mode)

if __name__=="__main__": unittest.main()

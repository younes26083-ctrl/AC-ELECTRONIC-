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
            page=s.awin_consent.decorate(s.public_product_page(row,[row]),"de").decode()
        page=html.escape(page,quote=True)
        script="""<script>
const results={};
function check(f){
 const d=f.contentDocument,w=f.contentWindow;
 const s=d.querySelector('.shipping-summary'), b=[...d.querySelectorAll('.affiliate-actions .buy')];
 const link=b[0],panel=d.getElementById('ac-awin-panel'),yes=d.getElementById('ac-awin-accept'),no=d.getElementById('ac-awin-decline'),settings=d.getElementById('ac-awin-settings'),key='ac-awin-preference-v1';
 const initialURL=link.dataset.optOutUrl,init=()=>new URL(link.href).searchParams.get('cons');
 w.localStorage.removeItem(key);w.dispatchEvent(new w.StorageEvent('storage',{key}));
 const initial=!panel.hidden&&init()==='0';
 const a=link.getBoundingClientRect(),y=yes.getBoundingClientRect(),n=no.getBoundingClientRect(),ca=w.getComputedStyle(link),cy=w.getComputedStyle(yes),cn=w.getComputedStyle(no);
 const equal=Math.abs(y.width-n.width)<1&&Math.abs(y.height-n.height)<1&&cy.backgroundColor===cn.backgroundColor&&cy.color===cn.color;
 const arrangement=w.innerWidth>=320?Math.abs(y.top-n.top)<1:n.top>=y.bottom;
 yes.click();const opted=panel.hidden&&init()==='1';
 const record=JSON.parse(w.localStorage.getItem(key));const saved=record.choice===true&&record.expiresAt-record.chosenAt===30*86400000;
 const u0=new URL(initialURL),u1=new URL(link.href);u0.searchParams.delete('cons');u1.searchParams.delete('cons');const sameDestination=u0.href===u1.href;
 w.dispatchEvent(new w.Event('pageshow'));const persisted=panel.hidden&&init()==='1';
 settings.click();const reopened=!panel.hidden;no.click();const declined=panel.hidden&&init()==='0';
 w.dispatchEvent(new w.Event('pageshow'));const declinedPersisted=panel.hidden&&init()==='0';
 w.localStorage.setItem(key,JSON.stringify({version:1,choice:true,chosenAt:Date.now()-31*86400000,expiresAt:Date.now()-86400000}));
 w.dispatchEvent(new w.StorageEvent('storage',{key}));const expired=!panel.hidden&&init()==='0';
 w.localStorage.setItem(key,'corrupt');w.dispatchEvent(new w.StorageEvent('storage',{key}));const corrupt=!panel.hidden&&init()==='0';
 w.localStorage.removeItem(key);w.dispatchEvent(new w.StorageEvent('storage',{key}));
 results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth,before:s.getBoundingClientRect().bottom<a.top,count:b.length,full:Math.abs(a.width-d.querySelector('.affiliate-actions').getBoundingClientRect().width)<1,touch:a.height>=44&&y.height>=44&&n.height>=44,arrangement,equal,enabled:!yes.disabled&&!no.disabled&&!settings.hidden,text:link.textContent.trim()==='Zum Angebot →',initial,opted,saved,persisted,reopened,declined,declinedPersisted,expired,corrupt,sameDestination,contrast:ca.color==='rgb(19, 38, 62)'&&ca.backgroundColor==='rgb(243, 106, 50)'};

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
            self.assertEqual(result["count"],1)
            for key in ("full","touch","arrangement","equal","enabled","text","initial","opted","saved","persisted","reopened","declined","declinedPersisted","expired","corrupt","sameDestination","contrast"):self.assertTrue(result[key],(size,key,result))
    def test_compact_consent_all_locales_mobile_desktop(self):
        """Real product fixture; measure equal, accessible choices without outbound clicks."""
        chrome=next((p for name in ("google-chrome","chromium","chromium-browser") if (p:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        fixture=test_server.StartupPartnerTests()
        image="data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs="
        row=fixture.member(title="ROCKBROS Fahrrad Oberrohrtasche wasserdicht",gtin="6938692434947",price_cents=3699,shipping_cents=499,brand="ROCKBROS",stock_status="in_stock",image_url="https://approved.example/product.png")
        pages={}
        with patch.dict(os.environ,fixture.config(AC_AWIN_CLICKREF_COHORT=s.product_path(row).split('/')[-1]),clear=True):
            for lang in s.awin_consent.COPY:
                pages[lang]=s.awin_consent.decorate(s.public_product_page(row,[row],lang=lang),lang).decode().replace("https://approved.example/product.png",image)
        # Snapshot of previous geometry only; never change stored choices, URLs or JavaScript.
        old_css=""".ac-awin-panel{line-height:1.45;margin:12px auto;padding:16px 18px}.ac-awin-panel h2{font-size:1.05rem;margin:0 0 5px}.ac-awin-panel p{font-size:.92rem;margin:0 0 9px}.ac-awin-panel .ac-awin-choices{gap:10px;max-width:740px}.ac-awin-panel button{min-height:48px;font-size:.94rem;line-height:1.3;padding:10px 12px}.ac-awin-panel a{display:inline-block;min-height:0;padding:5px 0}.ac-awin-panel .ac-awin-links{gap:14px;margin:5px 0 0}@media(max-width:720px){.ac-awin-panel{margin:10px 12px;padding:14px}.ac-awin-panel .ac-awin-choices{grid-template-columns:1fr;max-width:740px}}"""
        script="""<script>
const results={},oldCSS=OLD_CSS;
function check(f){
 const d=f.contentDocument,w=f.contentWindow,k='ac-awin-preference-v1';
 const p=d.getElementById('ac-awin-panel'), y=d.getElementById('ac-awin-accept'),n=d.getElementById('ac-awin-decline'),sett=d.getElementById('ac-awin-settings'),a=d.querySelector('.affiliate-actions .buy');
 w.localStorage.removeItem(k);w.dispatchEvent(new w.StorageEvent('storage',{key:k}));
 const r=y.getBoundingClientRect(),t=n.getBoundingClientRect(),b=a.getBoundingClientRect(),cy=w.getComputedStyle(y),cn=w.getComputedStyle(n),links=[...p.querySelectorAll('a')];
 const after=p.getBoundingClientRect().height;
 const old=d.createElement('style');old.textContent=oldCSS;d.head.append(old);const before=p.getBoundingClientRect().height;old.remove();
 const flag=()=>new URL(a.href).searchParams.get('cons'),ref=()=>new URL(a.href).searchParams.get('clickref');const initial=!p.hidden&&flag()==='0'&&ref()===null;const u0=new URL(a.href);
 y.click();const optIn=p.hidden&&flag()==='1'&&/^ac1-122456-de-web-[a-f0-9]{24}$/.test(ref());const u1=new URL(a.href);u0.searchParams.delete('cons');u1.searchParams.delete('cons');u1.searchParams.delete('clickref');
 sett.click();const reopened=!p.hidden;n.click();const optOut=p.hidden&&flag()==='0'&&ref()===null;
 w.localStorage.removeItem(k);w.dispatchEvent(new w.StorageEvent('storage',{key:k}));
 results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth,lang:p.lang,dir:p.dir,before,after,
  equal:Math.abs(r.width-t.width)<1&&Math.abs(r.height-t.height)<1&&cy.backgroundColor===cn.backgroundColor&&cy.color===cn.color&&cy.fontSize===cn.fontSize&&cy.fontWeight===cn.fontWeight&&cy.border===cn.border,
  sideBySide:Math.abs(r.top-t.top)<1,touch:r.height>=44&&t.height>=44&&r.width>=44&&t.width>=44,focusable:y.tabIndex===0&&n.tabIndex===0&&!y.disabled&&!n.disabled,
  links:links.length===2&&links.every(l=>l.getBoundingClientRect().height>=24)&&links[0].getAttribute('href')==='/datenschutz'&&links[1].getAttribute('href')==='https://www.awin.com/de/datenschutzerklarung',
  noDefault:!y.hasAttribute('autofocus')&&!n.hasAttribute('autofocus'),offer:d.querySelectorAll('.affiliate-actions .buy').length===1&&b.height>=50&&b.width>=Math.abs(d.querySelector('.affiliate-actions').getBoundingClientRect().width)-1,
  initial,optIn,optOut,reopened,sameDestination:u0.href===u1.href};
 document.getElementById('out').textContent=JSON.stringify(results);
}
</script>""".replace("OLD_CSS",json.dumps(old_css))
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script
        for lang,page in pages.items():
            for width in (320,390,1440):
                wrapper+=f'<iframe id="{lang}-{width}" style="width:{width}px;height:960px;border:0" onload="check(this)" srcdoc="'+html.escape(page,quote=True)+'"></iframe>'
        wrapper+='</body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"layout.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1600,1000","--user-data-dir="+str(Path(td)/"profile"),"--virtual-time-budget=20000","--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=100,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{f"{lang}-{width}" for lang in pages for width in (320,390,1440)})
        for mode,result in data.items():
            lang,width=mode.rsplit('-',1);width=int(width)
            self.assertEqual(result['inner'],width,mode);self.assertLessEqual(result['scroll'],width,mode)
            self.assertEqual(result['lang'],lang,mode);self.assertEqual(result['dir'],'rtl' if lang=='ar' else 'ltr',mode)
            self.assertLess(result['after'],result['before'],(mode,result))
            for key in ('equal','sideBySide','touch','focusable','links','noDefault','offer','initial','optIn','optOut','reopened','sameDestination'):
                self.assertTrue(result[key],(mode,key,result))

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

    def test_localized_storefront_mobile_desktop_functional_parity(self):
        import europe
        chrome=next((q for name in ("google-chrome","chromium","chromium-browser") if (q:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        fixture=test_server.StartupPartnerTests()
        names=["Lenkertasche","Fahrradhelm","Radtrikot","Fahrradpumpe","Fahrradlicht","Fahrradpedale","Mountainbike","Fitnessband"]
        rows=[fixture.member(category="sports",title=name,gtin="",offer_id="122456:"+str(8000+i),
            price_cents=1999+i,image_url="https://approved.example/product.png",url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(8000+i)) for i,name in enumerate(names)]
        with patch.dict(os.environ,fixture.config(AC_PREVIEW_IMAGE_HOSTS="approved.example"),clear=True),patch.object(s,"approved_offers",return_value=rows):
            data=s.localized_storefront_data()
        self.assertEqual(len(data["groups"]),8);self.assertEqual(len(data["products"]),8)
        script="""<script>const results={};function check(f){try{
          const d=f.contentDocument,w=f.contentWindow,photos=[...d.querySelectorAll('.department-photo')],cards=[...d.querySelectorAll('.local-product')];
          const search=d.querySelector('#product-search'),saved=d.querySelector('#saved-products'),btn=cards[0].querySelector('.save-product'),cmp=cards[0].querySelector('.compare-check');
          const marker=cards[0].dataset.name;const event=(type)=>new w.Event(type,{bubbles:true});
          search.value=marker;search.dispatchEvent(event('input'));const filtered=cards.filter(c=>!c.hidden).length;
          search.value='';search.dispatchEvent(event('input'));btn.click();saved.click();const favorites=cards.filter(c=>!c.hidden).length;saved.click();
          cmp.checked=true;cmp.dispatchEvent(event('change'));const compare=d.getElementById('compare-result').textContent.includes(marker);
          const sort=d.getElementById('product-sort');sort.value='price-desc';sort.dispatchEvent(event('change'));
          const prices=[...d.querySelectorAll('.local-product')].map(x=>Number(x.dataset.price));const descending=prices.every((p,i)=>!i||prices[i-1]>=p);
          const head=d.querySelector('.local-header-search'),hero=d.querySelector('.hero-illustration'),resources=d.querySelector('.local-resources');
          const product=cards[0],photo=product.querySelector('.local-product-photo'),productImage=photo.querySelector('img'),box=photo.getBoundingClientRect(),pi=productImage.getBoundingClientRect(),price=product.querySelector('.product-price').getBoundingClientRect(),shipping=product.querySelector('.catalog-shipping').getBoundingClientRect(),cta=product.querySelector('.local-buy').getBoundingClientRect();
          const img=hero.querySelector('img'),caption=hero.querySelector('figcaption'),im=img.getBoundingClientRect(),fr=hero.getBoundingClientRect(),cr=caption?caption.getBoundingClientRect():{height:0},section=hero.closest('.shophero').getBoundingClientRect();
          const cp=d.getElementById('ac-awin-panel'),cy=d.getElementById('ac-awin-accept'),cn=d.getElementById('ac-awin-decline'),cs=d.getElementById('ac-awin-settings');
          const overflow=[...d.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return (r.width>0&&(r.right>w.innerWidth+1||r.left< -1))&&!e.closest('.local-department-nav')}).slice(0,12).map(e=>({tag:e.tagName,className:typeof e.className==='string'?e.className:'',id:e.id,left:Math.round(e.getBoundingClientRect().left),right:Math.round(e.getBoundingClientRect().right),scroll:e.scrollWidth}));
          results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth,overflow,count:photos.length,products:cards.length,consentLang:cp.lang,consentDir:cp.dir,consentControls:!!(cy&&cn&&cs),
            hero:hero.getBoundingClientRect().width>0, imageWidth:im.width,imageHeight:im.height,figureHeight:fr.height,captionHeight:cr.height,captionAbsent:!caption,heroHeight:section.height, art:photos.every(x=>w.getComputedStyle(x).backgroundSize==='400% 200%'&&x.getBoundingClientRect().width>0),
            resourcesClosed:!resources.open, backdrop:w.getComputedStyle(d.body).backgroundImage.includes("linear-gradient")&&w.getComputedStyle(d.body).backgroundImage.includes("rgb(248, 244, 237)"), direction:d.documentElement.dir, shippingLang:product.querySelector(".catalog-shipping").lang, shippingHeight:shipping.height, form:head.getAttribute('action')==='/produkte'&&head.querySelector('[name=buy]').value==='1',
            filtered, favorites, compare, descending, productPhotoHeight:box.height, productImageHeight:pi.height, productPhotoWidth:box.width, productImageWidth:pi.width, fit:w.getComputedStyle(productImage).objectFit==='contain', imageLoaded:productImage.naturalWidth===640&&productImage.naturalHeight===941, order:box.bottom<=price.top&&price.bottom<=shipping.top&&shipping.bottom<=cta.top};
          }catch(error){results[f.id]={error:String(error),stack:String(error.stack),card:f.contentDocument.querySelector(".local-product")?.outerHTML.slice(0,3000),saved:!!f.contentDocument.querySelector("#saved-products")}}document.getElementById('out').textContent=JSON.stringify(results);
        }</script>"""
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script
        fixture_image="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20width='640'%20height='941'%3E%3Crect%20width='640'%20height='941'%20fill='gray'/%3E%3C/svg%3E"
        for lang in europe.LANGS:
            page=html.escape(s.awin_consent.decorate(europe.render(lang,s.PUBLIC_URL,buyable=True,storefront=data),lang).decode().replace("https://approved.example/product.png",fixture_image).replace('loading="lazy"','loading="eager"'),quote=True)
            for mode,width in (("phone",390),("desktop",1836)):
                wrapper+='<iframe id="'+lang+'-'+mode+'" style="width:'+str(width)+'px;height:720px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe>'
        wrapper+='</body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"localized.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1900,1000","--user-data-dir="+str(Path(td)/"profile"),"--virtual-time-budget=10000","--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=70,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        self.assertTrue(match.group(1),result.stderr[-6000:])
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{lang+"-"+mode for lang in europe.LANGS for mode in ("phone","desktop")})
        for mode,row in data.items():
            self.assertNotIn("error",row,(mode,row))
            self.assertLessEqual(row["scroll"],row["inner"],(mode,row.get("overflow",[])))
            self.assertEqual(row["count"],8,mode)
            self.assertEqual(row["products"],8,mode)
            self.assertGreater(row["imageWidth"],100,mode)
            self.assertLessEqual(abs(row["imageHeight"]-row["imageWidth"]*941/1672),2,(mode,row))
            self.assertTrue(row["captionAbsent"],mode)
            self.assertEqual(row["captionHeight"],0,mode)
            self.assertLessEqual(abs(row["figureHeight"]-row["imageHeight"]),3,(mode,row))
            self.assertLessEqual(row["heroHeight"],900 if mode.endswith("-phone") else 680,(mode,row))
            self.assertGreaterEqual(row["productPhotoHeight"],128,mode)
            self.assertLessEqual(row["productPhotoHeight"],160 if mode.endswith("-phone") else 220,(mode,row))
            self.assertLessEqual(row["productImageHeight"],row["productPhotoHeight"],(mode,row))
            self.assertLessEqual(row["productImageWidth"],row["productPhotoWidth"],(mode,row))
            self.assertEqual(row["direction"],"rtl" if mode.startswith("ar-") else "ltr",mode)
            self.assertEqual(row["shippingLang"],mode.split("-")[0],mode)
            self.assertEqual(row["consentLang"],mode.split("-")[0],mode)
            self.assertEqual(row["consentDir"],"rtl" if mode.startswith("ar-") else "ltr",mode)
            self.assertTrue(row["consentControls"],mode)
            self.assertLessEqual(row["shippingHeight"],220 if mode.endswith("-phone") else 185,(mode,row))
            self.assertEqual(row["filtered"],1,mode)
            self.assertEqual(row["favorites"],1,mode)
            for key in ("hero","art","resourcesClosed","backdrop","form","compare","descending","fit","imageLoaded","order"):
                self.assertTrue(row[key],(mode,key,row))

    def test_support_card_mobile_desktop_all_locales(self):
        import europe
        chrome=next((q for name in ("google-chrome","chromium","chromium-browser") if (q:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        script="""<script>const results={};function check(f){try{
          const d=f.contentDocument,w=f.contentWindow,box=d.querySelector('.ac-support'),a=box.querySelector('.ac-support-whatsapp'),b=box.querySelector('.ac-support-email'),note=box.querySelector('.ac-support-privacy');
          const ar=a.getBoundingClientRect(),br=b.getBoundingClientRect(),r=box.getBoundingClientRect();
          results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth,card:r.width,ar:ar.width,br:br.width,
            oneAboveOther:ar.bottom<=br.top, sideBySide:Math.abs(ar.top-br.top)<1&&(ar.right<=br.left||br.right<=ar.left),
            bothButtons:ar.height>=44&&br.height>=44,
            colors:w.getComputedStyle(a).backgroundColor==='rgb(18, 96, 68)'&&w.getComputedStyle(b).backgroundColor==='rgb(19, 37, 60)'&&w.getComputedStyle(a).color==='rgb(255, 255, 255)'&&w.getComputedStyle(b).color==='rgb(255, 255, 255)',
            hrefs:a.href==='https://wa.me/491746565087'&&b.href==='mailto:ac.engeneering@outlook.com', privacy:note.getBoundingClientRect().top>=Math.max(ar.bottom,br.bottom)&&!!note.querySelector('a[href="/datenschutz"]'),lang:box.lang,dir:box.dir};
        }catch(error){results[f.id]={error:String(error)}}document.getElementById('out').textContent=JSON.stringify(results);
        }</script>"""
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script
        for lang in europe.LANGS:
            direction="rtl" if lang=="ar" else "ltr"
            css=s.EDITORIAL_STYLE if lang=="de" else '<style>'+europe.CSS+europe.ACTIVE_STORE_CSS+europe.SHOP_BACKDROP_CSS+'</style>'
            page=('<!doctype html><html lang="'+lang+'" dir="'+direction+'"><head>'+css+'</head><body><footer></footer></body></html>').encode()
            page=html.escape(s.customer_support_links(page,lang).decode(),quote=True)
            for mode,width in (("phone",390),("desktop",1836)):
                wrapper+='<iframe id="'+lang+'-'+mode+'" style="width:'+str(width)+'px;height:420px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe>'
        wrapper+='</body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"support.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1900,1000","--user-data-dir="+str(Path(td)/"profile"),"--virtual-time-budget=10000","--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=60,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        self.assertTrue(match.group(1),result.stderr[-3000:])
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{lang+"-"+mode for lang in europe.LANGS for mode in ("phone","desktop")})
        for mode,row in data.items():
            self.assertNotIn("error",row,(mode,row))
            self.assertLessEqual(row["scroll"],row["inner"],mode)
            self.assertLessEqual(row["card"],row["inner"],mode)
            self.assertGreater(row["ar"],100,mode)
            self.assertGreater(row["br"],100,mode)
            self.assertEqual(row["lang"],mode.split("-")[0],mode)
            self.assertEqual(row["dir"],"rtl" if mode.startswith("ar-") else "ltr",mode)
            for key in ("bothButtons","colors","hrefs","privacy","oneAboveOther" if mode.endswith("-phone") else "sideBySide"):
                self.assertTrue(row[key],(mode,key,row))

    def test_product_photo_geometry_root_and_catalog_cards(self):
        chrome=next((q for name in ("google-chrome","chromium","chromium-browser") if (q:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        fixture=test_server.StartupPartnerTests()
        row=fixture.member(category="sports",title="Test Fahrradtasche",gtin="",offer_id="122456:8751",
            price_cents=1999,image_url="https://approved.example/product.png",url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p=8751")
        international=dict(row,market="US",currency="USD",_member=False)
        with patch.dict(os.environ,fixture.config(AC_PREVIEW_IMAGE_HOSTS="approved.example"),clear=True),patch.object(s,"approved_offers",return_value=[row]),patch.object(s,"international_offers",return_value=[international]):
            pages={"root":s.study_catalog_landing().decode(),"catalog":s.international_catalog_page({"buy":["1"]},full=True).decode(),"international":s.international_catalog_page({},full=False).decode()}
        fixture_image="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20width='640'%20height='941'%3E%3Crect%20width='640'%20height='941'%20fill='gray'/%3E%3C/svg%3E"
        script="""<script>const results={};function check(f){try{
          const d=f.contentDocument,w=f.contentWindow,card=d.querySelector('.live-product,.product'),photo=card.querySelector('.live-image,.photo'),image=photo.querySelector('img');
          const box=photo.getBoundingClientRect(),pi=image.getBoundingClientRect(),price=card.querySelector('.live-price,.price').getBoundingClientRect(),shipping=card.querySelector('.catalog-shipping').getBoundingClientRect(),cta=card.querySelector('.live-buy,.detail').getBoundingClientRect();
          results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth,photoHeight:box.height,photoWidth:box.width,imageHeight:pi.height,imageWidth:pi.width,
            fit:w.getComputedStyle(image).objectFit==='contain',loaded:image.naturalWidth===640&&image.naturalHeight===941,order:box.bottom<=price.top&&price.bottom<=shipping.top&&shipping.bottom<=cta.top};
        }catch(error){results[f.id]={error:String(error)}}document.getElementById('out').textContent=JSON.stringify(results);}</script>"""
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script
        for name,page in pages.items():
            page=html.escape(page.replace("https://approved.example/product.png",fixture_image).replace('loading="lazy"','loading="eager"'),quote=True)
            for mode,width in (("phone",390),("desktop",1836)):
                wrapper+='<iframe id="'+name+'-'+mode+'" style="width:'+str(width)+'px;height:720px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe>'
        wrapper+='</body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"photos.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1900,1000","--user-data-dir="+str(Path(td)/"profile"),"--virtual-time-budget=10000","--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=70,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        self.assertTrue(match.group(1),result.stderr[-3000:])
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{name+"-"+mode for name in pages for mode in ("phone","desktop")})
        for mode,row in data.items():
            self.assertNotIn("error",row,(mode,row))
            self.assertLessEqual(row["scroll"],row["inner"],mode)
            self.assertGreaterEqual(row["photoHeight"],128,mode)
            self.assertLessEqual(row["photoHeight"],160 if mode.endswith("-phone") else 220,(mode,row))
            self.assertLessEqual(row["imageHeight"],row["photoHeight"],(mode,row))
            self.assertLessEqual(row["imageWidth"],row["photoWidth"],(mode,row))
            for key in ("fit","loaded","order"):
                self.assertTrue(row[key],(mode,key,row))

    def test_destination_filter_layout_for_catalog_and_international(self):
        chrome=next((q for name in ("google-chrome","chromium","chromium-browser") if (q:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        fx=test_server.StartupPartnerTests()
        de=fx.member(category="tools",title="German drill",shipping_country="DE")
        us=dict(de,market="US",currency="USD",title="American preview",_member=False,shipping_country="")
        with patch.dict(os.environ,fx.config(),clear=True),patch.object(s,"approved_offers",return_value=[de,us]),patch.object(s,"international_offers",return_value=[us]):
            pages={
                "catalog-"+lang:s.international_catalog_page({"buy":["1"],"market":["DE"],"delivery":["DE"],"currency":["EUR"],"lang":[lang]},full=True).decode()
                for lang in s.europe.LANGS
            }
            pages.update({"international-"+lang:s.international_catalog_page({"market":["US"],"delivery":["US"],"currency":["USD"],"lang":[lang]}).decode()
                          for lang in ("de","en","ar")})
        script="""<script>const results={};function check(f){try{
          const d=f.contentDocument,w=f.contentWindow,form=d.querySelector("form.filters"),market=form.querySelector("select[name=market]"),delivery=form.querySelector("select[name=delivery]"),currency=form.querySelector("select[name=currency]"),button=form.querySelector("button"),fields=[form.querySelector("input[name=q]"),market,delivery,currency,button];
          const box=form.getBoundingClientRect(),rects=fields.map(x=>x.getBoundingClientRect()),noOverlap=rects.every((a,i)=>rects.every((b,j)=>i===j||a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1));
          results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth,within:rects.every(r=>r.left>=box.left&&r.right<=box.right&&r.top>=box.top&&r.bottom<=box.bottom&&r.width>70&&r.height>34),noOverlap,rects:rects.map(r=>({x:r.x,y:r.y,w:r.width,h:r.height,top:r.top,bottom:r.bottom,left:r.left,right:r.right})),box:{x:box.x,y:box.y,w:box.width,h:box.height,top:box.top,bottom:box.bottom,left:box.left,right:box.right},market:market.value,delivery:delivery.value,currency:currency.value,
            distinct:market!==delivery,method:form.method,action:form.getAttribute("action"),noMatch:!!d.querySelector("#delivery-no-match"),cards:d.querySelectorAll("article.product").length,match:d.querySelector("article.product")?.dataset.delivery||"",lang:d.documentElement.lang,dir:d.documentElement.dir,labels:[market,delivery,currency].map(x=>x.parentElement.firstChild.textContent)};
        }catch(error){results[f.id]={error:String(error)}}document.getElementById("out").textContent=JSON.stringify(results);}</script>"""
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script
        for name,page in pages.items():
            page=html.escape(page,quote=True)
            for mode,width in (("phone",390),("desktop",1836)):
                wrapper+='<iframe id="'+name+"-"+mode+'" style="width:'+str(width)+'px;height:720px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe>'
        wrapper+='</body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"destination.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1900,1000","--user-data-dir="+str(Path(td)/"profile"),"--virtual-time-budget=10000","--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=70,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        self.assertTrue(match.group(1),result.stderr[-3000:])
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{name+"-"+mode for name in pages for mode in ("phone","desktop")})
        for key,row in data.items():
            self.assertNotIn("error",row,(key,row))
            lang=key.split("-")[1]
            self.assertEqual(row["lang"],lang,(key,row))
            self.assertEqual(row["dir"],"rtl" if lang=="ar" else "ltr",(key,row))
            self.assertEqual(row["labels"],[s.MARKET_FILTER_I18N[lang][x] for x in ("market","delivery","currency")],(key,row))
            self.assertLessEqual(row["scroll"],row["inner"],(key,row))
            for field in ("within","distinct","noOverlap"):self.assertTrue(row[field],(key,field,row))
            self.assertEqual(row["method"],"get")
            if key.startswith("catalog"):
                self.assertEqual((row["market"],row["delivery"],row["currency"],row["action"],row["cards"],row["match"]),("DE","DE","EUR","/produkte",1,"DE"))
                self.assertFalse(row["noMatch"])
            else:
                self.assertEqual((row["market"],row["delivery"],row["currency"],row["action"],row["cards"]),("US","US","USD","/international",0))
                self.assertTrue(row["noMatch"])

    def test_reviewed_card_titles_fit_all_locales_mobile_desktop(self):
        """Check reviewed card text and category hierarchy in every actual locale."""
        import europe
        chrome=next((q for name in ("google-chrome","chromium","chromium-browser") if (q:=shutil.which(name))),None)
        if not chrome or (chrome=="/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").exists()):
            if os.getenv("GITHUB_ACTIONS")=="true": self.fail("Chrome is required on CI runner")
            self.skipTest("Local browser binary unavailable")
        fixture=test_server.StartupPartnerTests()
        names=[raw for raw,(family,_) in europe.CARD_LABEL_MATCHES.items() if not family.startswith(("batch-","review"))]
        # Stress-test the longest title from each latest verified cohort in all ten
        # locales, while retaining every original layout fixture and fallback.
        for prefix in ("review13-14-","review15-16-","review17-18-","review19-20-","review21-22-","review23-24-","review25-26-","review27-28-","review29-30-","review31-","review33-","review35-","review31to36-extra-","review37to40-","review37to40single-","review41to44-","review41to44single-","review45to48-","review45to48single-","review49to52-","review49to52single-","review53to54-","review55to56-","review59to60-","review57to58-","review57to58single-","review59to60single-","review61to63-","reviewresidual1-","reviewresidual2-","reviewresidual3-","reviewresidual4-","reviewresidual5-","reviewresidual7-"):
            candidates=[raw for raw,(family,_) in europe.CARD_LABEL_MATCHES.items() if family.startswith(prefix)]
            self.assertTrue(candidates,prefix)
            names.append(max(candidates,key=lambda raw:max(len(europe.localized_product_title(raw,lang)) for lang in europe.LANGS)))
        names.append("Unreviewed model 991X")
        rows=[fixture.member(category="sports",title=name,gtin="",offer_id="122456:"+str(9000+i),
              price_cents=1999+i,image_url="https://approved.example/product.png",
              url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(9000+i)) for i,name in enumerate(names)]
        with patch.dict(os.environ,fixture.config(AC_PREVIEW_IMAGE_HOSTS="approved.example"),clear=True),patch.object(s,"approved_offers",return_value=rows),patch.object(s,"PUBLIC_HOME_PRODUCTS_PER_CATEGORY",len(names)):
            data=s.localized_storefront_data()
        self.assertEqual(len(data["products"]),len(names))
        script="""<script>const results={};function check(f){try{
          const d=f.contentDocument,w=f.contentWindow,cards=[...d.querySelectorAll('.local-product')];
          const fit=cards.every(c=>{const h=c.querySelector('.local-card-heading'),p=c.querySelector('.product-price'),t=c.querySelector('.local-buy');return !!(h&&p&&t)&&h.scrollHeight<=h.clientHeight+1&&c.scrollWidth<=c.clientWidth+1&&h.getBoundingClientRect().bottom<=p.getBoundingClientRect().top+1&&p.getBoundingClientRect().bottom<=t.getBoundingClientRect().top+1;});
          results[f.id]={inner:w.innerWidth,scroll:d.documentElement.scrollWidth,count:cards.length,fit,office:cards.some(c=>c.dataset.category==='office'),protection:cards.some(c=>c.dataset.category==='sport-protection')};
          }catch(error){results[f.id]={error:String(error)}}document.getElementById('out').textContent=JSON.stringify(results);
        }</script>"""
        wrapper='<!doctype html><html><body><pre id="out"></pre>'+script
        fixture_image="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20width='640'%20height='941'%3E%3Crect%20width='640'%20height='941'%20fill='gray'/%3E%3C/svg%3E"
        for lang in europe.LANGS:
            page=html.escape(s.awin_consent.decorate(europe.render(lang,s.PUBLIC_URL,buyable=True,storefront=data),lang).decode().replace("https://approved.example/product.png",fixture_image).replace('loading="lazy"','loading="eager"'),quote=True)
            for mode,width in (("phone",390),("desktop",1836)):
                wrapper+='<iframe id="'+lang+'-'+mode+'" style="width:'+str(width)+'px;height:720px;border:0" onload="check(this)" srcdoc="'+page+'"></iframe>'
        wrapper+='</body></html>'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"reviewed-card.html";path.write_text(wrapper)
            result=subprocess.run([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-background-networking","--no-first-run","--window-size=1900,1000","--user-data-dir="+str(Path(td)/"profile"),"--virtual-time-budget=10000","--dump-dom",path.as_uri()],capture_output=True,text=True,timeout=70,check=True)
        import re
        match=re.search(r'<pre id="out">(.*?)</pre>',result.stdout,re.S)
        self.assertIsNotNone(match)
        data=json.loads(html.unescape(match.group(1)))
        self.assertEqual(set(data),{lang+"-"+mode for lang in europe.LANGS for mode in ("phone","desktop")})
        for mode,row in data.items():
            self.assertNotIn("error",row,(mode,row))
            self.assertLessEqual(row["scroll"],row["inner"],mode)
            self.assertEqual(row["count"],len(names),mode)
            for key in ("fit","office","protection"):self.assertTrue(row[key],(mode,key,row))

if __name__=="__main__": unittest.main()

import http.client
import os
import threading
import unittest
from unittest.mock import patch
import kaufhilfe as guides
import auswahl
import europe
from test_server import env, offer, StartupPartnerTests
import server

class TestGuides(unittest.TestCase):
    def test_shopping_video_aggregate(self):
        src="utm_source=tiktok&utm_medium=organic&utm_campaign=europe_26&utm_content="
        with patch("builtins.print") as out:
            for i in range(1,8):
                europe.record("de",src+"de&clip="+str(i)+"&private=secret")
                out.assert_any_call("shopping_video de "+str(i)+" tiktok",flush=True)
            self.assertNotIn("secret",str(out.call_args_list))
            out.reset_mock()
            for q in ("clip=1",src+"de&clip=8",src+"de&clip=1&clip=2",src+"de&clip=1%0Asecret",src+"de&clip=01"):
                europe.record("de",q)
            europe.record("fr",src+"fr&clip=1")
            self.assertNotIn("shopping_video",str(out.call_args_list))
            self.assertNotIn("secret",str(out.call_args_list))

    def test_preview(self):
        o=offer(title="Black trousers <test>", image_url='https://cdn.example.com/item.jpg')
        with patch.dict(os.environ,env([o],AC_STUDY_MODE="yes"),clear=True), patch.object(server,"sync_status",return_value={"networks":{"awin":{"state":"ok"}}}),server.ThreadingHTTPServer(("127.0.0.1",0),server.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            c=http.client.HTTPConnection(*httpd.server_address,timeout=4)
            def get(path,code=200):
                c.request("GET",path)
                r=c.getresponse()
                self.assertEqual(code,r.status)
                return r.read()
            try:
                self.assertIn(b'href="/hose"',get('/'))
                root=get('/')
                xml=get('/sitemap.xml')
                self.assertIn(b'id="acx-suche"',root)
                self.assertIn(b'id="vergleich"',root)
                self.assertIn("Redaktionelle Vorschau · keine Kaufangebote".encode(),root)
                self.assertIn(b'href="/produkte?buy=1"',root)
                buyable=get('/produkte?buy=1')
                for item in auswahl.ITEMS:
                    self.assertNotIn(('href="/vergleich/'+item["slug"]).encode(),buyable)
                for slug in auswahl.GROUPS:
                    self.assertIn(('href="/'+slug+'"').encode(),root)
                    self.assertIn((server.PUBLIC_URL+slug).encode(),xml)
                    self.assertTrue(get('/ratgeber/'+slug+'.jpg').startswith(b'\xff\xd8'))
                    with patch("builtins.print") as output:
                        h=get('/'+slug+'?utm_source=tiktok&utm_medium=organic&utm_campaign=vergleich_de&utm_content='+slug+'&private=secret').decode()
                        self.assertIn('<output',h)
                        self.assertIn('Dieses Preisbeispiel dient der Orientierung und ist kein Kaufangebot.',h)
                        self.assertIn('Historische Preisbeispiele vom 19.12.2026',h)
                        self.assertIn('Keine aktuellen Live-Preise oder Verfügbarkeitszusagen',h)
                        self.assertIn('href="/produkte?buy=1"',h)
                        self.assertIn('Zur Startseite',h)
                        self.assertNotIn('href="https://www.awin',h)
                        self.assertNotIn('href="/checkout',h)
                        self.assertNotIn('Versand kommt hinzu, sofern er nicht ausdrücklich enthalten ist.',h)
                        self.assertIn('?via='+slug+'-tt',h)
                        self.assertNotIn('secret',h)
                        output.assert_any_call('guide_event '+slug+' guide tiktok',flush=True)
                        self.assertNotIn('secret',str(output.call_args_list))
                for item in auswahl.ITEMS:
                    route="vergleich/"+item["slug"]
                    self.assertIn(route.encode(),root)
                    self.assertIn((server.PUBLIC_URL+route).encode(),xml)
                    with patch("builtins.print") as output:
                        h=get('/'+route+'?via='+item['kind']+'-tt&private=secret').decode()
                        self.assertIn(item['name'],h)
                        self.assertIn(auswahl.money(item['cents']),h)
                        self.assertIn('19.12.2026',h)
                        self.assertIn('Historischer Artikelpreis',h)
                        self.assertIn('Dieses Preisbeispiel dient der Orientierung und ist kein Kaufangebot.',h)
                        self.assertIn('Keine aktuellen Live-Preise oder Verfügbarkeitszusagen',h)
                        self.assertIn('href="/produkte?buy=1"',h)
                        self.assertIn('Zur Startseite',h)
                        self.assertNotIn('href="/checkout',h)
                        self.assertNotIn('Versand kommt hinzu, sofern er nicht ausdrücklich enthalten ist.',h)
                        if item["slug"]=="dinner-muenchen":
                            self.assertIn('Anbieterinformation geprüft am 24.12.2026',h)
                            self.assertIn('als PDF per E-Mail kostenfrei erhältlich',h)
                            self.assertIn('Termine sind beim Veranstalter zu prüfen',h)
                        else:
                            self.assertNotIn('als PDF per E-Mail kostenfrei erhältlich',h)
                        self.assertIn('rel="canonical" href="'+server.PUBLIC_URL+route+'"',h)
                        self.assertNotIn('secret',h)
                        self.assertNotIn(item['src'],h)
                        if item["kind"]!="zeit":
                            amount,ref=auswahl.BENCHMARKS[item["slug"]]
                            self.assertIn(auswahl.money(amount)+" inkl. Versand",h)
                            self.assertNotIn(ref,h)
                            self.assertLessEqual(amount,item["cents"])
                        else: self.assertNotIn("Weiterer Gesamtpreis",h)
                        self.assertNotIn('href="https://www.awin',h)
                        self.assertNotIn('secret',str(output.call_args_list))
                        output.assert_any_call('editorial_item '+item['slug']+' tiktok',flush=True)
                        output.assert_any_call('guide_event '+item['kind']+' detail tiktok',flush=True)
                self.assertNotIn(b'secret',get('/vergleich/soundcore-p30i?via=secret-tt'))
                get('/vergleich/keine-auswahl',404)
                for lang in europe.LANGS:
                    self.assertIn(('href="/'+lang+'"').encode(),root)
                    self.assertIn((server.PUBLIC_URL+lang).encode(),xml)
                    with patch("builtins.print") as output:
                        page=get('/'+lang+'?utm_source=tiktok&utm_medium=organic&utm_campaign=europe_26&utm_content='+lang+'&extra=secret').decode()
                        for part in ('lang="'+lang+'"','rel="canonical" href="'+server.PUBLIC_URL+lang+'"','id="sum"','id="plans"','hreflang="x-default"',europe.I18N[lang]['title']):
                            self.assertIn(part,page)
                        self.assertNotIn('secret',page)
                        self.assertNotIn('secret',str(output.call_args_list))
                        self.assertNotIn('href="https://simbye',page)
                        localized=europe.SHOPPING_I18N[lang]
                        self.assertIn('<h1>'+localized["headline"]+'</h1>',page)
                        self.assertIn(localized["preview_cta"],page)
                        self.assertIn(localized["preview_notice"],page)
                        self.assertIn(localized["merchant_notice"],page)
                        self.assertIn('href="/produkte?buy=0'+('&amp;lang='+lang if lang!='de' else '')+'"',page)
                        self.assertNotIn('href="/produkte?buy=1'+('&amp;lang='+lang if lang!='de' else '')+'"',page)
                        if lang!='de': self.assertIn('name="lang" value="'+lang+'"',page)
                        self.assertIn('method="get" action="/produkte"',page)
                        self.assertIn('name="buy" value="0"',page)
                        self.assertIn('name="q" maxlength="160"',page)
                        self.assertLess(page.index('<h1>'),page.index('id="tools"'))
                        self.assertLess(page.index('id="tools"'),page.index('id="cost"'))
                        for other in europe.LANGS:
                            self.assertIn('hreflang="'+other+'" href="'+server.PUBLIC_URL+other+'"',page)
                        if lang=="ar":
                            self.assertIn('<html lang="ar" dir="rtl">',page)
                        if lang in ("ar","hi"):
                            self.assertNotIn('/ratgeber/eu-'+lang+'.jpg',page)
                        output.assert_any_call('europe_event '+lang+' view tiktok',flush=True)
                        get('/'+lang+'?utm_source=tiktok')
                        output.assert_any_call('europe_event '+lang+' view other',flush=True)
                for k in europe.POSTERS:
                    self.assertTrue(get('/ratgeber/'+k+'.jpg').startswith(b'\xff\xd8'))
                self.assertEqual(sum(map(len,europe.PLANS.values())),62)
                for slug in guides.GUIDES:
                    self.assertIn((server.PUBLIC_URL+slug).encode(), get('/sitemap.xml'))
                    self.assertIn(b'<output',get('/'+slug))
                    self.assertTrue(get('/ratgeber/'+slug+'.jpg').startswith(b'\xff\xd8'))
                with patch("builtins.print") as log:
                    h=get('/hose?utm_source=tiktok&utm_medium=organic&utm_campaign=vergleich_de&utm_content=hose&private=secret').decode()
                    self.assertIn('Black trousers &lt;test&gt;',h)
                    self.assertIn(server.product_path(o)+'?via=hose-tt',h)
                    self.assertNotIn('secret',h)
                    self.assertNotIn(o['url'],h)
                    self.assertNotIn('secret',str(log.call_args_list))
                    log.assert_any_call('guide_event hose guide tiktok',flush=True)
                    get(server.product_path(o)+'?via=hose-tt')
                    log.assert_any_call('guide_event hose detail tiktok',flush=True)
                self.assertIn(b'/#produkte',get('/product/'+'f'*24,404))
                self.assertNotIn(b'?via=',get('/reise'))
                self.assertFalse(server.commercial_ready())
            finally:
                c.close()
                httpd.shutdown()

    def test_localized_storefront_uses_real_affiliate_gate(self):
        self.assertEqual(set(europe.LANGS),{"de","en","fr","es","it","nl","pl","pt","ar","hi"})
        self.assertEqual(set(europe.I18N),set(europe.LANGS))
        self.assertEqual(set(europe.SHOPPING_I18N),set(europe.LANGS))
        config=env(AC_STUDY_MODE="yes",AC_PREVIEW_LEGAL_APPROVED="yes",
                   AC_PREVIEW_IMPRINT_TEXT="Fixture",AC_PREVIEW_PRIVACY_TEXT="Fixture",
                   AC_AFFILIATE_PILOT_APPROVED="yes",AC_AFFILIATE_PAYOUT_PENDING_ACCEPTED="yes",
                   AC_AFFILIATE_PRIVACY_APPROVED="yes",AC_AFFILIATE_PRIVACY_TEXT="Fixture")
        with patch.dict(os.environ,config,clear=True), server.ThreadingHTTPServer(("127.0.0.1",0),server.Handler) as httpd:
            self.assertTrue(server.affiliate_pilot_enabled())
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            c=http.client.HTTPConnection(*httpd.server_address,timeout=4)
            try:
                for lang in europe.LANGS:
                    c.request("GET","/"+lang)
                    response=c.getresponse();page=response.read().decode()
                    self.assertEqual(response.status,200,lang)
                    text=europe.SHOPPING_I18N[lang]
                    self.assertIn(text["headline"],page)
                    self.assertIn(text["active_cta"],page)
                    self.assertIn(text["active_notice"],page)
                    self.assertIn(text["merchant_notice"],page)
                    self.assertNotIn(text["preview_notice"],page)
                    self.assertIn('href="/produkte?buy=1'+('&amp;lang='+lang if lang!='de' else '')+'"',page)
                    if lang!='de': self.assertIn('name="lang" value="'+lang+'"',page)
                    self.assertIn('method="get" action="/produkte"',page)
                    self.assertIn('name="buy" value="1"',page)
                    self.assertIn('name="q" maxlength="160"',page)
                    self.assertNotRegex(page,r'href="https://(?:www\.)?awin1\.com/')
                    self.assertIn('href="https://www.awin.com/de/datenschutzerklarung"',page)
                    self.assertIn('id="ac-awin-panel"',page)
                    self.assertIn(server.awin_consent.COPY[lang][3],page)
                    self.assertNotIn('href="/checkout',page)
                    self.assertIn('id="sum"',page)
                    self.assertIn('id="plans"',page)
                    self.assertLess(page.index('class="shophero"'),page.index('id="tools"'))
                    for other in europe.LANGS:
                        self.assertIn('hreflang="'+other+'" href="'+server.PUBLIC_URL+other+'"',page)
                    self.assertIn('hreflang="x-default" href="'+server.PUBLIC_URL+'en"',page)
                    if lang=="ar": self.assertIn('dir="rtl"',page)
                    self.assertIn('property="og:image" content="'+server.PUBLIC_URL+'ratgeber/hero-shopping.webp"',page)
                    self.assertIn('src="/ratgeber/hero-shopping.webp"',page)
                    self.assertNotRegex(page,r'(?s)<figure class="hero-illustration">[^<]*<img[^>]*>\s*<figcaption')
                    self.assertIn('class="local-resources"',page)
                    self.assertIn('class="local-header-search"',page)
                    self.assertIn('class="local-department-nav"',page)
                    self.assertIn('href="/impressum"',page)
                    self.assertIn('href="/datenschutz"',page)
                    self.assertIn('href="https://wa.me/491746565087"',page)
                    self.assertEqual(page.count('href="https://wa.me/491746565087"'),1)
                    self.assertEqual(page.count('href="mailto:ac.engeneering@outlook.com"'),1)
                    self.assertIn('class="ac-support" aria-labelledby="ac-support-heading" lang="'+lang+'" dir="'+("rtl" if lang=="ar" else "ltr")+'"',page)
                    self.assertIn('class="ac-support-button ac-support-whatsapp"',page)
                    self.assertIn('class="ac-support-button ac-support-email"',page)
                    self.assertIn('rel="noopener noreferrer" target="_blank"',page)
                    self.assertIn(server.SUPPORT_LABELS[lang][1],page)
                    self.assertIn(server.SUPPORT_LABELS[lang][3],page)
                    self.assertIn(server.SUPPORT_LABELS[lang][4],page)
                    self.assertIn(server.SUPPORT_LABELS[lang][5],page)
                    self.assertIn('class="ac-support-privacy"',page)
                c.request("GET","/sitemap-urls.xml")
                response=c.getresponse();xml=response.read().decode()
                self.assertEqual(response.status,200)
                for lang in europe.LANGS:
                    self.assertIn(server.PUBLIC_URL+lang+"</loc>",xml)
            finally:
                c.close()
                httpd.shutdown()

    def test_localized_active_catalog_matches_german_home(self):
        import re, html
        fixture=StartupPartnerTests()
        titles=["Lenkertasche","Fahrradhelm","Radtrikot","Fahrradpumpe","Fahrradlicht","Fahrradpedale","Mountainbike","Fitnessband"]+["Lenkertasche "+str(i) for i in range(8)]
        rows=[fixture.member(category="sports",title=title,gtin="",offer_id="122456:"+str(9000+i),
                price_cents=1999+i,url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(9000+i),
                image_url="https://cdn.example.com/approved.jpg") for i,title in enumerate(titles)]
        rows.append(dict(rows[0],title="Ineligible",_member=False,offer_id="122456:9999"))
        with patch.dict(os.environ,fixture.config(AC_PREVIEW_IMAGE_HOSTS="cdn.example.com"),clear=True), patch.object(server,"approved_offers",return_value=rows):
            german=server.study_catalog_landing().decode()
            wanted=re.findall('data-id="(/product/[a-f0-9]{24})"',german)
            data=server.localized_storefront_data()
            self.assertEqual(len(wanted),12)
            self.assertIn(europe.SHOP_BACKDROP_CSS,german)
            self.assertEqual([r["path"] for r in data["products"]],wanted)
            self.assertEqual(len(data["groups"]),8)
            self.assertEqual(sum(r["count"] for r in data["groups"]),16)
            self.assertEqual(set(europe.LOCAL_GROUPS),set(europe.LANGS))
            self.assertEqual(set(europe.STORE_I18N),set(europe.LANGS))
            self.assertEqual(set(europe.CONTROL_I18N),set(europe.LANGS))
            for lang in europe.LANGS:
                page=europe.render(lang,server.PUBLIC_URL,buyable=True,storefront=data).decode()
                self.assertEqual(set(europe.LOCAL_GROUPS[lang]),set(server.GROUP_LABELS))
                self.assertIn('src="/ratgeber/hero-shopping.webp"',page)
                self.assertEqual(page.count('class="department-photo"'),8)
                self.assertIn(europe.SHOP_BACKDROP_CSS,page)
                self.assertEqual(re.findall('data-id="(/product/[a-f0-9]{24})"',page),wanted)
                self.assertLess(page.index('class="local-header-search"'),page.index('class="local-department-nav"'))
                self.assertLess(page.index('id="products-title"'),page.index('id="kategorien"'))
                self.assertLess(page.index('id="kategorien"'),page.index('id="product-grid"'))
                self.assertLess(page.index('id="product-grid"'),page.index('class="local-resources"'))
                self.assertIn(europe.STORE_I18N[lang]["source_note"],page)
                self.assertIn(europe.STORE_I18N[lang]["art"],page)
                self.assertIn(europe.localized_price(rows[0]["price_cents"],lang),page)
                self.assertIn('src="https://cdn.example.com/approved.jpg"',page)
                self.assertIn('class="catalog-shipping"',page)
                self.assertIn('class="catalog-shipping" lang="'+lang+'" dir="'+('rtl' if lang=='ar' else 'ltr')+'"',page)
                for key in ("product-search","product-category","product-market","product-sort","saved-products","compare-result"):
                    self.assertIn('id="'+key+'"',page)
                for row in data["groups"]:
                    self.assertIn('href="'+row["href"].replace("&","&amp;")+('&amp;lang='+lang if lang!='de' else '')+'"',page)
                    self.assertIn(html.escape(europe.LOCAL_GROUPS[lang][row["key"]]),page)
                self.assertNotIn("Ineligible",page)
                self.assertNotIn('href="https://www.awin',page)
                self.assertNotIn('href="/checkout',page)
                self.assertIn('id="sum"',page)
                self.assertIn('id="plans"',page)
            nonpilot=europe.render("en",server.PUBLIC_URL,buyable=False,storefront=data).decode()
            self.assertNotIn('class="department-photo"',nonpilot)
            self.assertNotIn(europe.SHOP_BACKDROP_CSS,nonpilot)
            self.assertNotIn('class="local-product"',nonpilot)
            self.assertIn('href="/produkte?buy=0&amp;lang=en"',nonpilot)
            self.assertNotIn('href="/produkte?buy=1"',nonpilot)

    def test_support_card_is_localized_idempotent_plain_links(self):
        import html
        self.assertEqual(set(server.SUPPORT_LABELS),set(europe.LANGS))
        page=b"<html><head></head><body><footer></footer></body></html>"
        for lang,labels in server.SUPPORT_LABELS.items():
            result=server.customer_support_links(page,lang)
            text=result.decode()
            self.assertEqual(server.customer_support_links(result,lang),result)
            self.assertEqual(text.count('href="https://wa.me/491746565087"'),1)
            self.assertEqual(text.count('href="mailto:ac.engeneering@outlook.com"'),1)
            self.assertIn('href="/datenschutz"',text)
            self.assertIn('rel="noopener noreferrer" target="_blank"',text)
            self.assertNotIn('<script',text)
            self.assertNotIn('<img',text)
            self.assertNotIn('<iframe',text)
            for label in labels:
                self.assertIn(html.escape(label),text)
            self.assertIn('lang="'+lang+'" dir="'+("rtl" if lang=="ar" else "ltr")+'"',text)
        self.assertIn('Wie können wir helfen?',server.customer_support_links(page).decode())

    def test_compact_home_language_and_pilot_resources(self):
        # Check both home renderers; actual provider eligibility remains separate.
        for renderer in (server.public_landing, server.study_catalog_landing):
            with patch.object(server,"affiliate_pilot_enabled",return_value=True), patch.object(server,"approved_offers",return_value=[]):
                page=renderer().decode()
                self.assertEqual(page.count('class="home-language"'),1)
                self.assertLess(page.index('class="home-language"'),page.index('class="department-nav"'))
                self.assertLess(page.index('class="home-language"'),page.index('<main>'))
                picker=page.split('class="home-language"',1)[1].split('</details>',1)[0]
                for lang,label in europe.LANGS.items():
                    self.assertIn('href="/'+lang+'" lang="'+lang+'" hreflang="'+lang+'"',picker)
                    self.assertIn(label,picker)
                self.assertIn('Produktdetails können weiterhin auf Deutsch sein',picker)
                self.assertNotIn('Deine nächste<br>Entdeckung.',page)
                self.assertNotIn('class="acgrid"',page)
                self.assertNotIn('class="ac-campaign"',page)
                self.assertEqual(page.count('id="vergleich"'),1)
                self.assertIn('Historische Preisbeispiele vom 19.12.2026',page)
                self.assertIn('Keine aktuellen Live-Preise oder Verfügbarkeitszusagen',page)
                self.assertLess(page.index('id="products-title"'),page.index('id="vergleich"'))
                for slug in (*auswahl.GROUPS,*guides.GUIDES):
                    self.assertIn('href="/'+slug+'"',page)
                self.assertNotIn('aria-label="Illustrative Einkaufswelten"',page)
                self.assertIn('href="/produkte?buy=1"',page)
        with patch.object(server,"affiliate_pilot_enabled",return_value=False), patch.object(server,"approved_offers",return_value=[]):
            page=server.study_catalog_landing().decode()
            self.assertEqual(page.count('class="home-language"'),1)
            self.assertLess(page.index('class="home-language"'),page.index('class="department-nav"'))
            self.assertIn('Deine nächste<br>Entdeckung.',page)
            self.assertIn('class="acgrid"',page)
            self.assertIn('Redaktionelle Vorschau · keine Kaufangebote',page)
        # Reject inappropriate and absent generated assets; no broken images.
        with patch.object(server,"OFFER_ILLUSTRATIONS",(("sport","../x.webp","Test"),("sport","hero-shopping.webp","Test"),("sport","not-existing.webp","Test"))):
            self.assertEqual(server.offer_illustration_assets(),{"not-existing.webp"})
            self.assertEqual(server.offer_illustrations([{"category":"sport"}]),"")

    def test_filtering(self):
        for k,t,bad in [('hose','Black pants','Black shoes'),('reise','Austria eSIM 1 GB','France eSIM 1 GB'),('tasten','ISO Keyboard','Keyboard Carrying Case')]:
            o=offer(title=t)
            self.assertEqual([o],list(guides.selection(k,[offer(title=bad),o,o],server.product_path)))
        self.assertFalse(list(guides.selection('hose',[offer(title="Blue pants",market="IT")],server.product_path)))
        self.assertFalse(guides.tagged('utm_source=tiktok','hose'))

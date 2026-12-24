import http.client
import os
import threading
import unittest
from unittest.mock import patch
import kaufhilfe as guides
import auswahl
import europe
from test_server import env, offer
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
                        self.assertIn('href="/produkte?buy=0"',page)
                        self.assertNotIn('href="/produkte?buy=1"',page)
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
                    self.assertIn('href="/produkte?buy=1"',page)
                    self.assertIn('method="get" action="/produkte"',page)
                    self.assertIn('name="buy" value="1"',page)
                    self.assertIn('name="q" maxlength="160"',page)
                    self.assertNotIn('href="https://www.awin',page)
                    self.assertNotIn('href="/checkout',page)
                    self.assertIn('id="sum"',page)
                    self.assertIn('id="plans"',page)
                    self.assertLess(page.index('class="shophero"'),page.index('id="tools"'))
                    for other in europe.LANGS:
                        self.assertIn('hreflang="'+other+'" href="'+server.PUBLIC_URL+other+'"',page)
                    self.assertIn('hreflang="x-default" href="'+server.PUBLIC_URL+'en"',page)
                    if lang=="ar": self.assertIn('dir="rtl"',page)
                    if lang in ("ar","hi"): self.assertNotIn('property="og:image"',page)
                c.request("GET","/sitemap-urls.xml")
                response=c.getresponse();xml=response.read().decode()
                self.assertEqual(response.status,200)
                for lang in europe.LANGS:
                    self.assertIn(server.PUBLIC_URL+lang+"</loc>",xml)
            finally:
                c.close()
                httpd.shutdown()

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

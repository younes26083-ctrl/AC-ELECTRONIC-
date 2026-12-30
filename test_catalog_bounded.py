import os
import unittest
from unittest.mock import patch
import server as s
from test_server import offer,env

class BoundedPreviewTests(unittest.TestCase):
    def test_bottle_750_buyer_guide_exact_variant_all_locales_clickref(self):
        import html,http.client,re,threading,json
        from urllib.parse import urlencode,parse_qs,urlsplit
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests();dest='https://rockbrosbike.de/products/rockbros-sport-trinkflasche-750ml-fahrrad-wasserflasche-bpa-frei?variant=46956921586009'
        link='https://www.awin1.com/cread.php?'+urlencode({'awinmid':'122456','awinaffid':'3184717','ued':dest})
        raw='ROCKBROS Sport Trinkflasche 750ml Fahrrad Wasserflasche BPA-Frei - Schwarz+transparent'
        row=fx.member(gtin='709688669317',title=raw,brand='ROCKBROS',category='sports',stock_status='in_stock',price_cents=1899,shipping_cents=None,url=link)
        path=s.product_path(row);self.assertEqual(path,'/product/6b9095cd9d86fcac2994a6ca');ref='ac1-122456-de-web-'+path.split('/')[-1]
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(AC_AWIN_CLICKREF_COHORT=path.split('/')[-1]),clear=True),patch.dict(s._sync_rows,{'awin':[row]}),patch.dict(s._sync_state,{'awin':{'state':'ready'}}),patch.object(s,'_first_sync_complete',ready),patch.object(s,'_product_index',None),patch.object(s.europe,'record'):
            self.assertTrue(s.affiliate_purchase_allowed(row));self.assertEqual(set(s.europe.DETAIL_BOTTLE_750_GUIDE),set(s.europe.LANGS))
            for bad in (dict(row,gtin='709688669300'),dict(row,shop='other seller'),dict(row,market='AT'),dict(row,merchant_id='17430'),dict(row,currency='USD'),dict(row,_member=False),dict(row,checked_at='2020-01-01T00:00:00Z'),dict(row,url=link.replace('46956921586009','46956921553241')),dict(row,url=link.replace('rockbrosbike.de','other.invalid')),dict(row,url=link+'&ued=duplicate'),dict(row,url=link.replace('46956921586009','46956921586009%26variant%3D46956921553241')),dict(row,url=fx.member()['url'])):
                self.assertNotIn('DCBT69TBK',s.verified_buyer_guide(bad))
            self.assertEqual(s.verified_buyer_guide(row,'invalid'),'')
            malicious=dict(s.europe.DETAIL_BOTTLE_750_GUIDE['en'],heading='<script>alert(1)</script>')
            with patch.dict(s.europe.DETAIL_BOTTLE_750_GUIDE,{'en':malicious}):
                content=s.verified_buyer_guide(row,'en');self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;',content);self.assertNotIn('<script>',content)
            with s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start();c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    def get(p):
                        c.request('GET',p);reply=c.getresponse();out=reply.read().decode();self.assertEqual(reply.status,200,p);return reply,out
                    for lang,copy in s.europe.DETAIL_BOTTLE_750_GUIDE.items():
                        suffix='' if lang=='de' else '?lang='+lang;_,catalog=get('/produkte?buy=1&lang='+lang);self.assertIn(path+suffix,catalog)
                        reply,detail=get(path+suffix);self.assertEqual(detail.count('class="buyer-guide"'),1);section=re.search(r'<section class="buyer-guide".*?</section>',detail,re.S).group(0)
                        self.assertIn('lang="'+lang+'"',section);self.assertIn('dir="'+('rtl' if lang=='ar' else 'ltr')+'"',section)
                        for value in [copy['heading'],copy['note']]+copy['points']:self.assertIn(html.escape(value,quote=True),section,lang)
                        self.assertEqual(section.count('<li>'),4);self.assertNotIn('href=',section);self.assertNotIn('€',section);self.assertNotIn('<script',section)
                        self.assertIn('rel="canonical" href="'+s.PUBLIC_URL.rstrip('/')+path+'"',detail);self.assertIn('index, follow',reply.getheader('X-Robots-Tag'))
                        expected_title=s.localized_offer_title(row,lang);h1=re.search(r'<h1>(.*?)</h1>',detail,re.S).group(1);self.assertEqual(html.unescape(re.sub('<[^>]+>','',h1)),expected_title)
                        product=next(json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',detail,re.S) if json.loads(x)['@type']=='Product');self.assertEqual(product['gtin'],row['gtin']);self.assertEqual(product['offers']['price'],'18.99');self.assertEqual(product['name'],expected_title)
                        a=re.search(r'<a class="buy"[^>]*id="affiliate-offer-link"[^>]*>',detail).group();attr=lambda key:html.unescape(re.search(r'\b'+key+r'="([^"]+)"',a).group(1));off=parse_qs(urlsplit(attr('data-opt-out-url')).query);on=parse_qs(urlsplit(attr('data-opt-in-url')).query)
                        self.assertEqual(attr('href'),attr('data-opt-out-url'));self.assertEqual(on.pop('clickref'),[ref]);self.assertNotIn('clickref',off);self.assertEqual(off.pop('cons'),['0']);self.assertEqual(on.pop('cons'),['1']);self.assertEqual(off,on);self.assertEqual(off['ued'],[dest]);self.assertEqual(off['awinmid'],['122456']);self.assertEqual(off['awinaffid'],['3184717'])
                    for suffix in ('?delivery=MX','?lang=ar&delivery=MX'):
                        _,blocked=get(path+suffix);self.assertNotIn('id="affiliate-offer-link"',blocked);self.assertNotIn('class="buyer-guide"',blocked)
                finally:c.close();httpd.shutdown()
            self.assertEqual(row['title'],raw);self.assertEqual(row['url'],link)

    def test_verified_merchant_variants_are_exact_and_all_language_surfaces(self):
        import html, http.client, json, re, threading
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests()
        rows=[]
        for i,((path,gtin,raw),labels) in enumerate(s._EXACT_VARIANT_TITLES.items(),500):
            row=fx.member(gtin=gtin,title=raw,brand="ROCKBROS",offer_id="122456:"+str(i),url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p="+str(i))
            self.assertEqual(s.product_path(row),path);self.assertEqual(labels['de'],raw);self.assertEqual(set(labels),set(s.europe.LANGS));rows.append(row)
        self.assertEqual(len(rows),11)
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(),clear=True),patch.dict(s._sync_rows,{'awin':rows}),patch.dict(s._sync_state,{'awin':{'state':'ready'}}),patch.object(s,'_first_sync_complete',ready),patch.object(s,'_product_index',None),patch.object(s.europe,'record'):
            for row in rows:
                labels=s.verified_exact_titles(row);self.assertTrue(labels);self.assertTrue(s.affiliate_purchase_allowed(row))
                for bad in (dict(row,gtin='0000000000000'),dict(row,shop='other'),dict(row,title=row['title']+' changed'),dict(row,merchant_id='17430'),dict(row,market='AT'),dict(row,currency='USD'),dict(row,_member=False),dict(row,checked_at='2020-01-01T00:00:00Z')):
                    self.assertEqual(s.verified_exact_titles(bad),{})
                for lang,label in labels.items():self.assertEqual(s.localized_offer_title(row,lang),label)
            coverage=s.compute_title_coverage(rows)['eligible'];self.assertEqual(coverage['unique_products'],11)
            for lang in s.europe.LANGS:
                self.assertEqual(coverage['locales'][lang]['source_language_review' if lang=='de' else 'reviewed_translation'],11)
            with s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start();c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    for lang in s.europe.LANGS:
                        suffix='' if lang=='de' else '?lang='+lang
                        c.request('GET','/produkte?buy=1&lang='+lang);r=c.getresponse();catalog=r.read().decode();self.assertEqual(r.status,200)
                        for row in rows:
                            label=s.verified_exact_titles(row)[lang];self.assertIn(html.escape(label),catalog)
                            path=s.product_path(row);c.request('GET',path+suffix);r=c.getresponse();detail=r.read().decode();self.assertEqual(r.status,200)
                            self.assertEqual(html.unescape(re.sub('<[^>]+>','',re.search(r'<h1>(.*?)</h1>',detail,re.S).group(1))),label)
                            if lang!='de':self.assertIn('<bdi lang="de">'+html.escape(row['title'])+'</bdi>',detail)
                            product=next(json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',detail,re.S) if json.loads(x)['@type']=='Product')
                            self.assertEqual(product['name'],label);self.assertEqual(product['gtin'],row['gtin']);self.assertIn('id="affiliate-offer-link"',detail)
                finally:c.close();httpd.shutdown()

    def test_refresh_title_coverage_counts_exact_locale_and_owner_only(self):
        import contextlib,copy,http.client,io,json,threading
        from urllib.parse import urlencode
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests()
        def row(number,title,**extra):
            return fx.member(gtin='',offer_id='122456:'+str(number),url='https://www.awin1.com/pclick.php?a=3184717&m=122456&p='+str(number),title=title,brand='ROCKBROS',**extra)
        reviewed=row(1,'0,9L Fahrrad Oberrohrtasche Wasserdicht Drehverschluss - Schwarz')
        fallback=row(2,'Camping Picknickdecke - Blau-Grün (Kompakt)')
        neutral=row(3,'ROCKBROS AS-160')
        invalid=row(4,'---')
        conflict=row(5,'Verschiedener Titel A');different=dict(conflict,title='Verschiedener Titel B')
        preview=row(6,'Nur Vorschau',_member=False)
        suspicious=row(7,'token=fixture-secret@example.invalid')
        exact_url='https://rockbrosbike.de/products/rockbros-trinkflasche-faltbare-wasserflasche-500ml-fur-laufen-wandern-radfahren?variant=48184420270425'
        link='https://www.awin1.com/cread.php?'+urlencode({'awinmid':'122456','awinaffid':'3184717','ued':exact_url})
        bottle=fx.member(gtin='720073146978',title=s.europe.DETAIL_BOTTLE_TITLES['de'],brand='ROCKBROS',category='sports',url=link)
        rows=[reviewed,copy.deepcopy(reviewed),fallback,neutral,invalid,conflict,different,preview,suspicious,bottle]
        original=copy.deepcopy(rows)
        with patch.dict(os.environ,fx.config(PREVIEW_USER='owner',PREVIEW_PASSWORD='fixture-private',AC_AWIN_CLICKREF_COHORT=s.product_path(bottle).split('/')[-1]),clear=True),patch.object(s,'_title_coverage',{'state':'not_calculated'}),patch.dict(s._sync_state,{'awin':{'state':'ok'}}),patch.object(s,'approved_offers',return_value=rows) as approved,patch.object(s,'download') as download,patch.object(s,'_opener') as opener:
            before=s.eligible_catalog_offers(rows);capture=io.StringIO()
            with contextlib.redirect_stdout(capture):s.refresh_title_coverage()
            approved.assert_called_once_with(scope='all');download.assert_not_called();opener.open.assert_not_called()
            report=s.title_coverage_snapshot();self.assertEqual(report['state'],'calculated');self.assertEqual(report['source_sync_state'],'ok');self.assertEqual(report['unique_total'],8);self.assertEqual(report['eligible']['unique_products'],7);self.assertEqual(report['preview_only']['unique_products'],1);self.assertEqual(report['eligible']['duplicate_rows'],2);self.assertEqual(report['eligible']['conflicting_paths'],1)
            self.assertEqual(len(before),report['eligible']['unique_products']);self.assertEqual(s.eligible_catalog_offers(rows),before);self.assertEqual(rows,original)
            self.assertEqual(set(report['eligible']['locales']),set(s.europe.LANGS))
            for lang in s.europe.LANGS:
                count=report['eligible']['locales'][lang];self.assertEqual(sum(count.values()),7);self.assertEqual(sum(report['preview_only']['locales'][lang].values()),1);self.assertEqual(count['invalid_or_conflict'],2)
                if lang=='de':self.assertEqual(count['source_language_review'],5)
                else:self.assertEqual(count['reviewed_translation'],2);self.assertEqual(count['literal_fallback_review'],2);self.assertEqual(count['neutral_token_review'],1)
            self.assertNotIn('fixture-secret',json.dumps(report));self.assertNotIn('awin1.com',json.dumps(report));self.assertNotIn('fixture-private',json.dumps(report));self.assertNotIn('candidate_examples',capture.getvalue());self.assertNotIn('/product/',capture.getvalue());self.assertNotIn('Camping Picknickdecke',capture.getvalue())
            # Changed original title and exact wrong variant are not claimed reviewed.
            for changed in (dict(bottle,title='Neue Flasche Beschreibung'),dict(bottle,url=link.replace('48184420270425','48184420270426'))):
                self.assertEqual(s.compute_title_coverage([changed])['eligible']['locales']['ar']['literal_fallback_review'],1)
            variant_conflict=s.compute_title_coverage([bottle,dict(bottle,url=link.replace('48184420270425','48184420270426'))]);self.assertEqual(variant_conflict['eligible']['locales']['ar']['invalid_or_conflict'],1)
            large=s.compute_title_coverage([row(n,'Unbekannter Titel '+str(n)) for n in range(100,130)]);self.assertEqual(len(large['eligible']['candidate_examples']),12)
            # The normal owner /ops consumes only the cached snapshot, never computes on request.
            with patch.object(s,'compute_title_coverage',side_effect=AssertionError('must not rerun')),s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start();c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    c.request('GET','/ops');resp=c.getresponse();self.assertNotIn('title_coverage',resp.read().decode())
                    c.request('GET','/ops',headers={'Cookie':'acpreview='+s.token('fixture-private')});resp=c.getresponse();self.assertEqual(resp.status,200);self.assertEqual(json.loads(resp.read())['title_coverage'],report)
                finally:c.close();httpd.shutdown()
            # An earlier result is not silently reused if the computation fails.
            with patch.object(s,'compute_title_coverage',side_effect=ValueError('password=do-not-log')),contextlib.redirect_stdout(capture):s.refresh_title_coverage()
            self.assertEqual(s.title_coverage_snapshot()['state'],'error');self.assertNotIn('password=do-not-log',capture.getvalue())

    def test_actual_refresh_cycle_computes_title_coverage_once(self):
        import contextlib,io
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests()
        row=fx.member(title="Unbekannter Titel",gtin="",offer_id="122456:123")
        with patch.dict(os.environ,fx.config(),clear=True),patch.dict(s._sync_rows,{"awin":[]}),patch.dict(s._sync_state,{"awin":{"state":"not_configured"}}),patch.object(s,"_title_coverage",{"state":"not_calculated"}),patch.object(s,"awin_refresh",return_value=[row]) as feed,patch.object(s,"refresh_title_coverage",wraps=s.refresh_title_coverage) as audit,patch.object(s,"download") as download,contextlib.redirect_stdout(io.StringIO()):
            s.refresh_cycle();feed.assert_called_once();audit.assert_called_once();download.assert_not_called()
            out=s.title_coverage_snapshot();self.assertEqual(out["source_sync_state"],"ok");self.assertEqual(out["eligible"]["unique_products"],1);self.assertEqual(out["eligible"]["locales"]["hi"]["literal_fallback_review"],1)
            self.assertEqual(s.approved_offers()[0]["title"],row["title"])

    def test_exact_bottle_display_title_catalog_home_detail_search_all_languages(self):
        import html,http.client,json,re,threading
        from urllib.parse import urlencode,parse_qs,urlsplit
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests();original=s.europe.DETAIL_BOTTLE_TITLES['de']
        destination='https://rockbrosbike.de/products/rockbros-trinkflasche-faltbare-wasserflasche-500ml-fur-laufen-wandern-radfahren?variant=48184420270425'
        link='https://www.awin1.com/cread.php?'+urlencode({'awinmid':'122456','awinaffid':'3184717','ued':destination})
        row=fx.member(gtin='720073146978',title=original,brand='ROCKBROS',category='sports',stock_status='in_stock',price_cents=1399,shipping_cents=None,url=link)
        path=s.product_path(row);self.assertEqual(path,'/product/e22f9fad7cee24ca7c76cbde');ref='ac1-122456-de-web-'+path.split('/')[-1]
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(AC_AWIN_CLICKREF_COHORT=path.split('/')[-1]),clear=True),patch.dict(s._sync_rows,{'awin':[row]}),patch.dict(s._sync_state,{'awin':{'state':'ready'}}),patch.object(s,'_first_sync_complete',ready),patch.object(s,'_product_index',None),patch.object(s.europe,'record'):
            self.assertEqual(set(s.europe.DETAIL_BOTTLE_TITLES),set(s.europe.LANGS))
            for bad in (dict(row,gtin='720073146977'),dict(row,shop='Other shop'),dict(row,merchant_id='17430'),dict(row,market='AT'),dict(row,currency='USD'),dict(row,_member=False),dict(row,title='changed source title'),dict(row,checked_at='2020-01-01T00:00:00Z'),dict(row,url=link.replace('48184420270425','48184420270426')),dict(row,url=link.replace('rockbrosbike.de','other.invalid')),dict(row,url=link+'&ued=duplicate'),dict(row,url=fx.member()['url'])):
                self.assertEqual(s.verified_bottle_titles(bad),{})
                self.assertEqual(s.localized_offer_title(bad,'ar'),bad['title'])
            self.assertEqual(s.localized_offer_title(row,'unsupported'),original)
            # Existing translated/unreviewed title mechanics remain in place for all other offers.
            self.assertEqual(s.localized_offer_title(dict(row,gtin='720073146977',title='unreviewed original title'),'ar'),'unreviewed original title')
            with s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start();c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    def get(p):
                        c.request('GET',p);reply=c.getresponse();out=reply.read().decode();self.assertEqual(reply.status,200,p);return reply,out
                    for lang,title in s.europe.DETAIL_BOTTLE_TITLES.items():
                        escaped=html.escape(title,quote=True);suffix='' if lang=='de' else '?lang='+lang
                        _,home=get('/'+lang); self.assertIn('<bdi>'+escaped+'</bdi>',home,lang)
                        # Search by localized wording (not AC name), as well as the unchanged source wording.
                        _,catalog=get('/produkte?'+urlencode({'buy':'1','lang':lang,'q':title}));self.assertIn('<h2>'+escaped+'</h2>',catalog,lang);self.assertIn(path+suffix,catalog)
                        _,catalog_orig=get('/produkte?'+urlencode({'buy':'1','lang':lang,'q':original}));self.assertIn('<h2>'+escaped+'</h2>',catalog_orig,lang)
                        reply,detail=get(path+suffix);self.assertIn('<title>'+escaped+' | AC GlobalShop</title>',detail)
                        self.assertIn('content="'+escaped+' | AC GlobalShop"',detail)
                        self.assertIn('rel="canonical" href="'+s.PUBLIC_URL.rstrip('/')+path+'"',detail)
                        h1=re.search(r'<h1>(.*?)</h1>',detail,re.S).group(1);self.assertEqual(html.unescape(re.sub('<[^>]+>','',h1)),title)
                        nav=re.search(r'<nav[^>]*>.*?</nav>',detail,re.S).group(0);self.assertIn(escaped,nav)
                        if lang!='de':
                            self.assertNotEqual(title,original);self.assertIn('<bdi lang="de">'+html.escape(original)+'</bdi>',detail)
                        blocks=[json.loads(raw) for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>',detail,re.S)]
                        product=next(x for x in blocks if x['@type']=='Product');crumb=next(x for x in blocks if x['@type']=='BreadcrumbList')
                        self.assertEqual(product['name'],title);self.assertEqual(product['gtin'],'720073146978');self.assertEqual(product['offers']['price'],'13.99');self.assertEqual(product['offers']['priceCurrency'],'EUR');self.assertEqual(product['offers']['seller']['name'],'ROCKBROS');self.assertEqual(crumb['itemListElement'][-1]['name'],title)
                        self.assertIn('class="buyer-guide"',detail);self.assertIn('35210027001',detail)
                        a=re.search(r'<a class="buy"[^>]*id="affiliate-offer-link"[^>]*>',detail).group();attr=lambda key:html.unescape(re.search(r'\b'+key+r'="([^"]+)"',a).group(1))
                        no=parse_qs(urlsplit(attr('data-opt-out-url')).query);yes=parse_qs(urlsplit(attr('data-opt-in-url')).query)
                        self.assertEqual(attr('href'),attr('data-opt-out-url'));self.assertEqual(yes.pop('clickref'),[ref]);self.assertNotIn('clickref',no);self.assertEqual(no.pop('cons'),['0']);self.assertEqual(yes.pop('cons'),['1']);self.assertEqual(no,yes);self.assertEqual(no['ued'],[destination])
                    _,blocked=get(path+'?lang=ar&delivery=MX');self.assertNotIn('id="affiliate-offer-link"',blocked);self.assertNotIn('class="buyer-guide"',blocked)
                finally:c.close();httpd.shutdown()
            self.assertEqual(row['title'],original);self.assertEqual(row['url'],link)

    def test_bottle_guide_exact_variant_all_customer_routes_preserves_clickref(self):
        import html,http.client,re,threading
        from urllib.parse import urlencode,urlsplit,parse_qs
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests()
        destination='https://rockbrosbike.de/products/rockbros-trinkflasche-faltbare-wasserflasche-500ml-fur-laufen-wandern-radfahren?variant=48184420270425'
        link='https://www.awin1.com/cread.php?'+urlencode({'awinmid':'122456','awinaffid':'3184717','ued':destination})
        row=fx.member(gtin='720073146978',title='ROCKBROS Trinkflasche Faltbare Wasserflasche 500ml für Laufen Wandern Radfahren',brand='ROCKBROS',category='sports',stock_status='in_stock',price_cents=1399,shipping_cents=None,url=link)
        path=s.product_path(row); self.assertEqual(path,'/product/e22f9fad7cee24ca7c76cbde')
        cohort=path.split('/')[-1];ref='ac1-122456-de-web-'+cohort
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(AC_AWIN_CLICKREF_COHORT=cohort),clear=True),patch.dict(s._sync_rows,{'awin':[row]}),patch.dict(s._sync_state,{'awin':{'state':'ready'}}),patch.object(s,'_first_sync_complete',ready),patch.object(s,'_product_index',None):
            self.assertTrue(s.affiliate_purchase_allowed(row));self.assertEqual(set(s.europe.DETAIL_BOTTLE_GUIDE),set(s.europe.LANGS))
            for bad in (dict(row,gtin='720073146977'),dict(row,shop='other shop'),dict(row,market='AT'),dict(row,currency='USD'),dict(row,_member=False),dict(row,merchant_id='17430'),dict(row,url=link.replace('48184420270425','48184420270426')),dict(row,url=link.replace('rockbrosbike.de','example.invalid')),dict(row,url=link+'&ued=duplicate'),dict(row,url=link.replace('48184420270425','48184420270425%26variant%3D48184420270426')),dict(row,checked_at='2020-01-01T00:00:00Z'),dict(row,url=fx.member()['url'])):
                self.assertNotIn('35210027001',s.verified_buyer_guide(bad))
            self.assertEqual(s.verified_buyer_guide(row,'unsupported'),'')
            malicious=dict(s.europe.DETAIL_BOTTLE_GUIDE['en'],heading='<script>alert(1)</script>')
            with patch.dict(s.europe.DETAIL_BOTTLE_GUIDE,{'en':malicious}):
                content=s.verified_buyer_guide(row,'en');self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;',content);self.assertNotIn('<script>',content)
            with s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start();c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    def get(p):
                        c.request('GET',p);reply=c.getresponse();out=reply.read().decode();self.assertEqual(reply.status,200,p);return reply,out
                    for lang,copy in s.europe.DETAIL_BOTTLE_GUIDE.items():
                        _,catalog=get('/produkte?buy=1&lang='+lang);suffix='' if lang=='de' else '?lang='+lang
                        self.assertIn(path+suffix,catalog)
                        reply,detail=get(path+suffix);self.assertEqual(detail.count('class="buyer-guide"'),1,lang)
                        section=re.search(r'<section class="buyer-guide".*?</section>',detail,re.S).group(0)
                        self.assertIn('lang="'+lang+'"',section);self.assertIn('dir="'+('rtl' if lang=='ar' else 'ltr')+'"',section)
                        for value in [copy['heading'],copy['note']]+copy['points']:self.assertIn(html.escape(value,quote=True),section,lang)
                        self.assertEqual(section.count('<li>'),4);self.assertNotIn('href=',section);self.assertNotIn('€',section);self.assertNotIn('<script',section)
                        self.assertIn('rel="canonical" href="'+s.PUBLIC_URL.rstrip('/')+path+'"',detail);self.assertIn('index, follow',reply.getheader('X-Robots-Tag'))
                        a=re.search(r'<a class="buy"[^>]*id="affiliate-offer-link"[^>]*>',detail).group()
                        attr=lambda key:html.unescape(re.search(r'\b'+key+r'="([^"]+)"',a).group(1))
                        q0=parse_qs(urlsplit(attr('data-opt-out-url')).query);q1=parse_qs(urlsplit(attr('data-opt-in-url')).query)
                        self.assertEqual(attr('href'),attr('data-opt-out-url'));self.assertEqual(q1.pop('clickref'),[ref]);self.assertNotIn('clickref',q0)
                        self.assertEqual(q0.pop('cons'),['0']);self.assertEqual(q1.pop('cons'),['1']);self.assertEqual(q0,q1)
                        self.assertEqual(q0['ued'],[destination]);self.assertEqual(q0['awinmid'],['122456']);self.assertEqual(q0['awinaffid'],['3184717'])
                    _,blocked=get(path+'?lang=es&delivery=MX');self.assertNotIn('id="affiliate-offer-link"',blocked);self.assertNotIn('class="buyer-guide"',blocked)
                    _,blocked_de=get(path+'?delivery=MX');self.assertNotIn('id="affiliate-offer-link"',blocked_de);self.assertNotIn('class="buyer-guide"',blocked_de)
                finally:c.close();httpd.shutdown()

    @patch.object(s, "_GETGOODS_ACCESS_HOLD", False)  # healthy merchant fixture; production hold covered independently
    def test_awin_clickref_cohort_consent_partner_identity_and_report(self):
        from test_server import StartupPartnerTests
        from urllib.parse import parse_qs,urlsplit, urlencode
        import awin_clickref as refs
        fx=StartupPartnerTests()
        r=fx.member(gtin="6938692434947",url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p=123&campaign=existing&extra=one%26two&CONS=1&gdpr=1")
        destination="https://rockbrosbike.de/products/100-wasserdichte-lenkertasche-1-3l-as-160?variant=57406760091993"
        c=fx.member(gtin="8581708543577",url="https://www.awin1.com/cread.php?"+urlencode({"awinmid":"122456","awinaffid":"3184717","ued":destination}))
        a=fx.member(merchant_id="17430",market="AT",shop="getgoods",gtin="6938692434947",offer_id="17430:999",url="https://www.awin1.com/pclick.php?a=3184717&m=17430&p=999")
        ids=','.join(s.product_path(row).split('/')[-1] for row in (r,c,a))
        with patch.dict(os.environ,fx.config(AC_AWIN_CLICKREF_COHORT=ids),clear=True):
            expected=set()
            for row in (r,c,a):
                self.assertTrue(s.affiliate_purchase_allowed(row))
                off,on=s.affiliate_consent_urls(row)
                q0=parse_qs(urlsplit(off).query,keep_blank_values=True);q1=parse_qs(urlsplit(on).query,keep_blank_values=True)
                ref=q1.pop('clickref')[0];expected.add(ref)
                self.assertLessEqual(len(ref),50);self.assertRegex(ref,r'^[a-z0-9-]+$')
                self.assertEqual(q0.pop('cons'),['0']);self.assertEqual(q1.pop('cons'),['1']);self.assertEqual(q0,q1)
                self.assertNotIn('CONS',q0);self.assertNotIn('gdpr',q0)
                decoded=refs.parse_ref(ref,row['merchant_id'],refs.cohort(ids));self.assertEqual(decoded['product_path'],s.product_path(row));self.assertEqual(decoded['merchant_market'],row['market']);self.assertEqual(decoded['channel'],'web')
                self.assertIsNone(refs.parse_ref(ref,row['merchant_id'],frozenset()));self.assertIsNone(refs.parse_ref(ref,'000000',refs.cohort(ids)));self.assertIsNone(refs.parse_ref(ref+'-extra',row['merchant_id'],refs.cohort(ids)))
                self.assertEqual(s.affiliate_consent_urls(dict(row,title='changed',price_cents=9999))[1].split('clickref=')[-1],on.split('clickref=')[-1])
                if row is c: self.assertLess(on.index('clickref='),on.index('ued='))
                # Existing partner-defined ClickRef family is never overwritten, duplicated or removed.
                for parameter in ('clickref=partner','ClickRef=partner','clickref1=partner','clickref2=partner','clickref=','CLICKREF=partner&clickref=another'):
                    old=dict(row,url=row['url']+'&'+parameter)
                    self.assertEqual(s.affiliate_consent_urls(old),(s.consent_link(old['url'],0),s.consent_link(old['url'],1)))
                duplicate=dict(row,url=row['url']+'&extra=duplicate&EXTRA=duplicate')
                self.assertNotIn('clickref=',s.affiliate_consent_urls(duplicate)[1])
                blocked=dict(row,_member=False);self.assertNotIn('clickref=',s.affiliate_consent_urls(blocked)[1]);self.assertNotIn('id="affiliate-offer-link"',s.affiliate_choice_html(blocked))
                self.assertNotIn('clickref=',refs.insert_ref('https://merchant.example/item?cons=1',ref))
                self.assertNotIn('clickref=',refs.insert_ref(off,ref))
                self.assertNotIn('clickref=',refs.insert_ref('https://www.awin1.com/awclick.php?cons=1',ref))
            self.assertEqual(len(expected),3)
            foreign='https://www.awin1.com/pclick.php?a=3184717&m=122456&p=99999'
            self.assertEqual(s.affiliate_consent_urls(r,foreign),s.affiliate_consent_urls(r))
            privacy=s.preview_legal_page('/datenschutz').decode();self.assertIn('ClickRef',privacy);self.assertIn('keine solche Referenz',privacy)
            self.assertEqual(refs.cohort(ids+','+ids.split(',')[0]),frozenset());self.assertEqual(refs.cohort('bad'),frozenset())
            self.assertEqual(refs.cohort(','.join(f'{i:024x}' for i in range(5001))),frozenset())
            for raw in ('','invalid',s.product_path(c).split('/')[-1]):
                with patch.dict(os.environ,{'AC_AWIN_CLICKREF_COHORT':raw}): self.assertNotIn('clickref=',s.affiliate_consent_urls(r)[1])

    def test_awin_clickref_real_product_route_all_languages_no_raw_input(self):
        import html,http.client,re,threading
        from urllib.parse import urlencode,parse_qs,urlsplit
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests()
        dest="https://rockbrosbike.de/products/100-wasserdichte-lenkertasche-1-3l-as-160?variant=57406760091993"
        link="https://www.awin1.com/cread.php?"+urlencode({"awinmid":"122456","awinaffid":"3184717","ued":dest})
        r=fx.member(gtin="8581708543577",title="Lenkertasche AS-160",brand="ROCKBROS",category="sports",stock_status="in_stock",price_cents=3399,shipping_cents=499,shipping_country="DE",url=link)
        path=s.product_path(r);tag='ac1-122456-de-web-'+path.split('/')[-1];ready=threading.Event();ready.set()
        with patch.dict(os.environ,fx.config(AC_AWIN_CLICKREF_COHORT=path.split('/')[-1]),clear=True),patch.dict(s._sync_rows,{"awin":[r]}),patch.dict(s._sync_state,{"awin":{"state":"ready"}}),patch.object(s,"_first_sync_complete",ready),patch.object(s,"_product_index",None):
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start();c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    def get(p):
                        c.request('GET',p,headers={'Referer':'https://example.invalid/?user=private','User-Agent':'fixture-person'});reply=c.getresponse();out=reply.read().decode();self.assertEqual(reply.status,200);return out
                    for lang in s.europe.LANGS:
                        page=get(path+'?lang='+lang+'&delivery=DE&campaign=private-email&clickref=raw-value');section=re.search(r'<a class="buy"[^>]*id="affiliate-offer-link"[^>]*>',page).group()
                        attr=lambda key:html.unescape(re.search(r'\b'+key+r'="([^"]+)"',section).group(1))
                        off=attr('data-opt-out-url');on=attr('data-opt-in-url');self.assertEqual(attr('href'),off)
                        self.assertNotIn('clickref=',off);self.assertNotIn('private-email',on);self.assertNotIn('raw-value',on);self.assertNotIn('fixture-person',on)
                        q0=parse_qs(urlsplit(off).query);q1=parse_qs(urlsplit(on).query);self.assertEqual(q1.pop('clickref'),[tag]);self.assertEqual(q0.pop('cons'),['0']);self.assertEqual(q1.pop('cons'),['1']);self.assertEqual(q0,q1)
                        actual_dest=dest.replace('/products/','/'+lang+'/products/') if lang in ('en','fr') else dest
                        self.assertEqual(q0['ued'],[actual_dest]);self.assertEqual(q0['awinaffid'],['3184717']);self.assertEqual(q0['awinmid'],['122456'])
                    blocked=get(path+'?lang=es&delivery=MX');self.assertNotIn('id="affiliate-offer-link"',blocked);self.assertNotIn(tag,blocked)
                    catalog=get('/produkte?buy=1&lang=ar');self.assertNotIn(tag,catalog);self.assertIn(path,catalog)
                finally:c.close();httpd.shutdown()

    def test_phone_guide_exact_variant_all_customer_routes(self):
        import html, http.client, re, threading
        from urllib.parse import urlencode
        from test_server import StartupPartnerTests
        fixture=StartupPartnerTests()
        dest="https://rockbrosbike.de/products/fahrrad-handyhalterung-360-drehbar-fur-4-5-7-2-zoll?variant=54687611552089"
        link="https://www.awin1.com/cread.php?"+urlencode({"awinmid":"122456","awinaffid":"3184717","ued":dest})
        row=fixture.member(gtin="6938692434947",title="Fahrrad Handyhalterung 360° Drehbar für 4,5-7,2 Zoll - Schwarz",brand="ROCKBROS",category="sports",stock_status="in_stock",price_cents=1699,shipping_cents=None,url=link)
        self.assertEqual(s.product_path(row),"/product/2e6b15e673411ee066435fc9")
        other=fixture.member(gtin="8581708543577",title="Lenkertasche AS-160",brand="ROCKBROS",category="sports",offer_id="122456:456")
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,fixture.config(),clear=True),patch.dict(s._sync_rows,{"awin":[row,other]}),patch.dict(s._sync_state,{"awin":{"state":"ready"}}),patch.object(s,"_first_sync_complete",ready),patch.object(s,"_product_index",None):
            self.assertEqual(set(s.europe.DETAIL_PHONE_GUIDE),set(s.europe.LANGS))
            self.assertTrue(s.affiliate_purchase_allowed(row))
            for changed in (dict(row,gtin="6938692434930"),dict(row,shop="different seller"),dict(row,market="AT"),dict(row,_member=False),dict(row,url=link.replace("54687611552089","54687611519321")),dict(row,url=link.replace("rockbrosbike.de","other.de")),dict(row,url=link+"&ued=other"),dict(row,url=fixture.member()["url"])):
                self.assertNotIn("25210030001",s.verified_buyer_guide(changed))
            malicious=dict(s.europe.DETAIL_PHONE_GUIDE["en"],heading='<script>alert(1)</script>')
            with patch.dict(s.europe.DETAIL_PHONE_GUIDE,{"en":malicious}):
                text=s.verified_buyer_guide(row,"en")
                self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;",text)
                self.assertNotIn("<script>",text)
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    def get(path):
                        c.request("GET",path);reply=c.getresponse();body=reply.read().decode();self.assertEqual(reply.status,200,path);return reply,body
                    for lang,copy in s.europe.DETAIL_PHONE_GUIDE.items():
                        suffix="" if lang=="de" else "?lang="+lang
                        # Link is present in real customer catalog and detail reachable via that href.
                        _,catalog=get("/produkte?buy=1&lang="+lang)
                        path=s.product_path(row)+suffix
                        self.assertIn(path,catalog)
                        reply,detail=get(path)
                        self.assertEqual(detail.count('class="buyer-guide"'),1)
                        section=re.search(r'<section class="buyer-guide".*?</section>',detail,re.S).group(0)
                        self.assertIn('lang="'+lang+'"',section)
                        self.assertIn('dir="'+("rtl" if lang=="ar" else "ltr")+'"',section)
                        for value in [copy["heading"],copy["intro"],copy["note"]]+copy["points"]:
                            self.assertIn(html.escape(value,quote=True),section,lang)
                        self.assertEqual(section.count("<li>"),4)
                        self.assertNotIn("href=",section);self.assertNotIn("<script",section);self.assertNotIn("€",section)
                        self.assertIn('rel="canonical" href="'+s.PUBLIC_URL.rstrip("/")+s.product_path(row)+'"',detail)
                        self.assertIn("index, follow",reply.getheader("X-Robots-Tag"))
                        self.assertIn('id="affiliate-offer-link"',detail);self.assertIn("cons=0",detail);self.assertIn("cons=1",detail)
                        self.assertIn('6938692434947',detail)
                        self.assertIn("16,99",detail if lang=="de" else detail.replace("16.99","16,99"))
                    _,blocked=get(s.product_path(row)+"?lang=es&delivery=MX")
                    self.assertNotIn('id="affiliate-offer-link"',blocked)
                    _,prior=get(s.product_path(other)+"?lang=en")
                    self.assertIn(s.europe.DETAIL_AS160_GUIDE["en"][0],prior)
                    self.assertNotIn("25210030001",prior)
                finally:c.close();httpd.shutdown()

    def test_verified_retailer_locale_mapping_preserves_offer_and_tracking(self):
        from urllib.parse import urlencode,urlsplit,parse_qs
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests()
        destination="https://rockbrosbike.de/products/100-wasserdichte-lenkertasche-1-3l-as-160?variant=57406760091993"
        link="https://www.awin1.com/cread.php?"+urlencode({"awinmid":"122456","awinaffid":"3184717","ued":destination,"clickref":"fixture"})
        row=fx.member(title="100% wasserdichte Lenkertasche 1,3L - AS-160",brand="ROCKBROS",gtin="8581708543577",category="sports",price_cents=3399,url=link)
        with patch.dict(os.environ,fx.config(),clear=True):
            self.assertTrue(s.affiliate_purchase_allowed(row))
            for lang in ("en","fr"):
                local,matched,verified=s.verified_locale_destination(row,lang)
                self.assertTrue(matched and verified)
                q=parse_qs(urlsplit(local).query)
                self.assertEqual(q["ued"],[destination.replace("/products/","/"+lang+"/products/")])
                self.assertEqual(q["awinaffid"],["3184717"]);self.assertEqual(q["awinmid"],["122456"]);self.assertEqual(q["clickref"],["fixture"])
                for consent in (0,1):
                    self.assertEqual(parse_qs(urlsplit(s.consent_link(local,consent)).query)["cons"],[str(consent)])
            for lang in ("es","it","nl","pl","pt","ar","hi"):
                self.assertEqual(s.verified_locale_destination(row,lang),(link,False,True))
                page=s.localized_product_detail(row,[row],[row],lang).decode()
                self.assertIn('retailer-language-note',page)
            self.assertEqual(s.verified_locale_destination(row,"de"),(link,True,True))
            for changed in (dict(row,gtin="unknown"),dict(row,url=link.replace("57406760091993","57406760091994")),dict(row,url=link.replace("rockbrosbike.de","other.de")),dict(row,_member=False)):
                self.assertEqual(s.verified_locale_destination(changed,"es")[0],changed["url"])
                self.assertFalse(s.verified_locale_destination(changed,"en")[1])

    def test_full_product_language_journey_over_http(self):
        import http.client,threading
        from test_server import StartupPartnerTests
        fx=StartupPartnerTests()
        row=fx.member(title="100% wasserdichte Lenkertasche 1,3L - AS-160",brand="ROCKBROS",gtin="8581708543577",category="sports",price_cents=3399,shipping_cents=None,stock_status="in_stock")
        second=fx.member(title="0,9L Fahrrad Oberrohrtasche Wasserdicht Drehverschluss - Schwarz",brand="ROCKBROS",gtin="17908825",category="sports",price_cents=3699,shipping_cents=None,stock_status="in_stock",offer_id="122456:124")
        ready=threading.Event();ready.set()
        path=s.product_path(row)
        with patch.dict(os.environ,fx.config(),clear=True),patch.dict(s._sync_rows,{"awin":[row,second]}),patch.dict(s._sync_state,{"awin":{"state":"ready"}}),patch.object(s,"_first_sync_complete",ready),patch.object(s,"_product_index",None):
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection(*httpd.server_address,timeout=5)
                try:
                    def get(url):
                        c.request("GET",url);reply=c.getresponse();body=reply.read().decode()
                        self.assertEqual(reply.status,200,url);return body
                    for lang,copy in s.europe.DETAIL_I18N.items():
                        home=get("/"+lang)
                        self.assertIn(path+"?lang="+lang,home,lang)
                        catalog=get("/produkte?buy=1&lang="+lang)
                        self.assertIn(path+"?lang="+lang,catalog,lang)
                        detail=get(path+"?lang="+lang)
                        self.assertIn('<html lang="'+lang+'" dir="'+("rtl" if lang=="ar" else "ltr")+'"',detail)
                        self.assertIn(s.europe.localized_product_title(row["title"],lang),detail)
                        self.assertIn(copy["shipping"],detail)
                        self.assertIn(copy["availability"],detail)
                        self.assertIn(copy["selected"],detail)
                        self.assertIn(copy["offer"],detail)
                        self.assertIn("8581708543577",detail)
                        self.assertIn('href="/produkte?lang='+lang+'"',detail)
                        self.assertIn(s.product_path(second)+"?lang="+lang,detail)
                        self.assertIn('id="affiliate-offer-link"',detail)
                        self.assertIn("cons=0",detail);self.assertIn("cons=1",detail)
                        self.assertIn(s.awin_consent.COPY[lang][3],detail)
                        self.assertIn(s.awin_consent.COPY[lang][4],detail)
                        self.assertNotIn("Preis und Versand im Überblick",detail)
                        self.assertNotIn("Warenpreis",detail)
                        self.assertNotIn("Dein ausgewähltes Angebot",detail)
                        self.assertIn('rel="canonical" href="'+s.PUBLIC_URL.rstrip("/")+path+'"',detail)
                    blocked=get(path+"?lang=es&delivery=MX")
                    self.assertNotIn('id="affiliate-offer-link"',blocked)
                    self.assertIn(s.europe.DETAIL_I18N["es"]["preview"],blocked)
                    german=get(path)
                    self.assertIn("Preis und Versand im Überblick",german)
                    self.assertIn('id="affiliate-offer-link"',german)
                finally: c.close();httpd.shutdown()

    def test_live_shelf_titles_localized_with_exact_identity_and_search(self):
        titles=[
          "0,9L Fahrrad Oberrohrtasche Wasserdicht Drehverschluss - Schwarz",
          "100% wasserdichte Lenkertasche 1,3L - AS-160",
          "100% Wasserdichtes Fahrrad Rahmentasche Dreiecktasche 1.9L AS-152 RideMate",
          "100% Wasserdichtes Fahrrad Satteltasche 13L AS-157 RideMate",
          "100% Wasserdichtes Fahrradtasche Lenkertasche 8L AS-154 RideMate",
          "100% Wasserdichtes Gepäckträgertasche Gepäckträger für Vordergabel 7L AS-156 RideMate - Eine Tasche + Fahrrad-Gepäckträger",
          "100% Wasserdichtes Gepäckträgertasche Gepäckträger für Vordergabel 7L AS-156 RideMate - Nur Eine Tasche",
          "100% Wasserdichtes Gepäckträgertasche Gepäckträger für Vordergabel 7L AS-156 RideMate - Zwei Taschen",
          "100% Wasserdichtes Gepäckträgertasche Gepäckträger für Vordergabel 7L AS-156 RideMate - Zwei Taschen + Zwei Fahrrad-Gepäckträger",
          "100% Wasserdichtes Oberrohrtasche 1L AS-151 RideMate",
          "15L-20L Fahrrad Gepäckträgertasche 3-in-1 - Grün",
          "15L-20L Fahrrad Gepäckträgertasche 3-in-1 - Schwarz",
          "15L-20L Fahrrad Gepäckträgertasche 3-in-1 - Vollreflektierend",
          "16 in 1 Fahrradwerkzeug Mini Tool Set Reifenheber mit Ratschenschlüssel",
          "17L Outdoor Rucksack mit 2L Hydration Bladder",
          "1L Isolier-Feedbag fürs Bikepacking – Trinkflaschenhalter & Provianttasche inkl. Schultergurt",
          "2-in-1 Fahrradbrille: Polarisiert und Selbsttönend",
          "2-in-1 Fahrradtasche Set Wasserabweisend - Blau",
          "2-in-1 Fahrradtasche Set Wasserabweisend - Khaki",
          "2-in-1 Fahrradtasche Set Wasserabweisend - Olivgrün",
          "2-in-1 Fahrradtasche Set Wasserabweisend - Schwarz",
          "2-in-1 Fahrradtasche Set Wasserabweisend - Weiß",
          "2-in-1 Kinder Halstuch & Mütze Doppelseitig Schlauchschal Wärmende Halswärmer Multifunktionstuch - Blau",
          "2-in-1 Kinder Halstuch & Mütze Doppelseitig Schlauchschal Wärmende Halswärmer Multifunktionstuch - Braun",
          "2-in-1 Kinder Halstuch & Mütze Doppelseitig Schlauchschal Wärmende Halswärmer Multifunktionstuch - Gelb",
          "2-in-1 Kinder Halstuch & Mütze Doppelseitig Schlauchschal Wärmende Halswärmer Multifunktionstuch - Rosa",
          "2-in-1 Lenkertasche Wasserabweisend mit Schultergurt 1,5L",
          "2-in-1 Lenkertasche Wasserabweisend mit Schultergurt 1.5L",
          "2-in-1 Oberrohrtasche Wasserabweisend mit Schultergurt 0,9L",
          "2-in-1 Rahmentasche Wasserabweisend mit Schultergurt 0.7L",
          "3 in 1 Wasserdicht Gepäckträgertasche Rucksack Umhängetasche 18L",
          "3in1 Fahrradtasche für Gepäckträger 11-16L Volumen - Grün",
          "3in1 Fahrradtasche für Gepäckträger 11-16L Volumen - Schwarz",
          "7A Antibakterielle Fahrradsocken 2 Paar - Schwarz / S(35-38)",
          "7A Antibakterielle Fahrradsocken 2 Paar - Weiß / M(39-42)",
          "8-in-1 Mini-Fahrrad-Ratsche Multitool",
          "A8 Fahrradpumpe Elektrisch Luftpumpe 150PSI - Grau(A8)",
          "ACS - 16 Zoll - Faltrad - Grün",
          "ACS - 16 Zoll - Faltrad - Orange",
          "ACS - 16 Zoll - Faltrad - Rosa",
          "Adaptive Selbsttönende Sportsonnenbrille (UV400) - Blau",
          "Adaptive Selbsttönende Sportsonnenbrille (UV400) - Durchsichtig",
          "Adaptive Selbsttönende Sportsonnenbrille (UV400) - Rosa",
          "AERIX Aluminium-Rennrad - Grün / L (Körpergröße 170–175 cm)",
          "AERIX Aluminium-Rennrad - Grün / M (Körpergröße 165–170 cm)",
          "AERIX Aluminium-Rennrad - Grün / S (Körpergröße 160–165 cm)",
          "AERIX Aluminium-Rennrad - Grün / XL (Körpergröße ab 175 cm)",
          "AERIX Aluminium-Rennrad - Schwarz / L (Körpergröße 170–175 cm)",
          "Fahrrad Handyhalterung 360° Drehbar für 4,5-7,2 Zoll - Schwarz",
          "Fahrrad Handyhalterung 360° Drehbar für 4,5-7,2 Zoll - Grau",
          "Fahrrad Handyhalterung 360° Drehbar für 4,5-7,2 Zoll - Orange"
        ]
        self.assertEqual(len(titles),51)
        for title in titles:
            self.assertEqual(s.europe.localized_product_title(title,"de"),title)
            for lang in s.europe.TITLE_LANGS:
                with self.subTest(title=title,lang=lang):
                    self.assertNotEqual(s.europe.localized_product_title(title,lang),title)
        screenshot=titles[0]
        self.assertIn("Bolsa de tubo superior",s.europe.localized_product_title(screenshot,"es"))
        self.assertIn("0,9 L",s.europe.localized_product_title(screenshot,"es"))
        self.assertIn("Negro",s.europe.localized_product_title(screenshot,"es"))
        self.assertIn("AS-160",s.europe.localized_product_title(titles[1],"es"))
        self.assertEqual(s.europe.localized_product_title("unreviewed original title","es"),"unreviewed original title")
        rows=[offer(title=screenshot,brand="ROCKBROS"),offer(title="unreviewed original title",brand="")]
        with patch.dict(os.environ,env(AC_STUDY_MODE="yes"),clear=True),patch.object(s,"approved_offers",return_value=rows),patch.object(s,"affiliate_purchase_allowed",return_value=False):
            page=s.international_catalog_page({"lang":["es"],"buy":["0"]},full=True).decode()
            self.assertIn("Bolsa de tubo superior",page)
            self.assertIn("source-title-note",page)
            self.assertNotIn("<h2>"+screenshot+"</h2>",page)
            found=s.international_catalog_page({"lang":["es"],"q":["bolsa de tubo superior"],"buy":["0"]},full=True).decode()
            self.assertIn("Bolsa de tubo superior",found)
            self.assertNotIn("<h2>unreviewed original title</h2>",found)
    def test_no_repeated_awin_banner_preserves_choice(self):
        for lang in s.europe.LANGS:
            page=s.awin_consent.decorate(b'<html><head></head><body><main>shop</main></body></html>',lang).decode()
            self.assertNotIn('class="ac-awin-disclosure"',page)
            self.assertIn('id="ac-awin-panel"',page)
            self.assertIn(s.awin_consent.COPY[lang][3],page)
            self.assertIn(s.awin_consent.COPY[lang][4],page)
            self.assertIn('id="ac-awin-settings"',page)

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

class ReviewedFamilyBatchTests(unittest.TestCase):
    def test_exact_variant_batch_all_locales(self):
        import europe
        batch={raw:(family,v) for raw,(family,v) in europe.CARD_LABEL_MATCHES.items() if family.startswith("batch-") and not family.startswith(("batch-second-","batch-third-","batch-fourth-"))}
        self.assertEqual(len(batch),49)
        self.assertEqual(len({f for f,v in batch.values()}),24)
        self.assertFalse(set(batch)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in batch.items():
            by_family.setdefault(family,[]).append(raw)
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertTrue(label and label!=raw,(raw,lang))
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("Elastic Interface®","ROCKBROS","SHOWDOW","TT-16","UV400","CO2","Presta","Schrader","USB","PC+ABS","Magic Arm"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token))
                if variant:
                    self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
        for names in by_family.values():
            for lang in europe.LANGS:
                self.assertEqual(len(set(europe.localized_product_title(raw,lang) for raw in names)),len(names),(lang,names))

class ReviewedSecondFamilyBatchTests(unittest.TestCase):
    def test_exact_variant_batch_all_locales(self):
        import europe
        batch={raw:(family,v) for raw,(family,v) in europe.CARD_LABEL_MATCHES.items() if family.startswith("batch-second-")}
        self.assertEqual(len(batch),83)
        self.assertEqual(len({f for f,v in batch.values()}),26)
        self.assertFalse(set(batch)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in batch.items():
            by_family.setdefault(family,[]).append(raw)
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertTrue(label and label!=raw,(raw,lang))
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("Elastic Interface®","ROCKBROS","SHOWDOW","TT-16","UV400","CO2","Presta","Schrader","USB","PC+ABS","Magic Arm","Brompton","SP204","EVA","PSI","9/16","BMX"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token))
                if variant:
                    self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
        for names in by_family.values():
            for lang in europe.LANGS:
                self.assertEqual(len(set(europe.localized_product_title(raw,lang) for raw in names)),len(names),(lang,names))

class ReviewedThirdFamilyBatchTests(unittest.TestCase):
    def test_exact_variant_batch_all_locales(self):
        import europe
        batch={raw:(family,v) for raw,(family,v) in europe.CARD_LABEL_MATCHES.items() if family.startswith("batch-third-")}
        self.assertEqual(len(batch),95)
        self.assertEqual(len({f for f,v in batch.values()}),23)
        self.assertFalse(set(batch)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in batch.items():
            by_family.setdefault(family,[]).append(raw)
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertTrue(label and label!=raw,(raw,lang))
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("Elastic Interface®","ROCKBROS","SHOWDOW","TT-16","UV400","CO2","Presta","Schrader","USB","PC+ABS","Magic Arm","Brompton","Thinsulate","3D","9/16"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token))
                if variant:
                    self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
        for names in by_family.values():
            for lang in europe.LANGS:
                self.assertEqual(len(set(europe.localized_product_title(raw,lang) for raw in names)),len(names),(lang,names))

class ReviewedFourthFamilyBatchTests(unittest.TestCase):
    def test_exact_variant_batch_all_locales(self):
        import europe
        batch={raw:(family,v) for raw,(family,v) in europe.CARD_LABEL_MATCHES.items() if family.startswith("batch-fourth-")}
        self.assertEqual(len(batch),100)
        self.assertEqual(len({f for f,v in batch.values()}),16)
        self.assertFalse(set(batch)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in batch.items():
            by_family.setdefault(family,[]).append(raw)
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertTrue(label and label!=raw,(raw,lang))
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("Elastic Interface®","ROCKBROS","SHOWDOW","TT-16","UV400","CO2","Presta","Schrader","USB","PC+ABS","Magic Arm","Brompton","NR3","SPD-SL","Look KEO","UV400","HD"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token))
                if variant:
                    self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
        for names in by_family.values():
            for lang in europe.LANGS:
                self.assertEqual(len(set(europe.localized_product_title(raw,lang) for raw in names)),len(names),(lang,names))

class RecoveredFamilyBatchTests(unittest.TestCase):
    def test_recovered_reviewed_variants(self):
        import europe
        groups={"review13-14-":52,"review15-16-":72,"review17-18-":41}
        for prefix,expected in groups.items():
            batch={raw:(family,v) for raw,(family,v) in europe.CARD_LABEL_MATCHES.items() if family.startswith(prefix)}
            self.assertEqual(len(batch),expected)
            self.assertFalse(set(batch)&set(europe.TITLE_MATCHES))
            by_family={}
            for raw,(family,variant) in batch.items():
                by_family.setdefault(family,[]).append(raw)
                self.assertEqual(europe.localized_product_title(raw,"de"),raw)
                for lang in europe.LANGS:
                    if lang=="de":continue
                    label=europe.localized_product_title(raw,lang)
                    self.assertTrue(label and label!=raw,(raw,lang))
                    self.assertNotIn("{v}",label)
                    self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                    for token in ("Graphene","PORON XRD","S372","3D","Brompton"):
                        if token in raw:self.assertIn(token,label,(raw,lang,token))
                    if variant:self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
            for names in by_family.values():
                for lang in europe.LANGS:
                    self.assertEqual(len(set(europe.localized_product_title(raw,lang) for raw in names)),len(names),(lang,names))

class NextReviewCohorts(unittest.TestCase):
    def test_catalogue_review_19_to_24_exact(self):
        import europe
        groups={"review19-20-":65,"review21-22-":70,"review23-24-":76}  # Seven exact continuation variants from pages 25–26.
        count=0
        for prefix,expected in groups.items():
            batch={raw:(family,v) for raw,(family,v) in europe.CARD_LABEL_MATCHES.items() if family.startswith(prefix)}
            self.assertEqual(len(batch),expected);count+=len(batch)
            self.assertFalse(set(batch)&set(europe.TITLE_MATCHES))
            by_family={}
            for raw,(family,variant) in batch.items():
                by_family.setdefault(family,[]).append(raw)
                self.assertEqual(europe.localized_product_title(raw,"de"),raw)
                self.assertIn(variant,europe.CARD_LABEL_VARIANTS)
                for lang in europe.LANGS:
                    if lang=="de":continue
                    label=europe.localized_product_title(raw,lang)
                    self.assertTrue(label and label!=raw,(lang,raw,label))
                    self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                    self.assertNotIn("{v}",label)
                    self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                    for token in ("SketchRide","MT200","27.5E","MT400","PGZ-RH 1.0","PGZ-RH 1.5","PGZ-RH 2.0","UV400","SP394","Qunature","EVA","3D","45","USB"):
                        if token in raw:self.assertIn(token,label,(raw,lang,token))
            for raws in by_family.values():
                for lang in europe.LANGS:
                    self.assertEqual(len(set(europe.localized_product_title(raw,lang) for raw in raws)),len(raws),(lang,raws))
        self.assertEqual(count,211)

class ReviewedPages25To30(unittest.TestCase):
    def test_reviewed_exact_regional_dimensions_and_continuations(self):
        import europe
        prefixes={"review25-26-":77,"review27-28-":72,"review29-30-":87}
        selected={}
        for prefix,expected in prefixes.items():
            batch={raw:(family,v) for raw,(family,v) in europe.CARD_LABEL_MATCHES.items() if family.startswith(prefix)}
            self.assertEqual(len(batch),expected)
            selected.update(batch)
        balaclava_prefix="Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - "
        for variant in ("Grün / M","Rosa / L","Rosa / M","Schwarz / L","Schwarz / M","White / L","White / M"):
            raw=balaclava_prefix+variant
            self.assertEqual(europe.CARD_LABEL_MATCHES[raw],("review23-24-f18",variant))
            selected[raw]=europe.CARD_LABEL_MATCHES[raw]
        self.assertEqual(len(selected),243)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in selected.items():
            by_family.setdefault(family,[]).append(raw)
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            self.assertIn(variant,europe.CARD_LABEL_VARIANTS)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertTrue(label and label!=raw,(raw,lang,label))
                self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("Qunature","EVA","4D","T500","SPD-SL/Look KEO","SHIMANO TIAGRA R4700","ROAD TO SKY","ROCKBROS","TLS005","SBR","700C*440","700C*473","100", "50-58", "40-48"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token))
        for raws in by_family.values():
            for lang in europe.LANGS:
                self.assertEqual(len(set(europe.localized_product_title(r,lang) for r in raws)),len(raws),(lang,raws))


class ReviewedPages31To36(unittest.TestCase):
    def test_exact_reviewed_251_and_preserved_variants(self):
        import europe,re
        by_family={}
        totals={}
        for p,count in (("review31-",92),("review33-",89),("review35-",70)):
            selected={r:v for r,v in europe.CARD_LABEL_MATCHES.items() if v[0].startswith(p)}
            self.assertEqual(len(selected),count)
            self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
            for raw,(family,variant) in selected.items():
                by_family.setdefault(family,[]).append(raw)
                self.assertEqual(europe.localized_product_title(raw,"de"),raw)
                for lang in europe.LANGS:
                    if lang=="de":continue
                    label=europe.localized_product_title(raw,lang)
                    self.assertNotEqual(raw,label)
                    self.assertNotIn("{v}",label)
                    self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                    self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                    for token in ("ROCKBROS","ROAD TO SKY","Road to Sky","Road-to-Sky","4D","3D","UV400","30120043","9/16","Type-C","Ti","44-47","41-44","37-41","12*100 MM","15*110 MM","20*110 MM","2XL","3XL","4XL","XXS"):
                        if token in raw and token!="Ti" or token=="Ti" and variant=="Ti":
                            if token=="Type-C" and "Typ-C" in raw:continue
                            self.assertIn(token,label,(raw,lang,token))
        for group in by_family.values():
            for lang in europe.LANGS:
                self.assertEqual(len({europe.localized_product_title(r,lang) for r in group}),len(group),(lang,group))


class ReviewedRemainderAndPages37To40(unittest.TestCase):
    def test_181_exact_source_pairs_with_variant_and_number_integrity(self):
        import europe,re
        by_family={}
        for prefix,count in (("review31to36-extra-",35),("review37to40-",146)):
            selected={r:v for r,v in europe.CARD_LABEL_MATCHES.items() if v[0].startswith(prefix)}
            self.assertEqual(len(selected),count)
            self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
            for raw,(family,variant) in selected.items():
                by_family.setdefault(family,[]).append(raw)
                self.assertEqual(europe.localized_product_title(raw,"de"),raw)
                for lang in europe.LANGS:
                    if lang=="de":continue
                    label=europe.localized_product_title(raw,lang)
                    self.assertNotEqual(raw,label)
                    self.assertNotIn("{v}",label)
                    if variant:
                        self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                    self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                    for token in ("ROCKBROS","ROAD TO SKY","4D","3D","SBR","UV","BPA","9/16","A10","150 PSI","110 PSI","PVC","EVA","25","22,2","26–80","2XL","3XL","4XL","XS"):
                        if token in raw:
                            self.assertTrue(token in label or token=="22,2" and "22.2" in label or token=="UV" and lang=="ar" and "فوق البنفسجية" in label,(raw,lang,token,label))
        for group in by_family.values():
            for lang in europe.LANGS:
                self.assertEqual(len({europe.localized_product_title(r,lang) for r in group}),len(group),(lang,group))


class ReviewedSinglesAndPages41To44(unittest.TestCase):
    def test_199_exact_source_pairs_preserve_variants_and_safety_labels(self):
        import europe
        by_family={}
        for prefix,count in (("review37to40single-",42),("review41to44-",157)):
            selected={r:v for r,v in europe.CARD_LABEL_MATCHES.items() if v[0].startswith(prefix)}
            self.assertEqual(len(selected),count)
            self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
            for raw,(family,variant) in selected.items():
                by_family.setdefault(family,[]).append(raw)
                self.assertEqual(europe.localized_product_title(raw,"de"),raw)
                for lang in europe.LANGS:
                    if lang=="de":continue
                    label=europe.localized_product_title(raw,lang)
                    self.assertNotEqual(label,raw)
                    self.assertNotIn("{v}",label)
                    if variant:self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                    self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                    for token in ("ROCKBROS","EPS+PC","PC+EPS","1800 mAh","USB","4D","3D","IPX4","IPX5","IPX7","TPU","UV","GPS","R1","BK","100 PSI","Presta","Schrader","9/16","SPD","Brompton","2XL","3XL","4XL","XXL"):
                        if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in by_family.values():
            for lang in europe.LANGS:self.assertEqual(len({europe.localized_product_title(r,lang) for r in group}),len(group),(lang,group))


class ReviewedSinglesAndPages45To48(unittest.TestCase):
    def test_169_exact_source_pairs_and_model_variant_integrity(self):
        import europe
        by_family={}
        for prefix,count in (("review41to44single-",16),("review45to48-",153)):
            selected={r:v for r,v in europe.CARD_LABEL_MATCHES.items() if v[0].startswith(prefix)}
            self.assertEqual(len(selected),count)
            self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
            for raw,(family,variant) in selected.items():
                by_family.setdefault(family,[]).append(raw)
                self.assertEqual(europe.localized_product_title(raw,"de"),raw)
                for lang in europe.LANGS:
                    if lang=="de":continue
                    label=europe.localized_product_title(raw,lang)
                    self.assertNotEqual(label,raw)
                    self.assertNotIn("{v}",label)
                    if variant:self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                    self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                    for token in ("ROCKBROS","Thinsulate","4D","SBR","TPU","Brompton","360°","9/16","CO2","IPX5","PVC","100%","2XL","3XL","4XL","XXL","48-52","53-57","55-58"):
                        if token in raw:self.assertTrue(token in label or token=="100%" and "100 %" in label,(raw,lang,token,label))
        for group in by_family.values():
            for lang in europe.LANGS:self.assertEqual(len({europe.localized_product_title(r,lang) for r in group}),len(group),(lang,group))


class ReviewedSinglesAndPages49To52(unittest.TestCase):
    def test_130_reviewed_pairs_preserve_all_variants(self):
        import europe
        by_family={}
        for prefix,count in (("review45to48single-",22),("review49to52-",108)):
            selected={r:v for r,v in europe.CARD_LABEL_MATCHES.items() if v[0].startswith(prefix)}
            self.assertEqual(len(selected),count)
            self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
            for raw,(family,variant) in selected.items():
                by_family.setdefault(family,[]).append(raw)
                self.assertEqual(europe.localized_product_title(raw,"de"),raw)
                for lang in europe.LANGS:
                    if lang=="de":continue
                    label=europe.localized_product_title(raw,lang)
                    self.assertNotEqual(label,raw)
                    self.assertNotIn("{v}",label)
                    if variant:self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                    self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                    for token in ("ROCKBROS","Kevlar","BPA","PVC","UV400","UPF40+","UPF50+","2XL","3XL","4XL","XXL","41-43","44-46","38-40"):
                        if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in by_family.values():
            for lang in europe.LANGS:self.assertEqual(len({europe.localized_product_title(r,lang) for r in group}),len(group),(lang,group))


class ReviewedRemainingPages49To52(unittest.TestCase):
    def test_69_remaining_exact_pairs_preserve_source_and_safety(self):
        import europe
        selected={r:v for r,v in europe.CARD_LABEL_MATCHES.items() if v[0].startswith("review49to52single-")}
        self.assertEqual(len(selected),69)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertNotIn("{v}",label)
                if variant:self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("ROCKBROS","CNC","TPU","PVC","UV400","PP5","AS240 Pro","80 PSI","SPD","SV/AV","Presta","Schrader","360°","5000","2XL","XXL","2024"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))


class ReviewedPages53To54(unittest.TestCase):
    def test_83_exact_titles_preserve_variants_and_source(self):
        import europe
        selected={raw: val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("review53to54-")}
        self.assertEqual(len(selected),83)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            by_family.setdefault(family,[]).append(raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertNotIn("{v}",label)
                if variant:self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("ROCKBROS","TVI","Thermo-Sensitiv","T700","SHIMANO","TPU","MTB","Lock-on","2XL","XXL","XL/2XL","XL/XXL"):
                    if token in raw and token not in ("MTB","Lock-on"):
                        self.assertIn(token,label,(raw,lang,token,label))
        for group in by_family.values():
            for lang in europe.LANGS:self.assertEqual(len({europe.localized_product_title(r,lang) for r in group}),len(group),(lang,group))


class ReviewedPages55To56(unittest.TestCase):
    def test_86_exact_titles_preserve_variants_and_holds(self):
        import europe
        selected={raw: val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("review55to56-")}
        self.assertEqual(len(selected),86)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            by_family.setdefault(family,[]).append(raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertNotIn("{v}",label)
                if variant:self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("ROCKBROS","TPU","4XL","3XL","2XL","XXL","56-60","61-66"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in by_family.values():
            for lang in europe.LANGS:self.assertEqual(len({europe.localized_product_title(r,lang) for r in group}),len(group),(lang,group))

class ReviewedPages59To60(unittest.TestCase):
    def test_84_exact_titles_keep_brand_variant_and_ambiguities(self):
        import europe
        selected={raw: val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("review59to60-")}
        self.assertEqual(len(selected),84)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            by_family.setdefault(family,[]).append(raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertNotIn("{v}",label)
                self.assertNotIn("ROCKBROS",label)
                self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("TVI","TEEN-W22H","TRIH","240","620","1000","1200","550","650","4D","XXS","XS","XXL","XL"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in by_family.values():
            for lang in europe.LANGS:self.assertEqual(len({europe.localized_product_title(r,lang) for r in group}),len(group),(lang,group))
        for raw in ("TVI Damen 2 in 1 Fahrradrock Kurze Gepolstert Radlerhose mit Tasche - Schwarz (ohne Sitzpolster) / EU L / Asien XL","TVI Damen 2 in 1 Fahrradrock Kurze Gepolstert Radlerhose mit Tasche - Schwarz (ohne Sitzpolster) / EU XS / Asien S"):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)


class ReviewedRemaining57To60(unittest.TestCase):
    def test_88_new_exact_labels_preserve_source_and_variants(self):
        import europe
        prefixes=("review57to58-","review57to58single-","review59to60single-")
        selected={raw:val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith(prefixes)}
        self.assertEqual(len(selected),88)
        self.assertEqual(sum(v[0].startswith(prefixes[0]) for v in selected.values()),61)
        self.assertEqual(sum(v[0].startswith(prefixes[1]) for v in selected.values()),17)
        self.assertEqual(sum(v[0].startswith(prefixes[2]) for v in selected.values()),10)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        by_family={}
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            by_family.setdefault(family,[]).append(raw)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertNotIn("{v}",label)
                self.assertEqual("ROCKBROS" in raw,"ROCKBROS" in label)
                if variant:self.assertIn(europe.CARD_LABEL_VARIANTS[variant][europe.CARD_LABEL_LANGS.index(lang)],label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("UV400","SPD","TVI","SHOWDOW","700C","W2M","SGD","SKN","SLT","MTB","96","UPF","520","490","460","175–190","170–185","160–175","43–44","41–42","39–40","45–46","XXL","2XL","3XL","4XL","XL"):
                    if token in raw and not (token=="MTB" and lang in ("fr","ar","es")):
                        self.assertIn(token,label,(raw,lang,token,label))
        for group in by_family.values():
            for lang in europe.LANGS:self.assertEqual(len({europe.localized_product_title(x,lang) for x in group}),len(group),(lang,group))
        for raw in ('ROCKBROS Winter-Radanzug Jacke & Hose Leuchtendes Grün - 4XL / 3XL', 'ROCKBROS Winter-Radanzug Jacke & Hose Leuchtendes Grün - L / 3XL', 'ROCKBROS Winter-Radanzug Jacke & Hose Leuchtendes Grün - L / 4XL', 'ROCKBROS Winter-Radanzug Jacke & Hose Leuchtendes Grün - M / 2XL', 'ROCKBRSO Fahrradträger Tragbar Autodachträger Einfach zu installieren', 'Smarte Fahrradbrille mit Bluetooth: Elektronisch, Selbsttönend & Polarisiert - Grau -Polarisiert', 'Smarte Fahrradbrille mit Bluetooth: Elektronisch, Selbsttönend & Polarisiert - Rot -Polarisiert', 'Smarte Fahrradbrille mit Bluetooth: Elektronisch, Selbsttönend & Polarisiert - Schwarz -Selbsttönend', 'Solarrucksack Solar Rucksack 20L mit Flexiblem Abnehmbarem 10V 14W - Grün', 'SPIN-P2M 700C Trekkingräder - Farbverlauf Grün / 440"(M)', 'SPIN-P2M 700C Trekkingräder - Farbverlauf Rot / 440"(M)', 'SPIN-P2M 700C Trekkingräder - Farbverlauf Rot / 480"(L)', 'SPIN-P2M 700C Trekkingräder - Sandbeige / 400"(S)', 'SPIN-P2M 700C Trekkingräder - Sandbeige / 440"(M)', 'SPIN-P2M 700C Trekkingräder - Sandbeige / 480"(L)', 'SPIN-P2M 700C Trekkingräder - Weiß / 400"(S)', 'SPIN-P2M 700C Trekkingräder - Weiß / 440"(M)', 'SPIN-P2M 700C Trekkingräder - Weiß / 480"(L)', 'TVI Damen 2 in 1 Fahrradrock Kurze Gepolstert Radlerhose mit Tasche - Schwarz (ohne Sitzpolster) / EU L / Asien XL', 'TVI Damen 2 in 1 Fahrradrock Kurze Gepolstert Radlerhose mit Tasche - Schwarz (ohne Sitzpolster) / EU XS / Asien S'):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)


class ColdStartOfferRecovery(unittest.TestCase):
    def test_manual_localized_check_only_during_pending_partner_refresh(self):
        from test_server import StartupPartnerTests
        from urllib.parse import urlsplit,parse_qs
        import html
        fx=StartupPartnerTests()
        row=fx.member(title="ROCKBROS sample", category="sports",price_cents=999)
        row["_member"]=False
        with patch.dict(os.environ,fx.config(),clear=True):
            for state in ("cached","warming","ready","error"):
                with patch.object(s,"sync_status",return_value={"networks":{"awin":{"state":state}}}):
                    for lang in s.europe.LANGS:
                        page=s.public_product_page(row,[row],[row],lang).decode()
                        self.assertNotIn('id="affiliate-offer-link"',page)
                        self.assertNotIn('class="buy"',page)
                        if state in ("cached","warming"):
                            expected=html.escape(s.localized_detail_href(s.product_path(row),lang,""),quote=True)
                            self.assertIn('class="offer-update" role="status"',page)
                            self.assertIn('href="'+expected+'"',page)
                            self.assertIn(html.escape(s._OFFER_UPDATE_COPY[lang][0]),page)
                            self.assertNotIn("http-equiv=\"refresh\"",page)
                        else:self.assertNotIn('class="offer-update"',page)
            with patch.object(s,"sync_status",return_value={"networks":{"awin":{"state":"warming"}}}):
                self.assertEqual(s.offer_update_notice(dict(row,merchant_id="unapproved"),"de"),"")
                self.assertEqual(s.offer_update_notice(dict(row,currency="USD"),"de"),"")
                self.assertIn("delivery=FR",s.offer_update_notice(row,"fr","FR"))
                self.assertNotIn("awin1",s.offer_update_notice(row,"fr","FR"))
                with patch.object(s,"affiliate_pilot_enabled",return_value=False):
                    self.assertEqual(s.offer_update_notice(row,"de"),"")
        with patch.dict(os.environ,fx.config(),clear=True),patch.object(s,"sync_status",return_value={"networks":{"awin":{"state":"warming"}}}):
            row["_member"]=True
            self.assertTrue(s.affiliate_purchase_allowed(row))
            page=s.localized_product_detail(row,[row],[row],"en").decode()
            self.assertIn('id="affiliate-offer-link"',page)
            self.assertNotIn('class="offer-update"',page)


class ReviewedFinal61To63(unittest.TestCase):
    def test_114_exact_labels_from_final_pages(self):
        import europe
        selected={raw:val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("review61to63-")}
        self.assertEqual(len(selected),114)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            self.assertFalse(variant)
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertNotIn("ROCKBROS",label)
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                for token in ("TVI","SBR","UV400","UPF","VDS","3D","2XL","3XL","4XL","XXL","XL","XS","20"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in (['TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Grün / L', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Grün / M', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Grün / S', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Grün / XS', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Lila / L', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Lila / M', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Lila / S', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Lila / XS', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Rosa / L', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Rosa / M', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Rosa / S', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Weiß / L', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Weiß / M', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Weiß / S', 'TVI Fahrradjacke Damen Atmungsaktiv Leicht, Windbreaker Frauen Radjacke - Weiß / XS'], ['TVI Lange Fahrradhose mit Sitzpolster Atmungsaktiv Warm - S', 'TVI Lange Fahrradhose mit Sitzpolster Atmungsaktiv Warm - XS'], ['TVI Radtrikot Damen-Radsporttrikot Langarm Warm - Braun / L', 'TVI Radtrikot Damen-Radsporttrikot Langarm Warm - Braun / XL', 'TVI Radtrikot Damen-Radsporttrikot Langarm Warm - Weiß / 2XL', 'TVI Radtrikot Damen-Radsporttrikot Langarm Warm - Weiß / L', 'TVI Radtrikot Damen-Radsporttrikot Langarm Warm - Weiß / XL'], ['Ultraleichte Polarisierte Fahrradbrille mit UV400 - Grau', 'Ultraleichte Polarisierte Fahrradbrille mit UV400 - Schwarz'], ['Ultraleichte und Selbsttönende Fahrradbrille (UV400) - Blau', 'Ultraleichte und Selbsttönende Fahrradbrille (UV400) - Gelb', 'Ultraleichte und Selbsttönende Fahrradbrille (UV400) - Grau', 'Ultraleichte und Selbsttönende Fahrradbrille (UV400) - Grün', 'Ultraleichte und Selbsttönende Fahrradbrille (UV400) - Grün Antibeschlag', 'Ultraleichte und Selbsttönende Fahrradbrille (UV400) - Transparent Antibeschlag', 'Ultraleichte und Selbsttönende Fahrradbrille (UV400) - Weiß'], ['Ultraleichter Packbarer Rucksack - Khaki', 'Ultraleichter Packbarer Rucksack - Schwarz'], ['Unisex Beinlinge Beinwärmer Winddicht Warm Schwarz S-4XL - L-XL', 'Unisex Beinlinge Beinwärmer Winddicht Warm Schwarz S-4XL - S-M', 'Unisex Beinlinge Beinwärmer Winddicht Warm Schwarz S-4XL - XXL-3XL'], ['Unisex Fahrrad-Sonnenbrille mit Starkem UV-Schutz - Blau', 'Unisex Fahrrad-Sonnenbrille mit Starkem UV-Schutz - Schwarz', 'Unisex Fahrrad-Sonnenbrille mit Starkem UV-Schutz - Schwarz Rot', 'Unisex Fahrrad-Sonnenbrille mit Starkem UV-Schutz - Weiß'], ['Urban Cycling Leichter Fahrradhelm - Grau', 'Urban Cycling Leichter Fahrradhelm - Grau+Brille', 'Urban Cycling Leichter Fahrradhelm - Mattweiß', 'Urban Cycling Leichter Fahrradhelm - Mattweiß+Brille', 'Urban Cycling Leichter Fahrradhelm - Reinweiß', 'Urban Cycling Leichter Fahrradhelm - Schwarz', 'Urban Cycling Leichter Fahrradhelm - Schwarz+Brille'], ['VDS - 20 Zoll - Faltrad - Gelb', 'VDS - 20 Zoll - Faltrad - Grün', 'VDS - 20 Zoll - Faltrad - Olivgrün', 'VDS - 20 Zoll - Faltrad - Silber'], ['Wasserabweisende Herren-Regenhose für Fahrrad & Outdoor - 2XL', 'Wasserabweisende Herren-Regenhose für Fahrrad & Outdoor - 3XL', 'Wasserabweisende Herren-Regenhose für Fahrrad & Outdoor - L', 'Wasserabweisende Herren-Regenhose für Fahrrad & Outdoor - XL'], ['Wendbares Thermo-Mütze (2-in-1) Wintermütze mit Ohrenschutz - Blau', 'Wendbares Thermo-Mütze (2-in-1) Wintermütze mit Ohrenschutz - Braun', 'Wendbares Thermo-Mütze (2-in-1) Wintermütze mit Ohrenschutz - Orange', 'Wendbares Thermo-Mütze (2-in-1) Wintermütze mit Ohrenschutz - Rosa', 'Wendbares Thermo-Mütze (2-in-1) Wintermütze mit Ohrenschutz - Rot', 'Wendbares Thermo-Mütze (2-in-1) Wintermütze mit Ohrenschutz - Schwarz'], ['Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Grün / 2XL', 'Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Grün / L', 'Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Grün / M', 'Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Grün / S', 'Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Schwarz / S', 'Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Schwarz / XL', 'Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Weiß / L', 'Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Weiß / M', 'Winddichte Fahrradjacke, Leichte Atmungsaktive Schnelltrocknende Windbreaker, Faltbare - Weiß / XL'], ['Winddichte Wärme-Touchscreen-Fahrradhandschuhe - EU L / Asian XL', 'Winddichte Wärme-Touchscreen-Fahrradhandschuhe - EU M / Asian L', 'Winddichte Wärme-Touchscreen-Fahrradhandschuhe - EU S / Asian M', 'Winddichte Wärme-Touchscreen-Fahrradhandschuhe - EU XL / Asian XXL', 'Winddichte Wärme-Touchscreen-Fahrradhandschuhe - EU XS / Asian S'], ['Winter Fahrradhandschuhe Atmungsaktiv Schlagfest Touchscreen Braun - 2XL', 'Winter Fahrradhandschuhe Atmungsaktiv Schlagfest Touchscreen Braun - L', 'Winter Fahrradhandschuhe Atmungsaktiv Schlagfest Touchscreen Braun - M', 'Winter Fahrradhandschuhe Atmungsaktiv Schlagfest Touchscreen Braun - XL'], ['Winter Fahrradhandschuhe Touchscreen Warm Winddicht - 2XL', 'Winter Fahrradhandschuhe Touchscreen Warm Winddicht - M'], ['Winter Fleece Fahrrad-Armstulpen mit Daumenschlaufe - 2XL/3XL', 'Winter Fleece Fahrrad-Armstulpen mit Daumenschlaufe - S/M'], ['Winter Halbe Sturmhaube Fahrrad Balaclava mit Krempe - Grau', 'Winter Halbe Sturmhaube Fahrrad Balaclava mit Krempe - Schwarz'], ['Winter Schlauchschal Fleece Halswärmer, Winddichtes Multifunktionstuch - Grün', 'Winter Schlauchschal Fleece Halswärmer, Winddichtes Multifunktionstuch - Khaki', 'Winter Schlauchschal Fleece Halswärmer, Winddichtes Multifunktionstuch - Orange', 'Winter Schlauchschal Fleece Halswärmer, Winddichtes Multifunktionstuch - Schwarz'], ['Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Braun / 2XL', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Braun / L', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Braun / M', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Braun / S', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Braun / XL', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Schwarz / 2XL', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Schwarz / L', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Schwarz / M', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Schwarz / S', 'Ärmellose Fahrradweste Fahrradjacke Packbar Atmungsaktiv - Schwarz / XL']):
            for lang in europe.LANGS:
                self.assertEqual(len({europe.localized_product_title(raw,lang) for raw in group}),len(group),(lang,group))
        for raw in ('TVI Lange Trägerhose Fahrradhose mit Sitzpolster Abnehmbare - EU XS / Asien S', 'TVI Lange Trägerhose Fahrradhose mit Sitzpolster Abnehmbare - EU XXS / Asien XS', 'Winddichte Selbsttönende und Polarisierte Radbrille - Grün', 'Winddichte Selbsttönende und Polarisierte Radbrille - Klarlila', 'Winddichte Selbsttönende und Polarisierte Radbrille - Klarweiß (Antibeschlag)', 'Winddichte Selbsttönende und Polarisierte Radbrille - Polarisierend-Weiß'):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)


class ReviewedResidualFirstBatch(unittest.TestCase):
    def test_121_exact_titles_and_15_holds(self):
        import europe,re
        selected={raw:val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("reviewresidual1-")}
        self.assertEqual(len(selected),121)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            self.assertFalse(variant)
            nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",raw)}
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertEqual("ROCKBROS" in raw,"ROCKBROS" in label)
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                label_nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",label)}
                missing=nums-label_nums
                if "1 Paar" in raw:missing.discard("1")
                if lang=="ar" and ("2er-Pack" in raw or "2 Rollen" in raw):missing.discard("2")
                self.assertFalse(missing,(raw,lang,missing,label))
                for token in ("AERIX","Darwin","FGD","FLR-W3","GRX","Gravis","Brompton","LK-79","SBR","UV400","2XL","3XL","4XL","XXL","XL","XS","700C"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in (['AERIX Aluminium-Rennrad - Schwarz / M (Körpergröße 165–170 cm)', 'AERIX Aluminium-Rennrad - Schwarz / XL (Körpergröße ab 175 cm)', 'AERIX Aluminium-Rennrad - Weiß / L (Körpergröße 170–175 cm)', 'AERIX Aluminium-Rennrad - Weiß / M (Körpergröße 165–170 cm)', 'AERIX Aluminium-Rennrad - Weiß / S (Körpergröße 160–165 cm)', 'AERIX Aluminium-Rennrad - Weiß / XL (Körpergröße ab 175 cm)'], ['Bikepacking Heck-Gepäckträger + Wasserdichte Kompressionstasche Set-A - Khaki / 12L', 'Bikepacking Heck-Gepäckträger + Wasserdichte Kompressionstasche Set-A - Khaki / 3L', 'Bikepacking Heck-Gepäckträger + Wasserdichte Kompressionstasche Set-A - Khaki / 6L', 'Bikepacking Heck-Gepäckträger + Wasserdichte Kompressionstasche Set-A - Schwarz / 12L', 'Bikepacking Heck-Gepäckträger + Wasserdichte Kompressionstasche Set-A - Schwarz / 3L', 'Bikepacking Heck-Gepäckträger + Wasserdichte Kompressionstasche Set-A - Schwarz / 6L'], ['Damen Langarm Radtrikot – Antibakteriell, UV-Schutz, Reflektierend mit Zopfauslass & Smartwatch-Fenster - Beige / L', 'Damen Langarm Radtrikot – Antibakteriell, UV-Schutz, Reflektierend mit Zopfauslass & Smartwatch-Fenster - Beige / M', 'Damen Langarm Radtrikot – Antibakteriell, UV-Schutz, Reflektierend mit Zopfauslass & Smartwatch-Fenster - Beige / S', 'Damen Langarm Radtrikot – Antibakteriell, UV-Schutz, Reflektierend mit Zopfauslass & Smartwatch-Fenster - Beige / XL', 'Damen Langarm Radtrikot – Antibakteriell, UV-Schutz, Reflektierend mit Zopfauslass & Smartwatch-Fenster - Blau / M', 'Damen Langarm Radtrikot – Antibakteriell, UV-Schutz, Reflektierend mit Zopfauslass & Smartwatch-Fenster - Blau / S', 'Damen Langarm Radtrikot – Antibakteriell, UV-Schutz, Reflektierend mit Zopfauslass & Smartwatch-Fenster - Blau / XL'], ['Damen Langarm-Radtrikot Schnell Trocknend Atmungsaktiv - 2XL', 'Damen Langarm-Radtrikot Schnell Trocknend Atmungsaktiv - L', 'Damen Langarm-Radtrikot Schnell Trocknend Atmungsaktiv - M', 'Damen Langarm-Radtrikot Schnell Trocknend Atmungsaktiv - XL'], ['Damen Sporttop Atmungsaktiv baselayer Unterhemd für Radfahren - Rosa / M-L', 'Damen Sporttop Atmungsaktiv baselayer Unterhemd für Radfahren - Rosa / XL-XXL', 'Damen Sporttop Atmungsaktiv baselayer Unterhemd für Radfahren - Rosa / XS-S', 'Damen Sporttop Atmungsaktiv baselayer Unterhemd für Radfahren - Weiß / M-L', 'Damen Sporttop Atmungsaktiv baselayer Unterhemd für Radfahren - Weiß / XS-S'], ['Fahrrad Flaschenhalter aus Aluminium Leicht - Grün', 'Fahrrad Flaschenhalter aus Aluminium Leicht - Schwarz'], ['Fahrrad Gepäckträgertasche Reflektierend 5,2L-8L mit Regenschutz - 5.2L', 'Fahrrad Gepäckträgertasche Reflektierend 5,2L-8L mit Regenschutz - 8L'], ['Fahrrad Handyhalterung 360° Drehbar für Handy 4.5~7.2" - Grün - Lenker', 'Fahrrad Handyhalterung 360° Drehbar für Handy 4.5~7.2" - Schwarz - Lenker', 'Fahrrad Handyhalterung 360° Drehbar für Handy 4.5~7.2" - Weiß - Lenker'], ['Fahrrad Lenkerband Griffband Lang 220cm für MTB Rennrad Vier Farben - Blau', 'Fahrrad Lenkerband Griffband Lang 220cm für MTB Rennrad Vier Farben - Gelb', 'Fahrrad Lenkerband Griffband Lang 220cm für MTB Rennrad Vier Farben - Schwarz Reifenmuster', 'Fahrrad Lenkerband Griffband Lang 220cm für MTB Rennrad Vier Farben - Weiß Reifenmuster'], ['Fahrrad Satteltasche mit Flaschenhalter und 0,3L Mini Tragbare Fahrradsatteltasche - Grün', 'Fahrrad Satteltasche mit Flaschenhalter und 0,3L Mini Tragbare Fahrradsatteltasche - Schwarz'], ['Fernsteuerbarer Smart Fahrradhelm mit Licht - Blau', 'Fernsteuerbarer Smart Fahrradhelm mit Licht - Gelb', 'Fernsteuerbarer Smart Fahrradhelm mit Licht - Grau', 'Fernsteuerbarer Smart Fahrradhelm mit Licht - Schwarz', 'Fernsteuerbarer Smart Fahrradhelm mit Licht - Weiß'], ['FGD - Laufrad 12" für Kinder - Gelb', 'FGD - Laufrad 12" für Kinder - Weiß'], ['Flaschenhalter Fahrrad 2er-Pack Getränkehalter Fahrrad PC 34g - Transparent', 'Flaschenhalter Fahrrad 2er-Pack Getränkehalter Fahrrad PC 34g - Weiß'], ['Flaschenhalter Fahrrad 2er-Pack Getränkehalter Fahrrad,Leichtgewicht 5 Farbe - Blau', 'Flaschenhalter Fahrrad 2er-Pack Getränkehalter Fahrrad,Leichtgewicht 5 Farbe - Grün'], ['Flaschenhalter Fahrrad Getränkehalter Aluminiumlegierung Leicht - Blau', 'Flaschenhalter Fahrrad Getränkehalter Aluminiumlegierung Leicht - Rot'], ['Flat Fahrradpedale Rutschfest mit Reflektorstreifen - Blau', 'Flat Fahrradpedale Rutschfest mit Reflektorstreifen - Orange', 'Flat Fahrradpedale Rutschfest mit Reflektorstreifen - Rot', 'Flat Fahrradpedale Rutschfest mit Reflektorstreifen - Schwarz'], ['FLR-W3 Rennrad - Lila / L', 'FLR-W3 Rennrad - Weiß Grün / S'], ['Gravel-/Reiserad – Shimano GRX Trekkingräder - Rot / L(700C*470)', 'Gravel-/Reiserad – Shimano GRX Trekkingräder - Rot / M(700C*450)', 'Gravel-/Reiserad – Shimano GRX Trekkingräder - Türkis / L(700C*470)', 'Gravel-/Reiserad – Shimano GRX Trekkingräder - Türkis / M(700C*450)', 'Gravel-/Reiserad – Shimano GRX Trekkingräder - Verlaufgrün / L(700C*470)', 'Gravel-/Reiserad – Shimano GRX Trekkingräder - Verlaufgrün / M(700C*450)'], ['Langarm Ärmel Radtrikot Herren, Warm Fahrradtrikot Bekleidung Atmungsaktiv - Asian Size M/L (EU size S/M)', 'Langarm Ärmel Radtrikot Herren, Warm Fahrradtrikot Bekleidung Atmungsaktiv - Asian Size XL/2XL (EU size L/XL)', 'Langarm Ärmel Radtrikot Herren, Warm Fahrradtrikot Bekleidung Atmungsaktiv - Asian Size XS/S (EU size XXS/XS)'], ['Leichte Fahrradjacke Nachleuchtend Faltbar Sommer Herren/Damen - Asiatische Größe 2XL / Europäische Größe XL', 'Leichte Fahrradjacke Nachleuchtend Faltbar Sommer Herren/Damen - Asiatische Größe 3XL / Europäische Größe 2XL', 'Leichte Fahrradjacke Nachleuchtend Faltbar Sommer Herren/Damen - Asiatische Größe 4XL / Europäische Größe 3XL', 'Leichte Fahrradjacke Nachleuchtend Faltbar Sommer Herren/Damen - Asiatische Größe L / Europäische Größe M', 'Leichte Fahrradjacke Nachleuchtend Faltbar Sommer Herren/Damen - Asiatische Größe M / Europäische Größe S', 'Leichte Fahrradjacke Nachleuchtend Faltbar Sommer Herren/Damen - Asiatische Größe S / Europäische Größe XS', 'Leichte Fahrradjacke Nachleuchtend Faltbar Sommer Herren/Damen - Asiatische Größe XL / Europäische Größe L'], ['Leichte Sturmhaube mit UV-Schutz – Multifunktionale Gesichtsbedeckung - Kurz', 'Leichte Sturmhaube mit UV-Schutz – Multifunktionale Gesichtsbedeckung - Lang'], ['Leichter Fahrradhelm LK-79 - Chamäleonblau', 'Leichter Fahrradhelm LK-79 - Hellviolett', 'Leichter Fahrradhelm LK-79 - Rosa Matt', 'Leichter Fahrradhelm LK-79 - Schwarz', 'Leichter Fahrradhelm LK-79 - Titan', 'Leichter Fahrradhelm LK-79 - Weiß'], ['Lenkerband Rennrad, 2 Rollen Rennrad Lenkerband, Super Lang 220cm und Dicke 3mm - Blau', 'Lenkerband Rennrad, 2 Rollen Rennrad Lenkerband, Super Lang 220cm und Dicke 3mm - Grau', 'Lenkerband Rennrad, 2 Rollen Rennrad Lenkerband, Super Lang 220cm und Dicke 3mm - Schwarz'], ['Lenkergriffe 22 mm Doppelverschluss - Schwarz', 'Lenkergriffe 22 mm Doppelverschluss - Weiß'], ['Lenkergriffe Anti-Rutsch Fahrradgriffe Lock-On Design Fahrrad Griffe - Blau', 'Lenkergriffe Anti-Rutsch Fahrradgriffe Lock-On Design Fahrrad Griffe - Bunt', 'Lenkergriffe Anti-Rutsch Fahrradgriffe Lock-On Design Fahrrad Griffe - Rot', 'Lenkergriffe Anti-Rutsch Fahrradgriffe Lock-On Design Fahrrad Griffe - Schwarz']):
            for lang in europe.LANGS:
                self.assertEqual(len({europe.localized_product_title(raw,lang) for raw in group}),len(group),(lang,group))
        for raw in ('Darwin -20" Starrgabel/ Federgabel für Kinder - Federgabel', 'Darwin -20" Starrgabel/ Federgabel für Kinder - Starrgabel', 'Darwin -24" Starrgabel/ Federgabel für Kinder - Federgabel', 'Darwin -24" Starrgabel/ Federgabel für Kinder - Starrgabel', 'Darwin -26" Federgabel für Kinder', 'Darwin -Riemenantrieb 16" & 20" für Kinder - Darwin -Riemenantrieb 16inch', 'Darwin -Riemenantrieb 16" & 20" für Kinder - Darwin -Riemenantrieb 16inch Upgrade', 'Darwin -Riemenantrieb 16" & 20" für Kinder - Darwin -Riemenantrieb 20inch', 'Fahrrad Handyhalterung 360° Drehbar für Handy 4.5~7.2" - Schwar - Stem', 'Fahrrad Lenkerhalter+Wasserdichte Kompressionstasche Set-A - Khaki / Khaki / 12L', 'Fahrrad Lenkerhalter+Wasserdichte Kompressionstasche Set-A - Khaki / Schwarz / 12L', 'Fahrrad Lenkerhalter+Wasserdichte Kompressionstasche Set-A - Khaki / Schwarz / 3 L', 'Gepäckträgertasche Wasserfest Schnellspanner Design mit Halterung - Gepäckträgertasche', 'Gepäckträgertasche Wasserfest Schnellspanner Design mit Halterung - Halterung', 'Lenkerband Rennrad, 2 Rollen Rennrad Lenkerband, Super Lang 220cm und Dicke 3mm - Orange'):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)


class ReviewedResidualSecondBatch(unittest.TestCase):
    def test_103_exact_titles_and_19_holds(self):
        import europe,re
        selected={raw:val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("reviewresidual2-")}
        self.assertEqual(len(selected),103)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            self.assertFalse(variant)
            nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",raw)}
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertEqual("ROCKBROS" in raw,"ROCKBROS" in label)
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                label_nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",label)}
                missing=nums-label_nums
                if lang=="ar" and "2 Schlüsseln" in raw and "مفتاحين" in label:missing.discard("2")
                self.assertFalse(missing,(raw,lang,missing,label))
                for token in ("ROCKBROS","AERIX","Darwin","FGD","FLR-W3","GRX","Gravis","Brompton","LK-79","SBR","UV400","2XL","3XL","4XL","XXL","XL","XS","700C"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in (['Fahrrad Schutzbleche Set Vorne/Hinten Flexible Fahrradschutzblech Verstellbar - Hinter', 'Fahrrad Schutzbleche Set Vorne/Hinten Flexible Fahrradschutzblech Verstellbar - Vorder', 'Fahrrad Schutzbleche Set Vorne/Hinten Flexible Fahrradschutzblech Verstellbar - Vorder+Hinter'], ['Fahrradbrille Drei-Gläser Konfigurationssystem - BOUNDLESS Serie - Schwarze Fassung', 'Fahrradbrille Drei-Gläser Konfigurationssystem - BOUNDLESS Serie - Transparente Fassung', 'Fahrradbrille Drei-Gläser Konfigurationssystem - BOUNDLESS Serie - Weiße Fassung'], ['Fahrradbrille Photochromatisch Sonnenbrille UV400-Schutz - Schwarzer Rahmen mit photochromer roter Linse', 'Fahrradbrille Photochromatisch Sonnenbrille UV400-Schutz - Weißer Rahmen mit photochromer roter Linse'], ['Fahrradbrille Photochromatisch Unisex - Grau', 'Fahrradbrille Photochromatisch Unisex - Lila'], ['Fahrradbrille Selbsttönend UV400-Schutz Ohne Rahmen -SWIFT - Blau/Selbsttönend', 'Fahrradbrille Selbsttönend UV400-Schutz Ohne Rahmen -SWIFT - Rosa/Selbsttönend', 'Fahrradbrille Selbsttönend UV400-Schutz Ohne Rahmen -SWIFT - Transparentes Rosa/Selbsttönend', 'Fahrradbrille Selbsttönend UV400-Schutz Ohne Rahmen -SWIFT - Weiß/Selbsttönend'], ['Fahrradbrille UV 400 Photochromatisch - Farbiger Rahmen', 'Fahrradbrille UV 400 Photochromatisch - Roter und blauer Rahmen'], ['Fahrradbrille Verspiegelte Gläser UV400-Schutz Ohne Rahmen -SWIFT - Lila/Verspiegelte Gläser', 'Fahrradbrille Verspiegelte Gläser UV400-Schutz Ohne Rahmen -SWIFT - Schwarz-Gold/Verspiegelte Gläser'], ['Fahrradcomputer Halterung für Garmin und Bryton GPS für 31,8 mm Lenker - Fahrradcomputer Halterung', 'Fahrradcomputer Halterung für Garmin und Bryton GPS für 31,8 mm Lenker - Fahrradcomputer Halterung mit Erweiterung'], ['Fahrradcomputer Halterung Lenkerhalterung für Garmin/Bryton/Giant - Typ A- Großes Logo', 'Fahrradcomputer Halterung Lenkerhalterung für Garmin/Bryton/Giant - Typ B- Kleines Logo'], ['Fahrradflasche mit auslaufsicherem Pull-Top-Verschluss 600/750ml - Verlauf Grau-Weiß (750ml)', 'Fahrradflasche mit auslaufsicherem Pull-Top-Verschluss 600/750ml - Verlauf Rot'], ['Fahrradgriffe, Lenkergriffe & Handgriffe – rutschfest, Stoßdämpfend & Leicht, Schaumstoff - Grün-Schwarz', 'Fahrradgriffe, Lenkergriffe & Handgriffe – rutschfest, Stoßdämpfend & Leicht, Schaumstoff - Rot-Rot', 'Fahrradgriffe, Lenkergriffe & Handgriffe – rutschfest, Stoßdämpfend & Leicht, Schaumstoff - Rot-Schwarz', 'Fahrradgriffe, Lenkergriffe & Handgriffe – rutschfest, Stoßdämpfend & Leicht, Schaumstoff - Schwarz-Rot'], ['Fahrradhelm 58-62cm Einstellbare - Schwarz Glänzend', 'Fahrradhelm 58-62cm Einstellbare - Type 1（Farbverlauf lila）', 'Fahrradhelm 58-62cm Einstellbare - Type 1（Grau）', 'Fahrradhelm 58-62cm Einstellbare - Type 2（Dunkel Rosa）', 'Fahrradhelm 58-62cm Einstellbare - Type 2（Rosa Glänzend）', 'Fahrradhelm 58-62cm Einstellbare - Type 2（Weiß Glänzend）', 'Fahrradhelm 58-62cm Einstellbare - Weiß'], ['Fahrradhelm Einheitsgröße 56-62 cm - Schwarz Blau', 'Fahrradhelm Einheitsgröße 56-62 cm - Schwarz Blau Weiß', 'Fahrradhelm Einheitsgröße 56-62 cm - Schwarz Gelb', 'Fahrradhelm Einheitsgröße 56-62 cm - Schwarz-Rot'], ['Fahrradhelm mit Belüftungssystem Verstellbar & Leicht - Beige', 'Fahrradhelm mit Belüftungssystem Verstellbar & Leicht - Grün'], ['Fahrradsattel Fahrradsitz 5cm Memory Foam Atmungsaktiv Wasserdicht 3 Type - Bahnrennen', 'Fahrradsattel Fahrradsitz 5cm Memory Foam Atmungsaktiv Wasserdicht 3 Type - Freizeitradfahren', 'Fahrradsattel Fahrradsitz 5cm Memory Foam Atmungsaktiv Wasserdicht 3 Type - Straßenrennen'], ['Fahrradschloss 95 cm aus legiertem Stahl - Orange', 'Fahrradschloss 95 cm aus legiertem Stahl - Schwarz'], ['Fahrradschloss mit 5,5 mm Stahlkabel Doppelring - Rot', 'Fahrradschloss mit 5,5 mm Stahlkabel Doppelring - Schwarz'], ['Fahrradschloss, Kabelschloss Fahrrad mit 3 Zahlencode - 32CM', 'Fahrradschloss, Kabelschloss Fahrrad mit 3 Zahlencode - 54CM'], ['Fahrradtasche Lenkertasche Aufbewahrungstasche mit Schultergurt - Schwarzgrün', 'Fahrradtasche Lenkertasche Aufbewahrungstasche mit Schultergurt - Weiß'], ['Fahrradtasche Lenkertasche für Brompton 15L+1,8L - Orange', 'Fahrradtasche Lenkertasche für Brompton 15L+1,8L - Schwarz'], ['Fahrradtrikot Damen Sommer Kurzarm Atmungsaktiv Radtrikot - Blau / L', 'Fahrradtrikot Damen Sommer Kurzarm Atmungsaktiv Radtrikot - Blau / S', 'Fahrradtrikot Damen Sommer Kurzarm Atmungsaktiv Radtrikot - Blau / XS', 'Fahrradtrikot Damen Sommer Kurzarm Atmungsaktiv Radtrikot - Grün / L'], ['Kinder Fahrrad Sonnenbrille - Polarisiert/Photochrom mit UV400 Schutz - Grün / Polarisiert', 'Kinder Fahrrad Sonnenbrille - Polarisiert/Photochrom mit UV400 Schutz - Rosa / Photochrom', 'Kinder Fahrrad Sonnenbrille - Polarisiert/Photochrom mit UV400 Schutz - Rot / Polarisiert', 'Kinder Fahrrad Sonnenbrille - Polarisiert/Photochrom mit UV400 Schutz - Schwarz / Polarisiert', 'Kinder Fahrrad Sonnenbrille - Polarisiert/Photochrom mit UV400 Schutz - Weiß / Polarisiert'], ['Kinderhelm Fahrradhelm 48-52cm 2-5 Jahre - Blau', 'Kinderhelm Fahrradhelm 48-52cm 2-5 Jahre - Braun', 'Kinderhelm Fahrradhelm 48-52cm 2-5 Jahre - Gelb', 'Kinderhelm Fahrradhelm 48-52cm 2-5 Jahre - Rosa'], ['Kinderhelm Rücklicht-Kompatibel 54–58 cm 6–18 Jahre - Blau-Grün -Glänzend', 'Kinderhelm Rücklicht-Kompatibel 54–58 cm 6–18 Jahre - Grau Tarnung -Matt', 'Kinderhelm Rücklicht-Kompatibel 54–58 cm 6–18 Jahre - Hallo Welt -Glänzend', 'Kinderhelm Rücklicht-Kompatibel 54–58 cm 6–18 Jahre - Halloween Graffiti -Matt', 'Kinderhelm Rücklicht-Kompatibel 54–58 cm 6–18 Jahre - Weiß-Khaki -Glänzend']):
            for lang in europe.LANGS:
                self.assertEqual(len({europe.localized_product_title(raw,lang) for raw in group}),len(group),(lang,group))
        for raw in ('Fahrradbrille Polarisiert Magnetische Haftung Herren/Damen - Rot', 'Fahrradcomputer Halterung Kompatibel mit Garmin/Bryton/GPS Fahrradlicht', 'Fahrradhelm 58-62cm Einstellbare - Type 1（Helle Weiß）', 'Fahrradhelm 58-62cm Einstellbare - Type 2（Dunkl Schwarz）', 'Fahrradhelm 58-62cm Leichtgewicht 240g Antibakteriell - Chamäleonblau', 'Fahrradhelm 58-62cm Leichtgewicht 240g Antibakteriell - Mattes Schwarz', 'Fahrradhelm 58-62cm Leichtgewicht 240g Antibakteriell - Nackt-Aprikose Matt', 'Fahrradhelm 58-62cm Leichtgewicht 240g Antibakteriell - Rosa Matt', 'Fahrradhelm 58-62cm Leichtgewicht 240g Antibakteriell - Schwarz Glänzend', 'Fahrradhelm 58-62cm Leichtgewicht 240g Antibakteriell - Weiß Glänzend', 'Fahrradhelm 58-62cm Leichtgewicht 240g Antibakteriell - Weiß Matt', 'Fahrradschloss Hohe Sicherheit 14 mm Bügelschloss', 'Fahrradspiegel, 360° Verstellbar Blendfrei, Konvexer Rückspiegel mit HD-Glas Bruchfest - Links', 'Fahrradspiegel, 360° Verstellbar Blendfrei, Konvexer Rückspiegel mit HD-Glas Bruchfest - Recht', 'Fahrradständer Aufhängebügel Faltbar Rostfrei Tragfähig bis 80/120 kg - Drei-Fahrräder-Version(80kg)', 'Fahrradständer Aufhängebügel Faltbar Rostfrei Tragfähig bis 80/120 kg - Fünf-Fahrräder-Version(120kg)', 'Kinder Fahrradsocken mit 5A Antibakteriell Kompressionszonen Katzenpfoten Design - L', 'Kinder Fahrradsocken mit 5A Antibakteriell Kompressionszonen Katzenpfoten Design - M', 'Kinder Fahrradsocken mit 5A Antibakteriell Kompressionszonen Katzenpfoten Design - S'):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)


class ReviewedResidualThirdBatch(unittest.TestCase):
    def test_51_exact_titles_and_13_holds(self):
        import europe,re
        selected={raw:val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("reviewresidual3-")}
        self.assertEqual(len(selected),51)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            self.assertFalse(variant)
            nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",raw)}
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertEqual("ROCKBROS" in raw,"ROCKBROS" in label)
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                label_nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",label)}
                missing=nums-label_nums
                if "3-Schicht-Technologie" in raw:missing.discard("3")
                if lang=="ar" and "3D" in raw and ("ثلاثية الأبعاد" in label or "ثلاثي الأبعاد" in label):missing.discard("3")
                if lang=="ar" and "1 Paar" in raw and "زوج واحد" in label:missing.discard("1")
                if lang=="ar" and "2 Stück" in raw and "قطعتان" in label:missing.discard("2")
                self.assertFalse(missing,(raw,lang,missing,label))
                for token in ("ROCKBROS","AERIX","Darwin","FGD","FLR-W3","GRX","Gravis","Brompton","LK-79","SBR","UV400","2XL","3XL","4XL","XXL","XL","XS","700C","6H+"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in (['Fahrradhelm mit Belüftungssystem Verstellbar & Leicht - Schwarz', 'Fahrradhelm mit Belüftungssystem Verstellbar & Leicht - Titan', 'Fahrradhelm mit Belüftungssystem Verstellbar & Leicht - Weiß'], ['Fahrradhelm mit Magnetverschluss –54-60CM - Schwarz', 'Fahrradhelm mit Magnetverschluss –54-60CM - Weiß'], ['Fahrradhelm mit Rücklicht 55-61cm - Rosa', 'Fahrradhelm mit Rücklicht 55-61cm - Schwarz', 'Fahrradhelm mit Rücklicht 55-61cm - Titan', 'Fahrradhelm mit Rücklicht 55-61cm - Weiß'], ['Fahrradhelm mit Verstärkungsrahmen 58-62cm - Blau', 'Fahrradhelm mit Verstärkungsrahmen 58-62cm - Grau', 'Fahrradhelm mit Verstärkungsrahmen 58-62cm - Schwarz', 'Fahrradhelm mit Verstärkungsrahmen 58-62cm - Weiß', 'Fahrradhelm mit Verstärkungsrahmen 58-62cm - Weiß Gelb Blau Matt, 3D Grid', 'Fahrradhelm mit Verstärkungsrahmen 58-62cm - Weiß Gelb Blau, 3D Grid'], ['Handyhalterung Fahrrad Handyhalter Motorrad 360° Drehbar für 4,7-7,0 Zoll - Lenker / Blau', 'Handyhalterung Fahrrad Handyhalter Motorrad 360° Drehbar für 4,7-7,0 Zoll - Lenker / Rosa', 'Handyhalterung Fahrrad Handyhalter Motorrad 360° Drehbar für 4,7-7,0 Zoll - Lenker / Schwarz', 'Handyhalterung Fahrrad Handyhalter Motorrad 360° Drehbar für 4,7-7,0 Zoll - Rückspiegel / Rosa', 'Handyhalterung Fahrrad Handyhalter Motorrad 360° Drehbar für 4,7-7,0 Zoll - Rückspiegel / Schwarz'], ['Herren Fahrradjacke mit 3-Schicht-Technologie - Winddicht, Atmungsaktiv, Reflektierend - 3XL', 'Herren Fahrradjacke mit 3-Schicht-Technologie - Winddicht, Atmungsaktiv, Reflektierend - M', 'Herren Fahrradjacke mit 3-Schicht-Technologie - Winddicht, Atmungsaktiv, Reflektierend - S'], ['Herren Radtrikot Fahrradtrikot Kurzarm, Atmungsaktiv Fahrrad Trikot - 2XL', 'Herren Radtrikot Fahrradtrikot Kurzarm, Atmungsaktiv Fahrrad Trikot - 4XL'], ['IFN 14-Zoll - Faltrad - Khaki', 'IFN 14-Zoll - Faltrad - Weiß']):
            for lang in europe.LANGS:
                self.assertEqual(len({europe.localized_product_title(raw,lang) for raw in group}),len(group),(lang,group))
        for raw in ('Fahrradpedale aus Carbon Ultralight und rutschfest mit 3 Abgedichtete - L', 'Fahrradpedale aus Carbon Ultralight und rutschfest mit 3 Abgedichtete - S', 'Fahrradträger Umgekehrte Dachträger für das Auto', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Haze-Lila-matt / L (58-62 cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Haze-Lila-matt / M (54-58cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Rosa-matt / L (58-62 cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Rosa-matt / M (54-58cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Schwarz-matt / L (58-62 cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Schwarz-matt / M (54-58cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Silber-glänzend / L (58-62 cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Silber-glänzend / M (54-58cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Weiß-matt / L (58-62 cm)', 'Integrierter Fahrradhelm Stoßfest Verstellbar - Weiß-matt / M (54-58cm)'):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)


class ReviewedResidualFourthBatch(unittest.TestCase):
    def test_66_exact_titles_and_17_holds(self):
        import europe,re
        selected={raw:val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("reviewresidual4-")}
        self.assertEqual(len(selected),66)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            self.assertFalse(variant)
            nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",raw)}
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertEqual("ROCKBROS" in raw,"ROCKBROS" in label)
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                label_nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",label)}
                self.assertFalse(nums-label_nums,(raw,lang,nums-label_nums,label))
                for token in ("ROCKBROS","AERIX","Darwin","FGD","FLR-W3","GRX","Gravis","Brompton","LK-79","SBR","UV400","2XL","3XL","4XL","XXL","XL","XS","700C","6H+"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in (["LEVO -16'' Kinderfahrrad mit Stützrädern - Violett", "LEVO -16'' Kinderfahrrad mit Stützrädern - Weiß"], ['MBS - 20 Zoll - Faltrad - Grün', 'MBS - 20 Zoll - Faltrad - Titanium Color', 'MBS - 20 Zoll - Faltrad - Weiß'], ['Mini Fahrradpumpe mit CO₂-Adapter - Tragbar, Presta & Schrader Kompatibel, bis 80 PSI - Schwarz', 'Mini Fahrradpumpe mit CO₂-Adapter - Tragbar, Presta & Schrader Kompatibel, bis 80 PSI - Silber'], ['MT300 27.5E MTB - Rot / M(18")', 'MT300 27.5E MTB - Verlauf Grün / M(18")'], ['Photochromic Radbrille für Damen und Herren (UV-Filter) - Schwarz', 'Photochromic Radbrille für Damen und Herren (UV-Filter) - Weiß'], ['Polarisiert Fahrradbrille, UV400 mit TR90 Rahmen - Dunkelgrau / Polarisiert Violett', 'Polarisiert Fahrradbrille, UV400 mit TR90 Rahmen - Transparent Violett / Polarisiert Rosa'], ['Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Gefleckte Farbe', 'Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Lila', 'Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Olivgrün', 'Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Rosa', 'Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Rot', 'Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Rot-Blau', 'Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Schwarz', 'Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Transparent Grün', 'Polarisierte Kinder-Fahrradbrille mit UV400-Schutz - Weiß'], ['Polarisierte Sportbrille für Radfahrer (UV-Schutz) - Dunkelblau', 'Polarisierte Sportbrille für Radfahrer (UV-Schutz) - Dunkelblau+rosa', 'Polarisierte Sportbrille für Radfahrer (UV-Schutz) - Weiß Blau', 'Polarisierte Sportbrille für Radfahrer (UV-Schutz) - Weiß Rot'], ['Polarisierte Überbrille für MTB und Rennrad - Blau-Rahmen weiß', 'Polarisierte Überbrille für MTB und Rennrad - Rot-Rahmen schwarz', 'Polarisierte Überbrille für MTB und Rennrad - Schwarz'], ['Qunature Anti-Nebel Skibrille Doppellinse - Hellgrün', 'Qunature Anti-Nebel Skibrille Doppellinse - Weiß'], ['Qunature Antifog UV400 Skibrille für Brillenträger - Militärgrün', 'Qunature Antifog UV400 Skibrille für Brillenträger - Schwarz', 'Qunature Antifog UV400 Skibrille für Brillenträger - Weiß'], ['Qunature Skibrille Anti-Nebel Schneebrille Ski Brille - Grün', 'Qunature Skibrille Anti-Nebel Schneebrille Ski Brille - Schwarz', 'Qunature Skibrille Anti-Nebel Schneebrille Ski Brille - Weiß']):
            for lang in europe.LANGS:
                self.assertEqual(len({europe.localized_product_title(raw,lang) for raw in group}),len(group),(lang,group))
        for raw in ('Mini Fahrradklingel 100dB für mehr Sicherheit - Rot', 'Mini Fahrradklingel 100dB für mehr Sicherheit - Schwarz', 'Mini Fahrradklingel 100dB für mehr Sicherheit - Ti', 'Motorradtaschen 100% Wasserdicht 5L, Seitentasche Motorrad mit Schultergurt', 'Oberrohrtasche 1 L Vollständig Reflektierend Weiß/Orange - Orange', 'Oberrohrtasche 1 L Vollständig Reflektierend Weiß/Orange - Silberweiß', 'Polarisierte Überbrille für MTB und Rennrad - Hell Schwarz', 'Qunature Jugend Skibrille für Kinder & Eltern - Orange / Klei', 'Qunature Jugend Skibrille für Kinder & Eltern - Orange / Mittlere', 'Qunature Jugend Skibrille für Kinder & Eltern - Weiß / Mittlere', 'Qunature Leichtgewichtige Eispickel für Wander - L', 'Qunature Leichtgewichtige Eispickel für Wander - M', 'Qunature Leichtgewichtige Eispickel für Wander - S', 'Qunature Live Shield – EAS Rückenprotektor verstellbare Jacke - EU size L (Asian Size XL)', 'Qunature Live Shield – EAS Rückenprotektor verstellbare Jacke - EU size M (Asian Size L)', 'Qunature Live Shield – EAS Rückenprotektor verstellbare Jacke - EU size XS (Asian Size S)', 'Qunature Ski-Trainingsrucksack Ski Snowboardgeschirr'):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)


class ReviewedResidualFifthBatch(unittest.TestCase):
    def test_40_exact_titles_and_4_holds(self):
        import europe,re
        selected={raw:val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("reviewresidual5-")}
        self.assertEqual(len(selected),40)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            self.assertFalse(variant)
            nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",raw)}
            for lang in europe.LANGS:
                if lang=="de":continue
                label=europe.localized_product_title(raw,lang)
                self.assertNotEqual(label,raw)
                self.assertEqual("ROCKBROS" in raw,"ROCKBROS" in label)
                self.assertNotIn("{v}",label)
                self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                label_nums={x.replace(",",".") for x in re.findall(r"\d+(?:[.,]\d+)?",label)}
                missing=nums-label_nums
                if lang=="ar" and "1 Stück" in raw and "قطعة واحدة" in label:missing.discard("1")
                self.assertFalse(missing,(raw,lang,missing,label))
                for token in ("ROCKBROS","Qunature","AERIX","Darwin","FGD","FLR-W3","GRX","Gravis","Brompton","LK-79","SBR","UV400","2XL","3XL","4XL","XXL","XL","XS","700C","6H+"):
                    if token in raw:self.assertIn(token,label,(raw,lang,token,label))
        for group in (['Qunature UV400 Antifog Rahmenlose Skibrille - Lila', 'Qunature UV400 Antifog Rahmenlose Skibrille - Wasserblau'], ['Qunature UV400 Antifog Skibrille - Grau', 'Qunature UV400 Antifog Skibrille - Rosa', 'Qunature UV400 Antifog Skibrille - Schwarz', 'Qunature UV400 Antifog Skibrille - Weiß'], ['Qunature Verstellbare Weiche Ellenbogenschoner mit SBR Polster - EU size L (Asian Size XL)', 'Qunature Verstellbare Weiche Ellenbogenschoner mit SBR Polster - EU size XS (Asian Size S)'], ['Qunature Verstellbare Weiche Ellenbogenschoner/Knieschoner mit SBR Polster - EU size L (Asian Size XL)', 'Qunature Verstellbare Weiche Ellenbogenschoner/Knieschoner mit SBR Polster - EU size XS (Asian Size S)'], ['Qunature Verstellbare Weiche Knieschoner mit SBR Polster - EU size L (Asian Size XL)', 'Qunature Verstellbare Weiche Knieschoner mit SBR Polster - EU size M (Asian Size L)', 'Qunature Verstellbare Weiche Knieschoner mit SBR Polster - EU size S (Asian Size M)', 'Qunature Verstellbare Weiche Knieschoner mit SBR Polster - EU size XS (Asian Size S)'], ['Qunature Wanderstöcke Kinder, 51–100 cm verstellbar Trekkingstöcke, Aluminium 1 Stück - Grün', 'Qunature Wanderstöcke Kinder, 51–100 cm verstellbar Trekkingstöcke, Aluminium 1 Stück - Olivgrün'], ['Qunature Warme Strick-Beanie mit Ohrenschutz - beige', 'Qunature Warme Strick-Beanie mit Ohrenschutz - schwarz'], ['Radtrikot Herren Kurzarm Fahrradtrikot - 3XL', 'Radtrikot Herren Kurzarm Fahrradtrikot - XL'], ['Regenjacke Wasserdichte Atmungsaktiv Regenponcho Regenmantel Windjacke - Grau Weiß', 'Regenjacke Wasserdichte Atmungsaktiv Regenponcho Regenmantel Windjacke - Schwarz'], ['Rennrad MTB Fahrradklingel mit Doppel-Klopfer 180° drehbar - Kupferfarben', 'Rennrad MTB Fahrradklingel mit Doppel-Klopfer 180° drehbar - Schwarz'], ['Rennrad Sattel Fahrradsattel Ergonomisch Wasserabweisend - Braun', 'Rennrad Sattel Fahrradsattel Ergonomisch Wasserabweisend - Schwarz'], ['ROAD TO SKY 2-in-1 Fahrrad Flaschenhalter mit Reifenheber Leicht - Blau-Orange', 'ROAD TO SKY 2-in-1 Fahrrad Flaschenhalter mit Reifenheber Leicht - Schwarz']):
            for lang in europe.LANGS:
                self.assertEqual(len({europe.localized_product_title(raw,lang) for raw in group}),len(group),(lang,group))
        for raw in ('Qunature Titanstahl Pfeife', 'ROAD TO SKY 100 % Wasserdicht Lenkertasche 2L - Blau', 'ROAD TO SKY 100 % Wasserdicht Lenkertasche 2L - Orange', 'ROAD TO SKY 100 % Wasserdicht Lenkertasche 2L Grün'):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)


class ReviewedResidualSeventhBatch(unittest.TestCase):
    def test_three_exact_titles_preserve_road_warning_and_variant(self):
        import europe
        selected={raw:val for raw,val in europe.CARD_LABEL_MATCHES.items() if val[0].startswith("reviewresidual7-")}
        self.assertEqual(len(selected),3)
        self.assertFalse(set(selected)&set(europe.TITLE_MATCHES))
        road=[raw for raw in selected if "Nicht im Straßenverkehr verwenden" in raw]
        self.assertEqual(len(road),2)
        for raw,(family,variant) in selected.items():
            self.assertEqual(europe.localized_product_title(raw,"de"),raw)
            self.assertFalse(variant)
            for lang in europe.LANGS:
                label=europe.localized_product_title(raw,lang)
                if lang!="de":
                    self.assertNotEqual(label,raw)
                    self.assertEqual("ROCKBROS" in raw,"ROCKBROS" in label)
                    self.assertNotIn("{v}",label)
                    self.assertEqual(europe.localized_product_title(raw+" OTHER MODEL",lang),raw+" OTHER MODEL")
                if raw in road:
                    self.assertIn({'de': 'Nicht im Straßenverkehr verwenden', 'en': 'Do not use in road traffic', 'fr': 'Ne pas utiliser dans la circulation routière', 'es': 'No utilizar en el tráfico vial', 'it': 'Non utilizzare nella circolazione stradale', 'nl': 'Niet gebruiken in het wegverkeer', 'pl': 'Nie używać w ruchu drogowym', 'pt': 'Não utilizar no trânsito rodoviário', 'ar': 'لا تستخدمه في حركة المرور على الطرق', 'hi': 'सड़क यातायात में उपयोग न करें'}[lang],label)
                    if "*2" in raw:self.assertIn("2",label)
        for lang in europe.LANGS:
            self.assertNotEqual(europe.localized_product_title(road[0],lang),europe.localized_product_title(road[1],lang))
        for raw in ('ROCKBROS Fahrradsattel Atmungsaktiv Sattelbezug Regenschutz Rot/Blau - Rot', 'ROCKBROS Rahmen Box Abschließbare Fahrradbox Niemals Verformen/Sicher/Wasserdicht - Beige-Braun', 'ROCKBROS Rahmen Box Abschließbare Fahrradbox Niemals Verformen/Sicher/Wasserdicht - Blau-Orange', 'ROCKBROS Regen-Set Wasserdicht Atmungsaktiv - L / 4XL'):
            for lang in europe.LANGS:self.assertEqual(europe.localized_product_title(raw,lang),raw)

if __name__=="__main__": unittest.main()

import unittest,os,threading,http.client
from unittest.mock import patch
from urllib.parse import urlencode
from html.parser import HTMLParser
from html import unescape
import re
import server as s
from test_server import StartupPartnerTests

class ReviewedCardUX(unittest.TestCase):
    def fixture(self):
        f=StartupPartnerTests()
        raws=[raw for raw,(family,_) in s.europe.CARD_LABEL_MATCHES.items() if not family.startswith(("batch-","review"))]+["ROCKBROS Fahrradtaschen-Halter","Kettenstrebenschutz 2er Set, Universal Chain Guard Rahmen Schutzhülle","Not reviewed model 991X"]
        # Synthetic products use only local approved fixture links. No external requests.
        rows=[f.member(gtin="",offer_id="122456:"+str(400+i),url="https://www.awin1.com/pclick.php?"+urlencode({"a":"3184717","m":"122456","p":str(400+i)}),title=t,category="sports",brand="ROCKBROS",stock_status="in_stock",price_cents=499+i*100) for i,t in enumerate(raws)]
        return f,rows
    def test_exact_locales_category_source_and_fallback(self):
        f,rows=self.fixture()
        originals=[dict(x) for x in rows]
        for raw,(family,_) in s.europe.CARD_LABEL_MATCHES.items():
            if family.startswith(("batch-","review")):continue
            for lang in s.europe.LANGS:
                name=s.europe.localized_product_title(raw,lang)
                self.assertEqual(name==raw,lang=="de")
                for code in ("0089JS","SP65JJ","33-36","Classic Brass","ROCKBROS","Qunature"):
                    if code in raw:self.assertIn(code.replace("-","–") if code=="33-36" and lang!="de" else code,name)
                self.assertEqual(s.europe.localized_product_title(raw+" NEW",lang),raw+" NEW")
        self.assertEqual(s.catalog_group(rows[0]),"office")
        self.assertEqual(s.catalog_group(rows[1]),"sport-protection")
        self.assertEqual(s.catalog_group(rows[2]),"sport-protection")
        self.assertEqual(s.semantic_card_category("Laptop Notebook 249","electronics"),"electronics")
        self.assertEqual(s.semantic_card_category("Notizblock Haftnotizen", "sports"),"office")
        with patch.dict(os.environ,f.config(),clear=True),patch.dict(s._sync_rows,{"awin":rows}),patch.dict(s._sync_state,{"awin":{"state":"ready"}}),patch.object(s,"_first_sync_complete",threading.Event()),patch.object(s,"_product_index",None),patch.object(s.europe,"record"):
            s._first_sync_complete.set();o=s.approved_offers(scope="all")
            self.assertEqual(len(o),len(rows)); self.assertEqual(len(s.eligible_catalog_offers(o)),len(rows))
            saved={r['title']:r for r in o}
            for raw in rows:
                new=saved[raw['title']]
                for key in ('url','price_cents','shipping_cents','market','currency','title','offer_id'):
                    self.assertEqual(raw[key],new[key])
                self.assertEqual(s.product_path(raw),s.product_path(new))
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                c=http.client.HTTPConnection("127.0.0.1",httpd.server_port,timeout=5)
                try:
                    def get(path):
                        c.request("GET",path);r=c.getresponse();self.assertEqual(r.status,200,path);return r.read().decode("utf-8")
                    for lang in s.europe.LANGS:
                        with self.subTest(lang=lang):
                            home=get("/"+lang)
                            cards=re.findall(r'<article class="local-product".*?</article>',home,re.S)
                            self.assertGreaterEqual(len(cards),12)
                            needle=next(x for x in cards if 'data-original="'+rows[0]['title']+'"' in unescape(x))
                            self.assertIn('data-category="office"',needle)
                            self.assertIn(s.europe.LOCAL_GROUPS[lang]["office"],unescape(needle))
                            self.assertIn('data-name="'+s.europe.localized_product_title(rows[0]["title"],lang)+'"',unescape(needle))
                            self.assertIn('class="local-card-heading"',needle)
                            self.assertIn(s.product_path(rows[0]),needle)
                            self.assertEqual(home.count('data-group="office"'),1)
                            catalog=get("/produkte?buy=1&group=office&lang="+lang)
                            self.assertEqual(catalog.count('<article class="product"'),1)
                            self.assertIn(s.europe.localized_product_title(rows[0]["title"],lang),unescape(catalog))
                            self.assertNotIn(rows[1]["title"],unescape(catalog))
                            detail=get(s.product_path(rows[1])+"?lang="+lang)
                            title=unescape(re.search(r'<h1>(.*?)</h1>',detail,re.S).group(1))
                            self.assertIn("0089JS",title)
                            label=s.GROUP_LABELS["sport-protection"] if lang=="de" else s.europe.LOCAL_GROUPS[lang]["sport-protection"]
                            self.assertIn(label,unescape(detail))
                            self.assertIn(rows[1]['title'],unescape(detail))
                            if lang!="de":self.assertNotEqual(title,rows[1]['title'])
                            fallback=get("/produkte?buy=1&lang="+lang+"&q=991X")
                            self.assertIn("Not reviewed model 991X",fallback)
                            if lang!="de":self.assertIn('class="source-title-note"',fallback)
                    root=get("/")
                    self.assertIn('data-category="office"',root)
                    self.assertIn('data-category="sport-protection"',root)
                finally:
                    c.close();httpd.shutdown()
        self.assertEqual(rows,originals)
if __name__=="__main__":unittest.main()

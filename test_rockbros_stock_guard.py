"""Regression evidence for the narrow public-stock conflict; no live network or tracking clicks."""
import unittest, json, os, re, http.client, threading
from datetime import datetime,timezone,timedelta
from urllib.parse import urlencode
from unittest.mock import patch,Mock,MagicMock
import server as s
import rockbros_stock_guard as g
import test_server

GTIN=g.ARCHIVE_GTIN
VARIANT=g.VARIANTS[GTIN]
TITLE=g.ARCHIVE_TITLE
LOCAL_PATH=g.ARCHIVE_PATH

def row(gtin=GTIN,**overrides):
    variant=g.VARIANTS.get(gtin,57406760091993)
    o=test_server.StartupPartnerTests().member(gtin=gtin,price_cents=755,stock_status="in_stock",title=TITLE,brand="Qunature",
        url="https://www.awin1.com/cread.php?"+urlencode({"awinaffid":"3184717","awinmid":"122456","ued":"https://rockbrosbike.de"+g.PATH+"?variant="+str(variant)}))
    o.update(overrides);return o

def payload(available=False,price=755):
    return {"handle":g.PATH.rsplit("/",1)[-1],"variants":[{"id":ident,"barcode":gtin,"price":price,"available":available} for gtin,ident in g.VARIANTS.items()]}

def mocked_opener(raw,status=200):
    op=MagicMock();res=MagicMock()
    res.status=status;res.read.return_value=raw
    op.open.return_value.__enter__.return_value=res
    return op,res

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime.now(timezone.utc)
        self.snapshot=patch.object(g,"_snapshot",None);self.snapshot.start()
    def tearDown(self): self.snapshot.stop()

    def refresh(self,data):
        op,response=mocked_opener(json.dumps(data).encode())
        self.assertTrue(g.refresh([row()],op,now=self.now))
        args,kw=op.open.call_args
        self.assertEqual(args[0].full_url,g.ENDPOINT)
        self.assertEqual(kw["timeout"],12)
        self.assertFalse(any(k.lower() in ("authorization","cookie","referer") for k,v in args[0].header_items()))
        response.read.assert_called_once_with(g.MAX_BYTES+1)

    def test_fixed_scope_all_six_and_no_network_for_other(self):
        op=Mock()
        unrelated=row("8581708543577")
        self.assertEqual(g.state(unrelated),"unaffected")
        self.assertIsNone(g.refresh([unrelated],op));op.open.assert_not_called()
        for gtin in g.VARIANTS:
            self.assertEqual(g.state(row(gtin)),"unverified")
        for variant in (row(market="AT"),row(currency="USD"),row(merchant_id="17430")):
            self.assertFalse(g.blocked(variant))

    def test_verified_negative_and_release_exact_only(self):
        self.refresh(payload())
        for gtin in g.VARIANTS:
            self.assertEqual(g.state(row(gtin),now=self.now),"out_of_stock")
        before=self.now
        p=payload()
        p["variants"][2]["available"]=True
        self.refresh(p)
        self.assertEqual(g.state(row(),now=self.now),"verified_available")
        self.assertEqual(g.state(row(price_cents=756),now=self.now),"unverified")
        self.assertEqual(g.state(row(url="https://www.awin1.com/pclick.php?a=3184717&m=122456&p=123"),now=self.now),"unverified")
        self.assertEqual(g.state(row(url=row()["url"].replace(str(VARIANT),str(VARIANT+1))),now=self.now),"unverified")
        self.assertEqual(g.state(row(url=row()["url"].replace("rockbrosbike.de","example.org")),now=self.now),"unverified")
        self.assertEqual(g.state(row(),now=before+g.MAX_AGE+timedelta(seconds=1)),"unverified")
        self.assertEqual(g.state(row("8581702384718"),now=self.now),"out_of_stock")

    def test_malformed_oversized_wrong_variant_fail_closed(self):
        p=payload(True)
        self.refresh(p)
        malformed=[]
        bad=payload();bad["variants"][0]["id"]+=1;malformed.append(json.dumps(bad).encode())
        bad=payload();bad["variants"].append(bad["variants"][0]);malformed.append(json.dumps(bad).encode())
        bad=payload();bad["variants"].pop();malformed.append(json.dumps(bad).encode())
        bad=payload();bad["variants"][0]["available"]="false";malformed.append(json.dumps(bad).encode())
        bad=payload();bad["handle"]="another-product";malformed.append(json.dumps(bad).encode())
        malformed.extend([b"{}",b"not json",b"x"*(g.MAX_BYTES+1)])
        for raw in malformed:
            op,res=mocked_opener(raw)
            self.assertFalse(g.refresh([row()],op,now=self.now))
            self.assertEqual(g.state(row(),now=self.now),"unverified")
            self.refresh(p)
        op=Mock();op.open.side_effect=TimeoutError("not published")
        self.assertFalse(g.refresh([row()],op,now=self.now))
        self.assertEqual(g.state(row(),now=self.now),"unverified")
        self.refresh(payload())
        self.assertFalse(g.refresh([row()],op,now=self.now))
        self.assertEqual(g.state(row(),now=self.now),"out_of_stock")
        self.assertEqual(g.state(row(),now=self.now+g.MAX_AGE+timedelta(seconds=1)),"unverified")

    def test_actual_http_routes_hold_preserve_canonical_and_unrelated(self):
        self.refresh(payload())
        held=row()
        unchanged=row("8581708543577",title="ROCKBROS AS-160",price_cents=3399)
        cfg=test_server.StartupPartnerTests().config()
        ready=threading.Event();ready.set()
        with patch.dict(os.environ,cfg,clear=True),patch.dict(s._sync_rows,{"awin":[held,unchanged]}),patch.dict(s._sync_state,{"awin":{"state":"ok"}}),patch.object(s,"_first_sync_complete",ready),patch.object(s,"_product_index",None),s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
            thread=threading.Thread(target=httpd.serve_forever,daemon=True);thread.start()
            client=http.client.HTTPConnection(*httpd.server_address,timeout=10)
            def get(path):
                client.request("GET",path);r=client.getresponse();return r.status,r.read().decode()
            try:
                self.assertEqual(s.product_path(held),LOCAL_PATH)
                offers=s.approved_offers(scope="all")
                self.assertEqual(len(offers),2)
                self.assertEqual(next(o for o in offers if o["gtin"]==GTIN)["stock_status"],"out_of_stock")
                self.assertEqual([o["gtin"] for o in s.eligible_catalog_offers(offers)],["8581708543577"])
                for lang in s.europe.LANGS:
                    code,body=get(LOCAL_PATH+"?lang="+lang)
                    self.assertEqual(code,200,lang)
                    self.assertIn('rel="canonical" href="'+s.PUBLIC_URL.rstrip("/")+LOCAL_PATH+'"',body)
                    self.assertIn(g.status_text(held,lang),body)
                    self.assertNotIn('id="affiliate-offer-link"',body)
                    self.assertNotIn('class="buy" href="https://www.awin1.com',body)
                    data=json.loads(re.findall(r'<script type="application/ld\+json">(.*?)</script>',body)[0])
                    self.assertEqual(data["gtin"],GTIN)
                    self.assertEqual(data["url"],s.PUBLIC_URL.rstrip("/")+LOCAL_PATH)
                    self.assertNotIn("offers",data)
                code,only=get("/produkte?buy=1&lang=nl")
                self.assertEqual(code,200);self.assertNotIn(LOCAL_PATH,only);self.assertIn(s.product_path(unchanged),only)
                code,full=get("/produkte?buy=0&lang=nl")
                self.assertEqual(code,200);self.assertIn(LOCAL_PATH,full);self.assertIn(g.status_text(held,"nl"),full)
                code,other=get(s.product_path(unchanged)+"?lang=nl")
                self.assertEqual(code,200);self.assertIn('id="affiliate-offer-link"',other)
                # A subsequent successful sync removes the rejected row: the known
                # existing canonical still resolves, but no price or offer survives.
                with patch.dict(s._sync_rows,{"awin":[unchanged]}):
                    code,archived=get(LOCAL_PATH+"?lang=nl")
                    self.assertEqual(code,200);self.assertIn(g.archive_text("nl"),archived)
                    self.assertIn('rel="canonical" href="'+s.PUBLIC_URL.rstrip("/")+LOCAL_PATH+'"',archived)
                    self.assertNotIn('id="affiliate-offer-link"',archived)
                    self.assertNotIn('class="price"',archived)
                    data=json.loads(re.findall(r'<script type="application/ld\+json">(.*?)</script>',archived)[0])
                    self.assertNotIn("offers",data)
                    code,other_missing=get("/product/"+"f"*24+"?lang=nl")
                    self.assertEqual(code,404)
            finally:
                client.close();httpd.shutdown();thread.join()

    def test_commercial_fallback_does_not_bypass_hold(self):
        self.refresh(payload())
        held=row()
        with patch.object(s,"commercial_ready",return_value=True),patch.object(s,"affiliate_pilot_enabled",return_value=False),patch.object(s,"study_mode",return_value=False):
            for lang in ("de","nl","ar"):
                body=s.public_product_page(held,[held],lang=lang).decode()
                self.assertNotIn('class="buy" href="https://www.awin1.com',body)
                self.assertIn(g.status_text(held,lang),body)
            self.assertNotIn('class="live-buy" href="https://www.awin1.com',s.public_catalog([held]))
            with patch.object(s,"approved_offers",return_value=[held]):
                self.assertEqual(s.marketing_drafts()["offer_drafts"],[])

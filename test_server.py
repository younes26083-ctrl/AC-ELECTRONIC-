import os, unittest, json
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit
import server as s
G="4006381333931"
def offer(**kw):
    d=dict(network="ebay",market="DE",gtin=G,title="Pilot item",shop="Test seller",category="tools",price_cents=1000,shipping_cents=200,currency="EUR",url="https://www.ebay.de/itm/123",checked_at=datetime.now(timezone.utc).isoformat())
    d.update(kw); return d
def env(rows=None,**kw):
    return {"AC_CATALOG_APPROVED":"yes","AC_APPROVED_LINK_HOSTS":"www.ebay.de,www.awin1.com","AC_APPROVED_OFFERS_JSON":json.dumps(rows or []),"AC_TARGET_GTINS_JSON":json.dumps({G:"tools"}),**kw}
class Tests(unittest.TestCase):
    def setUp(self):
        for k in s._sync_rows: s._sync_rows[k]=[]
    def test_gtin(self):
        self.assertTrue(s.gtin_ok(G))
        self.assertFalse(s.gtin_ok("0000000000000"))
        self.assertFalse(s.gtin_ok(G[:-1]+"2"))
    def test_cents(self):
        self.assertEqual(s.cents("1.29"),129)
        for v in ("NaN","-1","1.234","Infinity","foo",None):
            self.assertIsNone(s.cents(v))
    def test_approval_default(self):
        with patch.dict(os.environ,{},clear=True): self.assertEqual(s.approved_offers(),[])
    def test_total_and_unknown(self):
        with patch.dict(os.environ,env([offer(price_cents=900,shipping_cents=None),offer(price_cents=1100,shipping_cents=0),offer()]),clear=True):
            self.assertEqual([x["price_cents"] for x in s.approved_offers()],[1100,1000,900])
    def test_stale(self):
        stamp=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat()
        with patch.dict(os.environ,env([offer(checked_at=stamp)]),clear=True): self.assertEqual(s.approved_offers(),[])
    def test_host(self):
        with patch.dict(os.environ,env([offer(url="https://evil.example/"),offer(url="https://evil.example@www.ebay.de/")]),clear=True): self.assertEqual(s.approved_offers(),[])
    def test_query(self):
        with patch.dict(os.environ,env([offer()]),clear=True):
            self.assertEqual(len(s.approved_offers("pilot tools")),1)
            self.assertEqual(s.approved_offers("unknown"),[])
    def test_target_limit(self):
        with patch.dict(os.environ,env(AC_TARGET_GTINS_JSON=json.dumps({G:"tools","0000000000000":"tools"})),clear=True): self.assertEqual(s.targets(),{G:"tools"})
    def test_disabled_no_requests(self):
        with patch.dict(os.environ,{},clear=True),patch.object(s,"download") as fetch:
            s.refresh_cycle()
            fetch.assert_not_called()
            self.assertEqual(s.sync_status()["networks"]["ebay"]["state"],"not_configured")
    def test_ebay_mock(self):
        d={"conditionId":"1000","buyingOptions":["FIXED_PRICE"],"gtin":G,"price":{"currency":"EUR","value":"10.00"},"shippingOptions":[{"shippingCostType":"FIXED","shippingCost":{"currency":"EUR","value":"2.00"}}],"itemAffiliateWebUrl":"https://www.ebay.de/itm/123","title":"Pilot item","seller":{"username":"test"}}
        with patch.dict(os.environ,env(AC_EBAY_ENABLED="yes",EBAY_CLIENT_ID="fake",EBAY_CLIENT_SECRET="fake",EBAY_CAMPAIGN_ID="123"),clear=True),patch.object(s,"api",side_effect=[{"access_token":"fake"},{"itemSummaries":[{"itemId":"x"}]},d]) as api:
            r=s.ebay_refresh()
            self.assertEqual(len(r),1); self.assertEqual(r[0]["shipping_cents"],200)
            self.assertIn("affiliateCampaignId=123",api.call_args_list[1].args[1]["X-EBAY-C-ENDUSERCTX"])
    def test_ebay_wrong_gtin(self):
        d={"conditionId":"1000","buyingOptions":["FIXED_PRICE"],"gtin":"0000000000000"}
        with patch.dict(os.environ,env(EBAY_CLIENT_ID="fake",EBAY_CLIENT_SECRET="fake",EBAY_CAMPAIGN_ID="123"),clear=True),patch.object(s,"api",side_effect=[{"access_token":"fake"},{"itemSummaries":[{"itemId":"x"}]},d]):
            self.assertEqual(s.ebay_refresh(),[])
    def test_awin_mock(self):
        cfg=[dict(approved=True,merchant_id="12",download_url="https://productdata.awin.com/datafeed/download/example")]
        payload=("merchant_id,currency,in_stock,product_condition,ean,search_price,aw_deep_link,last_updated,product_name,merchant_name,delivery_cost\n12,EUR,1,new,"+G+",15.00,https://www.awin1.com/cread.php,"+datetime.now(timezone.utc).isoformat()+",Pilot,Test seller,3.00\n").encode()
        with patch.dict(os.environ,env(AC_AWIN_ENABLED="yes",AC_AWIN_FEEDS_JSON=json.dumps(cfg)),clear=True),patch.object(s,"download",return_value=payload):
            r=s.awin_refresh(); self.assertEqual(len(r),1); self.assertEqual(r[0]["price_cents"],1500)
    def test_worker_error_safe(self):
        with patch.dict(os.environ,env(AC_EBAY_ENABLED="yes",EBAY_CLIENT_ID="fake",EBAY_CLIENT_SECRET="fake",EBAY_CAMPAIGN_ID="123"),clear=True),patch.object(s,"ebay_refresh",side_effect=RuntimeError("secret not logged")):
            s.refresh_cycle(); self.assertEqual(s.sync_status()["networks"]["ebay"]["error_type"],"RuntimeError")
    def test_no_fake_catalog(self):
        h=s.storefront(True).decode()
        self.assertIn("const local=false;",h)
        self.assertIn("ac-live-watch-v1",h)
        self.assertIn("if(local&&productImages[g])",h)
    def test_blocked_api_host(self):
        with self.assertRaises(ValueError): s.download("https://evil.example/")
    def test_public_landing(self):
        text=s.public_landing().decode()
        self.assertIn("AC GlobalShop",text)
        self.assertIn("In Vorbereitung",text)
        self.assertNotIn("Demo Shop",text)
        self.assertNotIn("localStorage",text)
    def test_marketing_no_unapproved_claims(self):
        with patch.dict(os.environ,{},clear=True):
            self.assertFalse(s.commercial_ready())
            d=s.marketing_drafts()
            self.assertEqual(d["offer_drafts"],[])
            self.assertEqual(d["publication"],"not_connected")
    def test_commercial_gate_legal(self):
        with patch.dict(os.environ,{"AC_PUBLIC_COMMERCIAL_APPROVED":"yes","AC_CATALOG_APPROVED":"yes"},clear=True):
            self.assertFalse(s.commercial_ready())
    def test_owner_awin_feed_directory(self):
        u="https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/delimiter/%7C/"
        payload=("Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL\n"
                 "11,DE,inactive,Awin,42,"+u+"\n12,DE,active,Awin,42,"+u+"\n").encode()
        with patch.dict(os.environ,env(AC_AWIN_ENABLED="yes",**{"Awin Product Feed":u}),clear=True),patch.object(s,"download",return_value=payload):
            self.assertTrue(s.awin_configured())
            self.assertEqual(s.awin_feed_config(),[{"approved":True,"merchant_id":"12","download_url":u,"delimiter":"|"}])
    def test_owner_awin_blocks_external_host(self):
        with patch.dict(os.environ,env(**{"Awin Product Feed":"https://evil.example/secret"}),clear=True),patch.object(s,"download") as fetch:
            with self.assertRaises(ValueError): s.awin_feed_config()
            fetch.assert_not_called()
    def test_owner_awin_requires_active_de(self):
        u="https://productdata.awin.com/datafeed/download/apikey/fake/fid/42/"
        payload=("Advertiser ID,Primary Region,Membership Status,Datafeed Format,Feed ID,URL\n"
                 "12,AT,active,Awin,42,"+u+"\n").encode()
        with patch.dict(os.environ,env(**{"Awin Product Feed":u}),clear=True),patch.object(s,"download",return_value=payload):
            with self.assertRaises(ValueError): s.awin_feed_config()
    def test_public_approved_films(self):
        h=s.public_landing().decode()
        self.assertIn("https://static.metricool.com/planner/202612/8755326-file-11395565247585051582.mp4",h)
        self.assertIn("https://static.metricool.com/planner/202612/8755326-file-4693082320010571927.mp4",h)
        self.assertIn("rel=\"noopener noreferrer\"",h)
        self.assertNotIn("<video",h)
        self.assertNotIn("GlobalShop AI",h)
if __name__=="__main__": unittest.main()

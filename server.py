import os, hmac, hashlib, time, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from http.cookies import SimpleCookie
HTML = Path(__file__).with_name("index.html").read_bytes()
LOGIN = """<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AC GlobalShop AI</title><style>body{margin:0;background:#f2f6fa;font:16px system-ui;color:#12243c;display:grid;place-items:center;min-height:100vh}main{box-sizing:border-box;width:min(92%,420px);background:white;border-radius:20px;padding:32px;box-shadow:0 12px 40px #142c4920}h1{font-size:26px;direction:ltr}p{line-height:1.6}label{display:block;margin:16px 0 6px}input,button{box-sizing:border-box;width:100%;border:1px solid #c5d0dc;padding:14px;border-radius:10px;font:inherit}input{direction:ltr}button{background:#087c76;color:white;border:0;margin-top:22px;font-weight:700}</style><main><h1>AC GlobalShop AI</h1><p>مرحباً بك. هذه معاينة خاصة قبل الإطلاق التجاري.</p><form method="post" action="/login"><label for="u">اسم المستخدم</label><input id="u" name="user" autocomplete="username" value="owner" required><label for="p">كلمة المرور</label><input id="p" name="password" type="password" autocomplete="current-password" required><button>دخول إلى المتجر</button></form></main></html>"""
def credentials():
    return os.getenv("PREVIEW_USER",""),os.getenv("PREVIEW_PASSWORD","")
def signature(value,password):
    return hmac.new(password.encode(),value.encode(),hashlib.sha256).hexdigest()
def token(password):
    value=str(int(time.time())+43200)+"."+secrets.token_hex(16)
    return value+"."+signature(value,password)
import json, re
from datetime import datetime, timezone, timedelta
# Bounded, opt-in affiliate refresh. No purchases or listings are performed.
import base64, csv, gzip, io, threading
from decimal import Decimal, InvalidOperation
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlencode, quote
from zoneinfo import ZoneInfo
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
_opener=build_opener(NoRedirect())
def download(url,headers=None,data=None,limit=2_000_000):
    u=urlsplit(url)
    if u.scheme!="https" or u.hostname not in {"api.ebay.com","productdata.awin.com"} or u.username or u.password or u.port not in (443,None):
        raise ValueError("unapproved API host")
    with _opener.open(Request(url,data=data,headers=headers or {}),timeout=15) as response:
        payload=response.read(limit+1)
        if len(payload)>limit: raise ValueError("feed exceeds pilot size cap")
        return payload
def api(url,headers=None,data=None):
    value=json.loads(download(url,headers,data))
    if not isinstance(value,dict): raise ValueError("invalid API response")
    return value
def gtin_ok(g):
    return isinstance(g,str) and bool(re.fullmatch(r"[0-9]{8}|[0-9]{12}|[0-9]{13}|[0-9]{14}",g)) and any(c!="0" for c in g) and sum(int(c)*(3 if i%2 else 1) for i,c in enumerate(reversed(g)))%10==0
def cents(v):
    try:
        n=Decimal(str(v))
        if not n.is_finite() or not 0<=n<=1000000 or n*100!=(n*100).to_integral_value(): return None
        return int(n*100)
    except (InvalidOperation,ValueError,TypeError): return None
def targets():
    try: raw=json.loads(os.getenv("AC_TARGET_GTINS_JSON","{}"))
    except ValueError: return {}
    if not isinstance(raw,dict): return {}
    return {g:c for g,c in list(raw.items())[:8] if gtin_ok(g) and c in ("electronics","home","sports","tools")}
def ebay_configured():
    return os.getenv("AC_EBAY_ENABLED")=="yes" and all(os.getenv(k) for k in ("EBAY_CLIENT_ID","EBAY_CLIENT_SECRET","EBAY_CAMPAIGN_ID")) and bool(targets())
def ebay_refresh():
    campaign=os.environ["EBAY_CAMPAIGN_ID"]
    if not re.fullmatch(r"[0-9]{1,30}",campaign): raise ValueError("invalid campaign")
    auth=base64.b64encode((os.environ["EBAY_CLIENT_ID"]+":"+os.environ["EBAY_CLIENT_SECRET"]).encode()).decode()
    data=urlencode({"grant_type":"client_credentials","scope":"https://api.ebay.com/oauth/api_scope"}).encode()
    tok=api("https://api.ebay.com/identity/v1/oauth2/token",{"Authorization":"Basic "+auth,"Content-Type":"application/x-www-form-urlencoded"},data)["access_token"]
    hdr={"Authorization":"Bearer "+tok,"X-EBAY-C-MARKETPLACE-ID":"EBAY_DE","X-EBAY-C-ENDUSERCTX":"affiliateCampaignId="+campaign+",contextualLocation=country%3DDE"}
    now=datetime.now(timezone.utc).isoformat()
    rows=[]
    for g,cat in targets().items():
        params=urlencode({"gtin":g,"limit":"5","filter":"buyingOptions:{FIXED_PRICE},conditionIds:{1000},deliveryCountry:DE"})
        result=api("https://api.ebay.com/buy/browse/v1/item_summary/search?"+params,hdr)
        for hit in result.get("itemSummaries",[])[:5]:
            if not isinstance(hit,dict) or not hit.get("itemId"): continue
            d=api("https://api.ebay.com/buy/browse/v1/item/"+quote(hit["itemId"],safe=""),hdr)
            if str(d.get("conditionId"))!="1000" or "FIXED_PRICE" not in d.get("buyingOptions",[]): continue
            # Verify returned GTIN, never infer from a title or a keyword search.
            actual=d.get("gtin") or d.get("product",{}).get("gtin")
            actual=actual if isinstance(actual,list) else [actual]
            if not any(gtin_ok(x) and x.zfill(14)==g.zfill(14) for x in actual): continue
            p=d.get("price",{})
            if p.get("currency")!="EUR" or cents(p.get("value")) in (None,0): continue
            costs=[cents(x.get("shippingCost",{}).get("value")) for x in d.get("shippingOptions",[]) if x.get("shippingCost",{}).get("currency")=="EUR" and x.get("shippingCostType")=="FIXED"]
            known=[x for x in costs if x is not None]
            link=d.get("itemAffiliateWebUrl","")
            if urlsplit(link).hostname not in ("www.ebay.de","ebay.de","www.ebay.com","ebay.com"): continue
            title=d.get("title",""); seller=d.get("seller",{}).get("username","")
            if not title or not seller: continue
            rows.append({"network":"ebay","market":"DE","gtin":g,"title":title,"shop":"eBay · "+seller,"category":cat,"price_cents":cents(p.get("value")),"shipping_cents":min(known) if known else None,"currency":"EUR","url":link,"checked_at":now})
    return rows
def awin_configured():
    return os.getenv("AC_AWIN_ENABLED")=="yes" and bool(os.getenv("AC_AWIN_FEEDS_JSON")) and bool(targets())
def awin_refresh():
    feeds=json.loads(os.environ["AC_AWIN_FEEDS_JSON"])
    if not isinstance(feeds,list) or not 1<=len(feeds)<=2: raise ValueError("expected one or two approved feeds")
    rows=[]; wanted=targets()
    for feed in feeds:
        if not isinstance(feed,dict) or feed.get("approved") is not True: continue
        merchant=str(feed.get("merchant_id",""))
        if not merchant.isdigit(): continue
        url=feed.get("download_url","")
        if urlsplit(url).hostname!="productdata.awin.com" or not urlsplit(url).path.startswith("/datafeed/download/"): continue
        payload=download(url,limit=4_000_000)
        if payload.startswith(b"\x1f\x8b"):
            with gzip.GzipFile(fileobj=io.BytesIO(payload)) as gz: payload=gz.read(12_000_001)
        if len(payload)>12_000_000: raise ValueError("feed exceeds pilot size cap")
        reader=csv.DictReader(io.StringIO(payload.decode("utf-8-sig")),delimiter=feed.get("delimiter",","))
        for i,row in enumerate(reader):
            if i>=50000: break
            if str(row.get("merchant_id",""))!=merchant or row.get("currency")!="EUR" or row.get("in_stock")!="1": continue
            if row.get("is_for_sale")=="0" or row.get("product_condition","").lower() not in ("new","neu"): continue
            g=row.get("product_GTIN") or row.get("product_gtin") or row.get("ean") or ""
            if g not in wanted: continue
            p=cents(row.get("search_price")); link=row.get("aw_deep_link","")
            if p in (None,0) or urlsplit(link).hostname not in ("www.awin1.com","awin1.com"): continue
            stamp=row.get("last_updated","")
            if len(stamp)<16: continue
            try:
                dt=datetime.fromisoformat(stamp.replace("Z","+00:00"))
                if dt.tzinfo is None: dt=dt.replace(tzinfo=ZoneInfo("Europe/Berlin"))
                dt=dt.astimezone(timezone.utc)
            except ValueError: continue
            rows.append({"network":"awin","market":"DE","gtin":g,"title":row.get("product_name",""),"shop":row.get("merchant_name",""),"category":wanted[g],"price_cents":p,"shipping_cents":cents(row.get("delivery_cost")),"currency":"EUR","url":link,"checked_at":dt.isoformat()})
            if len(rows)>=500: return rows
    return rows
_sync_lock=threading.Lock()
_sync_rows={"ebay":[],"awin":[]}
_sync_state={"ebay":{"state":"not_configured"},"awin":{"state":"not_configured"}}
_sync_started=None
def sync_status():
    with _sync_lock:
        return {"mode":"private_preview","interval_minutes":60,"last_cycle":_sync_started,"networks":{k:dict(v) for k,v in _sync_state.items()}}
def refresh_cycle():
    global _sync_started
    _sync_started=datetime.now(timezone.utc).isoformat()
    for name,configured,fetch in (("ebay",ebay_configured,ebay_refresh),("awin",awin_configured,awin_refresh)):
        if os.getenv("AC_CATALOG_APPROVED")!="yes" or not configured():
            with _sync_lock:
                _sync_rows[name]=[]
                _sync_state[name]={"state":"not_configured","count":0}
            continue
        try:
            rows=fetch()
            with _sync_lock:
                _sync_rows[name]=rows
                _sync_state[name]={"state":"ok","count":len(rows),"updated_at":datetime.now(timezone.utc).isoformat()}
        except Exception as e:
            # Do not log request URLs, response bodies, or keys.
            with _sync_lock:
                _sync_state[name]={"state":"error","error_type":type(e).__name__,"last_attempt":_sync_started,"count":len(_sync_rows[name])}
    print("affiliate_refresh "+json.dumps(sync_status()),flush=True)
def sync_worker():
    while True:
        try: refresh_cycle()
        except Exception as e: print("affiliate_refresh_error "+type(e).__name__,flush=True)
        time.sleep(3600)

def approved_offers(query=""):
    # This preview accepts only owner-reviewed, authorized feed snapshots.
    # No scraping, automatic enrollment, or external requests occur here.
    if os.getenv("AC_CATALOG_APPROVED")!="yes": return []
    hosts={x.strip().lower() for x in os.getenv("AC_APPROVED_LINK_HOSTS","").split(",") if x.strip()}
    try:
        rows=json.loads(os.getenv("AC_APPROVED_OFFERS_JSON","[]"))
        if not isinstance(rows,list): return []
    except ValueError: return []
    with _sync_lock:
        rows=rows+list(_sync_rows['ebay'])+list(_sync_rows['awin'])
    now=datetime.now(timezone.utc)
    found=[]
    for o in rows[:5000]:
        if not isinstance(o,dict): continue
        if o.get("network") not in {"awin","ebay"} or o.get("currency")!="EUR" or o.get("market")!="DE": continue
        g=str(o.get("gtin",""))
        if not re.fullmatch(r"[0-9]{8}|[0-9]{12}|[0-9]{13}|[0-9]{14}",g): continue
        if sum(int(c)*(3 if i%2 else 1) for i,c in enumerate(reversed(g)))%10: continue
        if not any(c!="0" for c in g): continue
        p,s=o.get("price_cents"),o.get("shipping_cents")
        if type(p) is not int or not 0<p<=100000000: continue
        if s is not None and (type(s) is not int or not 0<=s<=100000000): continue
        title,shop,cat=o.get("title"),o.get("shop"),o.get("category")
        if not all(isinstance(v,str) and 0<len(v.strip())<=200 for v in (title,shop,cat)): continue
        try:
            checked=datetime.fromisoformat(o.get("checked_at","").replace("Z","+00:00"))
            if not now-timedelta(hours=24)<=checked<=now+timedelta(minutes=5): continue
            url=o.get("url","")
            u=urlsplit(url)
            if u.scheme!="https" or u.hostname not in hosts or u.username or u.password or u.port not in (443,None): continue
        except (ValueError,TypeError,AttributeError): continue
        if not all(w in (title+" "+shop+" "+cat+" "+g).casefold() for w in query.casefold().split()): continue
        found.append({"gtin":g,"title":title,"shop":shop,"category":cat,"price_cents":p,"shipping_cents":s,"currency":"EUR","url":url,"checked_at":checked.isoformat()})
    return sorted(found,key=lambda o:(o["shipping_cents"] is None,o["price_cents"]+(o["shipping_cents"] or 0)))
CATALOG_LABELS={"de":"Echte Angebote · Nur freigegebene, aktuelle Händlerdaten. Keine Demopreise.","en":"Live catalog · Approved, current merchant data only. No demo prices.","ar":"الكتالوج الحقيقي · بيانات متاجر معتمدة وحديثة فقط. لا أسعار افتراضية.","fr":"Catalogue réel · Données marchands approuvées et actuelles uniquement.","es":"Catálogo real · Solo datos actuales y autorizados.","it":"Catalogo reale · Solo dati attuali e autorizzati.","pt":"Catálogo real · Apenas dados atuais e aprovados."}
def storefront(live):
    html=HTML.decode("utf-8")
    nav='<nav style="padding:12px 4%;text-align:center;background:#e8f1e7;font:600 14px system-ui"><a href="/">Demo / معاينة</a> &nbsp; | &nbsp; <a href="/catalog">Live catalog / الكتالوج الحقيقي</a></nav>'
    html=html.replace("<body>","<body>"+nav,1)
    if live:
        html=html.replace("const local=true;","const local=false;",1)
        html=html.replace("const demoCopy={", "const demoCopyOriginal={",1)
        html=html.replace("const imageLabels=", "const demoCopy="+json.dumps(CATALOG_LABELS,ensure_ascii=False)+"; const imageLabels=",1)
        html=html.replace("ac-preview-watch-v4","ac-live-watch-v1")
        guide={"de":"Vergleiche Gesamtpreise inklusive Versand. Prüfe Zustand, Rückgabe und Händler.","en":"Compare total prices including delivery. Check condition, returns and seller.","ar":"قارن السعر الإجمالي مع الشحن، وتحقق من حالة المنتج وسياسة الإرجاع والبائع.","fr":"Comparez les prix totaux avec livraison, l’état et le vendeur.","es":"Compara precios totales con envío, estado y vendedor.","it":"Confronta prezzi totali con spedizione, condizioni e venditore.","pt":"Compare preços totais com envio, estado e vendedor."}
        html=html.replace("const guideCopy=", "const oldGuideCopy=",1)
        html=html.replace(";let modal='';",";const guideCopy="+json.dumps(guide,ensure_ascii=False)+";let modal='';",1)

        html=html.replace("if(productImages[g])","if(local&&productImages[g])")
        html=html.replace("else{pic.innerHTML=icon(arr[0].category)}","else{pic.innerHTML=icon(cats.includes(arr[0].category)?arr[0].category:'box')}")
        html=html.replace("if(u){const dest=", "if(u){const dest=",1)
    return html.encode()

class Handler(BaseHTTPRequestHandler):
    def send_body(self,status,body,typ="text/plain; charset=utf-8",extra=None):
        self.send_response(status)
        headers={"Cache-Control":"no-store","X-Robots-Tag":"noindex, nofollow","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY"}
        for k,v in {**headers,**(extra or {})}.items(): self.send_header(k,v)
        self.send_header("Content-Type",typ)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def login_page(self,failed=False):
        body=LOGIN.replace("<form",'<p style="color:#a52626">بيانات الدخول غير صحيحة. حاول مجدداً.</p><form',1) if failed else LOGIN
        return self.send_body(200,body.encode(),"text/html; charset=utf-8")
    def authorized(self,password):
        try:
            cookies=SimpleCookie(self.headers.get("Cookie",""))
            value,mac=cookies["acpreview"].value.rsplit(".",1)
            expiry=int(value.split(".",1)[0])
            return int(time.time())<expiry<=int(time.time())+43200 and hmac.compare_digest(mac,signature(value,password))
        except (KeyError,ValueError,TypeError): return False
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/health": return self.send_body(200,b"ok")
        user,password=credentials()
        if not user or not password: return self.send_body(503,b"Private preview not configured")
        if path not in ("/","/login","/catalog","/api/offers","/ops"): return self.send_body(404,b"Not found")
        if not self.authorized(password):
            if path=="/api/offers": return self.send_body(401,b'{"error":"unauthorized"}',"application/json")
            return self.login_page()
        if path=="/ops":
            status=sync_status()
            status["valid_offers"]=len(approved_offers())
            return self.send_body(200,json.dumps(status,ensure_ascii=False,indent=2).encode(),"application/json; charset=utf-8")
        if path=="/api/offers":
            try: q=parse_qs(urlsplit(self.path).query,max_num_fields=4).get("q",[""])[0][:160]
            except ValueError: return self.send_body(400,b'{"error":"invalid query"}',"application/json")
            return self.send_body(200,json.dumps({"offers":approved_offers(q),"search_mode":"keywords_fallback"}).encode(),"application/json")
        return self.send_body(200,storefront(path=="/catalog"),"text/html; charset=utf-8")
    def do_POST(self):
        if urlsplit(self.path).path!="/login": return self.send_body(404,b"Not found")
        user,password=credentials()
        if not user or not password: return self.send_body(503,b"Private preview not configured")
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=4096: return self.send_body(400,b"Bad request")
            form=parse_qs(self.rfile.read(n).decode(),max_num_fields=4)
            valid=hmac.compare_digest(form.get("user",[""])[0].encode(),user.encode()) & hmac.compare_digest(form.get("password",[""])[0].encode(),password.encode())
        except (ValueError,UnicodeError): return self.send_body(400,b"Bad request")
        if not valid:
            time.sleep(0.5)
            return self.login_page(True)
        return self.send_body(303,b"",extra={"Location":"/","Set-Cookie":"acpreview="+token(password)+"; Path=/; Max-Age=43200; Secure; HttpOnly; SameSite=Strict"})
if __name__=="__main__":
    threading.Thread(target=sync_worker,daemon=True,name="affiliate-sync").start()
    ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8080"))),Handler).serve_forever()

import os, hmac, hashlib, time, secrets
import kaufhilfe
import auswahl
import europe
import rockbros_enhanced
import rockbros_stock_guard
import awin_consent
import awin_clickref
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from http.cookies import SimpleCookie
HTML = Path(__file__).with_name("index.html").read_bytes()
LOGIN = """<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AC GlobalShop</title><style>body{margin:0;background:#f2f6fa;font:16px system-ui;color:#12243c;display:grid;place-items:center;min-height:100vh}main{box-sizing:border-box;width:min(92%,420px);background:white;border-radius:20px;padding:32px;box-shadow:0 12px 40px #142c4920}h1{font-size:26px;direction:ltr}p{line-height:1.6}label{display:block;margin:16px 0 6px}input,button{box-sizing:border-box;width:100%;border:1px solid #c5d0dc;padding:14px;border-radius:10px;font:inherit}input{direction:ltr}button{background:#087c76;color:white;border:0;margin-top:22px;font-weight:700}</style><main><h1>AC GlobalShop</h1><p>مرحباً بك. هذه معاينة خاصة قبل الإطلاق التجاري.</p><form method="post" action="/login"><label for="u">اسم المستخدم</label><input id="u" name="user" autocomplete="username" value="owner" required><label for="p">كلمة المرور</label><input id="p" name="password" type="password" autocomplete="current-password" required><button>دخول إلى المتجر</button></form></main></html>"""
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
from urllib.error import HTTPError
from urllib.parse import urlencode, quote
from zoneinfo import ZoneInfo
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
_opener=build_opener(NoRedirect())
def download(url,headers=None,data=None,limit=2_000_000,timeout=15):
    u=urlsplit(url)
    allowed=(u.hostname=="productdata.awin.com" or (u.hostname=="ui.awin.com" and re.fullmatch(r"/productdata-darwin-download/publisher/3184717/[A-Za-z0-9._~-]+/1/feedList/?",u.path) and not u.query and not u.fragment))
    if u.scheme!="https" or not allowed or u.username or u.password or u.port not in (443,None):
        raise ValueError("unapproved API host")
    with _opener.open(Request(url,data=data,headers=headers or {}),timeout=timeout) as response:
        payload=response.read(limit+1)
        if len(payload)>limit: raise ValueError("feed exceeds pilot size cap")
        return payload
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
    return {g:c for g,c in list(raw.items())[:8] if gtin_ok(g) and c in ("electronics","home","sports","tools","beauty")}
def awin_merchant():
    merchant=os.getenv("AC_AWIN_MERCHANT_ID","131974")
    return merchant if merchant in ("131974","17430","auto") else ""
def awin_feed_url():
    return os.getenv("AC_AWIN_FEED_URL","").strip() or os.getenv("Awin Product Feed","").strip()
def awin_configured():
    return os.getenv("AC_AWIN_ENABLED")=="yes" and bool(awin_merchant()) and bool(os.getenv("AC_AWIN_FEEDS_JSON") or awin_feed_url()) and (bool(targets()) or awin_merchant()=="auto")
class NoApprovedFeed(ValueError):
    pass

def catalog_timestamp(value):
    try:
        dt=datetime.fromisoformat(str(value).strip().replace("Z","+00:00"))
        if dt.tzinfo is None: dt=dt.replace(tzinfo=ZoneInfo("Europe/Berlin"))
        return dt.astimezone(timezone.utc)
    except (ValueError,TypeError): return None

def awin_feed_config():
    explicit=os.getenv("AC_AWIN_FEEDS_JSON")
    if explicit:
        feeds=json.loads(explicit)
        if not isinstance(feeds,list) or len(feeds)!=1 or not isinstance(feeds[0],dict) or feeds[0].get("approved") is not True or str(feeds[0].get("merchant_id"))!=awin_merchant():
            raise ValueError("unexpected advertiser configuration")
        supplied=feeds[0].get("download_url","")
    else:
        supplied=awin_feed_url()
    # The owner's pasted feed stays in Railway. Confirm German market and active membership
    # using the authenticated Awin feed directory before processing any product data.
    from urllib.parse import unquote
    u=urlsplit(supplied)
    if u.scheme!="https" or u.hostname not in ("productdata.awin.com","ui.awin.com") or u.username or u.password or u.port not in (443,None):
        raise ValueError("invalid Awin feed host")
    if u.hostname=="ui.awin.com":
        listing=re.fullmatch(r"/productdata-darwin-download/publisher/3184717/([A-Za-z0-9._~-]+)/1/feedList/?",u.path)
        if not listing or u.query or u.fragment: raise ValueError("invalid Awin feed path")
        mode,key="list",listing.group(1)
    else:
        m=re.match(r"^/datafeed/(download|list)/apikey/([A-Za-z0-9._~-]+)(?:/|$)",u.path)
        if not m: raise ValueError("invalid Awin feed path")
        mode,key=m.groups()
    directory="https://ui.awin.com/productdata-darwin-download/publisher/3184717/"+key+"/1/feedList"
    raw=download(directory,limit=4_000_000)
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    selected=[]; getgoods_pilot=None
    fid=re.search(r"/fid/([0-9]+)(?:/|$)",u.path)
    mid=re.search(r"/mid/([0-9]+)(?:/|$)",u.path)
    if mode=="download" and not (fid or mid): raise ValueError("feed identifier required")
    joined=set(); joined_de=set(); rockbros_directory=[]; enhanced_rockbros=None
    directory_rows=0; active_de=set(); selected_merchant_rows=0; active_legacy_de=set(); statuses={}; regions={}; auto=awin_merchant()=="auto"
    for row in reader:
        v={str(k).strip().lower():str(val or "").strip() for k,val in row.items()}
        directory_rows+=1
        status=v.get("membership status","").lower()
        region=v.get("primary region","").upper()
        status_label=status if re.fullmatch(r"[a-z _-]{1,30}",status) else "other"
        region_label=region if re.fullmatch(r"[A-Z]{2}",region) else "other"
        statuses[status_label]=statuses.get(status_label,0)+1
        regions[region_label]=regions.get(region_label,0)+1
        mid_value=v.get("advertiser id","")
        if mid_value.isdigit() and status in ("active","joined"):
            joined.add(mid_value)
            if region=="DE": joined_de.add(mid_value)
        if mid_value==awin_merchant(): selected_merchant_rows+=1
        if mid_value.isdigit() and v.get("primary region","").upper()=="DE" and v.get("membership status","").lower()=="active":
            active_de.add(mid_value)
            if v.get("datafeed format","").lower() in ("awin","legacy"): active_legacy_de.add(mid_value)
        # Record only bounded, non-secret feed metadata for the approved German partner.
        # Never log URL, key, or arbitrary provider text.
        if auto and mid_value=="122456" and region=="DE" and status in ("active","joined"):
            fmt=v.get("datafeed format","").lower()
            raw_size=v.get("no of products","").replace(",","")
            rockbros_directory.append({"format":fmt if fmt in ("awin","legacy","google","enhanced") else "other",
                "products":int(raw_size) if raw_size.isdigit() and len(raw_size)<=8 else None,
                "vertical_category":classify_category(v.get("vertical","")),
                "fresh":bool(catalog_timestamp(v.get("last imported","")) and datetime.now(timezone.utc)-timedelta(hours=24)<=catalog_timestamp(v.get("last imported",""))<=datetime.now(timezone.utc)+timedelta(minutes=5))})
        if auto and mid_value=="122456" and region=="DE" and status in ("active","joined") and v.get("datafeed format","").lower()=="google":
            stamp=catalog_timestamp(v.get("last imported",""))
            if stamp and datetime.now(timezone.utc)-timedelta(hours=24)<=stamp<=datetime.now(timezone.utc)+timedelta(minutes=5) and os.getenv("AC_AWIN_PUBLISHER_TOKEN",""):
                # The separate publisher credential is used only at the fixed official API URL.
                if enhanced_rockbros is None or stamp>catalog_timestamp(enhanced_rockbros["last_imported"]):
                    enhanced_rockbros={"approved":True,"merchant_id":"122456","region":"DE","membership":status,"vertical":"sports","last_imported":stamp.isoformat(),"enhanced":True}
        if v.get("datafeed format","").lower() not in ("awin","legacy"): continue
        # The filtered Getgoods feed was generated by the official Create-a-Feed UI.
        # Authorize this exact advertiser + feed + region only on verified active membership.
        if auto and mode=="list" and mid_value=="17430" and region=="AT" and status in ("active","joined") and v.get("feed id")=="40071":
            getgoods_pilot=getgoods_at_feed(key,v)
            continue
        # The authenticated feed list contains joined and pre-join promotable feeds.
        # Only explicitly active or documented pre-join statuses are eligible; blocked/unknown statuses never qualify.
        if auto:
            if commercial_ready() and status not in ("active","joined"): continue
            if status not in ("active","joined","notjoined","not joined","soft","soft membership","auto-join","autojoin"): continue
            if region_label=="other": continue
            vertical=v.get("vertical","").lower()
            # ROCKBROS is verified as cycling equipment; only active German rows may use this fallback.
            if mid_value=="122456" and region=="DE" and status in ("active","joined") and classify_category(vertical)=="other":
                vertical="sports"
            if vertical and classify_category(vertical)=="other" and vertical not in ("retail","shopping","department stores","general merchandise","consumer goods","marketplace","multi category","other","various"): continue
            if not mid_value.isdigit(): continue
        elif region!="DE" or status!="active" or mid_value!=awin_merchant(): continue
        merchant=mid_value
        if fid and v.get("feed id")!=fid.group(1): continue
        if mid and merchant!=mid.group(1): continue
        url=supplied if mode=="download" else v.get("url","")
        p=urlsplit(url)
        if p.scheme!="https" or p.hostname!="productdata.awin.com" or p.username or p.password or p.port not in (443,None) or not p.path.startswith("/datafeed/download/apikey/"+key+"/"): continue
        d=re.search(r"/delimiter/([^/]+)(?:/|$)",p.path)
        delim=unquote(d.group(1)) if d else ","
        if delim not in (",",";","|","\\t"): continue
        candidate={"approved":True,"merchant_id":merchant,"download_url":url,"delimiter":delim}
        if auto:
            try: size=int(v.get("no of products","0").replace(",",""))
            except ValueError: continue
            if not 1<=size<=50000: continue
            candidate.update({"region":region,"vertical":vertical,"size":size,"membership":status,"last_imported":v.get("last imported","")})
            selected.append(candidate)
        else:
            selected.append(candidate)
            break
    if auto:
        print("partner_overview "+json.dumps({"directory_rows":directory_rows,"joined":len(joined),"joined_de":len(joined_de),"programs":{mid:mid in joined for mid in ("15039","30691","11717","68844","107814")}}),flush=True)
        now=datetime.now(timezone.utc)
        def feed_priority(f):
            dt=catalog_timestamp(f.get("last_imported"))
            fresh=bool(dt and now-timedelta(hours=24)<=dt<=now+timedelta(minutes=5))
            return (not fresh,f["membership"] not in ("active","joined"),f["region"] not in ("DE","AT","FR","NL","BE","ES","IT","IE","PT","FI"),not 150<=f["size"]<=8000,abs(f["size"]-1500))
        selected.sort(key=feed_priority)
        # Round-robin across verticals so a single retailer or product type cannot fill the catalog.
        unique=[]; seen=set(); groups={}
        for f in selected:
            if f["merchant_id"] in seen: continue
            seen.add(f["merchant_id"])
            groups.setdefault(classify_category(f.get("vertical","")),[]).append(f)
        while groups and len(unique)<BASE_FEED_LIMIT:
            for category in list(groups):
                unique.append(groups[category].pop(0))
                if not groups[category]: del groups[category]
                if len(unique)>=BASE_FEED_LIMIT: break
        # Keep fresh German feeds discoverable even if a vertical filled the shortlist.
        german = [f for f in selected if f["region"]=="DE" and not feed_priority(f)[0]]
        present = {f["merchant_id"] for f in unique}
        for f in german:
            if f["merchant_id"] not in present:
                unique.insert(0, f)
                present.add(f["merchant_id"])
        # Retain the existing diversified shortlist; extend it with fresh EUR-market
        # merchants rather than spending the whole budget on non-EUR feeds.
        # A newly joined, eligible, fresh German feed must not be displaced by preview-only feeds.
        active_de_priority=[f for f in selected if f["membership"] in ("active","joined") and f["region"]=="DE" and not feed_priority(f)[0]]
        active_first=[]; active_seen=set()
        for f in active_de_priority+unique:
            if f["merchant_id"] not in active_seen:
                active_first.append(f); active_seen.add(f["merchant_id"])
        shortlist=active_first[:BASE_FEED_LIMIT]
        included={f["merchant_id"] for f in shortlist}
        for f in selected:
            if len(shortlist)>=FEED_LIMIT: break
            if f["merchant_id"] in included or f["region"] not in EURO_MARKETS or feed_priority(f)[0]: continue
            shortlist.append(f)
            included.add(f["merchant_id"])
        selected=shortlist
        selected.sort(key=lambda f: (not bool(catalog_timestamp(f.get("last_imported")) and now-timedelta(hours=24)<=catalog_timestamp(f.get("last_imported"))<=now+timedelta(minutes=5)), f["region"] not in EURO_MARKETS))
        # Active partnerships in all supported markets precede preview-only feeds.
        selected.sort(key=lambda f: (0 if f["membership"] in ("active","joined") and f["region"]=="DE" else 1 if f["membership"] in ("active","joined") else 2))
        if enhanced_rockbros:
            selected=[f for f in selected if f["merchant_id"]!="122456"]
            selected.insert(0,enhanced_rockbros)
            selected=selected[:FEED_LIMIT]
        if getgoods_pilot: selected.insert(0,getgoods_pilot)
        print("rockbros_directory "+json.dumps({"rows":rockbros_directory[:8],"selected_legacy":any(f["merchant_id"]=="122456" and not f.get("enhanced") for f in selected),"selected_enhanced":any(f["merchant_id"]=="122456" and f.get("enhanced") is True for f in selected)}),flush=True)
    if not selected:
        print("affiliate_directory "+json.dumps({"rows":directory_rows,"recognized_columns":sum(1 for x in ("advertiser id","primary region","membership status","datafeed format","url") if x in [str(k).strip().lower() for k in (reader.fieldnames or [])]),"selected_merchant_rows":selected_merchant_rows,"active_de_ids":sorted(active_de)[:30],"active_legacy_de_ids":sorted(active_legacy_de)[:30],"statuses":statuses,"regions":regions}),flush=True)
        raise NoApprovedFeed("no verified active German legacy feed")
    return selected
def valid_product_link(link,merchant=None):
    merchant=merchant or awin_merchant()
    if not merchant or not merchant.isdigit(): return False
    try:
        u=urlsplit(link)
        if u.scheme!="https" or u.hostname not in ("www.awin1.com","awin1.com") or u.username or u.password or u.port not in (443,None):
            return False
        q=parse_qs(u.query)
        if u.path=="/pclick.php":
            return q.get("a")==["3184717"] and q.get("m")==[merchant] and len(q.get("p",[]))==1 and q["p"][0].isdigit()
        return u.path=="/cread.php" and q.get("awinaffid")==["3184717"] and q.get("awinmid")==[merchant] and len(q.get("ued",[]))==1
    except (ValueError,TypeError):
        return False

def product_image_url(value):
    # Only public HTTPS image locations from the authenticated feed.
    import ipaddress
    if not isinstance(value,str): return ""
    value=value.strip()
    if not 0<len(value)<=2048 or any(c.isspace() or ord(c)<32 for c in value): return ""
    try:
        u=urlsplit(value)
        host=u.hostname or ""
        if u.scheme!="https" or u.username or u.password or u.port not in (443,None) or not u.path or u.fragment: return ""
        if not re.fullmatch(r"[a-z0-9.-]+",host) or "." not in host or host.endswith((".local",".localhost",".internal",".test")): return ""
        try: ipaddress.ip_address(host); return ""
        except ValueError: pass
        if re.search(r"(?:apikey|access_token|secret|password)",value,re.I): return ""
        if host in ("ui.awin.com","productdata.awin.com","awin1.com","www.awin1.com"): return ""
        return value
    except ValueError: return ""

CATEGORY_NAMES={"electronics":"Elektronik / Electronics","fashion":"Mode & Accessoires / Fashion","home":"Wohnen & Haushalt / Home","garden":"Garten / Garden","sports":"Sport & Freizeit / Sports","tools":"Werkzeug & DIY / Tools","beauty":"Beauty & Pflege / Beauty","books":"Bücher & Medien / Books","office":"Büro & Schule / Office","kids":"Spielzeug & Familie / Family","pets":"Haustierbedarf / Pets","auto":"Auto & Zubehör / Automotive","food":"Lebensmittel / Food","other":"Weitere Produkte / More"}
def semantic_card_category(title, fallback):
    # Merchant vertical is not evidence that an explicit stationery product is sporting goods.
    # Do not infer "notebook" alone: it may mean a laptop.
    name=" ".join(str(title).casefold().split())
    if re.search(r"\b(?:notizblock|haftnotizen|sticky notes|sticky-note pad|bloc de notes adhésives|bloc de notas adhesivas)\b",name):return "office"
    return fallback

def catalog_category(title, shop, fallback):
    import re, unicodedata
    name = " ".join(unicodedata.normalize("NFKC", title).casefold().split())
    corrected=semantic_card_category(name,fallback)
    if corrected!=fallback:return corrected
    if name in {"shipping protection", "versandschutz", "shipping insurance"}:
        return None
    if re.search(r"\b(abito donna|costume triangolo|décolleté|decolletè|pantalone donna)\b", name):
        return "fashion"
    if "beshap" in shop.casefold() and re.search(r"\b(?:gaine|culotte|panty|body|collant|shapewear|soutien-gorge|legging)\b", name):
        return "fashion"
    if "wellshave" in (shop + " " + name).casefold() and "tondeuse" in name:
        return "beauty"
    if re.search(r"\b(schlangenbohrer|bandsägeblatt|tauchsägeblatt)\b", name):
        return "tools"
    return fallback

def classify_category(value):
    import unicodedata
    v=unicodedata.normalize("NFKD",str(value or "").casefold())
    v="".join(c for c in v if not unicodedata.combining(c))
    groups=(
      ("electronics",("electronic","computer","audio","telefon","elektronik","smartphone","laptop","tablet","informatique","ordinateur","auricular","headphone","kopfh o rer","kopfh orer","television","televiseur","smartwatch","cuffie","televisore","monitor","kamera","camera")),
      ("fashion",("fashion","clothing","apparel","mode","schuh","jewellery","jewelry","bekleidung","vetement","chaussure","ropa","calzado","abbigliamento","scarpe","kleding","schoenen","robe","kleid","trouser","pantalon","pantaloni","sneaker","handtasche","handbag","sac a main","t-shirt","pullover","sweater","jeans","blouse","hemd","shirt","jacke","mantel","bijoux","joyeria","gioielli","horloge","armband","schmuck")),
      ("garden",("garden","garten","jardin","giardino","tuin","pflanz","arrosage","rasenmaher","tondeuse","grasmaaier")),
      ("sports",("sport","fitness","outdoor","deporte","palestra","velo","bicycle","fahrrad","bicicleta","bici","running","training","yoga","hantel","dumbbell","camping","randonnee")),
      ("tools",("tool","diy","werkzeug","hardware","outillage","bricolage","herramienta","utensili","gereedschap","bohrmaschine","perceuse","akkuschrauber","industrial","industrie","industria","maschinen")),
      ("beauty",("beauty","cosmetic","pflege","kosmetik","health","gesundheit","beaute","soin","parfum","perfume","shampoo","maquillage","maquillaje","trucco","cosmetica","skincare","hautpflege","siero","creme","crema","salute","higiene","hygiene","seife","soap","serum","lipstick")),
      ("books",("book","media","bucher","livre","libro","boeken","novel","romanzo")),
      ("office",("office","stationery","buro","school","papeterie","papeleria","cartoleria","kantoor","schreibwaren","papier")),
      ("kids",("toy","baby","children","spielzeug","kinder","jouet","enfant","juguete","bebe","giocattol","speelgoed","puzzle","poussette","kinderwagen")),
      ("pets",("pet supplies","pet food","tierbedarf","haustier","chien","chat domestique","katze","hund","mascota","animali domestici","huisdier","croquette","hundefutter")),
      ("auto",("automotive","auto zubehor","car parts","car accessories","autoteile","pneumatique","reifen","tyre","neumatico","ricambi auto","accessoires auto","autobanden")),
      ("food",("food","lebensmittel","grocery","groceries","aliment","nourriture","epicerie","alimenti","cafe","coffee","kaffee","chocolate","chocolat","tee","pasta","olivenol","huile d olive")),
      ("home",("home","household","furniture","kitchen","wohnen","haushalt","mobel","kuche","maison","meuble","cuisine","hogar","mueble","cocina","casa","arredamento","cucina","huishoud","meubel","sofa","canape","lampe","lamp","bett","lit double","matratze","mattress","table basse","stuhl","chaise","sedia","decke","kissen","coussin","vaisselle","geschirr","assiette","pfanne","poele","tasse","mug","deco"))
    )
    for key,words in groups:
        if any(w in v for w in words): return key
    return "other"

CATALOG_LIMIT=8000
GETGOODS_AT_LIMIT=2000
PUBLIC_CATALOG_LIMIT=CATALOG_LIMIT+GETGOODS_AT_LIMIT
INTERNATIONAL_LIMIT=6000
INTERNATIONAL_PER_FEED=600
INTERNATIONAL_PER_MARKET=1800
# ISO codes with two decimal minor units only. Never infer a currency from a country.
INTERNATIONAL_CURRENCIES=frozenset("USD GBP CHF CAD AUD NZD CNY BRL PLN DKK SEK NOK CZK HUF RON MXN INR ZAR HKD SGD AED SAR MAD TRY ILS THB TWD".split())
BASE_FEED_LIMIT=100
FEED_LIMIT=150
# Only explicit EUR rows enter the current catalogue. Prioritize likely EUR markets.
EURO_MARKETS=frozenset("AT BE CY DE EE ES FI FR GR HR IE IT LT LU LV MT NL PT SI SK".split())
PER_FEED_LIMIT=1000
def feed_product_images(row):
    images=[]
    for field in ("large_image","merchant_image_url","aw_image_url","image_url","image_link","alternate_image","alternate_image_2","alternate_image_3","alternate_image_4","merchant_thumb_url","aw_thumb_url"):
        value=product_image_url(row.get(field))
        if value and value not in images: images.append(value)
    return images[:5]

def feed_product_image(row):
    images=feed_product_images(row)
    return images[0] if images else ""

def verified_text(value,limit=200):
    return " ".join(value.split())[:limit] if isinstance(value,str) else ""

def supplier_description(row):
    """Bounded, plain-text partner information; never render supplier HTML."""
    from html.parser import HTMLParser
    class PlainText(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.parts=[]
            self.hidden=0
        def handle_starttag(self,tag,attrs):
            if tag in ("script","style","noscript","template"): self.hidden+=1
            elif tag in ("p","br","li","div","h1","h2","h3"): self.parts.append(" ")
        def handle_endtag(self,tag):
            if tag in ("script","style","noscript","template"):
                self.hidden=max(0,self.hidden-1)
            elif tag in ("p","li","div","h1","h2","h3"): self.parts.append(" ")
        def handle_data(self,data):
            if not self.hidden: self.parts.append(data)
    for field in ("description","product_description","merchant_product_description","description_short"):
        value=row.get(field)
        if not isinstance(value,str): continue
        parser=PlainText()
        try:
            parser.feed(value[:12000]); parser.close()
        except (ValueError,AssertionError): continue
        text=re.sub(r"https?://[^\s<>]+|www\.[^\s<>]+"," ","".join(parser.parts),flags=re.I)
        text=" ".join(text.split())
        if len(text)<40: continue
        if len(text)>1200: text=text[:1200].rsplit(" ",1)[0].rstrip(" ,;:") + "…"
        return text
    return ""

def image_list(o):
    values=o.get("image_urls",[])
    if not isinstance(values,list): values=[]
    result=[]
    for value in [o.get("image_url")]+values[:5]:
        v=product_image_url(value)
        if v and v not in result: result.append(v)
    return result[:5]

def preview_image_list(o):
    # On a legally configured preview only explicitly reviewed sources load
    # automatically in visitors' browsers. Keep original feed rows unchanged.
    images=image_list(o)
    if not preview_legal_ready() or not study_mode():
        return images
    allowed={v.strip().lower() for v in os.getenv("AC_PREVIEW_IMAGE_HOSTS","").split(",") if v.strip()}
    # Do not expose visitors to a newly added third-party host. Serve only the
    # exact supplier image from the approved AT product via a bounded same-origin path.
    if getgoods_preview_image_source(o):
        return [PUBLIC_URL+"getgoods-image/"+product_path(o).rsplit("/",1)[-1]+".jpg"]
    return [v for v in images if urlsplit(v).hostname in allowed]

def getgoods_preview_image_source(o):
    if o.get("market")!="AT" or o.get("brand")!="Wera" or o.get("shop")!="getgoods DE" or not gtin_ok(o.get("gtin")) or not str(o.get("offer_id","")).startswith("17430:") or not valid_product_link(o.get("url",""),"17430"): return ""
    for image in image_list(o):
        try:
            u=urlsplit(image)
            if u.hostname!="asset.re-in.de" or u.scheme!="https" or u.username or u.password or u.port not in (None,443) or u.fragment: continue
            if not re.fullmatch(r"/isa/160267/c1/-/de/([A-Za-z0-9_-]{1,64})/\1\.jpg",u.path): continue
            if parse_qs(u.query)!= {"y":["500"],"x":["500"],"align":["center"]}: continue
            return image
        except ValueError: continue
    return ""

# Fixed resource budget; no arbitrary URL relay, forwarding of visitor headers,
# cookies, or redirects. Cache only genuine JPEG bytes, never dynamic content.
from collections import OrderedDict
_GETGOODS_IMAGE_CACHE=OrderedDict()
_GETGOODS_IMAGE_LOCK=threading.Lock()
_GETGOODS_IMAGE_GATE=threading.BoundedSemaphore(2)
_GETGOODS_IMAGE_BYTES=0
_GETGOODS_IMAGE_DAY=""
_GETGOODS_IMAGE_DAY_BYTES=0
_GETGOODS_IMAGE_MAX_BYTES=500_000
_GETGOODS_IMAGE_CACHE_LIMIT=12_000_000
_GETGOODS_IMAGE_DAY_LIMIT=48_000_000

def getgoods_image_bytes(o):
    global _GETGOODS_IMAGE_BYTES,_GETGOODS_IMAGE_DAY,_GETGOODS_IMAGE_DAY_BYTES
    source=getgoods_preview_image_source(o)
    if not source: return None
    key=hashlib.sha256(source.encode()).hexdigest()
    def cached():
        global _GETGOODS_IMAGE_BYTES
        with _GETGOODS_IMAGE_LOCK:
            c=_GETGOODS_IMAGE_CACHE.get(key)
            if c and time.monotonic()<c[0]:
                _GETGOODS_IMAGE_CACHE.move_to_end(key); return c[1]
            if c:
                del _GETGOODS_IMAGE_CACHE[key]; _GETGOODS_IMAGE_BYTES-=len(c[1])
    b=cached()
    if b: return b
    if not _GETGOODS_IMAGE_GATE.acquire(timeout=.25): return None
    try:
        b=cached()
        if b: return b
        with _GETGOODS_IMAGE_LOCK:
            day=datetime.now(timezone.utc).date().isoformat()
            if day!=_GETGOODS_IMAGE_DAY: _GETGOODS_IMAGE_DAY=day; _GETGOODS_IMAGE_DAY_BYTES=0
            if _GETGOODS_IMAGE_DAY_BYTES+_GETGOODS_IMAGE_MAX_BYTES>_GETGOODS_IMAGE_DAY_LIMIT: return None
            _GETGOODS_IMAGE_DAY_BYTES+=_GETGOODS_IMAGE_MAX_BYTES
        try:
            with _opener.open(Request(source,headers={"Accept":"image/jpeg","User-Agent":"AC-GlobalShop-Product-Images"}),timeout=6) as response:
                if response.status!=200 or response.headers.get_content_type()!="image/jpeg": return None
                b=response.read(_GETGOODS_IMAGE_MAX_BYTES+1)
            if not 4<=len(b)<=_GETGOODS_IMAGE_MAX_BYTES or not b.startswith(b"\xff\xd8\xff") or not b.endswith(b"\xff\xd9"): return None
        except (ValueError,HTTPError,OSError): return None
        with _GETGOODS_IMAGE_LOCK:
            _GETGOODS_IMAGE_DAY_BYTES-=_GETGOODS_IMAGE_MAX_BYTES-len(b)
            old=_GETGOODS_IMAGE_CACHE.pop(key,None)
            if old: _GETGOODS_IMAGE_BYTES-=len(old[1])
            while _GETGOODS_IMAGE_CACHE and _GETGOODS_IMAGE_BYTES+len(b)>_GETGOODS_IMAGE_CACHE_LIMIT:
                _,prev=_GETGOODS_IMAGE_CACHE.popitem(last=False);_GETGOODS_IMAGE_BYTES-=len(prev[1])
            _GETGOODS_IMAGE_CACHE[key]=(time.monotonic()+3600,b);_GETGOODS_IMAGE_BYTES+=len(b)
        return b
    finally: _GETGOODS_IMAGE_GATE.release()

def awin_offer_id(link,merchant):
    if not valid_product_link(link,merchant): return ""
    try:
        q=parse_qs(urlsplit(link).query)
        if urlsplit(link).path=="/pclick.php" and len(q.get("p",[]))==1 and re.fullmatch(r"[0-9]{1,32}",q["p"][0]): return merchant+":"+q["p"][0]
    except (TypeError,ValueError): pass
    return ""

def product_path(o):
    # Market and seller are part of the identity; title changes do not change the URL.
    raw=str(o.get("market","DE"))+"|"+str(o.get("gtin") or o.get("offer_id",""))+"|"+str(o.get("shop","")).casefold()
    # Keep existing EUR URLs stable; a different currency is a distinct offer.
    if o.get("currency","EUR")!="EUR": raw+="|"+str(o["currency"])
    return "/product/"+hashlib.sha256(raw.encode()).hexdigest()[:24]


SYNC_SECONDS = 900
_last_directory = None
_last_full_scan = 0.0

def demand_priority():
    from owner_dashboard import _RESEARCH
    rules = {}
    for _,_,term,freq,_ in _RESEARCH:
        words = tuple(re.findall(r"\w+",term.casefold()))
        if words:
            rules.setdefault(max(words,key=len),[]).append((words, freq))
    if not rules:
        return lambda title: 0
    anchors = re.compile("|".join(map(re.escape,sorted(rules,key=len,reverse=True))))
    def rank(title):
        title = title.casefold()
        return max((1+freq for word in set(anchors.findall(title))
                    for words,freq in rules[word] if all(w in title for w in words)),default=0)
    return rank

def getgoods_at_feed(key, directory_row):
    # Match the provider directory row before deriving the exact UI-generated filtered URL.
    stamp=catalog_timestamp(directory_row.get("last imported"))
    now=datetime.now(timezone.utc)
    if not stamp or not now-timedelta(hours=24)<=stamp<=now+timedelta(minutes=5): return None
    raw=directory_row.get("url", "")
    try:
        u=urlsplit(raw)
        if u.scheme!="https" or u.hostname!="productdata.awin.com" or u.username or u.password or u.port not in (443,None): return None
        if not u.path.startswith("/datafeed/download/apikey/"+key+"/"): return None
    except ValueError: return None
    columns="aw_deep_link,product_name,aw_product_id,merchant_product_id,merchant_image_url,description,merchant_category,search_price,merchant_name,merchant_id,category_name,category_id,aw_image_url,currency,store_price,delivery_cost,merchant_deep_link,language,last_updated,display_price,data_feed_id,brand_name,condition,commission_group,delivery_restrictions,delivery_time,in_stock,is_for_sale,ean,product_GTIN"
    url="https://productdata.awin.com/datafeed/download/apikey/"+key+"/language/de/fid/40071/bid/76779/columns/"+columns+"/format/csv/delimiter/%2C/compression/gzip/"
    return {"approved":True,"merchant_id":"17430","download_url":url,"delimiter":",","region":"AT","vertical":"tools","membership":directory_row["membership status"].lower(),"last_imported":directory_row["last imported"],"pilot":"getgoods_at_wera"}

def getgoods_at_offers(feed, payload):
    # Separate bounded reserve, so the existing preview catalog does not lose its slots.
    # Diagnostic counters contain only fixed labels and numbers, never row data,
    # provider URLs, account credentials, or customer details.
    counters={}
    def reject(code):
        counters[code]=counters.get(code,0)+1
    def finish(rows,accepted):
        print("getgoods_validation_summary "+json.dumps({"rows":rows,"accepted":len(accepted),"rejected":counters}),flush=True)
        return accepted
    if feed.get("pilot")!="getgoods_at_wera" or feed.get("merchant_id")!="17430" or feed.get("region")!="AT" or feed.get("membership") not in ("active","joined"):
        reject("unapproved_feed_identity"); return finish(0,[])
    dt=catalog_timestamp(feed.get("last_imported")); now=datetime.now(timezone.utc)
    if not dt or not now-timedelta(hours=24)<=dt<=now+timedelta(minutes=5):
        reject("directory_timestamp_invalid_or_stale"); return finish(0,[])
    if not payload.startswith(b"\x1f\x8b"): raise ValueError("unexpected filtered feed format")
    with gzip.GzipFile(fileobj=io.BytesIO(payload)) as gz: raw=gz.read(12_000_001)
    if len(raw)>12_000_000: raise ValueError("filtered feed exceeds size limit")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    required={"data_feed_id","merchant_id","merchant_name","brand_name","condition","in_stock","is_for_sale","currency","delivery_time","ean","merchant_deep_link","aw_deep_link","merchant_image_url","search_price","delivery_cost","product_name"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames): raise ValueError("filtered feed missing required columns")
    out=[]; seen=set(); rows=0
    for i,row in enumerate(reader):
        if i>=5000: raise ValueError("filtered feed exceeds row cap")
        rows+=1
        mismatch=next((k for k,v in {"data_feed_id":"40071","merchant_id":"17430","merchant_name":"getgoods DE","brand_name":"Wera","condition":"neu","in_stock":"1","is_for_sale":"1","currency":"EUR","delivery_time":"Auf Lager, Lieferzeit 3-4 Werktage"}.items() if row.get(k)!=v),None)
        if mismatch:
            reject("row_"+mismatch); continue
        gtin=(row.get("product_GTIN") or row.get("ean") or "").strip()
        if not gtin_ok(gtin) or gtin in seen:
            reject("gtin_invalid_or_duplicate"); continue
        # A direct merchant URL, never followed for tracking tests, explicitly identifies Austria.
        try:
            u=urlsplit(row["merchant_deep_link"])
            if u.scheme!="https" or u.hostname!="www.getgoods.com" or u.username or u.password or u.port not in (443,None) or parse_qs(u.query).get("dciso")!=["AT"]:
                reject("merchant_url_or_market_invalid"); continue
        except ValueError:
            reject("merchant_url_or_market_invalid"); continue
        link=row["aw_deep_link"]
        offer_id=awin_offer_id(link,"17430")
        if not offer_id:
            reject("tracking_link_invalid"); continue
        price=cents(row["search_price"]); shipping=cents(row["delivery_cost"])
        title=verified_text(row["product_name"]); image=product_image_url(row["merchant_image_url"])
        if not price or shipping is None or not title or not image or urlsplit(image).hostname!="asset.re-in.de":
            reject("price_shipping_title_image_invalid"); continue
        stamp=(row.get("last_updated") or "").strip()
        checked=catalog_timestamp(stamp) if stamp else dt
        if not checked:
            reject("row_timestamp_invalid"); continue
        if not now-timedelta(hours=24)<=checked<=now+timedelta(minutes=5):
            reject("row_timestamp_stale_or_future"); continue
        seen.add(gtin)
        out.append({"network":"awin","market":"AT","merchant_id":"17430","gtin":gtin,"offer_id":offer_id,"title":title,"shop":"getgoods DE","category":"tools","price_cents":price,"shipping_cents":shipping,"currency":"EUR","url":link,"image_url":image,"image_urls":[image],"brand":"Wera","supplier_description":supplier_description(row),"shipping_country":"AT","delivery_time":"3–4 Werktage","stock_status":"in_stock","checked_at":checked.isoformat(),"_member":True})
    # If the provider grows, cap deterministically by valid GTIN; don't claim all rows were imported.
    accepted=sorted(out,key=lambda x:x["gtin"])[:GETGOODS_AT_LIMIT]
    if len(out)>len(accepted): counters["row_limit"]=len(out)-len(accepted)
    return finish(rows,accepted)

def awin_refresh():
    global _last_directory, _last_full_scan
    feeds=awin_feed_config()
    if not isinstance(feeds,list) or not 1<=len(feeds)<=(FEED_LIMIT+1 if awin_merchant()=="auto" else 2): raise ValueError("unexpected number of approved feeds")
    auto = awin_merchant()=="auto"
    fingerprint = hashlib.sha256(json.dumps(feeds,sort_keys=True).encode()).digest()
    if (auto and _last_directory==fingerprint and time.monotonic()-_last_full_scan < 3500
            and all(f.get("last_imported") for f in feeds)):
        with _sync_lock:
            if _sync_rows["awin"] and _sync_state["awin"].get("state")=="ok":
                print("directory_unchanged reusing validated snapshot",flush=True)
                return list(_sync_rows["awin"])
    rank = demand_priority()
    rows=[]; pilot_rows=[]; enhanced_rows=[]; international=[]; int_markets={}; wanted=targets(); counts={}; seen=set()
    extra = 0
    started = time.monotonic()
    def bump(k): counts[k]=counts.get(k,0)+1
    # Restore validated sale routes before slower preview-only feeds. The directory
    # remains the authority for memberships and freshness.
    for feed in sorted(feeds,key=lambda f: 0 if isinstance(f,dict) and f.get("enhanced") is True and str(f.get("merchant_id"))=="122456" else 1):
        if not isinstance(feed,dict) or feed.get("approved") is not True: continue
        if auto and time.monotonic()-started>150 and (rows or international):
            bump("cycle_budget_reached"); break
        if auto and len(rows)>=CATALOG_LIMIT and len(international)>=INTERNATIONAL_LIMIT:
            if extra>=10 or time.monotonic()-started>120: break
            if feed.get("region")!="DE": continue
            stamp=catalog_timestamp(feed.get("last_imported"))
            if not stamp or stamp < datetime.now(timezone.utc)-timedelta(hours=24): continue
            extra+=1
        merchant=str(feed.get("merchant_id",""))
        auto=awin_merchant()=="auto"
        feed_accepted=0; int_feed_accepted=0
        if not merchant.isdigit() or (not auto and merchant!=awin_merchant()): continue
        if auto and feed.get("enhanced") is True and merchant=="122456" and feed.get("membership") in ("active","joined") and feed.get("region")=="DE":
            # Run the independently bounded feed and keep existing legacy catalog intact if it fails.
            import sys
            try:
                enhanced_rows, stats=rockbros_enhanced.retrieve(os.getenv("AC_AWIN_PUBLISHER_TOKEN",""),_opener,now=datetime.now(timezone.utc),directory_updated=catalog_timestamp(feed["last_imported"]),helpers=sys.modules[__name__])
                print("rockbros_enhanced_sync "+json.dumps(stats),flush=True)
                publish_startup_partner_rows(enhanced_rows)
            except Exception as error:
                bump("enhanced_feed_error")
                status=error.code if isinstance(error,HTTPError) else None
                print("rockbros_enhanced_sync "+json.dumps({"state":"error","type":type(error).__name__,"http_status":status}),flush=True)
            continue
        url=feed.get("download_url","")
        if urlsplit(url).hostname!="productdata.awin.com" or not urlsplit(url).path.startswith("/datafeed/download/"): continue
        if auto and feed.get("pilot")=="getgoods_at_wera":
            # Exact official authorized feed: tolerate one transient provider/transport
            # failure, never retry denials or validation/size failures.
            for attempt in range(2):
                try:
                    payload=download(url,limit=4_000_000,timeout=25)
                    pilot_rows=getgoods_at_offers(feed,payload)
                    print("getgoods_at_verified_pilot",len(pilot_rows),flush=True)
                    publish_startup_partner_rows(pilot_rows)
                    break
                except (ValueError,HTTPError,OSError,EOFError,UnicodeError,csv.Error) as e:
                    status=e.code if isinstance(e,HTTPError) else None
                    print("getgoods_feed_diagnostic "+json.dumps({"attempt":attempt+1,"error_type":type(e).__name__,"http_status":status}),flush=True)
                    transient=(status in (500,502,503,504) if isinstance(e,HTTPError) else isinstance(e,TimeoutError))
                    if attempt==0 and transient:
                        time.sleep(2)
                        continue
                    bump("feed_download_rejected")
                    break
            continue
        try: payload=download(url,limit=4_000_000)
        except (ValueError,HTTPError,OSError) as e:
            if not auto: raise
            bump("feed_download_rejected"); continue
        try:
            unpack_limit=12_000_000
            if payload.startswith(b"\x1f\x8b"):
                with gzip.GzipFile(fileobj=io.BytesIO(payload)) as gz: payload=gz.read(unpack_limit+1)
            elif payload.startswith(b"PK\x03\x04"):
                import zipfile
                with zipfile.ZipFile(io.BytesIO(payload)) as z:
                    files=[x for x in z.infolist() if not x.is_dir()]
                    if len(files)!=1 or files[0].file_size>unpack_limit: raise ValueError("unsupported feed archive")
                    with z.open(files[0]) as member: payload=member.read(unpack_limit+1)
            if len(payload)>unpack_limit: raise ValueError("feed exceeds pilot size cap")
            reader=csv.DictReader(io.TextIOWrapper(io.BytesIO(payload),encoding="utf-8-sig",newline="",errors="replace"),delimiter=feed.get("delimiter",","))
            del payload
            if not reader.fieldnames: raise ValueError("empty feed")
        except (ValueError,OSError,EOFError,UnicodeError,csv.Error) as e:
            if not auto: raise
            bump("feed_decode_or_size_rejected"); continue
        for i,row in enumerate(reader):
            if i>=50000:
                if auto: bump("feed_row_limit"); break
                raise ValueError("feed exceeds pilot row limit")
            bump("rows")
            if str(row.get("merchant_id",""))!=merchant: bump("merchant"); continue
            currency=str(row.get("currency","")).strip().upper()
            foreign=currency!="EUR"
            if foreign:
                if not auto or currency not in INTERNATIONAL_CURRENCIES:
                    bump("currency_"+(currency if re.fullmatch(r"[A-Z]{3}",currency) else "missing_or_invalid")); continue
                if len(international)>=INTERNATIONAL_LIMIT or int_feed_accepted>=INTERNATIONAL_PER_FEED or int_markets.get(feed.get("region","DE"),0)>=INTERNATIONAL_PER_MARKET:
                    bump("international_quota"); continue
            if row.get("in_stock")!="1": bump("stock"); continue
            if row.get("is_for_sale")=="0" or (row.get("product_condition") or row.get("condition") or "").strip().lower() not in ("new","neu"): bump("condition"); continue
            g=row.get("product_GTIN") or row.get("product_gtin") or row.get("ean") or ""
            if not auto and g not in wanted: bump("gtin"); continue
            p=cents(row.get("search_price")); link=row.get("aw_deep_link","")
            if p in (None,0) or not valid_product_link(link,merchant): bump("price_or_link"); continue
            offer_id=awin_offer_id(link,merchant)
            if not gtin_ok(g):
                if not auto or not offer_id: bump("gtin"); continue
                g=""
            stamp=(row.get("last_updated") or "").strip()
            # Awin directory Last Imported identifies the catalog snapshot age.
            # Use that timestamp for auto mode only when no product timestamp is supplied.
            if auto and not stamp: stamp=feed.get("last_imported","")
            if len(stamp)<10 or (not auto and len(stamp)<16): bump("timestamp"); continue
            try:
                dt=datetime.fromisoformat(stamp.replace("Z","+00:00"))
                if dt.tzinfo is None: dt=dt.replace(tzinfo=ZoneInfo("Europe/Berlin"))
                dt=dt.astimezone(timezone.utc)
            except ValueError: bump("invalid_timestamp"); continue
            if auto and not (datetime.now(timezone.utc)-timedelta(hours=24)<=dt<=datetime.now(timezone.utc)+timedelta(minutes=5)): bump("freshness"); continue
            # Prefer the actual product category over the merchant-wide category.
            category=classify_category(" ".join(str(row.get(k) or "") for k in ("merchant_category","category_name","category")))
            if category=="other": category=classify_category(row.get("product_name",""))
            if category=="other": category=classify_category(feed.get("vertical",""))
            category=wanted.get(g,category)
            identity=(merchant,feed.get("region","DE"),g or offer_id,currency)
            if auto and identity in seen: continue
            title=verified_text(row.get("product_name")); shop=verified_text(row.get("merchant_name"))
            if not title or not shop: bump("missing_name"); continue
            priority = rank(title) if auto and not foreign and feed.get("region")=="DE" else 0
            if auto and not foreign and (len(rows)>=CATALOG_LIMIT or feed_accepted>=PER_FEED_LIMIT) and not priority:
                continue
            corrected = catalog_category(title, shop, category)
            if corrected is None: bump("shipping_service"); continue
            if g not in wanted: category = corrected
            images=feed_product_images(row)
            if auto and not images: bump("image_missing"); continue
            seen.add(identity)
            item={"network":"awin","market":feed.get("region","DE"),"merchant_id":merchant,"gtin":g,"offer_id":offer_id,"title":title,"shop":shop,"category":category,"price_cents":p,"shipping_cents":cents(row.get("delivery_cost")),"currency":currency,"url":link,"image_url":images[0] if images else "","image_urls":images,"brand":verified_text(row.get("brand_name") or row.get("brand"),100),"checked_at":dt.isoformat()}
            # Descriptions are used only from an explicitly approved feed or an
            # actively joined advertiser. No description is inferred or generated.
            if not auto or feed.get("membership") in ("active","joined"):
                item["supplier_description"]=supplier_description(row)
            if foreign:
                item["_member"]=feed.get("membership") in ("active","joined")
                international.append(item)
                int_feed_accepted+=1
                int_markets[item["market"]]=int_markets.get(item["market"],0)+1
                continue
            rows.append(item)
            feed_accepted+=1
            if auto:
                rows[-1]["_member"]=feed.get("membership") in ("active","joined")
                rows[-1]["_rank"]=priority
                if feed.get("region")!="DE" and (len(rows)>=CATALOG_LIMIT or feed_accepted>=PER_FEED_LIMIT): break
                if len(rows)>=CATALOG_LIMIT+1500:
                    rows.sort(key=lambda r:-r["_rank"])
                    del rows[CATALOG_LIMIT:]
            if not auto and len(rows)>500: raise ValueError("offer snapshot exceeds pilot limit")
        del reader
    if auto:
        # Reserve existing catalog capacity for actively joined offers, never increase the resource cap.
        rows.sort(key=(lambda r:(not r.get("_member",False),-r["_rank"])) if enhanced_rows else (lambda r:-r["_rank"]))
        del rows[max(0,CATALOG_LIMIT-len(enhanced_rows)):]
        priority_count=sum(bool(row.pop("_rank")) for row in rows)
        rows=enhanced_rows+rows
        print("demand_search", "extra_de_feeds",extra,"matched_offers",priority_count,flush=True)
        if not counts.get("feed_download_rejected") and not counts.get("cycle_budget_reached") and not counts.get("enhanced_feed_error"):
            _last_directory, _last_full_scan = fingerprint, time.monotonic()
        else:
            _last_directory = None
    rows.extend(pilot_rows)
    distribution={}; markets={}; approved_markets={}
    for o in rows:
        distribution[o["category"]]=distribution.get(o["category"],0)+1
        market=o.get("market","DE")
        markets[market]=markets.get(market,0)+1
        if o.get("_member") or not auto:
            approved_markets[market]=approved_markets.get(market,0)+1
    print("affiliate_market_coverage "+json.dumps({"offers_by_market":markets,"member_offers_by_market":approved_markets,"currency":"EUR","capacity":PUBLIC_CATALOG_LIMIT}),flush=True)
    print("affiliate_import_counts "+json.dumps({"categories":distribution,"feeds":[{"merchant":f["merchant_id"],"region":f.get("region","DE"),"size":f.get("size"),"membership":f.get("membership","active"),"last_imported":(catalog_timestamp(f.get("last_imported")).isoformat() if catalog_timestamp(f.get("last_imported")) else None)} for f in feeds],"counts":counts,"accepted":len(rows),"without_gtin":sum(not o["gtin"] for o in rows),"with_images":sum(bool(o.get("image_url")) for o in rows)}),flush=True)
    int_currencies={}
    for item in international: int_currencies[item["currency"]]=int_currencies.get(item["currency"],0)+1
    print("international_catalog_coverage "+json.dumps({"offers":len(international),"markets":int_markets,"currencies":int_currencies,"member_offers":sum(bool(o.get("_member")) for o in international),"capacity":INTERNATIONAL_LIMIT}),flush=True)
    return rows+international
_sync_lock=threading.Lock()
_sync_rows={"awin":[]}
_sync_state={"awin":{"state":"not_configured"}}
_sync_started=None
_first_sync_complete=threading.Event()

def publish_startup_partner_rows(rows):
    """Expose only live, already-validated member rows during a cold start.
    The earlier preview cache remains noncommercial. Do not revive an offer
    from disk, promote an unjoined merchant, or loosen the existing legal gate.
    The full refresh still atomically replaces this bounded interim snapshot.
    """
    if (_first_sync_complete.is_set() or not study_mode() or commercial_ready()
            or awin_merchant()!="auto" or not awin_configured() or not affiliate_pilot_enabled()):
        return 0
    accepted={}
    for row in rows:
        if not isinstance(row,dict) or not affiliate_purchase_allowed(row):
            continue
        accepted[product_path(row)]=row
        if len(accepted)>=PUBLIC_CATALOG_LIMIT: break
    if not accepted: return 0
    with _sync_lock:
        if _first_sync_complete.is_set(): return 0
        cached=_sync_rows["awin"]
        # Preserve remaining preview links; chosen fresh rows replace equal
        # identities, preserving previously validated partner rows from this cycle.
        merged=list(accepted.values())
        seen=set(accepted)
        for row in cached:
            identity=product_path(row)
            if identity not in seen:
                seen.add(identity); merged.append(row)
            if len(merged)>=PUBLIC_CATALOG_LIMIT+INTERNATIONAL_LIMIT: break
        _sync_rows["awin"]=merged
        _sync_state["awin"]={"state":"warming","count":len(merged),"updated_at":datetime.now(timezone.utc).isoformat()}
    print("partner_startup_ready "+json.dumps({"new_verified":len(accepted)}),flush=True)
    return len(accepted)

def sync_status():
    with _sync_lock:
        return {"mode":"private_preview","interval_minutes":SYNC_SECONDS//60,"last_cycle":_sync_started,"networks":{k:dict(v) for k,v in _sync_state.items()}}
def refresh_cycle():
    global _sync_started
    _sync_started=datetime.now(timezone.utc).isoformat()
    for name,configured,fetch in (("awin",awin_configured,awin_refresh),):
        if os.getenv("AC_CATALOG_APPROVED")!="yes" or not configured():
            with _sync_lock:
                _sync_rows[name]=[]
                _sync_state[name]={"state":"not_configured","count":0}
            continue
        try:
            rows=fetch()
            # One fixed, bounded public merchant query for the exact known conflict.
            # No per-request lookups and no changes to other merchant offers.
            if affiliate_pilot_enabled() or commercial_ready():
                rockbros_stock_guard.refresh(rows,_opener)
            with _sync_lock:
                _sync_rows[name]=rows
                _sync_state[name]={"state":"ok","count":len(rows),"eur_count":sum(o.get("currency")=="EUR" for o in rows),"international_count":sum(o.get("currency") in INTERNATIONAL_CURRENCIES for o in rows),"updated_at":datetime.now(timezone.utc).isoformat()}
        except Exception as e:
            # Do not log request URLs, response bodies, or keys.
            with _sync_lock:
                if isinstance(e,NoApprovedFeed) or isinstance(e,HTTPError) and e.code in (401,403):
                    _sync_rows[name]=[]
                _sync_state[name]={"state":"error","error_type":type(e).__name__,"last_attempt":_sync_started,"count":len(_sync_rows[name])}
                # Log fixed diagnostic codes only; never log exception text or URLs.
                if isinstance(e,ValueError):
                    known={"invalid Awin feed host":"invalid_feed_host","invalid Awin feed path":"invalid_feed_path","feed identifier required":"missing_feed_identifier","feed exceeds pilot size cap":"feed_size_limit","feed exceeds pilot row limit":"feed_row_limit","unsupported feed archive":"unsupported_archive","offer snapshot exceeds pilot limit":"offer_limit","no verified active German legacy feed":"no_active_german_feed","unexpected advertiser configuration":"advertiser_config","unapproved API host":"unapproved_host"}
                    _sync_state[name]["error_code"]=known.get(str(e),"invalid_data")
                if isinstance(e,HTTPError): _sync_state[name]["http_status"]=e.code
    print("affiliate_config "+json.dumps({"catalog_approved":os.getenv("AC_CATALOG_APPROVED")=="yes","awin_enabled":os.getenv("AC_AWIN_ENABLED")=="yes","awin_feed_present":bool(os.getenv("AC_AWIN_FEEDS_JSON") or awin_feed_url()),"target_count":len(targets())}),flush=True)
    print("affiliate_refresh "+json.dumps(sync_status()),flush=True)
    refresh_title_coverage()
# IndexNow ownership file is public, not an account credential.
INDEXNOW_KEY="8bd923fac1d045739e7b5a27c61d349f"
_indexnow_attempted=False
def notify_indexnow():
    global _indexnow_attempted
    if study_mode() or _indexnow_attempted or os.getenv("AC_INDEXNOW_ONCE")!="yes": return
    if sync_status().get("networks",{}).get("awin",{}).get("state")!="ok": return
    paths={PUBLIC_URL.rstrip("/")+product_path(o) for o in approved_offers()}
    if not paths: return
    urls=[PUBLIC_URL]+sorted(paths)
    data={"host":urlsplit(PUBLIC_URL).hostname,"key":INDEXNOW_KEY,"keyLocation":PUBLIC_URL+INDEXNOW_KEY+".txt","urlList":urls}
    _indexnow_attempted=True
    try:
        req=Request("https://www.bing.com/indexnow",data=json.dumps(data).encode("utf-8"),headers={"Content-Type":"application/json; charset=utf-8","User-Agent":"ACGlobalShop/1.0"},method="POST")
        with _opener.open(req,timeout=15) as response:
            code=response.status
        print("indexnow_submission "+json.dumps({"urls":len(urls),"http_status":code}),flush=True)
    except HTTPError as e:
        print("indexnow_submission "+json.dumps({"urls":len(urls),"http_status":e.code}),flush=True)
    except (OSError,ValueError) as e:
        print("indexnow_submission "+json.dumps({"urls":len(urls),"error_type":type(e).__name__}),flush=True)
def sync_worker():
    from owner_dashboard import _RESEARCH
    while True:
        cycle_start=time.monotonic()
        try: refresh_cycle()
        except Exception as e: print("affiliate_refresh_error "+type(e).__name__,flush=True)
        finally:
            try: build_product_index()
            except Exception as e: print("preview_index_error "+type(e).__name__,flush=True)
            _first_sync_complete.set()
        # Preserve a bounded, private, short-lived copy of the approved feed
        # rows across Railway sleep. No feed keys or credentials are written.
        try: save_preview_cache()
        except Exception as e: print("preview_cache_error "+type(e).__name__,flush=True)
        try: save_sitemap_snapshot()
        except Exception as e: print("sitemap_snapshot_error "+type(e).__name__,flush=True)
        notify_indexnow()
        if _RESEARCH:
            try:
                de_titles = [o["title"].casefold() for o in approved_offers() if o.get("market") == "DE"]
                matched = 0
                for _, _, term, _, _ in _RESEARCH:
                    words = re.findall(r"\w+", term.casefold())
                    if words and any(all(word in title for word in words) for title in de_titles):
                        matched += 1
                print("owner_research_matches", matched, "of", len(_RESEARCH), "topics in", len(de_titles), "DE offers", flush=True)
            except Exception as error:
                print("owner_research_error", type(error).__name__, flush=True)
        time.sleep(max(60,SYNC_SECONDS-(time.monotonic()-cycle_start)))

def approved_offers(query="",scope="eur",*,pilot_home=False):
    # This preview accepts only owner-reviewed, authorized feed snapshots.
    # No scraping, automatic enrollment, or external requests occur here.
    if os.getenv("AC_CATALOG_APPROVED")!="yes": return []
    hosts={x.strip().lower() for x in os.getenv("AC_APPROVED_LINK_HOSTS","").split(",") if x.strip()}
    try:
        rows=json.loads(os.getenv("AC_APPROVED_OFFERS_JSON","[]"))
        if not isinstance(rows,list): return []
    except ValueError: return []
    auto=awin_merchant()=="auto"
    with _sync_lock:
        live_rows=list(_sync_rows["awin"])
    live_row_ids={id(row) for row in live_rows}
    rows=live_rows if auto else rows+live_rows
    now=datetime.now(timezone.utc)
    found=[]
    require_member=auto and commercial_ready()
    rows=rows[:PUBLIC_CATALOG_LIMIT+INTERNATIONAL_LIMIT]
    # Home in pilot mode only displays authorized EUR partner rows. When the
    # raw EUR count is within the existing pre-filter display bound, removing
    # impossible candidates cannot alter the sorted first-N semantics. Above
    # that bound retain the original full EUR normalization. No persistent
    # cache: membership, timestamps, link validation and stock gates run again
    # on every request and source generation.
    prune_pilot_home=(pilot_home and scope=="eur" and not query
        and affiliate_pilot_enabled()
        and sum(isinstance(o,dict) and o.get("currency")=="EUR" for o in rows)<=PUBLIC_CATALOG_LIMIT)
    for o in rows:
        if not isinstance(o,dict): continue
        if prune_pilot_home and (id(o) not in live_row_ids or o.get("_member") is not True
            or (str(o.get("merchant_id","")),str(o.get("market",""))) not in _AFFILIATE_PILOT_PARTNERS
            or o.get("currency")!="EUR" or getgoods_access_blocked(o)):
            continue
        if require_member and not o.get("_member"): continue
        # Automatic mode uses only live rows returned by the authenticated directory, never manual snapshots.
        if auto and not re.fullmatch(r"[A-Z]{2}",str(o.get("market",""))): continue
        currency=o.get("currency")
        if currency!="EUR" and (not auto or currency not in INTERNATIONAL_CURRENCIES): continue
        if scope=="eur" and currency!="EUR" or scope=="international" and currency=="EUR": continue
        if o.get("network")!="awin" or not valid_product_link(o.get("url",""),str(o.get("merchant_id","")) if auto else None) or (not auto and o.get("market")!="DE"): continue
        g=str(o.get("gtin",""))
        offer_id=awin_offer_id(o.get("url",""),str(o.get("merchant_id",""))) if auto else ""
        if not gtin_ok(g):
            if not auto or not offer_id or o.get("offer_id")!=offer_id: continue
            g=""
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
        cat=semantic_card_category(title,cat)
        if not all(w in (title+" "+shop+" "+cat+" "+g).casefold() for w in query.casefold().split()): continue
        stock_state="unverified" if getgoods_access_blocked(o) else rockbros_stock_guard.state(o)
        stock_status=("out_of_stock" if stock_state=="out_of_stock" else "" if stock_state=="unverified" else "in_stock" if id(o) in live_row_ids and o.get("_member") is True and o.get("stock_status")=="in_stock" else "")
        found.append({"gtin":g,"offer_id":offer_id,"merchant_id":str(o.get("merchant_id","")),"_member":id(o) in live_row_ids and o.get("_member") is True,"title":title,"shop":shop,"category":cat,"price_cents":p,"shipping_cents":s,"currency":currency,"url":url,"image_url":product_image_url(o.get("image_url")),"image_urls":image_list(o),"brand":verified_text(o.get("brand"),100),"supplier_description":verified_text(o.get("supplier_description"),1201) if id(o) in live_row_ids and (not auto or o.get("_member") is True) else "","market":o.get("market","DE"),"shipping_country":o.get("shipping_country","") if id(o) in live_row_ids and o.get("_member") is True and o.get("shipping_country") in ("DE","AT") else "","shipping_method":verified_text(o.get("shipping_method"),80) if id(o) in live_row_ids and o.get("_member") is True else "","delivery_time":verified_text(o.get("delivery_time"),80) if id(o) in live_row_ids and o.get("_member") is True else "","stock_status":stock_status,"checked_at":checked.astimezone(timezone.utc).isoformat()})
    return sorted(found,key=lambda o:(o["currency"],o["shipping_cents"] is None,o["price_cents"]+(o["shipping_cents"] or 0)))

def international_offers(query=""):
    return [o for o in approved_offers(query,scope="international") if o.get("currency") in INTERNATIONAL_CURRENCIES]

def price_label(o):
    currency=o.get("currency","EUR")
    price=o["price_cents"]
    return f"{price//100},{price%100:02d} "+("€" if currency=="EUR" else currency)
CATALOG_LABELS={"de":"Echte Angebote · Nur freigegebene, aktuelle Händlerdaten. Keine Demopreise.","en":"Live catalog · Approved, current merchant data only. No demo prices.","ar":"الكتالوج الحقيقي · بيانات متاجر معتمدة وحديثة فقط. لا أسعار افتراضية.","fr":"Catalogue réel · Données marchands approuvées et actuelles uniquement.","es":"Catálogo real · Solo datos actuales y autorizados.","it":"Catalogo reale · Solo dati attuali e autorizzati.","pt":"Catálogo real · Apenas dados atuais e aprovados."}
def compare_offers(offers):
    groups={}
    for o in offers:
        # approved_offers has already checked the market, GTIN, currency and timestamp.
        if offer_access_blocked(o) or o.get("currency","EUR")!="EUR" or not gtin_ok(o.get("gtin","")): continue
        key=o["gtin"].zfill(14)
        shop=" ".join(o["shop"].casefold().split())
        seller=groups.setdefault(key,{})
        if shop not in seller or o["checked_at"]>seller[shop]["checked_at"]:
            seller[shop]=o
    result=[]
    for gtin,shops in groups.items():
        def total(o):
            sh=scoped_shipping_cents(o)
            return None if sh is None else o["price_cents"]+sh
        destinations={shipping_destination(o) for o in shops.values()}
        comparable=len(destinations)==1 and None not in destinations
        ranked=sorted(shops.values(),key=lambda o:(total(o) is None,total(o) or 0) if comparable else (False,o["price_cents"]))
        state="single" if len(ranked)<2 else "incomplete" if not comparable or total(ranked[-1]) is None else "tie" if total(ranked[0])==total(ranked[1]) else "ranked"
        gap=total(ranked[1])-total(ranked[0]) if state in ("tie","ranked") else None
        result.append(dict(gtin=gtin,title=ranked[0]["title"],state=state,gap_cents=gap,
            offers=[dict(shop=o["shop"],price_cents=o["price_cents"],shipping_cents=scoped_shipping_cents(o),total_cents=total(o),shipping_country=shipping_destination(o),checked_at=o["checked_at"]) for o in ranked]))
    return result

def comparison_panel(offers):
    from html import escape
    labels={"single":"متجر واحد فقط","incomplete":"الشحن غير مكتمل، لا يمكن تحديد الأرخص","tie":"أقل إجمالي متساوٍ بين متجرين أو أكثر","ranked":"الفرق عن ثاني أقل إجمالي"}
    def euro(n):
        return "غير معروف" if n is None else f'<bdi>{n//100},{n%100:02d} €</bdi>'
    parts=['<section id="comparison"><h2>المقارنة التلقائية مع الشحن</h2>']
    groups=compare_offers(offers)
    if not groups: parts.append('<p>لا تتوفر عروض معتمدة وحديثة للمقارنة حالياً.</p>')
    for item in groups:
        parts.append('<h3>'+escape(item["title"])+'</h3><small>GTIN '+item["gtin"]+'</small>')
        parts.append('<p>'+labels[item["state"]]+(' · '+euro(item["gap_cents"]) if item["state"]=="ranked" else '')+'</p>')
        for row in item["offers"]:
            parts.append('<p>'+escape(row["shop"])+' · السعر '+euro(row["price_cents"])+' · الشحن '+euro(row["shipping_cents"])+' · الإجمالي '+euro(row["total_cents"])+'</p>')
    return ''.join(parts)+'</section>'

def storefront(live):
    html=HTML.decode("utf-8")
    nav='<nav style="padding:12px 4%;text-align:center;background:#e8f1e7;font:600 14px system-ui"><a href="/demo">Demo / معاينة</a> &nbsp; | &nbsp; <a href="/catalog">Live catalog / الكتالوج الحقيقي</a></nav>'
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

import html as html_lib
PUBLIC_URL="https://globalshop.acelectronic-shop.de/"
def study_mode():
    return os.getenv("AC_STUDY_MODE")=="yes"

def study_open():
    try:
        return study_mode() and datetime.now(timezone.utc)<datetime.fromisoformat(os.getenv("AC_STUDY_END",""))
    except (ValueError,TypeError): return False

STUDY_CATEGORIES={"electronics":"Elektronik","fashion":"Mode","home":"Wohnen und Haushalt","garden":"Garten","sports":"Sport und Freizeit","tools":"Werkzeug und DIY","beauty":"Beauty und Pflege","books":"Bücher und Medien","office":"Büro und Schule","kids":"Familie und Spielzeug","pets":"Tierbedarf","auto":"Auto und Zubehör","food":"Lebensmittel","other":"Sonstiges"}
STUDY_INTENT={"yes":"Ja","maybe":"Vielleicht","no":"Nein"}
STUDY_BUDGET={"under25":"Unter 25 €","25to99":"25–99 €","100to249":"100–249 €","250plus":"250 € oder mehr","unsure":"Noch offen"}
def study_page(result=""):
    from html import escape
    def options(values):
        return ''.join('<option value="'+escape(k,quote=True)+'">'+escape(v)+'</option>' for k,v in values.items())
    body='''<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>AC GlobalShop – Konzeptstudie</title><style>body{font:16px/1.6 system-ui,sans-serif;background:#f5f7fb;color:#142439;margin:0}main{max-width:680px;margin:32px auto;padding:24px}section{background:#fff;border:1px solid #e1e6ec;border-radius:18px;padding:24px}h1{font-size:2rem;line-height:1.15}label{display:block;font-weight:650;margin-top:18px}input,select,button{width:100%;padding:12px;font:inherit;box-sizing:border-box;border:1px solid #aab8c8;border-radius:9px;background:#fff;color:#142439}button{background:#142439;color:#fff;margin-top:22px;font-weight:700}.muted{color:#58687a;font-size:.9rem}.notice{background:#f3f6f9;padding:12px;border-radius:8px}a{color:inherit}</style></head><body><main><section><p>AC GLOBALSHOP · KONZEPTSTUDIE</p><h1>Wie würdest du online Preise vergleichen?</h1><p>Freiwilliger Konzepttest. Dies ist kein Shop und kein Kaufangebot. Es werden keine Bestellungen, Affiliate-Links oder Zahlungen angeboten.</p>'''
    if result=="thanks":
        body+='<p class="notice">Vielen Dank für deine Rückmeldung.</p>'
    elif not study_open():
        body+='<p class="notice">Die Befragung ist derzeit geschlossen.</p>'
    else:
        if result=="invalid": body+='<p class="notice">Bitte prüfe den Einladungscode und die Auswahl.</p>'
        body+='<form method="post" action="/study"><label>Einladungscode<input name="code" type="password" required maxlength="80" autocomplete="off"></label><label>Welche Produktkategorie interessiert dich am meisten?<select required name="category"><option value="">Bitte auswählen</option>'+options(STUDY_CATEGORIES)+'</select></label><label>Würdest du ein unabhängiges Preisvergleichsportal ausprobieren?<select required name="intent"><option value="">Bitte auswählen</option>'+options(STUDY_INTENT)+'</select></label><label>Typisches Budget für einen Einkauf<select required name="budget"><option value="">Bitte auswählen</option>'+options(STUDY_BUDGET)+'</select></label><p class="muted">Bitte nur einmal teilnehmen. Wir fragen weder Namen noch E-Mail-Adressen ab. Die Auswertung zählt lediglich die ausgewählten Antworten; technische Zugriffsprotokolle des Hostings können unabhängig davon entstehen. Keine zusätzlichen Analyse-Cookies oder Werbepixel.</p><button type="submit">Rückmeldung abgeben</button></form>'
    return (body+'</section></main></body></html>').encode()

def study_info_page():
    # Preserve the original marketplace design, without exposing merchant offers.
    from html import escape
    cats=list(STUDY_CATEGORIES.items())
    nav='<a href="#kategorien">Alle Kategorien</a>'+''.join('<a href="#kategorien" data-study-filter="'+escape(v,quote=True)+'">'+escape(v)+'</a>' for _,v in cats)
    cards=''.join('<article class="department-card" data-study-category="'+escape(v.lower(),quote=True)+'"><span>'+escape(v)+'</span><small>Thema der Konzeptstudie</small></article>' for _,v in cats)
    page="""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AC GlobalShop – Konzept für einen Preisvergleich in Deutschland</title>
<meta name="description" content="AC GlobalShop untersucht, wie Menschen in Deutschland Produkte und Preise online vergleichen. Informationen zur freiwilligen Konzeptstudie – kein Shop, keine Kaufangebote.">
<meta name="robots" content="index,follow"><link rel="canonical" href="__SITE__">
<meta property="og:title" content="AC GlobalShop – Konzeptstudie zum Online-Preisvergleich"><meta property="og:description" content="Eine nichtkommerzielle Studie zu den Anforderungen an einen Preisvergleich."><meta property="og:url" content="__SITE__"><meta property="og:type" content="website"><meta name="theme-color" content="#13253c">
"""+EDITORIAL_STYLE+"""<style>
.study-mosaic .hero-tile{flex-direction:column;text-align:left;align-items:flex-start;justify-content:center;padding:18px;gap:6px}.study-mosaic .hero-tile:first-child{background:#f7f4ee;padding:24px}.study-mosaic strong{font-size:clamp(1.12rem,2.5vw,2rem);line-height:1.15;letter-spacing:-.035em}.study-mosaic small{color:var(--muted);font-size:.79rem}.study-mosaic .formula{margin-top:10px;display:grid;gap:6px;width:100%;font-size:.84rem}.formula div{padding:8px 11px;background:#fff;border:1px solid var(--line);border-radius:7px}.formula div:last-child{font-weight:750;border-color:var(--orange)}.department-card{min-height:96px;justify-content:center}.department-card[hidden]{display:none}.study-box{background:var(--cream);padding:clamp(18px,4vw,35px);border-radius:16px;margin:28px 0}.study-box h2{margin:0 0 8px}.study-box .hero-cta{background:var(--navy);color:white}.study-status{font-size:.85rem;color:var(--muted)}.study-notice{font-size:.98rem;margin:16px 0}.study-footer{display:flex;flex-wrap:wrap;gap:18px;align-items:center;padding:23px 0;border-top:1px solid var(--line)}@media(max-width:820px){.study-mosaic{grid-template-rows:auto auto;min-height:0}.study-mosaic .hero-tile{padding:12px}.study-mosaic .hero-tile:first-child{padding:15px}.study-mosaic small{font-size:.7rem}.formula div{padding:6px}.department-card{min-height:76px}}@media(max-width:420px){.study-mosaic{grid-template-columns:1fr 1fr}.study-mosaic .hero-tile:first-child{grid-column:1/-1;grid-row:auto}.department-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style></head><body><div class="topline"><div class="wrap"><span>AC GlobalShop · International Shopping</span><span>Deutschland · Nichtkommerzielle Konzeptstudie</span></div></div>
<div class="wrap"><header class="header-main"><a href="/" class="brand" aria-label="AC GlobalShop Startseite"><span class="brand-mark">AC</span><span>Global<em>Shop</em></span></a><form class="mast-search" id="study-search" action="#kategorien" role="search"><input id="study-query" type="search" aria-label="Studienkategorien suchen" placeholder="Studienkategorien suchen …"><button type="submit">Suchen</button></form><div class="mast-actions"><a href="#kategorien">Kategorien</a><a href="/study" rel="nofollow">Befragung</a></div></header><nav class="department-nav" aria-label="Studienkategorien">"""+nav+"""</nav><main>
<section class="hero-market"><div><div class="hero-eyebrow">SHOPPING OHNE GRENZEN · KONZEPTSTUDIE</div><h1>Entdecken.<br>Vergleichen.<br>Auswählen.</h1><p>AC GlobalShop untersucht, welche Informationen Menschen für einen unabhängigen Online-Preisvergleich benötigen.</p><a class="hero-cta" href="#kategorien">Studienkategorien entdecken <span aria-hidden="true">→</span></a></div>
<div class="hero-visual study-mosaic"><div class="hero-tile"><small>Vergleichskonzept</small><strong>Gesamtpreis verstehen</strong><div class="formula"><div>Artikelpreis</div><div>+ Versandkosten</div><div>= Gesamtpreis</div></div></div><div class="hero-tile"><strong>Produkte</strong><small>Kategorien und Anforderungen</small></div><div class="hero-tile"><strong>Händler</strong><small>Informationen vergleichen</small></div></div></section>
<aside class="editorial-note study-notice"><strong>Aktuell reine Konzeptstudie.</strong> Dies ist kein Online-Shop. Kein öffentlicher Produktkatalog, keine Kaufangebote, Bestellungen, Affiliate-Links oder Zahlungen.</aside>
<div class="trustline"><div><strong>Produktkategorien</strong><span>Interessen verstehen</span></div><div><strong>Preisübersicht</strong><span>Gesamtpreis und Versand</span></div><div><strong>Vergleichbarkeit</strong><span>Klare Informationen</span></div></div>
<section id="kategorien" class="department-section"><div class="section-title"><div><h2>Entdecke die Themen unserer Konzeptstudie</h2><p>Die Kategorien dienen der Befragung, nicht dem Verkauf.</p></div><a href="#kategorien" id="study-reset">Alle ansehen →</a></div><p id="study-status" class="study-status" role="status"></p><div class="department-grid">"""+cards+"""</div></section>
<section class="study-box"><h2>Wie würdest du online Preise vergleichen?</h2><p>Die freiwillige Befragung ist separat und nur mit einem Einladungscode zugänglich. Es werden keine Namen oder E-Mail-Adressen abgefragt.</p><a class="hero-cta" href="/study" rel="nofollow">Zur Befragung mit Einladungscode →</a></section></main><footer class="study-footer"><strong>© AC GlobalShop</strong><a href="#kategorien">Studienkategorien</a><a href="/study" rel="nofollow">Befragung</a></footer></div>
<script>(function(){const q=document.getElementById('study-query'),tiles=[...document.querySelectorAll('[data-study-category]')],status=document.getElementById('study-status');function filter(){const v=q.value.trim().toLocaleLowerCase('de');let n=0;tiles.forEach(t=>{t.hidden=!t.dataset.studyCategory.includes(v);if(!t.hidden)n++});status.textContent=v?n+' passende Studienkategorien':''}document.getElementById('study-search').addEventListener('submit',e=>{e.preventDefault();filter();document.getElementById('kategorien').scrollIntoView()});q.addEventListener('input',filter);document.querySelectorAll('[data-study-filter]').forEach(a=>a.addEventListener('click',()=>{q.value=a.dataset.studyFilter;filter()}));document.getElementById('study-reset').addEventListener('click',()=>{q.value='';filter()});})();</script></body></html>"""
    verification=os.getenv("GOOGLE_SITE_VERIFICATION","")
    if re.fullmatch(r"[a-zA-Z0-9_-]{10,160}",verification):
        page=page.replace("</head>",'<meta name="google-site-verification" content="'+verification+'"></head>',1)
    if affiliate_pilot_enabled(): page=page.replace('</head>','<style>'+europe.SHOP_BACKDROP_CSS+'</style></head>',1)
    return home_language_navigation(page).replace("__SITE__",PUBLIC_URL).encode()

def study_info_sitemap():
    from xml.etree.ElementTree import Element, SubElement, tostring
    root=Element("urlset",{"xmlns":"http://www.sitemaps.org/schemas/sitemap/0.9"})
    SubElement(SubElement(root,"url"),"loc").text=PUBLIC_URL
    return tostring(root,encoding="utf-8",xml_declaration=True)

def study_response(form):
    if not study_open(): return False
    expected=os.getenv("AC_STUDY_CODE","")
    code=form.get("code",[""])[0]
    if not expected or not hmac.compare_digest(code.encode(),expected.encode()): return False
    category=form.get("category",[""])[0]; intent=form.get("intent",[""])[0]; budget=form.get("budget",[""])[0]
    if category not in STUDY_CATEGORIES or intent not in STUDY_INTENT or budget not in STUDY_BUDGET: return False
    # Only fixed, validated answer categories. Never log invitation code or personal identifiers here.
    print("study_response "+json.dumps({"category":category,"intent":intent,"budget":budget}),flush=True)
    return True

# Preview legal notices are deliberately independent of the commerce gate.
# Operator details are configured in deployment variables, never in source control.
PREVIEW_LEGAL_ROUTES = {
    "/impressum": ("Impressum", "AC_PREVIEW_IMPRINT_TEXT"),
    "/datenschutz": ("Datenschutz", "AC_PREVIEW_PRIVACY_TEXT"),
}

def preview_legal_ready():
    return (os.getenv("AC_PREVIEW_LEGAL_APPROVED") == "yes"
            and all(os.getenv(var, "").strip() for _, var in PREVIEW_LEGAL_ROUTES.values()))

def preview_public_path(path):
    return (path in ("/", "/international", "/produkte", "/study", *PREVIEW_LEGAL_ROUTES)
            or path[1:] in (*europe.LANGS, *auswahl.GROUPS, *kaufhilfe.GUIDES)
            or (path.startswith("/vergleich/") and path.removeprefix("/vergleich/") in auswahl.BY_ID)
            or bool(re.fullmatch(r"/product/[a-f0-9]{24}", path)))

def preview_legal_links(body,lang="de"):
    if not preview_legal_ready():
        return body
    labels=CATALOG_PAGE_I18N.get(lang,CATALOG_PAGE_I18N["de"])
    from html import escape
    links=('<nav aria-label="'+escape(labels["legal"],quote=True)+'" style="display:flex;flex-wrap:wrap;'
           'gap:1.2rem;padding:1rem;margin:0 auto;max-width:1070px">'
           '<a href="/impressum">'+escape(labels["imprint"])+'</a>'
           '<a href="/datenschutz">'+escape(labels["privacy"])+'</a></nav>').encode()
    # Insert inside the existing footer when present, otherwise before body end.
    marker = b"</footer>" if b"</footer>" in body else b"</body>"
    return body.replace(marker, links + marker, 1)

# Professional support links, localized on the ten public language entries.
# The routes remain simple links without third-party embeds or cookies.
SUPPORT_LABELS = {
    "de": ("Kundenservice","Wie können wir helfen?","Wählen Sie den Kontaktweg, der zu Ihnen passt.","Über WhatsApp schreiben","E-Mail senden","WhatsApp ist ein externer Dienst. Beim Öffnen verlassen Sie diese Website; WhatsApp kann Ihre Daten verarbeiten. Alternativ können Sie uns per E-Mail kontaktieren. Bitte keine Zahlungsdaten oder Passwörter senden.","Datenschutz"),
    "en": ("Customer support","How can we help?","Choose the contact method that works for you.","Message us on WhatsApp","Send an email","Opening WhatsApp takes you off this website. This external service may process your data. You can contact us by email instead. Please do not send payment details or passwords.","Privacy"),
    "fr": ("Service client","Comment pouvons-nous vous aider ?","Choisissez le moyen de contact qui vous convient.","Nous écrire sur WhatsApp","Envoyer un e-mail","En ouvrant WhatsApp, vous quittez ce site. Ce service externe peut traiter vos données. Vous pouvez aussi nous contacter par e-mail. N’envoyez ni données de paiement ni mots de passe.","Confidentialité"),
    "es": ("Atención al cliente","¿Cómo podemos ayudarte?","Elige el método de contacto que prefieras.","Escríbenos por WhatsApp","Enviar un correo electrónico","Al abrir WhatsApp, sales de este sitio web. Este servicio externo puede tratar tus datos. También puedes contactarnos por correo electrónico. No envíes datos de pago ni contraseñas.","Privacidad"),
    "it": ("Assistenza clienti","Come possiamo aiutarti?","Scegli il modo di contattarci che preferisci.","Scrivici su WhatsApp","Invia un’e-mail","Aprendo WhatsApp lasci questo sito. Il servizio esterno può trattare i tuoi dati. Puoi anche contattarci via e-mail. Non inviare dati di pagamento o password.","Privacy"),
    "nl": ("Klantenservice","Hoe kunnen we je helpen?","Kies de contactmethode die bij je past.","Stuur ons een WhatsApp-bericht","Stuur een e-mail","Als je WhatsApp opent, verlaat je deze website. Deze externe dienst kan je gegevens verwerken. Je kunt ons ook via e-mail bereiken. Stuur geen betaalgegevens of wachtwoorden.","Privacy"),
    "pl": ("Obsługa klienta","Jak możemy Ci pomóc?","Wybierz dogodny sposób kontaktu.","Napisz do nas na WhatsApp","Wyślij e-mail","Otwierając WhatsApp, opuszczasz tę witrynę. Ta usługa zewnętrzna może przetwarzać Twoje dane. Możesz też skontaktować się z nami przez e-mail. Nie przesyłaj danych płatniczych ani haseł.","Prywatność"),
    "pt": ("Apoio ao cliente","Como podemos ajudar?","Escolha a forma de contacto que preferir.","Fale connosco pelo WhatsApp","Enviar e-mail","Ao abrir o WhatsApp, sai deste site. Este serviço externo pode tratar os seus dados. Também pode contactar-nos por e-mail. Não envie dados de pagamento nem palavras-passe.","Privacidade"),
    "ar": ("خدمة العملاء","كيف يمكننا مساعدتك؟","اختر وسيلة التواصل المناسبة لك.","راسلنا عبر واتساب","أرسل بريداً إلكترونياً","عند فتح واتساب تغادر هذا الموقع. قد تعالج هذه الخدمة الخارجية بياناتك. يمكنك التواصل معنا بالبريد الإلكتروني بدلاً منها. يرجى عدم إرسال بيانات الدفع أو كلمات المرور.","الخصوصية"),
    "hi": ("ग्राहक सहायता","हम आपकी कैसे मदद कर सकते हैं?","अपनी सुविधानुसार संपर्क का तरीका चुनें।","WhatsApp पर संदेश भेजें","ईमेल भेजें","WhatsApp खोलने पर आप इस वेबसाइट से बाहर जाते हैं। यह बाहरी सेवा आपके डेटा को संसाधित कर सकती है। आप हमें ईमेल से भी संपर्क कर सकते हैं। भुगतान विवरण या पासवर्ड न भेजें।","गोपनीयता"),
}
SUPPORT_CSS = """<style>
.ac-support{box-sizing:border-box;width:min(1070px,94%);max-width:100%;margin:18px auto 28px;padding:clamp(16px,3vw,28px);display:block;overflow-wrap:anywhere;font:15px/1.5 system-ui,sans-serif;color:#142439;background:#fff;border:1px solid #dce5ec;border-radius:16px;box-shadow:0 5px 22px #1424390b}
.ac-support-layout{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.3fr);gap:18px;align-items:center}
.ac-support .ac-support-eyebrow{font-size:.72rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:#a74420;margin:0 0 5px}.ac-support h2{margin:0 0 6px;color:#142439;font-size:clamp(1.2rem,2.4vw,1.65rem);line-height:1.2;letter-spacing:-.025em}.ac-support p{margin:0;font-size:.86rem;color:#46576b}
.ac-support-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;align-items:stretch}
.ac-support .ac-support-button{box-sizing:border-box;display:flex;gap:10px;align-items:center;min-height:64px;padding:12px 14px;border-radius:10px;text-decoration:none;font-size:.9rem;line-height:1.25;font-weight:750;color:#fff;min-width:0}
.ac-support .ac-support-whatsapp{background:#126044}.ac-support .ac-support-email{background:#13253c}.ac-support .ac-support-whatsapp:hover{background:#0b4933;color:white}.ac-support .ac-support-email:hover{background:#203f59;color:white}
.ac-support .ac-support-button:focus-visible{outline:3px solid #ec602e;outline-offset:3px}.ac-support-button svg{width:23px;height:23px;min-width:23px;flex:0 0 auto;color:#fff}.ac-support-button>span{display:block;min-width:0;overflow-wrap:anywhere}.ac-support .ac-support-address{display:block;font-size:.72rem;line-height:1.3;font-weight:500;color:#e0e7ef;margin-top:4px;overflow-wrap:anywhere}
.ac-support .ac-support-privacy{border-top:1px solid #e1e6ec;padding-top:12px;margin:16px 0 0;color:#58687a;font-size:.77rem;line-height:1.5}.ac-support-privacy a{color:#164a70;text-decoration:underline;white-space:normal;font-weight:650}
[dir="rtl"].ac-support h2,[lang="hi"].ac-support h2{letter-spacing:normal}
@media(max-width:760px){.ac-support-layout{grid-template-columns:1fr;gap:12px}}
@media(max-width:470px){.ac-support-actions{grid-template-columns:1fr;gap:9px}.ac-support .ac-support-button{min-height:52px;padding:11px 13px}}
</style>"""

def customer_support_links(body, lang="de"):
    """Plain links only: no external SDK, embedded resource, cookies or automatic requests."""
    from html import escape
    if b'href="https://wa.me/491746565087"' in body:
        return body
    lang=lang if lang in SUPPORT_LABELS else "de"
    title,heading,intro,whatsapp,email,note,privacy=map(escape,SUPPORT_LABELS[lang])
    direction="rtl" if lang=="ar" else "ltr"
    chat_icon='<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11.5a8 8 0 0 1-8 8c-1.4 0-2.7-.3-3.9-.9L4 20l1.4-4.1A8 8 0 1 1 20 11.5Z"/><path d="M9 8.5c.7 2.6 2.9 4.8 5.5 5.5l1-1.5M9 8.5l-1 1"/></svg>'
    mail_icon='<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>'
    links=(f'<aside class="ac-support" aria-labelledby="ac-support-heading" lang="{lang}" dir="{direction}"><div class="ac-support-layout">'
           f'<div><p class="ac-support-eyebrow">{title}</p><h2 id="ac-support-heading">{heading}</h2><p>{intro}</p></div>'
           '<div class="ac-support-actions">'
           f'<a class="ac-support-button ac-support-whatsapp" href="https://wa.me/491746565087" rel="noopener noreferrer" target="_blank">{chat_icon}<span>{whatsapp}</span></a>'
           f'<a class="ac-support-button ac-support-email" href="mailto:ac.engeneering@outlook.com">{mail_icon}<span>{email}<span class="ac-support-address"><bdi>ac.engeneering@outlook.com</bdi></span></span></a></div></div>'
           f'<p class="ac-support-privacy">{note} <a href="/datenschutz">{privacy}</a></p></aside>').encode()
    return body.replace(b"</head>",SUPPORT_CSS.encode()+b"</head>",1).replace(b"</body>",links+b"</body>",1)

def preview_legal_page(path):
    from html import escape
    title, var = PREVIEW_LEGAL_ROUTES[path]
    canonical = PUBLIC_URL.rstrip("/") + path
    legal_text=os.environ[var]
    if path=="/datenschutz" and affiliate_pilot_enabled():
        old="Diese Hinweise gelten für die aktuelle Vorschau unter globalshop.acelectronic-shop.de. Über diese Vorschau werden derzeit keine Bestellungen, Zahlungen oder Affiliate-Weiterleitungen abgewickelt. Vor Freischaltung kommerzieller Funktionen passen wir die Datenschutzhinweise an die tatsächlichen Abläufe an."
        new="Diese Hinweise gelten für globalshop.acelectronic-shop.de. Über AC GlobalShop werden keine Bestellungen oder Zahlungen abgewickelt. Bei ausgewählten Partnerangeboten vermitteln wir auf Wunsch einen Besuch beim jeweiligen Händler; die nachfolgenden Hinweise zur Affiliate-Weiterleitung gelten für diese Funktion."
        legal_text=legal_text.replace(old,new)
        affiliate_text=os.environ["AC_AFFILIATE_PRIVACY_TEXT"]
        affiliate_text=awin_consent.update_privacy_notice(affiliate_text)
        if awin_clickref.cohort(os.getenv("AC_AWIN_CLICKREF_COHORT","")):
            affiliate_text += "\n\n"+awin_clickref.PRIVACY_NOTE
        legal_text += "\n\n"+affiliate_text
    if path=="/datenschutz" and study_mode():
        legal_text += "\n\nErgänzung vom 23. Dezember 2026 zu Abschnitt 3: Bei ausgewählten getgoods-Angeboten der Marke Wera werden die bereitgestellten Originalbilder über unseren Website-Server geladen (Quelle asset.re-in.de), nicht direkt über den Browser der Besuchenden. Unser Server übermittelt dem Bilddienst keine IP-Adresse, Cookies oder Referrer der Besuchenden. Der Browser ruft das Bild wie andere Ressourcen von unserer eigenen Domain ab; Abschnitt 2 gilt entsprechend. Die Originalbilder werden unverändert und zeitlich begrenzt zwischengespeichert."
    return ('<!doctype html><html lang="de"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="index,follow"><title>'+title+' | AC GlobalShop</title>'
            '<link rel="canonical" href="'+canonical+'"><style>'
            'body{font:16px/1.6 system-ui;color:#16382d;background:#f7f9f6;margin:0}'
            'main{max-width:850px;margin:auto;padding:24px}article{white-space:pre-wrap;overflow-wrap:anywhere}'
            'a{color:#126044}</style></head><body><main><a href="/">AC GlobalShop</a>'
            '<h1>'+title+'</h1><article>'+escape(legal_text)+'</article></main>'
            '</body></html>').encode()

def commercial_ready():
    return not study_mode() and os.getenv("AC_PUBLIC_COMMERCIAL_APPROVED")=="yes" and bool(os.getenv("AC_IMPRINT_TEXT")) and bool(os.getenv("AC_PRIVACY_TEXT")) and os.getenv("AC_CATALOG_APPROVED")=="yes"

# Narrow affiliate pilot: no Shopify checkout, no unapproved merchant and no implicit consent.
# Independent of the global commercial flag, and disabled by default.
_AFFILIATE_PILOT_PARTNERS={("17430","AT"),("122456","DE")}
def affiliate_pilot_enabled():
    return (os.getenv("AC_AFFILIATE_PILOT_APPROVED")=="yes"
            and (os.getenv("AC_AFFILIATE_TAX_PAYOUT_CONFIRMED")=="yes"
                 or os.getenv("AC_AFFILIATE_PAYOUT_PENDING_ACCEPTED")=="yes")
            and os.getenv("AC_AFFILIATE_PRIVACY_APPROVED")=="yes"
            and bool(os.getenv("AC_AFFILIATE_PRIVACY_TEXT","").strip())
            and preview_legal_ready()
            and os.getenv("AC_CATALOG_APPROVED")=="yes")
# Merchant access hold (29 Dec 2026): customer screenshot and independent
# untracked HTTPS requests to the getgoods homepage, Austria and product URLs
# returned HTTP 403. Keep feed data and product identities, but never represent
# the affected merchant as buyable until a genuine customer destination is
# verified and this narrowly scoped hold is explicitly reviewed.
_GETGOODS_ACCESS_HOLD=True
_GETGOODS_ACCESS_NOTICE={
    "de":"Händlerseite derzeit nicht erreichbar. Kauf vorübergehend nicht verfügbar.",
    "en":"The retailer's website is currently inaccessible. Purchase temporarily unavailable.",
    "fr":"Le site du commerçant est actuellement inaccessible. Achat temporairement indisponible.",
    "es":"El sitio del comercio no es accesible actualmente. Compra temporalmente no disponible.",
    "it":"Il sito del negozio non è attualmente accessibile. Acquisto temporaneamente non disponibile.",
    "nl":"De website van de verkoper is momenteel niet toegankelijk. Aankoop tijdelijk niet beschikbaar.",
    "pl":"Strona sprzedawcy jest obecnie niedostępna. Zakup tymczasowo niedostępny.",
    "pt":"O site do comerciante está atualmente inacessível. Compra temporariamente indisponível.",
    "ar":"موقع التاجر غير قابل للوصول حالياً. الشراء غير متاح مؤقتاً.",
    "hi":"विक्रेता की वेबसाइट फिलहाल उपलब्ध नहीं है। खरीद अस्थायी रूप से उपलब्ध नहीं है."
}

def getgoods_access_blocked(o):
    return _GETGOODS_ACCESS_HOLD and str(o.get("merchant_id",""))=="17430"

def offer_access_blocked(o):
    return getgoods_access_blocked(o) or rockbros_stock_guard.blocked(o)

def offer_access_notice(o,lang="de"):
    if getgoods_access_blocked(o):
        return _GETGOODS_ACCESS_NOTICE.get(lang,_GETGOODS_ACCESS_NOTICE["de"])
    return rockbros_stock_guard.status_text(o,lang)

def affiliate_purchase_allowed(o):
    if not affiliate_pilot_enabled() or o.get("_member") is not True or offer_access_blocked(o): return False
    merchant=str(o.get("merchant_id",""))
    if (merchant,o.get("market")) not in _AFFILIATE_PILOT_PARTNERS: return False
    if o.get("currency")!="EUR" or not valid_product_link(o.get("url",""),merchant): return False
    stamp=catalog_timestamp(o.get("checked_at"))
    now=datetime.now(timezone.utc)
    return bool(stamp and now-timedelta(hours=24)<=stamp<=now+timedelta(minutes=5))
def consent_link(url, choice):
    from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
    if choice not in (0,1): raise ValueError("invalid consent")
    u=urlsplit(url)
    query=[(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if k.casefold() not in ("cons","gdpr","gdpr_consent")]
    query.append(("cons",str(choice)))
    return urlunsplit((u.scheme,u.netloc,u.path,urlencode(query),""))
# Exact same-merchant locale mapping; no cross-country or guessed destinations.
# Official retailer hreflang/variant/SKU/GTIN independently checked 2026-12-25.
_ROCKBROS_AS160_PATH="/products/100-wasserdichte-lenkertasche-1-3l-as-160"
_ROCKBROS_AS160_VARIANT="57406760091993"
_RETAILER_LANGUAGE_NOTE={
"en":"The retailer's site may use a different language.",
"fr":"Le site du commerçant peut s'ouvrir dans une autre langue.",
"es":"La tienda puede abrirse en otro idioma; puedes usar el traductor del navegador.",
"it":"Il sito del negozio potrebbe aprirsi in un'altra lingua.",
"nl":"De winkelwebsite kan in een andere taal openen.",
"pl":"Witryna sklepu może otworzyć się w innym języku.",
"pt":"A loja pode abrir noutro idioma.",
"ar":"قد يُفتح موقع المتجر بلغة أخرى؛ يمكنك استعمال ترجمة المتصفح.",
"hi":"विक्रेता की वेबसाइट किसी दूसरी भाषा में खुल सकती है।"
}
_ROCKBROS_AS160_LANG_NOTE={
"es":"Esta oferta se abre en la tienda alemana; puedes traducirla con el navegador.",
"it":"Questa offerta apre il negozio tedesco; puoi usare la traduzione del browser.",
"nl":"Deze aanbieding opent de Duitse winkel; je kunt de browservertaling gebruiken.",
"pl":"Ta oferta otwiera niemiecki sklep; możesz użyć tłumaczenia przeglądarki.",
"pt":"Esta oferta abre a loja alemã; pode usar a tradução do navegador.",
"ar":"يفتح هذا العرض المتجر الألماني؛ يمكنك استعمال ترجمة المتصفح.",
"hi":"यह ऑफ़र जर्मन स्टोर खोलता है; आप ब्राउज़र का अनुवाद इस्तेमाल कर सकते हैं।"
}
def verified_locale_destination(o,lang):
    from urllib.parse import parse_qsl,urlunsplit,urlencode
    original=o.get("url","")
    if not affiliate_purchase_allowed(o): return original,False,False
    if str(o.get("merchant_id"))!="122456" or o.get("market")!="DE" or o.get("currency")!="EUR" or str(o.get("gtin"))!="8581708543577": return original,False,False
    try:
        u=urlsplit(original); fields=parse_qsl(u.query,keep_blank_values=True)
        dests=[v for k,v in fields if k=="ued"]
        if u.path!="/cread.php" or len(dests)!=1: return original,False,False
        dest=urlsplit(dests[0]); params=parse_qs(dest.query,keep_blank_values=True)
        if (dest.scheme!="https" or dest.netloc!="rockbrosbike.de" or dest.path!=_ROCKBROS_AS160_PATH or dest.fragment or params.get("variant")!=[_ROCKBROS_AS160_VARIANT] or set(params)!={"variant"}):
            return original,False,False
        if lang not in ("en","fr"): return original,lang=="de",True
        localized=urlunsplit((dest.scheme,dest.netloc,"/"+lang+dest.path,dest.query,""))
        result=urlunsplit((u.scheme,u.netloc,u.path,urlencode([(k,localized if k=="ued" else v) for k,v in fields]),""))
        return (result,True,True) if valid_product_link(result,"122456") else (original,False,True)
    except (TypeError,ValueError):
        return original,False,False

def affiliate_consent_urls(o, offer_url=None):
    # Never accept channel/campaign/reference values from query strings, headers or cookies.
    # The verified locale mapping is selected by the caller; validate its merchant, and
    # preserve the original approved destination except for that existing verified mapping.
    original=o.get("url", "")
    selected=original if offer_url is None else offer_url
    if selected!=original and (not valid_product_link(selected,str(o.get("merchant_id",""))) or selected not in (verified_locale_destination(o,"en")[0],verified_locale_destination(o,"fr")[0])):
        selected=original
    opt_out=consent_link(selected,0)
    opt_in=consent_link(selected,1)
    if not affiliate_purchase_allowed(o):
        return opt_out,opt_in
    ref=awin_clickref.placement_ref(product_path(o),o.get("merchant_id"),o.get("market"),awin_clickref.cohort(os.getenv("AC_AWIN_CLICKREF_COHORT","")))
    return opt_out,awin_clickref.insert_ref(opt_in,ref)

def affiliate_choice_html(o):
    from html import escape
    if not affiliate_purchase_allowed(o): return ""
    opt_out,opt_in=affiliate_consent_urls(o)
    consent=escape(opt_in,quote=True)
    declined=escape(opt_out,quote=True)
    return ('<section aria-label="Partnerangebot" class="affiliate-choice"><div class="affiliate-disclosure"><span class="affiliate-kicker">Werbung · Partnerangebot</span>'
            '<h2>Dein ausgewähltes Angebot</h2><p>Bestelle bei '+escape(o["shop"])+'. Kauf, Zahlung, Versand und Rückgabe erfolgen direkt dort. Bei qualifizierten Käufen können wir eine Provision erhalten.</p></div>'
            '<div class="affiliate-actions"><a class="buy" href="'+declined+'" rel="sponsored nofollow noopener noreferrer" target="_blank" data-opt-in-url="'+consent+'" id="affiliate-offer-link" data-ac-awin-offer="" data-opt-out-url="'+declined+'">Zum Angebot →</a></div></section>')

APP_HEAD = """<meta name="theme-color" content="#183c30"><link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" href="/app-192.png">"""
APP_PANEL = r"""<section id="ac-app" class="notice">
<style>
#ac-app{background:#183c30;color:#fff;padding:clamp(16px,4vw,36px);border-radius:24px;margin:24px auto}
#ac-app h2{color:#def5b8;margin:0 0 8px}#ac-app p{color:#fff}
#ac-app label{min-width:0}#ac-app fieldset{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;padding:12px 0;border:none;min-width:0;margin:0}
#ac-app legend{font-weight:bold;color:#def5b8}#ac-app input{display:block;width:100%;min-width:0;border:none;border-radius:10px;font:inherit;padding:12px;margin-top:6px;color:#183c30;background:white}
#ac-app output{display:block;padding:12px 0;font-weight:bold}
#ac-app button{font:inherit;background:#def5b8;color:#183c30;border:0;border-radius:30px;font-weight:bold;padding:10px 18px;cursor:pointer}
#ac-saved{border-top:1px solid #ffffff44;margin-top:18px;padding-top:16px}
#ac-saved small{display:block;color:#fff;margin-top:8px;line-height:1.5}
#ac-saved button:disabled{opacity:.6;cursor:default}
#ac-saved>div>div{display:flex;align-items:center;gap:8px;flex-wrap:wrap;border-top:1px solid #ffffff33;padding:12px 0}
#ac-saved span{white-space:pre-line;overflow-wrap:anywhere;flex:1 1 300px;line-height:1.7;font-variant-numeric:tabular-nums}
#ac-saved span~button{font-size:.9rem;padding:10px 12px}
#ac-saved span~button:last-child{background:transparent;color:white;border:1px solid #fff9}
</style>
<h2>Was kostet es mit Versand?</h2>
<p>Trage zwei Angebote ein. Bei kostenlosem Versand gib 0 ein. Deine Angaben bleiben auf diesem Gerät.</p>
<form autocomplete="off">
<fieldset><legend>Angebot A</legend><label>Preis (€)<input inputmode="decimal" maxlength="10"></label><label>Versand (€)<input inputmode="decimal" maxlength="10"></label></fieldset>
<fieldset><legend>Angebot B</legend><label>Preis (€)<input inputmode="decimal" maxlength="10"></label><label>Versand (€)<input inputmode="decimal" maxlength="10"></label></fieldset>
<output aria-live="polite"></output></form>
<button type="button" id="ac-install">App installieren</button>
<p id="ac-help" hidden>iPhone: In Safari auf Teilen → Zum Home-Bildschirm tippen. Android: Im Chrome-Menü „Zum Startbildschirm hinzufügen“ wählen, sofern verfügbar.</p>
<script>
(()=>{
const ui=document.querySelector('#ac-app'),btn=ui.querySelector('button'),help=ui.querySelector('#ac-help');
let invite;
btn.hidden=matchMedia('(display-mode: standalone)').matches || !!navigator.standalone || !navigator.onLine;
const shortcut=document.querySelector('#app-shortcut');
if(shortcut){shortcut.hidden=btn.hidden;if(btn.hidden)shortcut.style.display='none';shortcut.onclick=e=>{e.preventDefault();ui.scrollIntoView();btn.click()} }
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();invite=e});
window.addEventListener('appinstalled',()=>{btn.hidden=help.hidden=true;if(shortcut)shortcut.style.display="none"});
btn.onclick=async()=>{if(!invite){help.hidden=!help.hidden;return}const e=invite;invite=null;await e.prompt()};
const money=n=>new Intl.NumberFormat(tr[0],{style:'currency',currency:'EUR'}).format(n/100);
ui.querySelector('form').onsubmit=e=>e.preventDefault();
function calculate(){
 candidate=null;
const out=ui.querySelector('output'),v=[...ui.querySelectorAll('input')].map(i=>i.value.trim().replace(/[٠-٩]/g,d=>d.charCodeAt(0)-1632).replace(/[۰-۹]/g,d=>d.charCodeAt(0)-1776).replace('٫','.'));
if(v.some(x=>x&&!/^[0-9]{1,7}([.,][0-9]{1,2})?$/.test(x))){out.textContent=tr[19];return}
if(v.includes('')){out.textContent='';return}
const [p,s,q,t]=v.map(x=>Math.round(Number(x.replace(',','.'))*100)),a=p+s,b=q+t;
candidate=[p,s,q,t];
out.textContent='A: '+money(a)+' · B: '+money(b)+' — '+(a===b?tr[20]:(a<b?'A':'B')+': '+tr[21]+' '+money(Math.abs(a-b)));
};
const rows=[["de", "Deutsch", "In Vorbereitung", "Einkaufswelten entdecken.", "Vergleiche zwei Endpreise mit Versand in Deutschland. Gib die Beträge selbst ein.", "Versand vergleichen", "App installieren", "Unsere Kategorien", "Elektronik", "Haushalt", "Sport & Freizeit", "Werkzeug", "AC GlobalShop kennenlernen", "Unser Projekt in 20 Sekunden. Die Filme öffnen sich extern.", "Was kostet es mit Versand?", "Bei kostenlosem Versand 0 eingeben. Die Daten bleiben auf diesem Gerät.", "Angebot", "Preis", "Versand", "Bitte Beträge ab 0 mit maximal zwei Nachkommastellen eingeben.", "Gleicher Gesamtpreis", "Günstiger um", "Händlerangebote folgen nach Freischaltung. Keine Bestellungen oder Zahlungen.", "Teilen → Zum Home-Bildschirm", "Zum Startbildschirm hinzufügen", "Zurücksetzen", "Offline · Erneut verbinden"], ["en", "English", "Coming soon", "Explore our categories.", "Compare two totals including shipping in Germany. Enter your own prices.", "Compare totals", "Install app", "Categories", "Electronics", "Home", "Sports & leisure", "Tools", "Meet AC GlobalShop", "Our project in 20 seconds. Videos open on an external site.", "How much with delivery?", "Enter 0 for free shipping. Your data stays on this device.", "Offer", "Price", "Shipping", "Enter amounts from 0 with up to two decimal places.", "Same total", "Cheaper by", "Retailer offers are coming after approval. No orders or payments.", "Share → Add to Home Screen", "Add to Home screen", "Reset", "Offline · Reconnect"], ["ar", "العربية", "قريباً", "استكشف أقسام التسوق", "أدخل سعر كل عرض وتكلفة الشحن داخل ألمانيا لمعرفة أيهما أوفر.", "قارن التكلفة", "ثبّت التطبيق", "الأقسام", "الإلكترونيات", "المنزل", "الرياضة والترفيه", "الأدوات", "تعرّف على AC GlobalShop", "المشروع في 20 ثانية. تُفتح الفيديوهات على موقع خارجي.", "كم ستدفع مع الشحن؟", "أدخل صفراً للشحن المجاني. تبقى البيانات على جهازك.", "العرض", "السعر", "الشحن", "أدخل مبلغاً يبدأ من صفر وبمنزلتين عشريتين كحد أقصى.", "التكلفة متساوية", "أوفر بمقدار", "ستظهر عروض المتاجر بعد الموافقة. لا نستقبل طلبات أو مدفوعات.", "مشاركة ← إضافة إلى الشاشة الرئيسية", "إضافة إلى الشاشة الرئيسية", "مسح القيم", "غير متصل · إعادة الاتصال"], ["fr", "Français", "Bientôt disponible", "Explorez les catégories.", "Saisissez deux prix pour comparer les totaux avec livraison en Allemagne.", "Comparer les totaux", "Installer l’application", "Catégories", "Électronique", "Maison", "Sport et loisirs", "Outillage", "Découvrir AC GlobalShop", "Le projet en 20 secondes. Les vidéos s’ouvrent sur un site externe.", "Combien avec la livraison ?", "Indiquez 0 si la livraison est gratuite. Les données restent sur cet appareil.", "Offre", "Prix", "Livraison", "Saisissez un montant positif ou nul avec deux décimales au maximum.", "Même total", "Économie de", "Offres après validation des partenaires. Aucune commande ni paiement.", "Partager → Sur l’écran d’accueil", "Ajouter à l’écran d’accueil", "Effacer", "Hors ligne · Reconnexion"], ["es", "Español", "Próximamente", "Explora las categorías.", "Introduce dos precios y compara los totales con envío en Alemania.", "Comparar totales", "Instalar la aplicación", "Categorías", "Electrónica", "Hogar", "Deporte y ocio", "Herramientas", "Conoce AC GlobalShop", "El proyecto en 20 segundos. Los vídeos se abren en otra web.", "¿Cuánto cuesta con envío?", "Indica 0 para el envío gratis. Los datos se quedan en tu dispositivo.", "Oferta", "Precio", "Envío", "Introduce importes desde 0 con dos decimales como máximo.", "Mismo total", "Ahorro de", "Ofertas tras la aprobación. No se aceptan pedidos ni pagos.", "Compartir → Añadir a pantalla de inicio", "Añadir a pantalla de inicio", "Borrar", "Sin conexión · Reconectar"], ["it", "Italiano", "Prossimamente", "Esplora le categorie.", "Inserisci due prezzi e confronta i totali con spedizione in Germania.", "Confronta i totali", "Installa l’app", "Categorie", "Elettronica", "Casa", "Sport e tempo libero", "Attrezzi", "Scopri AC GlobalShop", "Il progetto in 20 secondi. I video si aprono su un sito esterno.", "Quanto costa con la spedizione?", "Inserisci 0 per la spedizione gratuita. I dati restano sul dispositivo.", "Offerta", "Prezzo", "Spedizione", "Inserisci importi da 0 con al massimo due decimali.", "Stesso totale", "Risparmio di", "Offerte dopo l’approvazione. Nessun ordine o pagamento.", "Condividi → Aggiungi alla schermata Home", "Aggiungi alla schermata Home", "Cancella", "Offline · Riconnetti"], ["pt", "Português", "Em breve", "Explore as categorias.", "Introduza dois preços e compare os totais com envio na Alemanha.", "Comparar totais", "Instalar a aplicação", "Categorias", "Eletrónica", "Casa", "Desporto e lazer", "Ferramentas", "Conheça a AC GlobalShop", "O projeto em 20 segundos. Os vídeos abrem num site externo.", "Quanto custa com envio?", "Indique 0 para envio gratuito. Os dados ficam neste dispositivo.", "Oferta", "Preço", "Envio", "Introduza valores a partir de 0 com até duas casas decimais.", "Mesmo total", "Poupança de", "Ofertas após aprovação. Sem encomendas nem pagamentos.", "Partilhar → Adicionar ao ecrã principal", "Adicionar ao ecrã principal", "Limpar", "Sem ligação · Voltar a ligar"]];
const picker=document.createElement('select');
picker.setAttribute('aria-label','Sprache / Language / اللغة');
picker.style.cssText='max-width:38vw;font:inherit;border:1px solid #aac2b4;color:#183c30;border-radius:20px;background:white;padding:8px';
rows.forEach(r=>picker.add(new Option(r[1],r[0])));
const slot=document.querySelector('header span');
if(slot)slot.replaceWith(picker);else ui.prepend(picker);
const reset=document.createElement('button');reset.type='button';reset.style.marginInlineEnd='8px';reset.style.marginBottom='8px';btn.before(reset);
reset.onclick=()=>{ui.querySelector('form').reset();ui.oninput()};
let tr=rows[0];
const historyLabels=[
 ['Vergleich merken','Meine Vergleiche','Laden','Löschen','Bis zu 10 Vergleiche bleiben bis zum Neuladen dieser Seite erhalten.'],
 ['Save comparison','My comparisons','Restore','Delete','Keep up to 10 comparisons until you reload this page.'],
 ['حفظ المقارنة','مقارناتي','استرجاع','حذف','يمكن حفظ 10 مقارنات حتى إعادة تحميل الصفحة.'],
 ['Enregistrer','Mes comparaisons','Restaurer','Supprimer','Jusqu’à 10 comparaisons conservées jusqu’au rechargement de la page.'],
 ['Guardar comparación','Mis comparaciones','Restaurar','Eliminar','Guarda hasta 10 comparaciones hasta que recargues la página.'],
 ['Salva confronto','I miei confronti','Ripristina','Elimina','Puoi salvare fino a 10 confronti fino a quando ricarichi la pagina.'],
 ['Guardar comparação','As minhas comparações','Restaurar','Eliminar','Guarde até 10 comparações até recarregar a página.']
];
const saved=[], inputs=[...ui.querySelectorAll('input')];
let candidate=null;
const create=(tag,parent,label)=>{const el=document.createElement(tag);el.textContent=label||'';parent.append(el);return el};
const tray=create('div',ui);
tray.id='ac-saved';
const save=create('button',tray), hint=create('small',tray), list=create('div',tray);
save.type='button';
list.setAttribute('aria-live','polite');
function renderSaved(){
 const [action,title,restore,remove,info]=historyLabels[rows.indexOf(tr)];
 save.textContent=action;
 save.disabled=!candidate||saved.length>=10||saved.some(item=>item.join()===candidate.join());
 hint.textContent=info;
 list.replaceChildren();
 if(saved.length)create('h3',list,title+' ('+saved.length+'/10)');
 saved.forEach(([p,s,q,t],i)=>{
  const row=create('div',list);
  const values=create('span',row,'A: '+money(p)+' + '+money(s)+' = '+money(p+s)+'\nB: '+money(q)+' + '+money(t)+' = '+money(q+t));
  values.dir='ltr';
  const load=create('button',row,restore), del=create('button',row,remove);
  for(const button of [load,del]){
   button.type='button';
   button.setAttribute('aria-label',button.textContent+' '+(i+1));
  }
  load.onclick=()=>{
   inputs.forEach((input,j)=>input.value=(saved[i][j]/100).toFixed(2));
   ui.oninput();
   inputs[0].focus();
  };
  del.onclick=()=>{saved.splice(i,1);renderSaved()};
 });
}
save.onclick=()=>{
 if(save.disabled)return;
 saved.unshift(candidate);
 renderSaved();
};
ui.oninput=()=>{calculate();renderSaved()};
function translate(){
 tr=rows.find(r=>r[0]===picker.value)||rows[0];
 document.documentElement.lang=tr[0];document.documentElement.dir=tr[0]==='ar'?'rtl':'ltr';
 const put=(s,i)=>{const el=document.querySelector(s);if(el)el.textContent=tr[i]};
 ['.copy small','.copy h1','.copy p','.copy a','#app-shortcut','#kategorien h2'].forEach((s,i)=>put(s,2+i));
 document.querySelectorAll('#kategorien article').forEach((el,i)=>{el.querySelector('h3').textContent=el.querySelector('img').alt=tr[8+i]});
 put('#film-title',12);put('.films > p',13);put('#ac-app h2',14);put('#ac-app > p',15);put('#ac-install',6);put('#reconnect',26);
 ui.querySelectorAll('legend').forEach((el,i)=>el.textContent=tr[16]+' '+(i?'B':'A'));
 ui.querySelectorAll('label').forEach((el,i)=>el.firstChild.nodeValue=tr[17+i%2]+' (€)');
 help.textContent='iPhone (Safari): '+tr[23]+' · Android (Chrome ⋮): '+tr[24];reset.textContent=tr[25];
 put('section.notice:not(#ac-app)',22);
const cover=document.querySelector('.hero img');if(cover)cover.alt=tr[7];
const admin=document.querySelector('footer a');if(admin)admin.textContent=['Inhaber-Login','Owner login','دخول المالك','Accès propriétaire','Acceso del propietario','Accesso proprietario','Acesso do proprietário'][rows.indexOf(tr)];
 if(slot)document.title='AC GlobalShop · '+tr[5];
 ui.oninput();
}
picker.value=rows.some(r=>r[0]===location.hash.slice(1))?location.hash.slice(1):'de';
picker.onchange=()=>{translate();history.replaceState(null,'','#'+picker.value)};
translate();
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',translate,{once:true});
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>{btn.hidden=true});
})();
</script></section>"""
def app_assets():
    manifest=dict(name="AC GlobalShop",short_name="GlobalShop",lang="de",start_url="/",scope="/",display="standalone",theme_color="#183c30",background_color="#f8faf6",icons=[dict(src=f"/app-{n}.png",sizes=f"{n}x{n}",type="image/png") for n in (192,512)])
    offline='<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AC GlobalShop</title><style>*{box-sizing:border-box}body{max-width:680px;margin:auto;padding:16px;font:16px/1.5 system-ui;color:#183c30}</style><strong>AC GlobalShop</strong><p><a id="reconnect" href="/">Erneut verbinden</a></p>'+APP_PANEL+'</html>'
    worker="""self.addEventListener('fetch',event=>{
const req=event.request,u=new URL(req.url);
if(req.mode==='navigate' && req.method==='GET' && u.origin===location.origin && u.pathname==='/' && !u.search)
event.respondWith(fetch(req).catch(()=>new Response(OFFLINE_PAGE,{headers:{'Content-Type':'text/html;charset=utf-8'}})));
});""".replace('OFFLINE_PAGE',json.dumps(offline))
    return {"/manifest.webmanifest":(json.dumps(manifest).encode(),"application/manifest+json"),"/sw.js":(worker.encode(),"application/javascript"),"/app-192.png":(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAMAAAADACAIAAADdvvtQAAANJ0lEQVR4nO3de1BU1x0H8LvAurzfz0UReSuKvAQFAwoLCqameUxqmknSNHXajOk0tU1r2hk1jzYmE5ukUxvbPJw4aeLkoU2M9YmoUcFggqCiIg9FQHkJyvJa2N3+sZkdA8g9e3+77LnL9/OXj3PPPXv3yz33nnPPRRG6OFkAkMrJ3g0AeUOAgAQBAhIECEgQICBBgIAEAQISBAhIECAgQYCABAECEgQISBAgIEGAgAQBAhIECEgQICBBgIAEAQISBAhIECAgQYCABAECEgQISBAgIEGAgAQBAhIECEgQICBBgIAEAQISBAhIECAgQYCABAECEgQISBAgIEGAgAQBAhIECEgQICBBgIAEAQISBAhIECAgQYCABAECEgQISBAgIEGAgAQBAhIECEgQICBBgIAEAQISBAhIECAgQYCAxMXeDZhCQoJ9E2LD46LVYaF+wUG+wYE+7m4qV1elappSEASdbqR/cKi7R9vV1dvU0nn1WsfF2ubL9a3DI3p7N3wiitDFyfZug8U+fvd3M2cEsZc3GI0PPrapreOW7Zp0NyqVMiM1NjtzdnZmQoC/l6Wb63Qj356p/7q85nj5hc6u27ZoIZH8AjQnfsa7f19j6VZbt+3fvqPUFu25m4jpQfffm7miIM3T041em9FovFDbvHN3+cHSM1ydk+QXoN8/c98DP1pk6VZNzR2rntpsi/aMpQ71X/1EQeHSZIVCYfXKu7p7d+4u3/VVec+tPqtXLoHMroGULs6aJfMlbBgxPSgxYcb5i9es3qQ7ubg4//zR/EcfzlW6ONtoFwF+XqsfL/D39dy85Qsb7cIiMgtQduZsby93adsWaVJtGqDIiOCNf1wVF6O23S44JLPb+KKCVMnbapbMt92JISMt9p231ky19AjyCpCvj8eiBfGSN/f2cs9eONuK7TFbUZi2+aUnPdxVtqicc3IKUGFesgvtFFJckGatxphpcpOeX/uQs7OcjqQVyeljF2mk918mixbE+/p4WKUxJgtSYtb/4SdONrjbkgvZXERHRYbEx4QTK3F2dirMS/5k1wmrNCkwwPuF5x+RdlKsa7hefrr23IWm5tbOjs7bg4M6g9Ho5jrNy9MtOMh3ujogPladNCcyNjrMFmMBViSbAFmr9ynWpFklQAqF4oV1qyw9n+n1hv2HK//z6bHGq21j/1fbN6jtG7ze1l11rnHPAUEQBF8fj6WL5y7XpM6bM5PeZluQR4CcnJyW5aVYpaq4GHVUZEjDlXG+P4usKExLSYqyaJNLdS1/2fxZXcN19k16bvXt2nNq155T8THhP30oJ39JEm/dpTyugTJSY1gmkvoHhlhqo5/MPD1cf/Xkcos22X+48pe/fdui9NzpUl3Lhk0fP/H0W+Wna6XVYCPyCBDjV77lnf+xzBMty09xciJ98IdWZvn7ebKX33Pg9IuvfaLTjVB2KghCfeONtX9+/08vfdjBzcSqDALk6eF6z6I5osUGh4b3lVSWV1wSLRng55WZFiu5PUoX5wfvs2AyrrK6YdObO41Go+Q9jnLk+LlJnhiegAwClJeTpFIpRYsdL6sZGNQdOlrFUmcRoRfLy0kK8GN9MKOvf2jDph16vUHy7jgngwAxDv8cPFIlCMLxsguDQ8OihXMWzfH0cJXWnvzcJPbC//7gAJ/P8VgL7wEKDwuYPzdStJhWO2DqvAYGdSdOXRAtP22aS16OBTkwc3dTsXd/nV23/7vnlIS9yAjvAWKcPT1y4rz58vlgKVMvJu1eLCUpSqlkHfv4Yu83w8PUC2fOcR0ghUKxPJ9p+Odg6Rnzn8sqLmn7BkU3SUqcGR4WYGmT5s6OYC+8v6TS0vplh+sAzZ8bqQ71Fy3W3aP9tqrB/Nfh4ZFjJ8+z1C/h4ZDEhBmMJa+1dDa3dllav+xwHSDGXqbkWLXB8IPbnENH2O7FNKmWzjTNmhnCWLKyutGimmWK3wCpVMq8nHksJcfGpaKyjuWR4bAQv+R5s9ibpFS6sI8fSh50lhd+A7Qke667m/gjWm3tPWdrmkb9o15vKD1+jmUvxZb0YqHBvuxnrGutnew1yxe/AWIf/hl3kJexF1t6zzxXhlFKE29vCx7HduzhHzNOAxQU6J2eGsNS8m5Dz1VnGzs6xb9CdzdVbvZcxlaxR00QhN7eAfbC8sVpgJblpbA8t9DU3FFb1zrufxmMxpJj1Sz7Yr8XM61BZqRz9BEgE04DxDhXNfGYIWMvlp4SExTozdQsS1hx9pRnPAYoIW76rIhglpIHJ4xIzaVrrddvilbipFAwPq02pBOfZTOz6HQlXzwGiPHOqLautam5Y+IyjJPzjANOLNO0Zp6eEidr5YW7ALm4OBcsSWYpefDIGYYyTAGKjAieHTddtFhvbz9LbSaBAdbvFjnEXYCyMhJ8GO6WjUbjoaPi18j1jTcam9pZ9styKX2jvYf9ymZGeCBjSVnjLkCM/dfZmqa29h6WkoyX0gVLkkUXPut0Izd7tCy1CYIQGxXGWFLW+AqQj7d7VkYCS0nGWAg/nKgX2XWm+K6vXGU6nwmCkDzPsjUbMsXXsp7CpayLl9euWbl2zUrr7r24IO3oCZFp/PMXm9KSo1lqi5geGB4W0HLdwSfk+ToD0RcvU7AsfD53YfS82wSWa6yzlo1nHAVoVkRwAsOtkO24uDgXiL29qrK6gf0hw5XLM9gfX5QpjgJEWSkxaW3o6x/65rvLjLUFBXr/eEUmuVFc4yVA7MPBNpUQGy76yBjL8IHZ6scLHHtAiJcApafaZEJKAtHrsMPHzt7sZr2Z9/Rw3bhulQO/PYiXD2aLVz9Js1xs4fPw8Mjnu8vYK0xNilr37ANWfEtLbnbi46uWWqs2Ii4C5OGuys1KtHcrvhcY4L1A7FGkT784adFbdlcUpq9/7mH6BXVUZMjml598Zf1jQdx0i1wEiHHx8qQp1oicDrXaga3b9llU57L8lH+98XTMLInD07HR6o3rVm3f+izlLZG2wMVNpn2Hf8bKyZrj4a7q65/oZTFf7TtdpEljWTVrlhAbvm3Lr/eVfPfRZ1+P+4KpsXx9PHKzE4s0aUmJeMHUXahD/Rm/hi/3Vmx683PKvhYvnP3aC0+IFlOplHk5Sbv3VUxQxmA0bnjl4w/e/g3L1K+Zs7PTisL0FYXpl+tbv3/FXUtnx83ewUGdwWB0VSm9vNxCgnxmhAfGRavnJUbGx6jxijsR7IuzGB/umcCp07Va7QDLL68oLkidOECCILR33tr46o7XX/yZhJus2Gh1bLQjvFTa/tdAjOP9N7u1392x/FSa4RH90ZM1LCWTEiPVYeKLYk+drn359U+nyNOr47JzgObPjWRcoH7469HLT6UpYTuNKRSKonymK7P9hytffWunVdomR3YOUJHY/Y4Z+/MbE6uorLt1m+nBQva+9cu9Fc9t+GBgQEdrmizZM0Dsi5fbOm6NXX4qjV5vEH1mw0Qd5p+UGMlYbdk3l1Y/u6WucUosZ76TPQOUk8X6mrCSo+MvP5WGsRcTLFz43HCl7aln/rF9R+kIT78QztbsGaDJ779Mvq1q6GZ7MtXSEc7hEf3Wbfsf+cXfDh2tttGV9c1u7bvbD7734SFbVC6B3W7jA/y9MtgWLze3dl283GLFXRsMhtLj5x64d6FoSQ93VU7WHMZXnpm1XO9a/9eP3v8w+P57FxZpUiW/jHEU06+8PFB6hqu3ntktQKJzlmbWPf2YlBytZgmQIAjFmjRLA2Rypan9jX9++fZ7ezPT47IzZy/KiGd/t6vZ8Ii+sqrhWFnN8bKa9k47/NJgUfL7nanyFRbiFx8bHhejDgvxCwnyDQr09nB3VU1TqlQuer1B2zfY1z/U1z/Y3dPXeLWtvvFGfeONhqttXJ1vxkKAgMT+I9EgawgQkCBAQIIAAQkCBCQIEJAgQECCAAEJAgQkCBCQ2P+h+nGd3L/J9IesZevs2xK7Mx0Kbo8Dj3Nh5vSYcHvsJgH/h4LHLozDw8QDPg8LjwESfniwRv0UTh13fnA+0yNwew00CufXAVYno58ZTs9AwnhxkdFhpRj7MXn+yeE3QMKUzJC80iPweRc2luwOqwQy/YzyCJBwl3OPLA6xKFl/NK67sDuNe0AdoEeTdXoEGZ2BzO4WGhkddMFRPoUgxwAJE554+P8CZN34sWQZIJOJ+y/evgx5tZadjANkwnIZZK+vh+e2WYvsA2TCfjVt6y+Mn5ZMDgcJkJm0+zJp3+Vk7otbjhYgM97u8B0sN2YOGyAz+ybJUXNj5vgBGsXWeXL4xIwy5QI0LlzNSIYAAYls5sKATwgQkCBAQIIAAQkCBCQIEJAgQECCAAEJAgQkCBCQIEBAggABCQIEJAgQkCBAQIIAAQkCBCQIEJAgQECCAAEJAgQkCBCQIEBAggABCQIEJAgQkCBAQIIAAQkCBCQIEJAgQECCAAEJAgQkCBCQIEBAggABCQIEJAgQkCBAQIIAAQkCBCQIEJAgQECCAAEJAgQk/wdXZOf7VGTg8wAAAABJRU5ErkJggg=="),"image/png"),"/app-512.png":(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAgAAAAIACAIAAAB7GkOtAAAmHklEQVR4nO3deVxX953v8d8GyL7KLgjigiir+y6Cis1k0tymNW2a2ix2sjTTzLSdTHtvptPObZN05mZzkmZtmqZZ2t42aTYTd43GXUFxiwJRBFTABVDg9wPuH+SRa6Iiwu98v+ecz+v5yB/to/T3+QTOOe/f+Z7v+X6diTPyHQAAeVy6GwAA6EEAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQBAAACEUAAIBQHt0NADBcQIAnKSE6OTE6NiYiNiY8NjosOjo8Iiw4NCQoJHRIaEhQUGCAx+P2uF1ut8vtdvl8XZ3ers5Ob6e3y+v1dXR4z55raz7TdvpMa+8/Tc0tx4431tU3e31duv/lMHAEAGA3wcGBmcMTszISR2QkZg5PTEmKHRoX4XI6+/8JAQGegABPaEhQ3z/W3d3dcOLM0eONx2pPVX16Yt/B2qqahq6u7sG1D3WciTPydfcAYLCGpcTl5qSPy04fPzZ9eHr8NV3u/aijw3voSN2+g8f2HTy2s7yqqblFSxvoJwLA5pZ8s3jpd+br7sLx/MsrXvzDKt1d2E1YWPDEgqzJRSMnF41KiI/S3c5lHKlu2Lrzky07Du3eU93Z6dPdDr6MALC511/4YVpqnO4uHMfrm25a8mvdXdhEVGTorGk5c2eMK8of4fG4dbfTL52dvh3lR1av37NuU2Vr6wXd7eAzBICdjctOe/axu3V38Zm7/vk35XtrdHdhYQEe94ypY69bMGFy0UiXy6rz97y+rq07Dq1cV7Fh077zFzp0tyMdD4HtbFFpke4W/r+ykiICYGCSk2K+dv20spLCyIgQ3b0MVoDHPX1y9vTJ2Z2dvtUbKv76zpY9+z7V3ZRc3AHYVkCA593XfxoWFqy7kc+0ne+4bvF/dHR4dTdiJXnjMhbfOGPmtLG6HuoqcLi6/s13tixftYsbAvUIANuaNyv3Fz/9pu4uvuDfHnptxZpy3V1YQ2HeiDtvLckbl6G7EUUuXOh854Ntf/jT+pONZ3X3IghDQLZlqvGfXotKigiAqxqXnXbXbQsLcjN1N6JUcHDgTTdMv+G6KctX7vz9G2tr65p0dyQCdwD2FBMd9tYffuJ2m+tRYXd39w23PNTYdE53IyYVHxd59x1l8+fm625Es+7u7tXr9zz53LunGjlUjGWuCwT8ZUFxgdmu/g6Hw+VyLSjO192FGXk87iU3F7/+4g+5+jscDpfLVTInL3vUMN2N2J/prhHwi7LSQt0tXJ4JB6a0GzMq9cVl9y5dMn9IUIDuXiALzwBsaOSI5KyMJN1dXF5GesKYkSkHPjmuuxFT8HjcS78z/5tfm2ndef2wNALAhhaZ9et/r7LSIgLA4XCkJMX+/Cc3Z49K1d0I5OJ7h9243S6TjyOXzsmzygIGximZnfu7p+/j6g+9CAC7mTpxdHRUmO4u+hIVGTpt0hjdXWjjcjrvum3hz3/yzZDgqyy2DBiNALAbSzxlNfkglXFCQ4Ie+fl3vv2NObobARwOngHYTHhY8PTJFvhyPW3SmMiIkLPnzutuRKnY6PBHf3lbVqZJn89DIO4AbKV0Tl5AgAVC3eNxl87J192FUqnJsc88dhdXf5gKAWArZVYY/+klahQoc3jCM4/elZwYo7sR4AsIAPtISx2aM8YyL0+OGZWakRavuwsVMtLin3z4TpM/mYdMBIB9WO47tYXuVwYsfdjQJx9ZytUf5kQA2ITL6Vwwz2IBsHBegb3fgB0aF/HYr+6IiebqD5Oy8+knSlH+iIShkbq7uDZxsRETC7N0d2GU0JCg//qP71rujwJRCACbsMT0/0stKrFk21fldrt+9eC3TbsiE9CLALCD4ODAWdNzdHcxELOmjQ0NseELsfct/cqEAtve3MA2LDBnHFdVPHN88JBA3V0MRFBQQPGs3LeXb9PdiD8tKC646Ybpurvol5bWC4er6usaTtc1NNfVN9efaG5pbe/o8F5o72xv7+zo8AYGeoYMCQwK9AQFBQ4ZEhARHpIYH5UQH5UYH5UwNCo5MSYpMdpp3/2KbY8AsANLT6dZVFpopwDIHJ7wLz+4UXcXfTnVeG5nxZGKvTXllTXVn57s6enp44fbO7ztHd4+fiAsLHh0VnL2qNTRI1OyR6YmJ/Gug5UQAJaXGB9dMN7CW4fn5gxPToqpq2/W3YgfBAR4fvbAYnPu63LmbNuaj/auWLO7fG9N3xf9a9LaemHH7iM7dh/p/a/JiTHTJo2ZOml0YW5mkCl/D7gYAWB5ZaWFlr4HdzqdZSWFL/x+pe5G/OAfvrvAhA9+Kw8ce/n1NZu2Hujq6ja6Vl1D85//tunPf9sUFBRQmJs5f27+nBnjSALTIgAsr6zEYtP/L1VWUvjiK6v8+LVUi4LczMU3ztDdxRfs2H3kd6+v2b7rsPrSHR3ej7cd/Hjbwf9c9mbJnLzr5k/IyU5T3wb6RgBYW25OempyrO4uBis5MSZv3PDde6p1NzJwAR73v/zjV81zK3a8vunXT7y5decnuhtxtJ3veOu9rW+9t3V4Wvw3vjpjUWmhJdYrFIJpoNZm0en/l7L6v8iti+empQ7V3YXD4XD4fF0vv77mW0sfNcPV/2I1R08+/Phfbrz14Vf/vP78hQ7d7cDhIAAsLTDQUzxzvO4u/GPuzPHWHSlOSYq9dfEc3V04HA5HbV3Tbfcu+81vP+js9Onu5fKamluWPffeV2956NnffdjSekF3O9IRABY2a+rYsLBg3V34R2hI0OxplnyXzeFw3HXbQjMMa2zefui27y87XF2vu5Gra2m98NKrq29a8us/vbVJwaNpXAkBYGGWnv5/KYuOAo0dPax4lv77sN+/sfaH//O3rZb6Tn2u5fyjT/3tW0sf3bhlv+5ehCIArCo2Onxy0UgFhZqaW6pqTigoNKEwa2hchIJC/nXPHWW6W3A8+ey7T7+4vNua06iO1p760YO/u++B56uPntTdizgEgFUtULWW8ur1FSvW7lZQyOV0LiguUFDIjwpyMwtyM/X2sOy59177vxv09jB423cdXnLX4y+9utrn69LdiyAEgFUpm/6/Ym35yrUVampZbhToO4vn6m3gqRfef/XP6/X24C9eX9ezv/vwtu8vO3j4uO5epCAALGl0VsqIjEQFhRpOnq48cOx4fdOBQ7UKyg1Pi88elaqgkF+MGZU6Scko3JX85Z3Nr/xxncYGjHC4qv6O+/776ReXd3T2tQYR/IIAsCRluz+uXFvR+4LuirXlaipa6CZA73u/e/Z9+tjTb2tswDhdXd2/f2Ptlu2HdDdifwSA9Xg87tK5+WpqrVz32XV/9foKNUs1lMzJC/C4FRQapKjI0Ln6XsJoam75yS9eYbgcg0QAWM/UiaOjIkMVFDpa23jocF3vfz5x6uyefUcVFI2MCJk2eYyCQoN0fdkkXUHV09Pz4K9ea2pu0VIddkIAWE+ZsvGfdV8Y9lnJKNBFrl84UVfpt5dv21VRpas67IQAsJiI8JDpk7PV1PrSFX/1horubhUvbSq7xRmw8WPTde180nS6Zdnz72spDfshACymdK6iIfLD1fU1X3wxp/l0664KFQt2qnzIMTALivN1lX7sqbet9bovzIwAsBhlwyOXnfuvcC6QeTc5cLtdxbNytZSu3H901XpF72RAAgLAStKHDVU2Tf6yI/5rP9qrZubJ6KyUzOEJCgoNQF7OcF0jVC+8Yod902AeBICVKPv6v+/gsbqGy2zSe67l/DZV20uVlZj0UfD0KYqewXzJ/kO1m5kaD78iACzD5XQumKdoqZw+Jvwomwu0UNViR9dquqZZqi++skpLXdiYGU8wXNaEgqz4uEgFhbp7evoYaF6/qdLrVbHZSGxM+KTCLAWFrklyYoyWnb+O1zexZjL8jgCwDGXT/yv21pxqPHel/7XtfMfH2w6q6cSELwToWvvzvRU7tdSFvREA1hASHDR7+jg1ta46yKNsFGjWtJyw0CFqavVT/vgM9UV7enreJwBgAALAGopnjR+iZMvcrq7u1Rv29P0zH23ef6G9U0EzgYEeXRMur6QgV0MA7Cyvajh5Wn1d2B4BYA3KBkN27D5y5mxb3z/T3uHduOWAmn5MNQoUEx2WnKjhBWA1G/JAIALAApISovPGDVdTq5+veikbBcrNSU9JilVT66pGj0zRUpeFkWEQAsACykoKnU6ngkJeX9e6TZX9+cmPtx1sbWs3up9eyp5+X9XoERoC4NNjp06cOqu+LiQgACxA2RVw87aD/Vxnxuv1bfh4n9H99FKWf1c1amSy+qJbd/D1H0YhAMwub9xwZWMg17TUj7JRoKSEaC1zby6Vma5hdYotOz5RXxRCEABmp2xFhPYO78bN1/Cq0dadn5w9d964fi5mhrXhXC6XlifAlQdU7MMDmQgAUwsKCiiepWjfwWud3NnV1b1u417j+rnY3JmKZsH2ISkh2qN8C7BTjeeUpSwEIgBMbda0screhBrAkI6y1aFDgoNmz1D0HtyVDEvRMBnpcHW9+qKQgwAwtUWqxn9a29oHsMDDrvKqptOKdqbV/kJAUkK0+qKHqwgAGIgAMK/YmPCJqlZDG9gSb909PWuu9tqwvxTlj1CzFt6VxMVGqC/KHQAMRQCYl8r1kAc8pUfZXCCVq2FflpYAqGtgBQgYiAAwL2WDHmfOtg14m5c9+44qe01J7yiQlgBobLrisqzA4BEAJjVmZEqGqlnnaz/a29XVPbD/b09Pz2pVu9SmDxs6dvQwNbUuFa18G8ienp6mZkWPWCATAWBSZQq/7Q5yGEfZXCCH1hcCQpUvTH3mbJuaHZghFgFgRh6Pu3ROnppaTc0tu/dUD+YTDhyqPV7f5K9++lYyJy9A+WT8Xup3JuhjWx7ALwgAM5o2aUyUqgGHVesqunt6BvkhK9cqGgWKCA/RtSe7+gBo6d+6TMCAEQBmpHKgY8U6PwzgrPTHh/STlkfBbrcrIMCjuGhHp1dxRUhDAJhOZETI1Elj1NSqP3G6cr8flpo5Ut1QffTk4D+nP6ZOHK3s9uhz6heBcDgcnZ3X/GYGcE0IANMpnZOvbJh71Tq/Dd2sUvUo2O12zS/OV1Prcx63hjOFOwAYjQAwHaXjP/67aisdBVK1QsbnuAOALREA5pKRFj9mVKqaWkdrT31ypM5/n9Z46LDfPq1vo7KSR2QkqqnVy63jDmAAi3MA14QAMBeV0//9Pn/fxo+CB/yi3GB4PKofO0MaAsBEXE7nQoXL3fh9GR9lk0EdDsf84nxlCyU5NAVAUCABAGMRACYysWiksgVnDlfVf3rslH8/s+Gkf+YU9UdsdPjkCSPV1HI4HFreyA3SvQcObI8AMBGVzzYNWr/BL28V9JPKUSCvjgAI5A4ABiMAzCI0JGjWtLHKyvlxAujFVq/fM/j3ivtp5pSxYWHBamp1dXWrz4BA5a+eQRoCwCyKZ+Uqu+WvPHCsrqHZiE9ubDpXPriVhfovMNAzT9WGyQ6Ho62tXVmtXsriDWIRAGahcvq/obu4KNsixqF2FKhVeQAMjdOwAwFEIQBMITkpJjdnuJpa3T09q4xcwX/NIHYXuFbjx6YPS4lTU0t9AERHhWl5/wBycHiZQllJodPpVFOrfE+1oftMnTnbtmP3EeM+/0vKShTdOZ0526am0OdcTmdsdLjiohCFANDP6XSWzbPJ+E8vlVvELCwpUJOdTc0aVufXsg8l5CAA9MsbNzw5KUZNra6u7jUf7TW6yrpNlcrmzCTGRxfkZioodErH9rzJidHqi0IOAkA/ZYMYDodj+67DCoYyWlsvbNl+yOgqn1PzC2xs0rA974iMJPVFIQcBoFlQUEDxrFxl5ZQt16NyLlDxzPHBQwKNrlJ/wpCJs33LylS65h2kIQA0mz0tJzQkSE0tr9e3bmOlmlobNu/r6FC0nH1wcODs6eOMrlJ7XNG+xxfLykxWXxRyEACaqZzJvnn7IWVzGS9c6Ny09YCaWg4lb1HUNTSrXxIuYWhkRHiI4qKQgwDQaWhcxITCLGXlVE7OUVyuMH9EwtBIQ0t0dXXXnzhtaInLyhkzTH1RCEEA6LSguMClavp/e4d34+b9amr12rT1wPkLHWpquZzOhcY/Cq6qaTC6xKUmFalb9BTSEAA6qdz+5aPN+y+0dyor53A4Ojt9Gz7ep6xcmfFrqSrb8uxik4pGqS8KIQgAbbJHpWakxSsrp3JazkVF1W0Rk5Yal5OdZmiJgzoCICMtnkWBYBDWm9WmTOHqbw6H46F/+7bKclqUlRQauiPNgU9qjfvwPkwuGvXOB9u1lIa9cQegh8fjLp2Tr7sLuymdkxdg5Br6Tc0tJ06eMe7zr6R0br76opCAANBj+uQxkRFM7/Oz8LDgGVOyDS2xa0+VoZ9/WUXGz3GCTASAHiqn/4ti9AsBu1Vtd3Mxl9Op4BE3BCIANIiKDJ06cbTuLuxpyoTR0VFhxn3+znINdwAO5U+MIAQBoEHp3HyPx627C3tyu10LivON+/zauqZjxxuN+/wrGZYSx5cG+B0BoIHK3R8FMnp4TeUSFxe77ZYSLXVhYwSAahnpCaOzUnR3YWdZmUlZmQauorxxi54AyBkzbPIEXgqDPxEAqvH4VwFDdwjYvaf67Lnzxn1+H2771jwtdWFXBIBSLpdr4bwC3V3Y34LiAuO2U/f5ulZv2GPQh/dt/Nj04lnjtZSGLREASk0qzIqNYZtvw8VEh002cgmdD1fvNu7D+3b/3deHhQXrqg6bIQCUYvxHGUN/1RWVNVqWhnY4HLHR4XfftlBLadgPAaBOWOiQmVPH6u5CiplTs8MN+6bc09Pz9vJtBn34Vf39okn54zN0VYedEADqFM/KDQoK0N2FFAEBnpLZBm62/Lf3t/p8XcZ9fh+cTufP//Xm2GjGEjFYBIA6jP8oZugvvPl061pVGyxfKi424n//r1t4nRCDRAAokpIUm5uTrrsLWXKy09JS44z7/Df+ssG4D7+q3Jz0H9z1dxobMI7L5brl67N56UEBAkAR1nLRwtB9IisPHNu+67Bxn39VN1435Zavz9bYgBGyMpKef+Keu28vCwpkvNRwBIAKTqeT6f9alM0rdBq56/JLr60x7sP74+7by27+HzP19uAvAR73nbeWvrjs3jEjeVVeEQJAhfzxGcmJMbq7kCghPqowL9O4z99ZfqR8r4YFoi/2/aVfWXzjDL09DF5R/oiXnrrvu9+ax4MNlQgAFVj9TSOjn70ve/59Qz+/P+773nX/8N0FLiPvdYyTljr0kX//zpMP35mRnqC7F3EIAMMNCQqYO5PX97WZM2NccHCgcZ9fuf/oGk0rQ1zs1sVzf/2LJdZ6STgiPOT+u/7ulWd+YPQ+brgSAsBws2eMCwkO0t2FXMFDAufOMDaAn35xudfrM7REf0ydOPqFJ+4ZkZGou5GrCwsLXnJz8Z9e+tFNN0xnzEcjAsBwTP/XzughuNq6ppffWGtoiX4alhL322XfX7pkfmCgR3cvlxcbE37PHYvefOWBpUvmG/eqNvrJpEeJbQyNiyjKH6G7C+kKcjMT4qNOnDxjXImXX19bOiff0NcO+snjcS+5ubhkdt6vn/jrNq2zVL9keFr812+Y/pX5RQEBXHbMgjsAYy2cV2jRR3N24nQ6y+YZexPg9foeefwvPT09hlbpv9Tk2McfuuOJh+4ozNP8/SM0JOj6sknPPnb3q8/90w1fmczV31T4YxjL0J1J0H9lpYUvvbba0BI7K6r++ObGb3zVRDMyJxRkTSjIqtx/9OU31m7aeqCrq1tZ6cBAT1HeiNK5eXNmjB/CElhmRQAYaOzoYcPT4nV3AYfD4RiWEjcuO23v/qOGVnnqheUT8rPM9hg2Jzvt4Z/deuZs2+oNe1asKa+orDHuTiU5MWbqpNHTJo4pzMtk6UPzIwAMpHj6//JVO3/+yB9VVhyku28vU7mSwaLSIqMDwOv1/ezh159//B4TXvuiIkNvvG7KjddNOdl4dmf5kfK9NRV7a2qOnRpkGISFDhmVlZI9KmX0yNTsUSkpSbH+ahgKEABGCfC4S+bkqaz4gb5tqgbmg9W7VAZAyezcR59+2+j5mkeqGx5+/K8P/vjrhlYZjPi4yIXzChfOK3Q4HOdazh+uqq9rOF1X33y8oam+4XRrW3t7u7e9o7O9vbOz0xcQ6BkSFBAUGDBkSEBQUGBkREjC0KjE+KiE+KiE+KjkxOjkxBhDF9uAoQgAo0yfkh0RHqKsXPPp1m07TTTloz+OVDdU1ZzIHK7o/c+wsOBZU8euWl9hdKHlq3aOHZP6teunGV1o8CLCQwrzRhQq/aICE2EWkFEUT/9fta68u1vdIz5/WbF2t8pyyv4oTzzz7s7yI2pqAQNGABgiKjJ0itrVzC03/tNL8e7qk4pGxkSHKSjk83U98O+/r6o5oaAWMGAEgCHmF+erfMG9tq5p38Fjysr5Uf2J00Y/mL2Y2+1aUKxoXe7WtvZ/+umLJxvPqikHDAABYIhFJUrHfz5YvUtlOf9SfBOgcmeek41nf/CvL5w+06qsInBNCAD/G5GROCorWWXFFWt2qyznXyvXlat8QSkrI2nkCHV/nZqjJ+/98XNnzrYpqwj0HwHgf4of/+4/VHu0tlFlRf86c7ZN8caKit/PqP70xL0/fpb7AJgQAeBnLpdrfnG+yoqWHv/p9aHaO5j5c/PdbqVHflXNie/d/3RdQ7PKosBVEQB+NnnCyNjocGXluru7V601fGK70dZtrOzo8CorFx0VNnXiaGXletXWNX3v/qcPV9crrgv0gQDwszK1j3+37zrSdLpFZUUjnL/QsXHLAZUVtSzS19Tccvc/P/Px1oPqSwOXRQD4U1jokFlTx6qsaIPxn16KR4FmTMnWshtJa1v7jx586ZU/rlNfGrgUAeBP82bnqtyJqaPDu25jpbJyhvp464GW1gvKygUEeErVrtT0ue6enqdeeP/BX712/kKHlgaAzxEA/qR4/s9HW/bb5iLi9XWt/WivyoplWrfqXLm2fMndTxw4VKuxB4AA8JvU5NjxY9NVVlT8CpXRFI8C5YwZlpY6VGXFL6mta1p6/9Ov/HGdFRdxgj0QAH6j+Ov/uZbzm7fZ6nHirvKqxqZzKisqfiHgUj5f11MvvH/nPz51pLpBbyeQiQDwD6fTubBE0SIzvVav3+P1damsaLTunp6V65ROaV1YYoodm/cfqv3uvU8+9/IKlXNhAQcB4C8FuZmJ8dEqK1p0+c++KR4Fio+LLMrXvGd6L5+v67d/WLX49v9cubZcdy/69X4V2H/IkusbWgsB4B+K55WfOHmmorJGZUU1Dihf1kLl2nBXdeLU2Qd/9dr37n96955q3b3o4fN1vfPB9ptv/68Hf/nqqUal44EyEQB+EDwksHjmeJUVP1yz27h9vfVSvEXM7OnjgoMDVVa8qj37Pr37h8/c98DzFZWf6u5FnQvtnX96a9NNSx755f/587HjFl7bylrYEtIP1F9EFA+VqPTh6t2331KirFxveL/74Q5lFftp+67D23cdLsjNXHzjjOlTss3wrMIgR6ob3nxvy/KVO9vO22ROs4UQAH6geDLJ4ep6G08aOXa88cAnx8eMTFFWsay0yIQB0GtXRdWuiqqUpNib/n7agnkFkRHqdpk2mtfrW71hz5vvbinfW6O7F7kIgMFKGBpZqPZBos2m/19qxZrdKgOgYHxGUkJ0/YnTyipeq+P1TY/95u3/fv69WdNyvrJgwqTCLJfLqoO3Pl/Xtl2HV62rWL+psrWtXXc70hEAg6V4KmFPT4+lt3/pjxVry++5c5Gy36rT6VxYUvjbP6xSU27AvL6uVesrVq2viIoMnT09Z+7M8UV5IxSvaz1gXl/Xroqq1esr1n5Uea7lvO528BkCYLAUz/8p31tz4pTNt5ltbDq3q7xK5QTNMisEwOfOnG17672tb723NTwseFLhyElFIycVjUoYGqm7r8v49NiprTsObd5xaFd5VTtvOZiPM3FGvu4eAAxWWmpcbs7wcdnp43PShw8b6tT00Njr9X1SVb//YG3lgWO7Ko7Y/suK1REAgN2EBAeNyEjMykgckZGYkZ6QmhwXFxtuRCR09/ScPHXmaG1j7fHGqpoT+w7VHqmqt9kL6vZGAAD2FxjoSU6MSUqMjouJiI0Oj4kJi4kKDw8PDg0JCg0ZEhoSFBQU4HG73W6Xx+NyOp2+rm6v19fZ6fN6uzq93o4O39lzbafPtJ0+09r7T2NzS21dU21dk9fr0/0vh4EjAABAKGtMIQAA+B0BAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBAABCEQAAIBQBYHabPnho0wcP6e4CuDYct5bgTJyRr7sHXN6Xzp9pCx7Q1QlwTS4+dDluzYw7AJPi2xPsgVsBM+MOwHT6OFv4MgXzu9IBzNFrQgSAuVz1uxJnEcyMA9haCACz6P9tMqcQzKmfxzAHsHkQAKZwrYOknEIwG45hK+IhsClwMkAUDniTIAAsiWkVMBUOSIsiAMziWr8TccrBJBj8sS4CwETIAFgOV39L4yGw6Qzgss5JBfU4UG2AOwDTGcBJwq0AFOPqbw8EgE2QAVCGg802CAAzGth3JU5LKDCww4yv/+ZEAJgUGQAT4upvMzwENrUBX9A55eBfHIq2xB2AqQ345OFWAH7E1d+uuAOwgMFczTkDMRgce/bGHYAFDOZE4lYAA8bV3/a4A7CMQV7KOSHRfxxsQnAHYBmDPKm4FUA/cfWXgzsA6+H8hEE4tKQhACxp8F/nOVdxMY4omQgAq/LLkA4nLTiQJCMALMxfw/qcvTJx/IAAsDxOY1wrjhn0IgDswI8zfDil7Y1DBRcjAGzCv7M8ObfthyMElyIAbMXvk/05z62OQwJ9IADsxogXvjjnrYgjAVdFANiTQe/9cv6bH3969B8BYGfGLf/A5cBs+FtjAAgAmzN6CSCuDnrx98VgEAAiKFgJjiuFSvxB4RcEgCBqFgTlwmEc/oLwLwJAHJXrQnMpGTz+XjAOASCU+u0BuLj0H38dqEEAiKZxlxiuOBfjDwEtCACYYrMwaZchfucwAwIAnzHDJelidro88buFOREA+DKzXa2+xMwXL351sBYCAJdn8mtZH4y7zPE7gc0QALgK6171wHUffSMA0F8kgVVw3Uc/EQC4ZiSBOXHdx7UiADBwJIEZcN3HgBEA8AOSQD2u+xg8AgB+RhgYh4s+/IsAgFFIAn/hug+DEABQhDzoP674UIMAgAaEwaW46EM9AgCmIC0SuNzDDAgAmJSdIoHLPcyJAICVmD8VuNbDQggA2I1xIcHFHTZDAACAUC7dDQAA9CAAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhCIAAEAoAgAAhPp/UiNysLC9vxEAAAAASUVORK5CYII="),"image/png")}
APP_ASSETS=app_assets()

GUIDES_DE = (
    ("Elektronik", "audio", "Kopfhörer für Bahn und Büro",
     "Im Zug zählt, wie gut der Kopfhörer gleichmäßiges Fahrgeräusch dämpft. Bei Videogesprächen ist wichtiger, wie klar die Gegenseite deine Stimme im Raum hört. Eine gute Geräuschunterdrückung am Ohr sagt darüber wenig aus.",
     "Prüfe, ob du gleichzeitig mit Notebook und Telefon verbunden bleiben kannst. Wer oft zwischen beiden wechselt, sollte in der Anleitung nach Multipoint suchen und die unterstützten Gerätekombinationen nachlesen.",
     "Vergleiche die Akkulaufzeit mit eingeschalteter Geräuschunterdrückung. Bei In-Ears gehört die Laufzeit der Hörer in eine eigene Spalte. Die Angabe inklusive Ladecase umfasst mehrere Ladepausen."),
    ("Haushalt", "kueche", "Küchenmaschinen für kleine Küchen",
     "Miss die freie Höhe unter dem Hängeschrank. Eine Maschine kann im geschlossenen Zustand passen und trotzdem beim Hochklappen des Rührarms anstoßen. Prüfe auch, ob sich die Schüssel nach vorne herausnehmen lässt.",
     "Für Brotteig ist die zulässige Teigmenge aussagekräftiger als das Volumen der Schüssel. Vergleiche die Angaben für dieselbe Teigart und achte darauf, ob der Hersteller Mehlgewicht oder fertigen Teig meint.",
     "Wenn du vor allem knetest, prüfe, ob der Knethaken enthalten ist. Rechne nur Zubehör hinzu, das du tatsächlich brauchst. Kontrolliere vor dem Kauf, welche Teile in die Spülmaschine dürfen."),
    ("Sport & Freizeit", "laufen", "Laufschuhe online auswählen",
     "Beginne mit einem Paar, das dir gut passt. Notiere Modell, Weite und Größe vom Etikett. Vergleiche beide Füße in Laufsocken im Stehen mit der Größentabelle des neuen Modells. Fußlänge und Innenlänge des Schuhs sind unterschiedliche Maße.",
     "Auf befestigten Wegen ist ein flacheres Profil oft angenehm. Für lose Waldwege lohnt sich ein Blick auf die Anordnung und Tiefe der Stollen. Wähle nach dem Untergrund, auf dem du die meisten Kilometer läufst.",
     "Prüfe vor der Anprobe die Rücksendekosten und teste zunächst drinnen auf sauberem Boden. Achte beim Abrollen auf Platz vor den Zehen und darauf, ob die Ferse bei jedem Schritt hochrutscht."),
    ("Werkzeug", "werkzeug", "Akkuschrauber als Solo-Gerät oder Set",
     "Lege die genaue Modellnummer deines vorhandenen Akkus neben die Kompatibilitätsliste des Geräts. Gleiche Spannung allein reicht nicht aus. Auch innerhalb einer Marke können unterschiedliche Akkusysteme existieren.",
     "Für den ersten Kauf gehören ein passender Akku und ein Ladegerät in die Rechnung. Bei zwei Sets prüfst du zusätzlich, wie viele Akkus enthalten sind und welche Kapazität jeder einzelne hat.",
     "Lege für beide Varianten denselben einsatzbereiten Lieferumfang fest. Addiere beim Solo-Gerät fehlende Teile zum Gerätepreis. Trage anschließend beide Summen und die jeweiligen Versandkosten unten getrennt ein.")
)


def add_guides(page):
    cards = []
    for category, anchor, title, intro, detail, tip in GUIDES_DE:
        page = page.replace(f"<h3>{category}</h3></article>",
                            f'<h3>{category}</h3><a class="read-guide" lang="de" href="#{anchor}">{title} →</a></article>', 1)
        cards.append(f'<article id="{anchor}"><h3>{title}</h3><p>{intro}</p><p>{detail}</p>'
                     f'<p>{tip}</p><a href="#ac-app">Gesamtpreis berechnen ↓</a></article>')
    guides = """<section lang="de" dir="ltr" id="ratgeber"><h2>Kaufberatung für Deutschland</h2>
<p>Vergleiche zuerst Modellnummer, Zustand und Lieferumfang. Welche Unterschiede den Preis verändern können, zeigen diese vier Einkaufsratgeber.</p>
<div class="guide-cards">""" + "".join(cards) + """</div>
<h2>So vergleichst du die Kosten</h2>
<p>Gib im Rechner den Warenpreis einschließlich notwendiger Extras und die Versandkosten für deine Lieferadresse ein. Bei kostenlosem Versand trägst du 0 ein. Der Rechner addiert beide Beträge pro Warenkorb und zeigt die Differenz. Bei einem Gleichstand lohnt sich ein Blick auf Lieferzeit und Rücksendekosten.</p>
<p>Die Ratgeber beruhen auf Auswahlkriterien für den Einkauf. Wir haben die Geräte nicht selbst getestet. Der Rechner verwendet deine Eingaben. Automatische Händlerangebote sind in Vorbereitung.</p></section>"""
    styles = """<style>#kategorien article{position:relative}.read-guide{display:block;padding:0 1rem 1.25rem;font-size:.93rem;overflow-wrap:anywhere}
.read-guide:after{content:"";position:absolute;inset:0}.read-guide:focus-visible:after{outline:3px solid teal;outline-offset:-4px}
.guide-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,27rem),1fr));gap:1rem}
.guide-cards article{background:white;border:1px solid #d8e3db;border-radius:18px;padding:clamp(16px,3vw,32px);scroll-margin:1rem}
.guide-cards article:target{border-color:#187659}.guide-cards h3{margin:0;padding:0;font-size:1.25rem}
#ratgeber{margin:2rem 0;line-height:1.65;overflow-wrap:anywhere}#ratgeber>p{max-width:76ch}
#ratgeber a,.read-guide{color:#126044;font-weight:650;text-underline-offset:3px}</style>"""
    return (page.replace("</head>", styles + "</head>", 1)
            .replace('<section class="films"', guides + '<section class="films"', 1)
            .replace("Einkaufswelten entdecken.", "Welcher Kauf lohnt sich?")
            .replace("Von Kopfhörern bis Werkstattbedarf. Entdecke die Kategorien für unseren Preisvergleich in Deutschland.",
                     "Lies vier Kaufhilfen und vergleiche zwei Warenkörbe inklusive Versand.")
            .replace("Vergleiche zwei Endpreise mit Versand in Deutschland. Gib die Beträge selbst ein.",
                     "Vier Kaufhilfen und ein Rechner für den Gesamtpreis mit Versand."))


def international_catalog_link():
    if affiliate_pilot_enabled():
        return '<p><a href="/international">Weitere internationale Angebote und Produktvorschauen ansehen</a></p>'
    count=len(international_offers())
    if not count: return '<p><a href="/international">Internationale Angebote in Originalwährung ansehen</a></p>'
    return '<a href="/international" class="hero-cta" style="display:inline-block;margin:16px 0">Internationale Angebote · '+str(count)+' Produkte in Originalwährung →</a>'

# Reusable, bounded first-party editorial artwork. Never attach an
# illustration to a merchant offer or put a synthetic product in the feed.
PREVIEW_CAMPAIGN_CSS = """<style>
.ac-campaign{margin:22px 0 26px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.24fr);gap:28px;align-items:center;background:linear-gradient(125deg,#101e35,#1d3c58);color:#fff;border-radius:22px;padding:clamp(20px,3.5vw,42px);box-shadow:0 12px 30px #152b4116}
.ac-campaign-copy{min-width:0}.ac-campaign-kicker{font-size:.75rem;letter-spacing:.14em;font-weight:800;color:#ffbe8d;margin:0 0 10px}
.ac-campaign-title{font-size:clamp(2rem,4vw,3.65rem);line-height:1.06;letter-spacing:-.045em;margin:0 0 12px;color:white}.ac-campaign-copy>p:not(.ac-campaign-kicker):not(.ac-campaign-title){line-height:1.5;color:#e0e9f5;font-size:1rem;margin:10px 0}
.ac-campaign-actions{display:flex;flex-wrap:wrap;gap:9px;margin:18px 0 9px}.ac-campaign-actions a,.ac-shop-quick a{white-space:normal;display:inline-flex;align-items:center;justify-content:center;padding:10px 15px;border-radius:10px;text-decoration:none;font-weight:750}
.ac-campaign-actions .primary{background:#ff761c;color:#102137}.ac-campaign-actions .secondary{border:1px solid #9eb7cb;color:white;background:#ffffff0b}.ac-campaign-actions a:hover{filter:brightness(1.08)}.ac-campaign-actions a:focus-visible,.ac-motif:focus-visible,.ac-world:focus-visible{outline:3px solid #ffba84;outline-offset:3px}
.ac-motifs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;align-items:start}.ac-motif{display:flex;flex-direction:column;min-width:0;overflow:hidden;border-radius:13px;text-decoration:none;color:#14263d;background:#f9fafb;box-shadow:0 6px 18px #0b172b28}
.ac-motif-art{display:block;width:100%;aspect-ratio:1/1;overflow:hidden;padding:0!important}.ac-motif img{display:block;width:100%;height:100%;object-fit:cover;object-position:center 65%;background:#e9eef4}
.ac-motif.gifts img{object-position:center 48%;transform:scale(1.72);transform-origin:center 49%}.ac-motif span{font-size:.9rem;font-weight:750;padding:11px 9px 3px;line-height:1.2;overflow-wrap:anywhere}.ac-motif small{padding:0 9px 11px;color:#536778;font-size:.69rem;line-height:1.2}
.ac-campaign-disclaimer{font-size:.75rem!important;color:#d4e0ee!important;margin-top:14px!important}
.ac-campaign-compact{padding:clamp(18px,2.8vw,32px);grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:20px}.ac-campaign-compact .ac-campaign-title{font-size:clamp(1.8rem,3vw,2.8rem)}
.ac-world{display:flex;gap:10px;align-items:center;width:max-content;max-width:100%;margin-top:14px;color:#e7eef8;text-decoration:none;font-size:.78rem;line-height:1.3}.ac-world img{width:min(110px,34vw);height:auto;max-width:198px;border-radius:7px;border:1px solid #aac0d044;object-fit:contain}.ac-world span{max-width:20ch}
.ac-shop-quick{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 15px}.ac-shop-quick a{border:1px solid #d6e0eb;background:#fff;color:#20384f;padding:8px 12px;font-size:.83rem}
@media(max-width:760px){.ac-campaign,.ac-campaign-compact{grid-template-columns:1fr;gap:16px;padding:20px;border-radius:17px;margin:14px 0 20px}.ac-campaign-title{font-size:2rem}.ac-motifs{gap:7px}.ac-motif{border-radius:9px}.ac-motif span{font-size:.76rem;padding:8px 6px 2px}.ac-motif small{font-size:.65rem;padding:0 6px 8px}.ac-campaign-actions{margin-top:14px}.ac-campaign-actions a{flex:1 1 auto}.ac-campaign-copy>p:not(.ac-campaign-kicker):not(.ac-campaign-title){font-size:.9rem}}
@media(prefers-reduced-motion:no-preference){.ac-motif{transition:box-shadow .16s ease}.ac-motif:hover{box-shadow:0 7px 22px #0005}}
</style>"""

def preview_campaign(total=None, compact=False):
    from html import escape
    motifs=(("audio","Audio & Sound","Kopfhörer als illustratives Motiv",""),("uhren","Smartwatches","Smartwatch-Symbolbild",""),("geschenke","Lifestyle & Geschenke","Geschenk- und Lifestyle-Symbolbild","gifts"))
    cards=[]
    for slug,title,alt,cls in motifs:
        cards.append('<a class="ac-motif '+cls+'" href="/'+slug+'"><span class="ac-motif-art"><img width="941" height="1672" loading="lazy" decoding="async" src="/ratgeber/'+slug+'.jpg" alt="'+escape(alt,quote=True)+'"></span><span>'+escape(title)+' →</span><small>Symbolbild · Ratgeber</small></a>')
    count=(str(total)+' Händlerangebote · ' if isinstance(total,int) and total>0 else '')
    pilot=affiliate_pilot_enabled()
    primary=('<a class="primary" href="/produkte?buy=1">Jetzt kaufen →</a>' if pilot else '<a class="primary" href="/produkte">Alle Produkte entdecken →</a>')
    disclosure=('Illustrative Produktmotive. Ausgewählte Partnerangebote mit Kauf beim Händler; andere Produkte bleiben Vorschau.' if pilot else 'Illustrative Produktmotive zur Inspiration. Produktvorschau ohne Verkauf oder Kaufvermittlung.')
    return ('<section class="ac-campaign'+(' ac-campaign-compact' if compact else '')+'" aria-label="Einkaufsinspiration">'
            '<div class="ac-campaign-copy"><p class="ac-campaign-kicker">AC GLOBALSHOP · ENTDECKEN &amp; VERGLEICHEN</p>'
            '<'+('h2' if compact else 'h1')+' class="ac-campaign-title">Deine nächste<br>Entdeckung.</'+('h2' if compact else 'h1')+'>'
            '<p>Technik, Lifestyle und mehr. '+count+'Entdecke echte Händlerdaten und vergleiche Produkte in ihrer Originalwährung.</p>'
            '<div class="ac-campaign-actions">'+primary+
            '<a class="secondary" href="/produkte?market=DE&amp;currency=EUR">Deutschland · €</a></div>'
            '<a class="ac-world" href="/produkte"><img src="/ratgeber/einkaufswelt.png" width="198" height="112" loading="lazy" decoding="async" alt="Illustratives Technik-und-Haushalt-Motiv"><span>Mehr Einkaufswelten entdecken →</span></a>'
            '<p class="ac-campaign-disclaimer">'+disclosure+'</p></div>'
            '<div class="ac-motifs">'+''.join(cards)+'</div></section>')

# Categories are computed from the actual eligible offer title, never inferred counts.
# Rules are ordered so accessories with "Rennrad" etc. do not become bicycles.
SPORT_GROUP_RULES=(
    ("sport-bags","Taschen & Transport",r"tasche|rucksack|pannier|saddlebag|handlebar bag|bike bag|gepäckträger|transportkorb"),
    ("sport-protection","Helme, Brillen & Zubehör",r"helm|brille|goggle|protektor|visor|helmet|schutzpolster|kurzsichtige fassungen"),
    ("sport-clothing","Sportbekleidung & Handschuhe",r"handschuh|trikot|fahrradjack|radjack|radlerhose|radhose|radweste|socken|baselayer|jersey|cycling gloves|armwärmer|beinwärmer|schuhüber|radschuh|cycling clothing"),
    ("sport-tools","Pumpen, Werkzeug & Pflege",r"pumpe|pump|werkzeug|tools? kit|reparatur|ratsche|flickzeug|fahrradreiniger|kettenöl|reifendicht"),
    ("sport-tech","Licht, Navigation & Zubehör",r"fahrradlicht|rücklicht|frontlicht|beleuchtung|fahrradcomputer|radcomputer|tachometer|tacho|gps|kamera|headlight|taillight|computer mount"),
    ("sport-parts","Fahrradteile & Zubehör",r"pedal|bremse|brems|schaltwerk|schalthebel|kettenblatt|kurbel|sattel|lenker|vorbau|gabel|rahmen|reifen|schlauch|ventil|flaschenhalter|flasche|klingel|schloss|ständer|halter|griff|nabe|speiche|felge|kassette|kette|schutzblech|bicycle parts|bike lock|bike mount"),
    ("sport-bikes","Fahrräder & Laufräder",r"kinderfahrrad|kinderrad|kinderlaufrad|laufrad.{0,30}kinder|faltrad|mountainbike|gravelbike|rennrad|trekkingrad|e-bike|folding bike|balance bike"),
)
SPORT_GROUP_LABELS={key:label for key,label,_ in SPORT_GROUP_RULES}
SPORT_GROUP_LABELS["sport-other"]="Weitere Sportartikel"
GROUP_LABELS={key:label.split(" / ")[0] for key,label in CATEGORY_NAMES.items()}
GROUP_LABELS.update(SPORT_GROUP_LABELS)

def catalog_group(o):
    key=semantic_card_category(o.get("title",""),o.get("category","other"))
    if key!="sports": return key if key in CATEGORY_NAMES else "other"
    title=o.get("title","").casefold()
    for group,_,pattern in SPORT_GROUP_RULES:
        if re.search(pattern,title): return group
    return "sport-other"

def unique_catalog_offers(offers):
    # Public offer identity is exactly the same stable path used by listing/detail.
    rows={}
    for o in offers:
        rows.setdefault(product_path(o),o)
    return list(rows.values())

def eligible_catalog_offers(offers):
    return unique_catalog_offers(o for o in offers if affiliate_purchase_allowed(o))

# Original authorized AI collage: Canva AaKpbo6GevJenMBtFJ4mZA / MAHeq6nmpQA.
# Every fixed crop is an illustration, never a supplier product image.
CATEGORY_PHOTO_ASSET = "sport-category-illustrations.webp"
CATEGORY_PHOTO_CROPS = {
    "sport-clothing": ("0% 0%", "Sportbekleidung und Handschuhe"),
    "sport-other": ("33.333333% 0%", "Trinkflasche, Sporthandtuch und Zubehör"),
    "sport-bags": ("66.666667% 0%", "Lenker- und Satteltaschen am Fahrrad"),
    "sport-parts": ("100% 0%", "Kassette, Kette und Pedale"),
    "sport-protection": ("0% 100%", "Fahrradhelm und Sportbrille"),
    "sport-bikes": ("33.333333% 100%", "Fahrrad vor einer Küstenlandschaft"),
    "sport-tools": ("66.666667% 100%", "Luftpumpe und Fahrradwerkzeug"),
    "sport-tech": ("100% 100%", "Fahrradlampe und Fahrradcomputer"),
}
CATEGORY_PHOTO_NOTICE = '<p class="category-photo-notice">KI-Illustrationen · keine konkreten Produktabbildungen</p>'

# Neutral icons remain for unillustrated categories and preview mode.
_DEPARTMENT_ICONS={
    "sport-bags":'<path d="M6 8h12l2 13H4L6 8zM9 8V6a3 3 0 0 1 6 0v2"/>',
    "sport-protection":'<path d="M3 13a9 9 0 0 1 18 0v4H10l-3-3H3zM13 17v4"/>',
    "sport-clothing":'<path d="m8 4-5 3 3 5 3-1v9h6v-9l3 1 3-5-5-3a4 4 0 0 1-8 0z"/>',
    "sport-tools":'<path d="m15 3 2 4-3 3-4-2-6 6a3 3 0 0 0 4 4l6-6 4 1 3-3-2-4"/>',
    "sport-tech":'<rect x="7" y="4" width="10" height="15" rx="3"/><path d="M10 8h4M10 12h4M8 21h8"/>',
    "sport-parts":'<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2"/>',
    "sport-bikes":'<circle cx="6" cy="17" r="4"/><circle cx="18" cy="17" r="4"/><path d="m6 17 5-9 6 9H6l5-9h4l3 9M10 6h3"/>',
    "sport-other":'<path d="M4 12h16M12 4v16"/><circle cx="12" cy="12" r="9"/>',
}
def eligible_department_counts(offers):
    groups={}
    for o in eligible_catalog_offers(offers):
        key=catalog_group(o)
        groups[key]=groups.get(key,0)+1
    return groups

def department_group_href(key):
    from urllib.parse import urlencode
    return "/produkte?"+urlencode({"buy":"1","group":key})

def pilot_department_nav(groups):
    from html import escape
    return '<a href="/produkte?buy=1">Alle Produkte</a>'+''.join(
        '<a href="'+escape(department_group_href(key),quote=True)+'">'+escape(GROUP_LABELS[key])+'</a>'
        for key,count in sorted(groups.items(),key=lambda pair:(-pair[1],pair[0])))

def department_cards(offers,pilot=False,groups=None):
    from html import escape
    if groups is None:
        groups=eligible_department_counts(offers) if pilot else {}
        if not pilot:
            for o in offers:
                key=o.get("category","other")
                groups[key]=groups.get(key,0)+1
    cards=[]
    for key,count in sorted(groups.items(),key=lambda pair:(-pair[1],pair[0])):
        label=GROUP_LABELS.get(key,key)
        icon=_DEPARTMENT_ICONS.get(key,'<path d="M4 5h6v6H4zM14 5h6v6h-6zM4 15h6v6H4zM14 15h6v6h-6z"/>')
        attrs=('href="'+escape(department_group_href(key),quote=True)+'" data-group="'+escape(key,quote=True)+'"' if pilot else 'href="#produkte" data-department="'+escape(key,quote=True)+'"')
        crop=CATEGORY_PHOTO_CROPS.get(key) if pilot else None
        if crop and Path(__file__).with_name("ratgeber").joinpath(CATEGORY_PHOTO_ASSET).is_file():
            position,description=crop
            illustration='<span class="department-photo" role="img" aria-label="KI-Illustration: '+escape(description,quote=True)+'" style="background-position:'+position+'"></span>'
        else:
            illustration='<span class="department-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'+icon+'</svg></span>'
        cards.append('<a class="department-card" '+attrs+'>'+illustration+'<span class="department-name">'+escape(label)+'</span><small>'+str(count)+(' Angebote' if pilot else ' Produkte')+'</small></a>')
    return cards

# A merchant/feed market is not evidence of delivery. Keep existing pilot
# rules and country scope; never infer a destination from market or currency.
_CATALOG_COUNTRY_LABELS = {
    "DE":"Deutschland / Germany","AT":"Österreich / Austria","FR":"Frankreich / France",
    "GB":"Vereinigtes Königreich / United Kingdom","US":"USA / United States",
    "CA":"Kanada / Canada","AU":"Australien / Australia","CH":"Schweiz / Switzerland",
    "ES":"Spanien / Spain","IT":"Italien / Italy","NL":"Niederlande / Netherlands",
    "BE":"Belgien / Belgium","PL":"Polen / Poland","PT":"Portugal","IE":"Irland / Ireland",
    "DK":"Dänemark / Denmark","SE":"Schweden / Sweden","NO":"Norwegen / Norway",
    "FI":"Finnland / Finland","CZ":"Tschechien / Czechia","GR":"Griechenland / Greece",
    "BR":"Brasilien / Brazil","MX":"Mexiko / Mexico","IN":"Indien / India","CN":"China",
    "JP":"Japan","AE":"VAE / UAE","SA":"Saudi-Arabien / Saudi Arabia","ZA":"Südafrika / South Africa",
    "NZ":"Neuseeland / New Zealand","MA":"Marokko / Morocco","TR":"Türkei / Türkiye",
    "HK":"Hongkong / Hong Kong","SG":"Singapur / Singapore","TH":"Thailand",
    "TW":"Taiwan","LU":"Luxemburg / Luxembourg","HU":"Ungarn / Hungary",
    "RO":"Rumänien / Romania","SK":"Slowakei / Slovakia","SI":"Slowenien / Slovenia",
    "HR":"Kroatien / Croatia","CY":"Zypern / Cyprus","EE":"Estland / Estonia",
    "LT":"Litauen / Lithuania","LV":"Lettland / Latvia","MT":"Malta","IL":"Israel",
}
def catalog_country_label(code):
    name=_CATALOG_COUNTRY_LABELS.get(code)
    return code+" · "+name if name else code

def verified_delivery_country(o):
    # Source-approved member row only. Published general policy estimates,
    # market/currency and unscoped shipping amounts are deliberately excluded.
    destination=shipping_destination(o)
    return destination if o.get("_member") is True and destination and scoped_shipping_cents(o) is not None else None

_MARKET_FILTER_KEYS=("market","delivery","currency","all_markets","all_offers","all_currencies","verified","unconfirmed","market_card","delivery_card","notice","delivery_empty","empty")
MARKET_FILTER_COPY={'de': ['Händlermarkt / Merchant market', 'Belegtes Lieferziel / Verified delivery destination', 'Originalwährung / Currency', 'Alle Märkte / All markets', 'Alle Angebote / All offers', 'Alle Währungen', 'Händlerdaten / merchant data', 'nicht bestätigt / unconfirmed', 'Händlermarkt / Market', 'Lieferziel / Delivery', 'Ein Lieferziel-Filter zeigt nur Angebote mit ausdrücklich zugeordnetem Lieferland in den Händlerdaten; allgemeine Versandtarife oder Länder des Feeds gelten nicht als Liefernachweis. Versand, Einfuhrabgaben und Verfügbarkeit beim Händler prüfen. Original merchant currency; no conversion or cross-currency price comparison. Delivery filter uses only offer-specific destination evidence, not seller market or general shipping estimates. Confirm delivery and availability with the merchant.', 'Keine passenden Angebote mit belegtem Lieferziel {country} in dieser Auswahl. Das ist kein Nachweis, dass Händler nicht dorthin liefern. No matching offer has verified delivery data for this destination; confirm directly with the merchant or change the filter.', 'Keine passenden aktuellen Angebote. Bitte ändern Sie Ihre Suche. / No matching current offers.'], 'en': ['Merchant market', 'Verified delivery destination', 'Original currency', 'All markets', 'All offers', 'All currencies', 'merchant data', 'unconfirmed', 'Merchant market', 'Delivery destination', 'The merchant market is not the delivery destination. The delivery filter uses only offer-specific evidence, not general shipping estimates. Prices remain in the original currency. Confirm shipping, duties and availability with the merchant.', 'No matching offer has verified delivery data for {country}. This does not establish that merchants cannot deliver there; check with the merchant or change the filter.', 'No matching current offers. Change the search.'], 'fr': ['Marché du marchand', 'Destination de livraison vérifiée', 'Devise d’origine', 'Tous les marchés', 'Toutes les offres', 'Toutes les devises', 'données du marchand', 'non confirmée', 'Marché du marchand', 'Destination de livraison', 'Le marché du marchand n’est pas la destination de livraison. Le filtre utilise uniquement les données propres à l’offre, pas les tarifs d’expédition généraux. Les prix restent dans la devise d’origine. Vérifiez livraison, droits et disponibilité auprès du marchand.', 'Aucune offre correspondante ne dispose de données de livraison vérifiées pour {country}. Cela ne signifie pas que le marchand ne livre pas dans ce pays ; vérifiez auprès de lui ou modifiez le filtre.', 'Aucune offre actuelle correspondante. Modifiez la recherche.'], 'es': ['Mercado del comercio', 'Destino de entrega verificado', 'Moneda original', 'Todos los mercados', 'Todas las ofertas', 'Todas las monedas', 'datos del comercio', 'sin confirmar', 'Mercado del comercio', 'Destino de entrega', 'El mercado del comercio no es el destino de entrega. El filtro utiliza únicamente datos específicos de la oferta, no tarifas generales de envío. Los precios se mantienen en la moneda original. Confirma envío, aranceles y disponibilidad con el comercio.', 'No hay ofertas coincidentes con datos de entrega verificados para {country}. Esto no demuestra que no puedan enviar allí; consulta al comercio o cambia el filtro.', 'No hay ofertas actuales que coincidan. Cambia la búsqueda.'], 'it': ['Mercato del negozio', 'Destinazione di consegna verificata', 'Valuta originale', 'Tutti i mercati', 'Tutte le offerte', 'Tutte le valute', 'dati del negozio', 'non confermata', 'Mercato del negozio', 'Destinazione di consegna', 'Il mercato del negozio non è la destinazione di consegna. Il filtro usa solo dati specifici dell’offerta, non tariffe generali di spedizione. I prezzi restano nella valuta originale. Verifica spedizione, dazi e disponibilità presso il negozio.', 'Nessuna offerta corrispondente ha dati di consegna verificati per {country}. Ciò non significa che i negozi non possano consegnarvi; verifica presso il negozio o cambia il filtro.', 'Nessuna offerta attuale corrispondente. Modifica la ricerca.'], 'nl': ['Winkelmarkt', 'Geverifieerde bezorgbestemming', 'Oorspronkelijke valuta', 'Alle markten', 'Alle aanbiedingen', 'Alle valuta’s', 'winkelgegevens', 'niet bevestigd', 'Winkelmarkt', 'Bezorgbestemming', 'De winkelmarkt is niet de bezorgbestemming. Het filter gebruikt alleen gegevens voor de specifieke aanbieding, geen algemene verzendtarieven. Prijzen blijven in de oorspronkelijke valuta. Controleer bezorging, invoerrechten en beschikbaarheid bij de winkel.', 'Geen passende aanbieding met geverifieerde bezorggegevens voor {country}. Dit bewijst niet dat winkels daar niet leveren; controleer het bij de winkel of wijzig het filter.', 'Geen passende actuele aanbiedingen. Wijzig de zoekopdracht.'], 'pl': ['Rynek sprzedawcy', 'Potwierdzony kraj dostawy', 'Waluta oryginalna', 'Wszystkie rynki', 'Wszystkie oferty', 'Wszystkie waluty', 'dane sprzedawcy', 'niepotwierdzony', 'Rynek sprzedawcy', 'Kraj dostawy', 'Rynek sprzedawcy nie jest krajem dostawy. Filtr uwzględnia tylko informacje dotyczące konkretnej oferty, nie ogólne stawki wysyłki. Ceny pozostają w oryginalnej walucie. Sprawdź dostawę, cło i dostępność u sprzedawcy.', 'Brak pasujących ofert z potwierdzonymi danymi dostawy do {country}. Nie oznacza to, że sprzedawcy tam nie dostarczają; sprawdź u sprzedawcy lub zmień filtr.', 'Brak pasujących aktualnych ofert. Zmień wyszukiwanie.'], 'pt': ['Mercado do comerciante', 'Destino de entrega verificado', 'Moeda original', 'Todos os mercados', 'Todas as ofertas', 'Todas as moedas', 'dados do comerciante', 'não confirmado', 'Mercado do comerciante', 'Destino de entrega', 'O mercado do comerciante não é o destino de entrega. O filtro usa apenas dados específicos da oferta, não tarifas gerais de envio. Os preços mantêm a moeda original. Confirme envio, direitos aduaneiros e disponibilidade com o comerciante.', 'Não há ofertas correspondentes com dados de entrega verificados para {country}. Isto não significa que os comerciantes não entreguem nesse país; confirme com o comerciante ou altere o filtro.', 'Não há ofertas atuais correspondentes. Altere a pesquisa.'], 'ar': ['سوق التاجر', 'وجهة التوصيل الموثَّقة', 'العملة الأصلية', 'كل الأسواق', 'كل العروض', 'كل العملات', 'بيانات التاجر', 'غير مؤكدة', 'سوق التاجر', 'وجهة التوصيل', 'سوق التاجر لا يحدد وجهة التوصيل. يعرض مرشح التوصيل فقط الأدلة الخاصة بالعرض، وليس تعريفات الشحن العامة. تبقى الأسعار بعملتها الأصلية. أكّد الشحن والرسوم الجمركية والتوفر مع التاجر.', 'لا توجد عروض مطابقة تتضمن بيانات توصيل موثَّقة إلى {country}. لا يعني ذلك أن التجار لا يوصلون إليها؛ تحقق من التاجر أو غيّر المرشح.', 'لا توجد عروض حالية مطابقة. غيّر البحث.'], 'hi': ['विक्रेता का बाज़ार', 'सत्यापित डिलीवरी गंतव्य', 'मूल मुद्रा', 'सभी बाज़ार', 'सभी ऑफ़र', 'सभी मुद्राएँ', 'विक्रेता डेटा', 'अपुष्ट', 'विक्रेता का बाज़ार', 'डिलीवरी गंतव्य', 'विक्रेता का बाज़ार डिलीवरी गंतव्य नहीं है। फ़िल्टर केवल विशिष्ट ऑफ़र के डिलीवरी प्रमाण का उपयोग करता है, सामान्य शिपिंग अनुमान का नहीं। कीमतें मूल मुद्रा में रहती हैं। शिपिंग, शुल्क और उपलब्धता विक्रेता से जाँचें।', '{country} के लिए सत्यापित डिलीवरी डेटा वाला कोई मेल खाता ऑफ़र नहीं है। इसका मतलब यह नहीं है कि विक्रेता वहाँ डिलीवरी नहीं करते; विक्रेता से जाँचें या फ़िल्टर बदलें।', 'कोई मेल खाता वर्तमान ऑफ़र नहीं है। खोज बदलें।']}
MARKET_FILTER_I18N={key:dict(zip(_MARKET_FILTER_KEYS,value,strict=True)) for key,value in MARKET_FILTER_COPY.items()}

def catalog_language(params):
    values=params.get("lang",["de"])
    lang=str(values[0]).lower() if values else "de"
    return lang if lang in europe.LANGS else "de"

# Language is solely a display / ordering preference, not a delivery assertion.
_LANGUAGE_MARKETS = {
    "de": ("DE","AT","CH","LI","LU"),
    "en": ("GB","US","CA","AU","NZ","IE","SG","ZA"),
    "fr": ("FR","BE","CH","CA","LU","MA","TN","DZ","SN","CI"),
    "es": ("ES","MX","AR","CO","CL","PE","EC","UY","PY","BO","CR","PA","GT","SV","HN","NI","DO","VE","CU"),
    "it": ("IT","CH","SM"),
    "nl": ("NL","BE","SR"),
    "pl": ("PL",),
    "pt": ("PT","BR","AO","MZ","CV","GW","ST","TL"),
    "ar": ("MA","DZ","TN","EG","AE","SA","QA","KW","OM","BH","JO","LB","IQ","PS","LY","SD","YE","MR"),
    "hi": ("IN",),
}
# ISO names for regional suggestions that are not already in the source dictionary.
_COUNTRY_EXTRA = {
    "LI":"Liechtenstein","TN":"Tunesien / Tunisia","DZ":"Algerien / Algeria","SN":"Senegal","CI":"Côte d’Ivoire","AR":"Argentinien / Argentina","CO":"Kolumbien / Colombia","CL":"Chile","PE":"Peru","EC":"Ecuador","UY":"Uruguay","PY":"Paraguay","BO":"Bolivien / Bolivia","CR":"Costa Rica","PA":"Panama","GT":"Guatemala","SV":"El Salvador","HN":"Honduras","NI":"Nicaragua","DO":"Dominikanische Republik / Dominican Republic","VE":"Venezuela","CU":"Kuba / Cuba","SM":"San Marino","SR":"Suriname","AO":"Angola","MZ":"Mosambik / Mozambique","CV":"Cabo Verde","GW":"Guinea-Bissau","ST":"São Tomé und Príncipe","TL":"Timor-Leste","EG":"Ägypten / Egypt","QA":"Katar / Qatar","KW":"Kuwait","OM":"Oman","BH":"Bahrain","JO":"Jordanien / Jordan","LB":"Libanon / Lebanon","IQ":"Irak / Iraq","PS":"Palästina / Palestine","LY":"Libyen / Libya","SD":"Sudan","YE":"Jemen / Yemen","MR":"Mauretanien / Mauritania",
}
_LOCAL_COUNTRY_NAMES = {
    "de":{"DE":"Deutschland","AT":"Österreich","CH":"Schweiz","LI":"Liechtenstein","LU":"Luxemburg"},
    "en":{"GB":"United Kingdom","US":"United States","CA":"Canada","AU":"Australia","NZ":"New Zealand","IE":"Ireland","SG":"Singapore","ZA":"South Africa"},
    "fr":{"FR":"France","BE":"Belgique","CH":"Suisse","CA":"Canada","LU":"Luxembourg","MA":"Maroc","TN":"Tunisie","DZ":"Algérie","SN":"Sénégal","CI":"Côte d’Ivoire"},
    "es":{"ES":"España","MX":"México","AR":"Argentina","CO":"Colombia","CL":"Chile","PE":"Perú","EC":"Ecuador","UY":"Uruguay","PY":"Paraguay","BO":"Bolivia","CR":"Costa Rica","PA":"Panamá","GT":"Guatemala","SV":"El Salvador","HN":"Honduras","NI":"Nicaragua","DO":"República Dominicana","VE":"Venezuela","CU":"Cuba","CH":"Suiza","US":"Estados Unidos"},
    "it":{"IT":"Italia","CH":"Svizzera","SM":"San Marino"},
    "nl":{"NL":"Nederland","BE":"België","SR":"Suriname"},
    "pl":{"PL":"Polska"},
    "pt":{"PT":"Portugal","BR":"Brasil","AO":"Angola","MZ":"Moçambique","CV":"Cabo Verde","GW":"Guiné-Bissau","ST":"São Tomé e Príncipe","TL":"Timor-Leste"},
    "ar":{"MA":"المغرب","DZ":"الجزائر","TN":"تونس","EG":"مصر","AE":"الإمارات","SA":"السعودية","QA":"قطر","KW":"الكويت","OM":"عُمان","BH":"البحرين","JO":"الأردن","LB":"لبنان","IQ":"العراق","PS":"فلسطين","LY":"ليبيا","SD":"السودان","YE":"اليمن","MR":"موريتانيا"},
    "hi":{"IN":"भारत"},
}

def language_market_rank(code,lang):
    ordered=_LANGUAGE_MARKETS.get(lang,())
    return ordered.index(code) if code in ordered else len(ordered)

def language_market_options(codes,lang):
    return sorted(codes,key=lambda code:(language_market_rank(code,lang),code))

def country_ui_label(code,lang):
    if lang=="de": return catalog_country_label(code) if code in _CATALOG_COUNTRY_LABELS else code+" · "+_COUNTRY_EXTRA[code] if code in _COUNTRY_EXTRA else code
    label=_LOCAL_COUNTRY_NAMES.get(lang,{}).get(code)
    if label: return code+" · "+label
    if code in ("DE","AT"):return code+" · "+europe.SHIP_CARD_I18N[lang][code]
    # Show actual source-market ISO code, never substitute a guessed delivery location.
    return code

CATALOG_PAGE_KEYS=("global_title","global_heading","full_title","full_heading","partner_heading","total","results","eur_home","home","pilot_disclosure","commercial_disclosure","preview_disclosure","buy_only","all_catalog","eligible_count","preview_explanation","show_eligible","partner_only","partner_payment","group_count","all_categories","pending","pending_partner","pending_availability","grid_aria","preview_badge","ad_badge","purchase","preview_cta","details","pagination","previous","next","footer","legal","imprint","privacy","page")
CATALOG_PAGE_COPY={'de': ['Internationale Angebote in Originalwährung', 'Internationale Angebote / Global offers', 'Alle Produkte', 'Alle Produkte / All products', 'Kaufbare Partnerangebote', 'Produkte in Originalwährungen', '{n} Treffer · Seite {page} von {pages}', 'EUR-Katalog', 'Startseite', 'Werbung · Ausgewählte Angebote sind beim jeweiligen Händler kaufbar. AC GlobalShop kann bei einem qualifizierten Kauf eine Provision erhalten; andere Angebote bleiben Vorschau.', 'Werbung · Kauf und Versand beim jeweiligen Händler.', 'Unverbindliche Konzeptvorschau · kein Verkauf über AC GlobalShop.', 'Nur kaufbare Partnerangebote', 'Gesamtkatalog inkl. Vorschau', '{n} Angebote mit Kaufvermittlung', 'von {n} Treffern. Die übrigen Angebote sind reine Produktvorschau.', 'Nur kaufbare Treffer anzeigen', 'Nur Angebote mit freigeschalteter Kaufvermittlung.', 'Kauf und Zahlung beim Händler; Datenschutz- und Cookie-Einstellungen jederzeit änderbar.', '{n} Treffer', 'Alle Kategorien ansehen', 'Aktuelle Händlerangebote werden synchronisiert. Die Seite aktualisiert sich automatisch.', 'Partnerangebote werden geprüft', 'Verfügbarkeit wird aktualisiert', 'Internationale Produkte', 'Produktvorschau · kein Kauflink verfügbar', 'Werbung · Kauf beim Händler', 'Jetzt kaufen', 'Vorschau ansehen', 'Produktdetails / Details', 'Ergebnisseiten', 'Zurück', 'Weiter', 'Produkte aus Händlerdaten', 'Rechtliche Informationen', 'Impressum', 'Datenschutz', 'Seite'], 'en': ['International offers in original currency', 'International offers', 'All products', 'All products', 'Purchasable partner offers', 'products in original currencies', '{n} results · page {page} of {pages}', 'EUR catalogue', 'Home', 'Advertising · Selected offers can be purchased from the retailer. AC GlobalShop may earn a commission on qualifying purchases; other offers remain previews.', 'Advertising · Purchase and shipping are handled by the retailer.', 'Non-binding concept preview · no sales through AC GlobalShop.', 'Purchasable partner offers only', 'Full catalogue including previews', '{n} offers with purchase referral', 'out of {n} results. Other offers are previews only.', 'Show purchasable results only', 'Only offers with active purchase referral.', 'Purchase and payment are handled by the retailer; privacy and cookie settings can be changed at any time.', '{n} results', 'View all categories', 'Current retailer offers are synchronizing. This page refreshes automatically.', 'Partner offers are being verified', 'Availability is being updated', 'International products', 'Product preview · no purchase link available', 'Advertising · Purchase from retailer', 'Buy from retailer', 'View preview', 'Product details', 'Result pages', 'Previous', 'Next', 'Products from retailer data', 'Legal information', 'Legal notice (German)', 'Privacy policy (German)', 'Page'], 'fr': ['Offres internationales en devise d’origine', 'Offres internationales', 'Tous les produits', 'Tous les produits', 'Offres partenaires achetables', 'produits en devises d’origine', '{n} résultats · page {page} sur {pages}', 'Catalogue EUR', 'Accueil', 'Publicité · Certaines offres sont achetables auprès du marchand. AC GlobalShop peut recevoir une commission pour les achats éligibles ; les autres offres restent des aperçus.', 'Publicité · Achat et livraison auprès du marchand.', 'Aperçu indicatif du concept · aucune vente via AC GlobalShop.', 'Offres partenaires achetables uniquement', 'Catalogue complet avec aperçus', '{n} offres avec redirection d’achat', 'sur {n} résultats. Les autres offres sont uniquement des aperçus.', 'Afficher uniquement les offres achetables', 'Uniquement les offres avec redirection d’achat active.', 'Achat et paiement auprès du marchand ; les paramètres de confidentialité et de cookies restent modifiables.', '{n} résultats', 'Voir toutes les catégories', 'Les offres actuelles des marchands sont en cours de synchronisation. La page s’actualise automatiquement.', 'Vérification des offres partenaires', 'Mise à jour de la disponibilité', 'Produits internationaux', 'Aperçu du produit · aucun lien d’achat disponible', 'Publicité · Achat auprès du marchand', 'Acheter chez le marchand', 'Voir l’aperçu', 'Détails du produit', 'Pages de résultats', 'Précédent', 'Suivant', 'Produits issus des données marchands', 'Informations légales', 'Mentions légales (allemand)', 'Politique de confidentialité (allemand)', 'Page'], 'es': ['Ofertas internacionales en moneda original', 'Ofertas internacionales', 'Todos los productos', 'Todos los productos', 'Ofertas de socios comprables', 'productos en monedas originales', '{n} resultados · página {page} de {pages}', 'Catálogo EUR', 'Inicio', 'Publicidad · Algunas ofertas se pueden comprar en el comercio. AC GlobalShop puede recibir una comisión por compras que cumplan los requisitos; las demás son vistas previas.', 'Publicidad · Compra y envío a cargo del comercio.', 'Vista previa orientativa del concepto · sin ventas a través de AC GlobalShop.', 'Solo ofertas de socios comprables', 'Catálogo completo con vistas previas', '{n} ofertas con enlace de compra', 'de {n} resultados. Las demás ofertas son solo vistas previas.', 'Mostrar solo resultados comprables', 'Solo ofertas con enlace de compra activo.', 'Compra y pago en el comercio; la configuración de privacidad y cookies puede cambiarse en cualquier momento.', '{n} resultados', 'Ver todas las categorías', 'Las ofertas actuales se están sincronizando. Esta página se actualiza automáticamente.', 'Se están verificando las ofertas de socios', 'Se está actualizando la disponibilidad', 'Productos internacionales', 'Vista previa · sin enlace de compra disponible', 'Publicidad · Compra en el comercio', 'Comprar en el comercio', 'Ver vista previa', 'Detalles del producto', 'Páginas de resultados', 'Anterior', 'Siguiente', 'Productos de datos de comercios', 'Información legal', 'Aviso legal (alemán)', 'Política de privacidad (alemán)', 'Página'], 'it': ['Offerte internazionali in valuta originale', 'Offerte internazionali', 'Tutti i prodotti', 'Tutti i prodotti', 'Offerte partner acquistabili', 'prodotti in valute originali', '{n} risultati · pagina {page} di {pages}', 'Catalogo EUR', 'Home', 'Pubblicità · Alcune offerte sono acquistabili presso il negozio. AC GlobalShop può ricevere una commissione sugli acquisti idonei; le altre offerte restano anteprime.', 'Pubblicità · Acquisto e spedizione presso il negozio.', 'Anteprima indicativa del progetto · nessuna vendita tramite AC GlobalShop.', 'Solo offerte partner acquistabili', 'Catalogo completo con anteprime', '{n} offerte con collegamento all’acquisto', 'su {n} risultati. Le altre offerte sono solo anteprime.', 'Mostra solo risultati acquistabili', 'Solo offerte con collegamento all’acquisto attivo.', 'Acquisto e pagamento presso il negozio; le impostazioni di privacy e cookie si possono modificare in qualsiasi momento.', '{n} risultati', 'Vedi tutte le categorie', 'Le offerte attuali dei negozi sono in sincronizzazione. La pagina si aggiorna automaticamente.', 'Verifica delle offerte partner', 'Aggiornamento della disponibilità', 'Prodotti internazionali', 'Anteprima prodotto · link di acquisto non disponibile', 'Pubblicità · Acquisto presso il negozio', 'Acquista dal negozio', 'Vedi anteprima', 'Dettagli del prodotto', 'Pagine dei risultati', 'Indietro', 'Avanti', 'Prodotti da dati dei negozi', 'Informazioni legali', 'Note legali (tedesco)', 'Informativa sulla privacy (tedesco)', 'Pagina'], 'nl': ['Internationale aanbiedingen in oorspronkelijke valuta', 'Internationale aanbiedingen', 'Alle producten', 'Alle producten', 'Koopbare partneraanbiedingen', 'producten in oorspronkelijke valuta’s', '{n} resultaten · pagina {page} van {pages}', 'EUR-catalogus', 'Startpagina', 'Advertentie · Geselecteerde aanbiedingen zijn bij de winkel te koop. AC GlobalShop kan commissie ontvangen op in aanmerking komende aankopen; andere aanbiedingen blijven voorbeelden.', 'Advertentie · Aankoop en verzending via de winkel.', 'Vrijblijvende conceptvoorbeelden · geen verkoop via AC GlobalShop.', 'Alleen koopbare partneraanbiedingen', 'Volledige catalogus inclusief voorbeelden', '{n} aanbiedingen met aankoopverwijzing', 'van {n} resultaten. De overige aanbiedingen zijn alleen voorbeelden.', 'Toon alleen koopbare resultaten', 'Alleen aanbiedingen met actieve aankoopverwijzing.', 'Aankoop en betaling bij de winkel; privacy- en cookie-instellingen kunnen op elk moment worden aangepast.', '{n} resultaten', 'Bekijk alle categorieën', 'Actuele winkelaanbiedingen worden gesynchroniseerd. De pagina wordt automatisch vernieuwd.', 'Partneraanbiedingen worden gecontroleerd', 'Beschikbaarheid wordt bijgewerkt', 'Internationale producten', 'Productvoorbeeld · geen aankooplink beschikbaar', 'Advertentie · Aankoop bij de winkel', 'Koop bij de winkel', 'Bekijk voorbeeld', 'Productdetails', 'Resultaatpagina’s', 'Vorige', 'Volgende', 'Producten uit winkelgegevens', 'Juridische informatie', 'Wettelijke kennisgeving (Duits)', 'Privacybeleid (Duits)', 'Pagina'], 'pl': ['Oferty międzynarodowe w oryginalnej walucie', 'Oferty międzynarodowe', 'Wszystkie produkty', 'Wszystkie produkty', 'Oferty partnerskie z możliwością zakupu', 'produktów w oryginalnych walutach', '{n} wyników · strona {page} z {pages}', 'Katalog EUR', 'Strona główna', 'Reklama · Wybrane oferty można kupić u sprzedawcy. AC GlobalShop może otrzymać prowizję od kwalifikowanych zakupów; pozostałe oferty są podglądami.', 'Reklama · Zakup i wysyłka u sprzedawcy.', 'Niewiążący podgląd projektu · brak sprzedaży przez AC GlobalShop.', 'Tylko oferty partnerskie z możliwością zakupu', 'Pełny katalog z podglądami', '{n} ofert z przekierowaniem do zakupu', 'z {n} wyników. Pozostałe oferty to tylko podglądy.', 'Pokaż tylko wyniki z możliwością zakupu', 'Tylko oferty z aktywnym przekierowaniem do zakupu.', 'Zakup i płatność u sprzedawcy; ustawienia prywatności i plików cookie można zmienić w dowolnym momencie.', '{n} wyników', 'Zobacz wszystkie kategorie', 'Trwa synchronizacja aktualnych ofert sprzedawców. Strona odświeża się automatycznie.', 'Trwa sprawdzanie ofert partnerskich', 'Trwa aktualizacja dostępności', 'Produkty międzynarodowe', 'Podgląd produktu · brak linku do zakupu', 'Reklama · Zakup u sprzedawcy', 'Kup u sprzedawcy', 'Zobacz podgląd', 'Szczegóły produktu', 'Strony wyników', 'Wstecz', 'Dalej', 'Produkty z danych sprzedawców', 'Informacje prawne', 'Informacje o wydawcy (niemiecki)', 'Polityka prywatności (niemiecki)', 'Strona'], 'pt': ['Ofertas internacionais em moeda original', 'Ofertas internacionais', 'Todos os produtos', 'Todos os produtos', 'Ofertas de parceiros compráveis', 'produtos em moedas originais', '{n} resultados · página {page} de {pages}', 'Catálogo EUR', 'Início', 'Publicidade · Algumas ofertas podem ser compradas junto do comerciante. A AC GlobalShop pode receber comissão em compras elegíveis; as outras ofertas são pré-visualizações.', 'Publicidade · Compra e envio pelo comerciante.', 'Pré-visualização indicativa do conceito · sem vendas através da AC GlobalShop.', 'Apenas ofertas de parceiros compráveis', 'Catálogo completo com pré-visualizações', '{n} ofertas com encaminhamento de compra', 'de {n} resultados. As restantes ofertas são apenas pré-visualizações.', 'Mostrar apenas resultados compráveis', 'Apenas ofertas com encaminhamento de compra ativo.', 'Compra e pagamento junto do comerciante; as definições de privacidade e cookies podem ser alteradas a qualquer momento.', '{n} resultados', 'Ver todas as categorias', 'As ofertas atuais estão a ser sincronizadas. A página é atualizada automaticamente.', 'As ofertas de parceiros estão a ser verificadas', 'A disponibilidade está a ser atualizada', 'Produtos internacionais', 'Pré-visualização · sem ligação de compra disponível', 'Publicidade · Compra junto do comerciante', 'Comprar junto do comerciante', 'Ver pré-visualização', 'Detalhes do produto', 'Páginas de resultados', 'Anterior', 'Seguinte', 'Produtos dos dados dos comerciantes', 'Informações legais', 'Aviso legal (alemão)', 'Política de privacidade (alemão)', 'Página'], 'ar': ['العروض الدولية بعملتها الأصلية', 'العروض الدولية', 'كل المنتجات', 'كل المنتجات', 'عروض الشركاء المتاحة للشراء', 'منتجات بعملاتها الأصلية', '{n} نتيجة · صفحة {page} من {pages}', 'كتالوج اليورو', 'الرئيسية', 'إعلان · يمكن شراء عروض مختارة من التاجر مباشرة. قد تحصل AC GlobalShop على عمولة للمشتريات المؤهلة؛ بينما تبقى العروض الأخرى معاينات.', 'إعلان · يتولى التاجر الشراء والشحن.', 'معاينة غير ملزمة للمشروع · لا بيع عبر AC GlobalShop.', 'عروض الشركاء المتاحة للشراء فقط', 'الكتالوج الكامل بما فيه المعاينات', '{n} عرضاً مع إحالة للشراء', 'من {n} نتيجة. العروض الأخرى معاينات فقط.', 'عرض النتائج المتاحة للشراء فقط', 'فقط العروض التي تم تفعيل الإحالة للشراء فيها.', 'الشراء والدفع لدى التاجر؛ يمكن تغيير إعدادات الخصوصية وملفات تعريف الارتباط في أي وقت.', '{n} نتيجة', 'عرض كل الفئات', 'تجري مزامنة عروض التجار الحالية. تتحدث الصفحة تلقائياً.', 'يجري التحقق من عروض الشركاء', 'يجري تحديث التوفر', 'منتجات دولية', 'معاينة المنتج · لا رابط شراء متاح', 'إعلان · الشراء لدى التاجر', 'اشترِ من التاجر', 'عرض المعاينة', 'تفاصيل المنتج', 'صفحات النتائج', 'السابق', 'التالي', 'منتجات من بيانات التجار', 'معلومات قانونية', 'الإشعار القانوني (بالألمانية)', 'سياسة الخصوصية (بالألمانية)', 'صفحة'], 'hi': ['मूल मुद्रा में अंतरराष्ट्रीय ऑफ़र', 'अंतरराष्ट्रीय ऑफ़र', 'सभी उत्पाद', 'सभी उत्पाद', 'खरीद योग्य पार्टनर ऑफ़र', 'उत्पाद मूल मुद्राओं में', '{n} परिणाम · पृष्ठ {page} / {pages}', 'EUR कैटलॉग', 'मुखपृष्ठ', 'विज्ञापन · चुनिंदा ऑफ़र विक्रेता से खरीदे जा सकते हैं। AC GlobalShop योग्य खरीद पर कमीशन अर्जित कर सकता है; अन्य ऑफ़र पूर्वावलोकन ही हैं।', 'विज्ञापन · खरीद और शिपिंग विक्रेता द्वारा की जाती है।', 'अप्रतिबद्ध अवधारणा पूर्वावलोकन · AC GlobalShop के माध्यम से बिक्री नहीं।', 'केवल खरीद योग्य पार्टनर ऑफ़र', 'पूर्वावलोकन सहित पूरा कैटलॉग', 'खरीद रेफ़रल वाले {n} ऑफ़र', 'कुल {n} परिणामों में से। अन्य ऑफ़र केवल पूर्वावलोकन हैं।', 'केवल खरीद योग्य परिणाम दिखाएँ', 'सिर्फ़ सक्रिय खरीद रेफ़रल वाले ऑफ़र।', 'खरीद और भुगतान विक्रेता के पास; गोपनीयता और कुकी सेटिंग किसी भी समय बदली जा सकती हैं।', '{n} परिणाम', 'सभी श्रेणियाँ देखें', 'वर्तमान विक्रेता ऑफ़र सिंक हो रहे हैं। पृष्ठ अपने आप रीफ़्रेश होता है।', 'पार्टनर ऑफ़र सत्यापित हो रहे हैं', 'उपलब्धता अपडेट हो रही है', 'अंतरराष्ट्रीय उत्पाद', 'उत्पाद पूर्वावलोकन · खरीद लिंक उपलब्ध नहीं', 'विज्ञापन · विक्रेता से खरीद', 'विक्रेता से खरीदें', 'पूर्वावलोकन देखें', 'उत्पाद विवरण', 'परिणाम पृष्ठ', 'पिछला', 'अगला', 'विक्रेता डेटा से उत्पाद', 'कानूनी जानकारी', 'कानूनी सूचना (जर्मन)', 'गोपनीयता नीति (जर्मन)', 'पृष्ठ']}
CATALOG_PAGE_I18N={key:dict(zip(CATALOG_PAGE_KEYS,value,strict=True)) for key,value in CATALOG_PAGE_COPY.items()}

def catalog_source_price(cents, currency, lang):
    # Format the source integer minor units; never generate EUR then replace
    # it, infer a currency from the language/market, or convert money.
    if type(cents) is not int or cents<0 or not isinstance(currency,str) or not re.fullmatch(r"[A-Z]{3}",currency):
        raise ValueError("invalid source monetary amount")
    decimal="." if lang in ("en","hi") else ("٫" if lang=="ar" else ",")
    return str(cents//100)+decimal+f"{cents%100:02d} "+currency

def international_catalog_page(params,pending=False,full=False):
    from html import escape
    from urllib.parse import urlencode
    def param(key,default=""):
        values=params.get(key,[default])
        return str(values[0])[:160] if values else default
    lang=catalog_language(params)
    direction="rtl" if lang=="ar" else "ltr"
    copy=MARKET_FILTER_I18N[lang]
    page_copy=CATALOG_PAGE_I18N[lang]
    storefront=europe.STORE_I18N[lang]
    controls=europe.CONTROL_I18N[lang]
    shop=europe.SHOPPING_I18N[lang]
    language_field='<input type="hidden" name="lang" value="'+lang+'">' if lang!="de" else ""
    query=param("q").strip()
    group=param("group") if full else ""
    if group not in GROUP_LABELS: group=""
    market=param("market").upper()
    delivery=param("delivery").upper()
    currency=param("currency").upper()
    if market and not re.fullmatch(r"[A-Z]{2}",market): market=""
    if delivery and not re.fullmatch(r"[A-Z]{2}",delivery): delivery=""
    if currency and not re.fullmatch(r"[A-Z]{3}",currency): currency=""
    raw_page=param("page","1")
    page=int(raw_page) if re.fullmatch(r"[0-9]{1,4}",raw_page) else 1
    partner_only=full and (param("buy")=="1" or (affiliate_pilot_enabled() and param("buy")!="0"))
    offers=approved_offers(scope="all") if full else international_offers()
    # Populate controls from the actually visible source catalogue even when
    # purchase eligibility narrows the result set. A selected absent market is
    # kept as a zero-result filter, never silently widened.
    source_markets={o["market"] for o in offers}
    source_currencies={o["currency"] for o in offers}
    source_destinations={d for o in offers if (d:=verified_delivery_country(o))}
    if partner_only:
        offers=eligible_catalog_offers(offers)
        # A restored preview cache deliberately has no purchase authority.
        # During an active first refresh show a status rather than an empty shop.
        if not offers and affiliate_pilot_enabled() and awin_configured() and not _first_sync_complete.is_set():
            pending=True
    total=len(offers)
    currencies=sorted(source_currencies|({currency} if currency else set()))
    markets=language_market_options(source_markets|({market} if market else set()),lang)
    verified_destinations={d for o in offers if (d:=verified_delivery_country(o))}
    # Other source markets can be selected as a destination request but must
    # produce no matches unless an individual row has explicit delivery proof.
    destinations=language_market_options(source_markets|source_destinations|set(_CATALOG_COUNTRY_LABELS)|set(_COUNTRY_EXTRA)|({delivery} if delivery else set()),lang)
    terms=query.casefold().split()
    selected=[o for o in offers if (not group or catalog_group(o)==group) and (not market or o["market"]==market) and (not delivery or verified_delivery_country(o)==delivery) and (not currency or o["currency"]==currency) and all(t in (o["title"]+" "+localized_offer_title(o,lang)+" "+o["shop"]+" "+o["category"]+" "+o["brand"]+" "+o["gtin"]).casefold() for t in terms)]
    if currency: selected.sort(key=lambda o:(o["price_cents"],o["title"].casefold()))
    elif full:
        # The complete catalogue remains accessible, but shoppers see eligible
        # partner offers before preview-only listings in the default ordering.
        selected.sort(key=lambda o:(not affiliate_purchase_allowed(o),o["market"]!="DE",o["currency"]!="EUR",o["currency"],o["title"].casefold(),product_path(o)))
    else: selected.sort(key=lambda o:(o["currency"],o["title"].casefold(),product_path(o)))
    page_size=48; total_pages=max(1,(len(selected)+page_size-1)//page_size)
    page=max(1,min(page,total_pages))
    base="produkte" if full else "international"
    title_text=page_copy["partner_heading"] if partner_only else (page_copy["full_title"] if full else page_copy["global_title"])
    heading_text=page_copy["partner_heading"] if partner_only else (page_copy["full_heading"] if full else page_copy["global_heading"])
    home_path=("/"+lang if lang!="de" else "/")
    canonical=PUBLIC_URL+base
    if page>1 and not (query or market or delivery or currency or group or partner_only or lang!="de"):
        canonical+="?page="+str(page)
        title_text+=" – "+page_copy["page"]+" "+str(page)
    total_text=(page_copy["pending_partner"] if pending and partner_only and not offers else str(total)+" "+page_copy["total"])
    results_text=(page_copy["pending_availability"] if pending and partner_only and not offers else page_copy["results"].format(n=len(selected),page=page,pages=total_pages))
    def options(items,active,label,display=lambda x:x):
        return '<option value="">'+escape(label)+'</option>'+''.join('<option value="'+escape(x,quote=True)+'"'+(' selected' if x==active else '')+'>'+escape(display(x))+'</option>' for x in items)
    def destination_label(code):
        return country_ui_label(code,lang)+" · "+copy["verified" if code in verified_destinations else "unconfirmed"]
    def href(n):
        base="/produkte" if full else "/international"
        fields={k:v for k,v in {"q":query,"market":market,"delivery":delivery,"currency":currency,"group":group,"buy":"1" if partner_only else "0" if full and affiliate_pilot_enabled() else "","lang":lang if lang!="de" else "","page":str(n) if n>1 else ""}.items() if v}
        return base+("?"+urlencode(fields) if fields else "")
    head='<!doctype html><html lang="'+lang+'" dir="'+direction+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title_text)+' | AC GlobalShop</title><meta name="description" content="'+escape(copy["notice"],quote=True)+'"><link rel="canonical" href="'+escape(canonical,quote=True)+'"><style> *{box-sizing:border-box}body{margin:0;background:#f5f7fa;color:#142b40;font:16px/1.55 system-ui,sans-serif}header{background:#173047;color:white;padding:18px 0}header a{color:white;text-decoration:none;font-weight:800;font-size:20px}main,.wrap{max-width:1240px;margin:auto;padding:0 20px}.lead{padding:30px 0 16px}h1{font-size:clamp(28px,5vw,44px);line-height:1.15;margin:0 0 12px}h2{margin:12px 0}a{color:#123d65}.notice{background:#e9f1f7;border-radius:10px;padding:12px 16px;margin-bottom:20px}.filters{display:grid;grid-template-columns:minmax(0,1.5fr) repeat(3,minmax(0,1fr)) auto;gap:12px;align-items:end;padding:16px;background:#fff;border:1px solid #dce4eb;border-radius:12px}.filters input,.filters select,.filters button{min-height:44px;max-width:100%}.filters button{min-width:90px}label{display:grid;gap:5px;font-weight:600}input,select,button{font:inherit;min-width:0;padding:10px;border-radius:8px;border:1px solid #b7c7d5;background:white;color:#142b40}button,.detail{background:#173047;border:0;color:white;padding:10px 16px;font-weight:650;cursor:pointer;border-radius:8px;text-decoration:none;text-align:center}.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.product{display:flex;flex-direction:column;gap:8px;min-width:0;background:white;padding:14px;border:1px solid #dce4eb;border-radius:12px}.photo{display:block;background:#fff;aspect-ratio:1;overflow:hidden}.photo img{width:100%;height:100%;object-fit:contain}.product h2{font-size:1rem;line-height:1.35;margin:0;overflow-wrap:anywhere}.product small{color:#516474}.price{font-size:1.5rem;font-weight:800;color:#143550}.detail{margin-top:auto}.pagination{display:flex;justify-content:center;align-items:center;gap:16px;padding:24px 0}.pagination a{padding:10px 14px;background:#fff;border:1px solid #dce4eb;border-radius:8px;text-decoration:none}footer{padding:24px 0;color:#516474}@media(max-width:820px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.filters{grid-template-columns:1fr 1fr}.filters label:has(input[type=search]),.filters label:has(#international-market),.filters label:has(#international-delivery){grid-column:1/-1}}@media(max-width:380px){main,.wrap{padding:0 12px}.grid{grid-template-columns:1fr}}</style><style>'+europe.PRODUCT_CARD_PHOTO_CSS+'</style>'
    if full: head+=PREVIEW_CAMPAIGN_CSS
    if pending: head+='<meta http-equiv="refresh" content="8">'
    parts=[head+'</head><body><header><div class="wrap"><a href="'+home_path+'">AC GlobalShop</a></div></header><main><div class="lead"><a href="'+home_path+('' if full else '#produkte')+'">← '+escape(page_copy["home"] if full else page_copy["eur_home"])+'</a><h1>'+escape(heading_text)+'</h1><p id="international-count">'+escape(total_text)+'</p></div><p class="notice">'+escape(("Händlerpreise in ihrer Originalwährung. Keine Umrechnung, kein Vergleich unterschiedlicher Währungen. Händlermarkt ist nicht das Liefergebiet. " if lang=="de" else "")+copy["notice"])+' '+escape(page_copy["pilot_disclosure"] if affiliate_pilot_enabled() else (page_copy["commercial_disclosure"] if commercial_ready() else page_copy["preview_disclosure"]))+'</p>']
    if full and affiliate_pilot_enabled():
        purchase_parameters={k:v for k,v in {"q":query,"market":market,"delivery":delivery,"currency":currency,"group":group,"buy":"1","lang":lang if lang!="de" else ""}.items() if v}
        all_parameters={k:v for k,v in {"q":query,"market":market,"delivery":delivery,"currency":currency,"group":group,"buy":"0","lang":lang if lang!="de" else ""}.items() if v}
        purchase_url="/produkte?"+urlencode(purchase_parameters)
        all_url="/produkte"+("?"+urlencode(all_parameters) if all_parameters else "")
        parts.append('<div class="ac-shop-quick"><a href="'+escape(purchase_url,quote=True)+'"'+(' aria-current="page"' if partner_only else '')+'>'+escape(page_copy["buy_only"])+'</a><a href="'+escape(all_url,quote=True)+'"'+(' aria-current="page"' if not partner_only else '')+'>'+escape(page_copy["all_catalog"])+'</a></div>')
        if not partner_only:
            eligible_count=sum(affiliate_purchase_allowed(o) for o in selected)
            parts.append('<p class="notice"><strong>'+escape(page_copy["eligible_count"].format(n=eligible_count))+'</strong> '+escape(page_copy["preview_explanation"].format(n=len(selected)))+' <a href="'+escape(purchase_url,quote=True)+'">'+escape(page_copy["show_eligible"])+' →</a></p>')
    if lang=="de" and full and page==1 and not (query or group or market or delivery or currency) and not partner_only: parts.append(preview_campaign(total,compact=True))
    if partner_only: parts.append('<p><strong>'+escape(page_copy["partner_only"])+'</strong> '+escape(page_copy["partner_payment"])+'</p>')
    if group:
        reset={k:v for k,v in {"q":query,"market":market,"delivery":delivery,"currency":currency,"buy":"1" if partner_only else "0","lang":lang if lang!="de" else ""}.items() if v}
        parts.append('<p class="notice"><strong>'+escape(europe.LOCAL_GROUPS[lang][group])+'</strong> · '+escape(page_copy["group_count"].format(n=len(selected)))+' · <a href="'+escape("/produkte?"+urlencode(reset),quote=True)+'">'+escape(page_copy["all_categories"])+' →</a></p>')
    parts.append('<form class="filters" method="get" action="/'+base+'">'+language_field+('<input type="hidden" name="group" value="'+escape(group,quote=True)+'">' if group else '')+('<input type="hidden" name="buy" value="1">' if partner_only else '<input type="hidden" name="buy" value="0">' if full and affiliate_pilot_enabled() else '')+'<label>'+escape("Produkt oder Händler / Product or merchant" if lang=="de" else shop["search_label"])+'<input name="q" type="search" maxlength="160" value="'+escape(query,quote=True)+'" placeholder="'+escape("z. B. Kopfhörer" if lang=="de" else shop["placeholder"],quote=True)+'"></label><label>'+escape(copy["market"])+'<select id="international-market" name="market">'+options(markets,market,copy["all_markets"],lambda code:country_ui_label(code,lang))+'</select></label><label>'+escape(copy["delivery"])+'<select id="international-delivery" name="delivery">'+options(destinations,delivery,copy["all_offers"],destination_label)+'</select></label><label>'+escape(copy["currency"])+'<select id="international-currency" name="currency">'+options(currencies,currency,copy["all_currencies"])+'</select></label><button type="submit">'+escape("Suchen / Search" if lang=="de" else shop["search_button"])+'</button></form><p id="international-results">'+escape(results_text)+'</p>')
    if pending: parts.append('<p>'+escape(page_copy["pending"])+'</p>')
    elif not selected:
        if delivery:
            parts.append('<p id="delivery-no-match" class="notice">'+escape(copy["delivery_empty"].format(country=country_ui_label(delivery,lang)))+'</p>')
        else: parts.append('<p>'+escape(copy["empty"])+'</p>')
    parts.append('<section class="grid" aria-label="'+escape(page_copy["grid_aria"],quote=True)+'">')
    for o in selected[(page-1)*page_size:page*page_size]:
        translated=localized_offer_title(o,lang); title=escape(translated); path=escape(localized_detail_href(product_path(o),lang,delivery),quote=True); images=preview_image_list(o); image=images[0] if images else ""
        title_note=('<small class="source-title-note">'+escape(europe.SHIP_CARD_I18N[lang]["original"])+'</small>') if lang!="de" and translated==o["title"] else ""
        if translated!=o["title"] and verified_exact_titles(o):
            title_note='<small class="source-title-note">'+escape(europe.SHIP_CARD_I18N[lang]["original"])+': <bdi lang="de">'+escape(o["title"])+'</bdi></small>'
        destination=verified_delivery_country(o)
        parts.append('<article class="product" data-currency="'+escape(o["currency"],quote=True)+'" data-market="'+escape(o["market"],quote=True)+'" data-delivery="'+escape(destination or "",quote=True)+'">')
        if image: parts.append('<a class="photo" href="'+path+'"><img loading="lazy" referrerpolicy="no-referrer" src="'+escape(image,quote=True)+'" alt="'+title+'"></a>')
        eligible=affiliate_purchase_allowed(o)
        parts.append('<small class="product-category">'+escape(europe.LOCAL_GROUPS[lang][catalog_group(o)])+'</small><small>'+escape(copy["market_card"])+': <bdi>'+escape(country_ui_label(o["market"],lang))+'</bdi> · <bdi>'+escape(o["shop"])+'</bdi></small><h2>'+title+'</h2>'+title_note+'<strong class="price"><bdi>'+escape(catalog_source_price(o["price_cents"],o["currency"],lang))+'</bdi></strong><small>'+escape("Preis laut Händlerdaten" if lang=="de" else storefront["source_price"])+'</small><small>'+escape(copy["delivery_card"])+': <bdi>'+escape(country_ui_label(destination,lang) if destination else copy["unconfirmed"])+'</bdi></small>'+europe.compact_shipping_html(shipping_quote(o),lang))
        hold_notice=offer_access_notice(o,lang)
        if hold_notice:
            parts.append('<small class="stock-hold" role="status">'+escape(hold_notice)+'</small>')
        if affiliate_pilot_enabled() and not eligible:
            parts.append('<small><strong>'+escape(page_copy["preview_badge"])+'</strong></small>')
        if eligible:
            parts.append('<small>'+escape(page_copy["ad_badge"])+'</small><a class="detail" href="'+path+'">'+escape(page_copy["purchase"])+'</a></article>')
        else:
            parts.append('<a class="detail" href="'+path+'">'+escape(page_copy["preview_cta"] if affiliate_pilot_enabled() else page_copy["details"])+'</a></article>')
    parts.append('</section><nav class="pagination" aria-label="'+escape(page_copy["pagination"],quote=True)+'">')
    if page>1: parts.append('<a href="'+escape(href(page-1),quote=True)+'">'+escape(page_copy["previous"])+'</a>')
    parts.append('<span>'+str(page)+' / '+str(total_pages)+'</span>')
    if page<total_pages: parts.append('<a href="'+escape(href(page+1),quote=True)+'">'+escape(page_copy["next"])+'</a>')
    parts.append('</nav><footer>AC GlobalShop · '+escape(page_copy["footer"])+' · <a href="'+home_path+'">'+escape(page_copy["home"])+'</a></footer></main></body></html>')
    print("international_public_catalog "+json.dumps({"total":total,"result_count":len(selected),"currency_count":len(currencies),"market_count":len(markets),"page":page}),flush=True)
    return ''.join(parts).encode()

PUBLIC_HOME_PRODUCTS_PER_CATEGORY=12

def public_catalog_sample(offers):
    offers=sorted(offers[:PUBLIC_CATALOG_LIMIT],key=lambda o:(CATEGORY_NAMES.get(o.get("category","other"),"Weitere Produkte"),o["price_cents"]))
    total=len(offers)
    if study_mode():
        # The complete searchable catalogue is served via /produkte, 48 rows per page.
        # Home only renders a bounded representative selection per category.
        per_category={}
        sample=[]
        for offer in offers:
            category=offer.get("category","other")
            if per_category.get(category,0) >= PUBLIC_HOME_PRODUCTS_PER_CATEGORY: continue
            per_category[category]=per_category.get(category,0)+1
            sample.append(offer)
        offers=sample

    return offers,total

def localized_storefront_data():
    # Exact same active-gate group counts and representative home catalog as
    # German landing. Cache-only approved_offers; no network fetch or tracking.
    catalogue=approved_offers(pilot_home=True)
    eligible=eligible_catalog_offers(catalogue)
    counts={}
    for o in eligible:
        key=catalog_group(o)
        counts[key]=counts.get(key,0)+1
    asset_exists=Path(__file__).with_name("ratgeber").joinpath(CATEGORY_PHOTO_ASSET).is_file()
    groups=[dict(key=k,count=n,href=department_group_href(k),
                 crop=CATEGORY_PHOTO_CROPS[k][0] if asset_exists and k in CATEGORY_PHOTO_CROPS else "")
            for k,n in sorted(counts.items(),key=lambda pair:(-pair[1],pair[0]))]
    # Same source, EUR scope and pre-filter bounded snapshot as study homepage.
    home=[o for o in catalogue[:PUBLIC_CATALOG_LIMIT] if affiliate_purchase_allowed(o)]
    sample,total=public_catalog_sample(home)
    products=[]
    for o in sample:
        images=preview_image_list(o)
        products.append(dict(title=o["title"],shop=o["shop"],market=o["market"],category=catalog_group(o),path=product_path(o),
                             price_cents=o["price_cents"],image=images[0] if images else "",stamp=o["checked_at"],
                             shipping_quote=shipping_quote(o),verified_titles=verified_exact_titles(o)))
    return dict(groups=groups,products=products,home_total=total)

def public_catalog(offers=None, *, category_section=""):
    from html import escape
    offers=approved_offers() if offers is None else offers
    if affiliate_pilot_enabled():
        offers=[o for o in offers if affiliate_purchase_allowed(o)]
    offers,total=public_catalog_sample(offers)
    live=commercial_ready()
    parts=['<section id="produkte" class="live-products" aria-labelledby="products-title"><div class="catalog-head"><div><p class="catalog-kicker">AC GLOBALSHOP · MARKTPLATZ</p><h2 id="products-title">Entdecke aktuelle Produkte</h2><p>Aktuelle Preise und Originalbilder aus Händlerdaten.</p></div><strong class="catalog-count">'+str(total)+' Produkte</strong></div>']
    if affiliate_pilot_enabled(): parts.append(category_section)
    if study_mode():
        parts.append('<p><a class="hero-cta" href="/produkte">Alle '+str(total)+' EUR-Produkte und internationale Angebote durchsuchen →</a><br>Auf der Startseite: ausgewählte Produkte je Kategorie. Im vollständigen Katalog: Suche und Seitenwechsel.</p>')
    if affiliate_pilot_enabled():
        parts.append('<p>Ausgewählte Angebote zugelassener Händler: Weiterleitung und Kauf beim Händler. Wähle ein Produkt und öffne das Angebot beim Händler. <a href="/produkte?buy=0">Gesamtkatalog inkl. Vorschau</a>.</p>')
    elif live:
        parts.append('<p>Werbung · Affiliate-Links. Bei einem qualifizierten Kauf können wir eine Provision erhalten. Kauf, Versand und Rückgabe erfolgen beim jeweiligen Händler.</p>')
    else:
        parts.append('<p>Produktvorschau · Noch keine Kaufvermittlung auf dieser Seite. Die kommerzielle Freischaltung steht aus.</p>')
    if not offers:
        parts.append('<p>Derzeit werden aktuelle Angebote synchronisiert. Bitte laden Sie die Seite erneut, sobald aktuelle Angebote vorliegen.</p>')
    else:
        category_for=lambda o: catalog_group(o) if affiliate_pilot_enabled() else semantic_card_category(o["title"],o.get("category","other"))
        labels=GROUP_LABELS if affiliate_pilot_enabled() else CATEGORY_NAMES
        categories={str(category_for(o)) for o in offers[:PUBLIC_CATALOG_LIMIT]}
        markets=sorted({str(o.get("market","DE")) for o in offers if re.fullmatch(r"[A-Z]{2}",str(o.get("market","DE")))})
        market_options=['<option value="all">Alle Märkte / All markets</option>']+['<option value="'+escape(m,quote=True)+'">'+escape(m)+'</option>' for m in markets]
        options=['<option value="all">Alle Kategorien / All categories</option>']
        for key in sorted(categories):
            options.append('<option value="'+escape(key,quote=True)+'">'+escape(labels.get(key,key))+'</option>')
        parts.append('<div class="catalog-controls"><label>Produktsuche / Search<input id="product-search" type="search" placeholder="Produkt oder Händler suchen…" autocomplete="off"></label><label>Kategorie / Category<select id="product-category">'+''.join(options)+'</select></label><label>Händlermarkt / Merchant market<select id="product-market">'+''.join(market_options)+'</select></label><label>Sortieren / Sort<select id="product-sort"><option value="default">Empfohlen</option><option value="price-asc">Preis aufsteigend</option><option value="price-desc">Preis absteigend</option><option value="name">Name A–Z</option></select></label></div><p id="catalog-status" role="status" aria-live="polite"></p><div class="live-product-grid" id="product-grid">')
        for o in offers[:PUBLIC_CATALOG_LIMIT]:
            price=o["price_cents"]
            shipping=o["shipping_cents"]
            region=escape(str(o.get("market","")))
            title=escape(o["title"])
            shop=escape(o["shop"])
            stamp=escape(o["checked_at"])
            images=preview_image_list(o)
            image=images[0] if images else ""
            category=str(category_for(o))
            parts.append('<article class="live-product" data-market="'+escape(str(o.get("market","DE")),quote=True)+'" data-category="'+escape(category,quote=True)+'" data-price="'+str(price)+'" data-name="'+escape(o["title"],quote=True)+'" data-id="'+product_path(o)+'">')
            if image:
                parts.append('<div class="live-image">'+editorial_picture(o)+'</div>')
            else:
                parts.append('<div class="live-image no-photo">Produktbild nicht verfügbar</div>')
            parts.append('<span class="product-category">'+escape(labels.get(category,category))+'</span><span class="market">'+region+' · '+shop+'</span><h3><a href="'+product_path(o)+'">'+title+'</a></h3><strong class="live-price">'+f'{price//100},{price%100:02d} €'+'</strong>'+shipping_card_html(o)+'<small>Datenstand: '+stamp+'</small>')
            parts.append('<a class="detail-link" href="'+product_path(o)+'">Produktdetails / Details</a><div class="card-actions"><button type="button" class="save-product" aria-pressed="false">♡ Merken</button><label><input type="checkbox" class="compare-check"> Vergleichen</label></div>')
            if affiliate_purchase_allowed(o):
                parts.append('<small>Werbung · Kauf beim Händler</small><a class="live-buy" href="'+product_path(o)+'">Jetzt kaufen</a>')
            elif live and not offer_access_blocked(o):
                parts.append('<a class="live-buy" href="'+escape(o["url"],quote=True)+'" target="_blank" rel="sponsored noopener noreferrer">Zum Händler · Werbung</a>')
            else:
                parts.append('<small>Produktvorschau · Kauf noch nicht freigeschaltet</small>')
            parts.append('</article>')
        parts.append('</div><button type="button" id="more-products" class="catalog-more">Weitere Produkte anzeigen</button><div id="compare-result" role="region" aria-label="Produktvergleich"></div>')
        parts.append("""<script>(function(){const g=document.getElementById('product-grid'),q=document.getElementById('product-search'),c=document.getElementById('product-category'),s=document.getElementById('product-sort'),m=document.getElementById('product-market'),status=document.getElementById('catalog-status');if(!g||!q||!c||!s||!m||!status)return;const cards=Array.from(g.children),favorites=new Set();const bar=document.createElement('div');bar.className='catalog-tools';const saved=document.createElement('button');saved.type='button';saved.textContent='♡ Merkliste';saved.setAttribute('aria-pressed','false');bar.appendChild(saved);status.before(bar);let onlySaved=false,perCategory=12;const more=document.getElementById("more-products");more.addEventListener("click",()=>{perCategory+=12;update()});saved.addEventListener('click',()=>{onlySaved=!onlySaved;saved.setAttribute('aria-pressed',String(onlySaved));update()});function compare(){const out=document.getElementById('compare-result');out.replaceChildren();const chosen=cards.filter(a=>a.querySelector('.compare-check').checked);if(!chosen.length)return;const h=document.createElement('h3');h.textContent='Ausgewählte Produkte vergleichen';out.append(h);const note=document.createElement('p');note.textContent='Preisvergleich der Auswahl; Versand und Zielland beim Händler prüfen.';out.append(note);const list=document.createElement('div');list.className='compare-list';chosen.forEach(a=>{const item=document.createElement('div');item.textContent=a.dataset.name+' · '+a.querySelector('.live-price').textContent+' · '+a.querySelector('.market').textContent;list.append(item)});out.append(list)}cards.forEach(a=>{const b=a.querySelector('.save-product');b.addEventListener('click',()=>{if(favorites.has(a.dataset.id)){favorites.delete(a.dataset.id)}else{favorites.add(a.dataset.id)}const active=favorites.has(a.dataset.id);b.setAttribute('aria-pressed',String(active));b.textContent=active?'♥ Gemerkt':'♡ Merken';update()});a.querySelector('.compare-check').addEventListener('change',compare);const img=a.querySelector('img');if(img&&!img.hasAttribute('data-fallbacks'))img.addEventListener('error',()=>{img.hidden=true;img.parentElement.classList.add('no-photo');img.parentElement.textContent='Produktbild nicht verfügbar'})});function update(){const term=q.value.trim().toLocaleLowerCase();let n=0,visible=0;let sorted=cards.slice();const groups=new Map();g.querySelectorAll('.catalog-category-heading').forEach(x=>x.remove());if(s.value==='price-asc')sorted.sort((a,b)=>Number(a.dataset.price)-Number(b.dataset.price));if(s.value==='price-desc')sorted.sort((a,b)=>Number(b.dataset.price)-Number(a.dataset.price));if(s.value==='name')sorted.sort((a,b)=>a.dataset.name.localeCompare(b.dataset.name));sorted.forEach(a=>{const show=(!onlySaved||favorites.has(a.dataset.id))&&(c.value==='all'||a.dataset.category===c.value)&&(m.value==='all'||a.dataset.market===m.value)&&a.textContent.toLocaleLowerCase().includes(term);a.hidden=true;if(show){const cat=a.dataset.category;if(!groups.has(cat))groups.set(cat,[]);groups.get(cat).push(a);n++}});Array.from(groups.entries()).sort((a,b)=>a[1][0].querySelector('.product-category').textContent.localeCompare(b[1][0].querySelector('.product-category').textContent,'de')).forEach(([cat,items])=>{const heading=document.createElement('h3');heading.className='catalog-category-heading';heading.textContent=items[0].querySelector('.product-category').textContent.split(' / ')[0]+' · '+items.length;g.appendChild(heading);items.forEach((a,i)=>{a.hidden=i>=perCategory;if(!a.hidden)visible++;g.appendChild(a)})});more.hidden=visible>=n;
const extra=document.getElementById('acx-suche');
const examples=extra&&!onlySaved ? extra.querySelectorAll('a[data-kind]:not([hidden])').length : 0;
if(extra) extra.hidden=examples===0;
status.textContent=examples?(n?visible+' von '+n+' Katalogprodukten und ':'')+examples+(examples===1?' Vergleichsbeispiel':' Vergleichsbeispiele'):visible+' von '+n+' Produkten';}q.addEventListener('input',update);c.addEventListener('change',update);m.addEventListener('change',update);s.addEventListener('change',update);update();})();</script>""")
    if live:
        parts.append('<details><summary>Impressum</summary><p>'+escape(os.getenv("AC_IMPRINT_TEXT",""))+'</p></details><details><summary>Datenschutz</summary><p>'+escape(os.getenv("AC_PRIVACY_TEXT",""))+'</p></details>')
    parts.append('</section>')
    print("public_catalog "+json.dumps({"visible_offers":len(offers[:PUBLIC_CATALOG_LIMIT]),"offers_with_image":sum(bool(product_image_url(o.get("image_url"))) for o in offers[:PUBLIC_CATALOG_LIMIT]),"purchase_links_enabled":live}),flush=True)
    return ''.join(parts)

PUBLIC_CATALOG_STYLE="""<style>
.live-products{margin:2rem 0;padding:1.25rem 0}.live-product-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:14px}
.live-product{display:flex;flex-direction:column;gap:10px;background:#fff;border:1px solid #dce5df;border-radius:14px;padding:18px;box-shadow:0 3px 12px #173d2610;min-width:0}
.live-image{aspect-ratio:1/1;height:auto;background:#fff;border:1px solid #edf1ee;border-radius:9px;display:flex;align-items:center;justify-content:center;overflow:hidden}
.live-image img{width:100%;height:100%;object-fit:contain;padding:8px;box-sizing:border-box}.live-image.no-photo{background:#f4f7f5;color:#60756a;font-size:.8rem;text-align:center}
.catalog-head{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-bottom:1rem}.catalog-head h2{margin:.25rem 0;letter-spacing:-.04em;font-size:clamp(1.8rem,3.5vw,2.8rem)}.catalog-head p{margin:.1rem 0}.catalog-kicker{font-size:.75rem;font-weight:800;letter-spacing:.14em;color:#126044}.catalog-count{border:1px solid #cbded3;padding:.6rem .9rem;border-radius:2rem;font-size:.9rem}.catalog-controls{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:12px;padding:14px;background:#edf4ee;border-radius:14px}.catalog-controls label{font-size:.78rem;font-weight:650;min-width:0}.catalog-controls input,.catalog-controls select{width:100%;font:inherit;font-size:1rem;padding:12px;border:1px solid #becfc3;border-radius:9px;background:white;color:#16382d;margin-top:4px}.live-product[hidden]{display:none!important}.product-category{font-size:.72rem;color:#126044;font-weight:750}.live-product{transition:box-shadow .15s}.live-product:hover{box-shadow:0 8px 24px #173d2620}.live-product:focus-within{outline:2px solid #126044}#catalog-status{font-size:.86rem;color:#435d50}.catalog-nav{display:flex;gap:14px;flex-wrap:wrap;align-items:center;font-size:.9rem;font-weight:650}.catalog-nav a{text-decoration:none}.catalog-nav a:hover{text-decoration:underline}.live-products{scroll-margin-top:1rem}@media(max-width:650px){.catalog-controls{grid-template-columns:1fr 1fr}.catalog-controls label:first-child{grid-column:1/-1}.live-product-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.live-product{padding:10px;gap:7px}.live-product h3{font-size:.88rem!important}.live-price{font-size:1.2rem!important}.live-image img{padding:4px}.catalog-nav{font-size:.78rem}}
.catalog-tools{display:flex;gap:8px;margin:.8rem 0}.catalog-tools button,.card-actions button,.detail-link{border:1px solid #c9d8cc;background:#fff;color:#16382d;padding:9px 12px;border-radius:8px;font:inherit;font-weight:650;cursor:pointer}.detail-link{text-align:center;text-decoration:none;display:block;margin-top:auto}.card-actions{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;font-size:.8rem}.card-actions button[aria-pressed=true],.catalog-tools button[aria-pressed=true]{background:#dcefc6}.compare-list{display:grid;gap:8px}.compare-list>div{border:1px solid #cedbce;background:white;padding:12px;border-radius:10px}#compare-result:not(:empty){margin:1rem 0;padding:1rem;background:#edf4ee;border-radius:14px}
.live-product h3{font-size:1.03rem;line-height:1.4;margin:0;overflow-wrap:anywhere;color:#173827}
.live-product .market,.live-product small{font-size:.78rem;line-height:1.4;color:#435d50;overflow-wrap:anywhere}
.live-product p{font-size:.88rem;margin:0}.live-price{font-size:1.5rem;color:#125b40;font-variant-numeric:tabular-nums}
.live-buy{display:block;background:#126044;color:#fff!important;text-decoration:none;text-align:center;padding:10px;border-radius:9px;margin-top:auto}.live-products details p{white-space:pre-wrap}
</style>"""+"<style>"+europe.PRODUCT_CARD_PHOTO_CSS+"</style>"

def editorial_selection(offers, limit=3):
    # Use only live merchant imagery, favoring different categories.
    chosen=[]; categories=set(); paths=set()
    for diverse in (True,False):
        for o in offers:
            if not preview_image_list(o) or product_path(o) in paths: continue
            category=o.get("category","other")
            if diverse and category in categories: continue
            chosen.append(o); categories.add(category); paths.add(product_path(o))
            if len(chosen)>=limit: return chosen
    return chosen

def homepage_illustration():
    # Existing owner-authorized generated shopping illustration; not product imagery.
    return ('<figure class="hero-visual hero-illustration">'
            '<img src="/ratgeber/hero-shopping.webp" width="1672" height="941" '
            'loading="eager" fetchpriority="high" decoding="async" '
            'alt="Illustration eines blauen Einkaufswagens mit bunten Einkaufstaschen · keine Produktdarstellung"></figure>')

def editorial_picture(o, eager=False):
    from html import escape
    images=preview_image_list(o)
    if not images: return '<div class="photo-empty">Bild nicht verfügbar</div>'
    return '<img src="'+escape(images[0],quote=True)+'" data-fallbacks="'+escape(json.dumps(images[1:],ensure_ascii=False),quote=True)+'" alt="'+escape(o["title"],quote=True)+'" loading="'+("eager" if eager else "lazy")+'" decoding="async" referrerpolicy="no-referrer" width="640" height="640">'

EDITORIAL_STYLE="""<style>
:root{--ink:#142439;--muted:#58687a;--line:#e1e6ec;--orange:#ec602e;--cream:#f7f4ee;--navy:#13253c;--paper:#fff}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;color:var(--ink);background:#fff;font:15px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}a{color:inherit}button,input,select{font:inherit}button,a{ -webkit-tap-highlight-color:transparent}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #ed8b49;outline-offset:3px}.wrap{width:min(1440px,94%);margin:auto}
.topline{background:var(--navy);color:white;padding:8px 0;font-size:.76rem;letter-spacing:.02em}.topline .wrap{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}.header-main{display:grid;grid-template-columns:220px 1fr auto;align-items:center;gap:26px;padding:23px 0}.brand{display:inline-flex;gap:10px;align-items:center;text-decoration:none;font-size:1.45rem;font-weight:800;letter-spacing:-.07em;white-space:nowrap}.brand-mark{background:var(--navy);color:white;width:42px;height:42px;display:grid;place-items:center;border-radius:12px;letter-spacing:-.08em;position:relative;font-size:1rem}.brand-mark:after{content:"";width:9px;height:9px;background:var(--orange);position:absolute;right:5px;bottom:5px;border-radius:50%}.brand em{color:var(--orange);font-style:normal}.mast-search{display:flex;align-items:center;border:1px solid #b4c0ce;border-radius:10px;overflow:hidden;background:#f8fafc}.mast-search input{width:100%;min-width:0;border:0;background:transparent;padding:14px;outline:none}.mast-search button{background:var(--orange);color:#fff;border:0;padding:14px 24px;cursor:pointer;font-weight:750}.mast-actions{display:flex;gap:18px;align-items:center;font-size:.84rem;font-weight:650}.mast-actions a{text-decoration:none;white-space:nowrap}
.department-nav{border-block:1px solid var(--line);display:flex;gap:23px;overflow:auto;scrollbar-width:thin;white-space:nowrap;padding:12px 0;align-items:center}.department-nav a{text-decoration:none;font-size:.86rem;font-weight:650}.department-nav a:first-child{color:#ba451e}.department-nav a:hover{color:#ba451e}
.hero-market{margin:22px 0 18px;border-radius:22px;background:linear-gradient(122deg,#172d46 0%,#203f59 60%,#304e61 100%);display:grid;grid-template-columns:1.05fr 1.15fr;gap:24px;overflow:hidden;padding:clamp(24px,4vw,56px);color:#fff;align-items:center;min-height:350px}.hero-eyebrow{font-size:.75rem;letter-spacing:.17em;font-weight:750;color:#ffcc9c}.hero-market h1{font-size:clamp(2.25rem,4.8vw,4.8rem);line-height:1.02;letter-spacing:-.065em;margin:14px 0}.hero-market p{max-width:40ch;color:#dce7f0;font-size:1rem}.hero-cta{display:inline-flex;background:#f8f3e8;color:#142439;border-radius:8px;padding:13px 20px;font-weight:750;text-decoration:none;margin-top:10px;gap:12px;align-items:center}.hero-visual{display:grid;grid-template-columns:1.15fr 1fr;grid-template-rows:repeat(2,minmax(100px,1fr));gap:13px;min-height:285px}.hero-tile{position:relative;display:flex;align-items:center;justify-content:center;background:#fff;border-radius:15px;overflow:hidden;min-width:0;text-decoration:none;color:var(--ink)}.hero-tile:first-child{grid-row:span 2}.hero-tile img{width:100%;height:100%;max-height:230px;object-fit:contain;padding:18px}.hero-tile:first-child img{max-height:280px}.hero-tile .hero-tag{position:absolute;bottom:10px;left:10px;right:10px;display:flex;align-items:center;justify-content:space-between;gap:8px;background:#f8fafbdf;border-radius:7px;padding:8px;font-size:.7rem}.hero-tag span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hero-tag strong{white-space:nowrap;font-size:.83rem}.hero-visual:empty{display:none}.hero-visual.hero-illustration{display:block;margin:0;min-height:0;min-width:0;border-radius:16px;overflow:hidden;background:#13253c;border:1px solid #f8f3e824;box-shadow:0 12px 28px #10223855}.hero-illustration img{display:block;width:100%;height:auto;aspect-ratio:1672/941;object-fit:contain}.hero-illustration figcaption{padding:6px 11px;font-size:.7rem;color:#dce7f0;text-align:end;line-height:1.4}.trustline{display:grid;grid-template-columns:repeat(3,1fr);border:1px solid var(--line);border-radius:12px;padding:14px 18px;gap:15px;font-size:.83rem}.trustline strong{display:block;font-size:.94rem}.trustline span{color:var(--muted)}
.department-section{margin:32px 0}.section-title{display:flex;justify-content:space-between;align-items:end;gap:12px;margin-bottom:16px}.section-title h2{font-size:clamp(1.35rem,2.6vw,2rem);letter-spacing:-.04em;margin:0}.section-title p{margin:0;color:var(--muted);font-size:.87rem}.department-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px;max-width:1180px}.department-card{display:flex;flex-direction:column;align-items:center;justify-content:center;background:#fff;border:1px solid #dce5ec;border-radius:13px;text-align:center;text-decoration:none;padding:16px 10px;gap:8px;font-weight:700;min-width:0;min-height:125px;box-shadow:0 2px 12px #1730470c;transition:border-color .15s,transform .15s}.department-card:hover{border-color:var(--orange);transform:translateY(-2px)}.department-icon{width:48px;height:48px;display:grid;place-items:center;border-radius:50%;background:#f4f7fb;color:#21435e;flex:0 0 auto}.department-icon svg{width:29px;height:29px}.department-photo{display:block;width:min(100%,112px);aspect-ratio:85/96;flex:0 0 auto;border-radius:9px;background-image:url("/ratgeber/sport-category-illustrations.webp");background-size:400% 200%;background-repeat:no-repeat;background-color:#edf1f5}.department-card:has(.department-photo){padding:8px;gap:5px}.category-photo-notice{margin:0 0 9px;font-size:.78rem;color:var(--muted);text-align:left}#produkte>.department-section{margin:18px 0 20px}.department-name{overflow-wrap:anywhere;line-height:1.2}.department-card img{display:block;width:100%;height:clamp(64px,6vw,100px);max-height:100px;aspect-ratio:auto;flex:0 0 auto;object-fit:contain;mix-blend-mode:multiply}.department-card small{font-weight:400;color:var(--muted)}.editorial-note{margin:22px 0 0;border-left:3px solid var(--orange);background:#fff7ee;padding:10px 14px;color:#5a4333;font-size:.83rem}
.catalog-category-heading{grid-column:1/-1;font-size:1.3rem!important;font-weight:750;margin:22px 0 2px;padding:14px 0 8px;border-bottom:2px solid #e1e6ec;color:#142439;letter-spacing:-.025em}.catalog-more{display:block;margin:22px auto 0;padding:12px 25px;border:1px solid #b4c0ce;border-radius:10px;background:#13253c;color:#fff;font-weight:700;cursor:pointer}.catalog-more[hidden]{display:none}.live-image img{image-rendering:auto}
.live-products{margin:32px 0!important;padding:0!important}.catalog-head h2{font-size:clamp(1.5rem,3vw,2.4rem)!important;color:var(--ink)!important}.catalog-kicker,.product-category{color:#9e3e20!important}.catalog-head p{color:var(--muted)}.catalog-controls{background:#f2f5f8!important;border:1px solid var(--line)}.catalog-controls input,.catalog-controls select{border-color:#cdd6df!important;color:var(--ink)!important}.catalog-count{border-color:var(--line)!important}.live-product-grid{grid-template-columns:repeat(auto-fill,minmax(235px,1fr))!important;gap:18px!important}.live-product{padding:14px!important;border:1px solid var(--line)!important;box-shadow:none!important;border-radius:13px!important;gap:8px!important;position:relative;min-width:0}.live-image{background:#fff!important;border:0!important;aspect-ratio:1/1!important;border-radius:9px!important}.live-image img{padding:9px!important;object-fit:contain!important}.live-image.no-photo,.photo-empty{background:#f2f4f6!important;color:var(--muted);padding:12px;font-size:.8rem}.live-product h3{color:var(--ink)!important;font-size:1rem!important;font-weight:650;line-height:1.4!important;min-height:2.8em}.live-product .market{color:var(--muted)!important}.live-price{color:var(--ink)!important;font-size:1.65rem!important;letter-spacing:-.045em}.live-product p{color:var(--muted)}.detail-link{background:var(--navy)!important;color:white!important;border:none!important;border-radius:8px!important;font-size:.85rem;padding:12px 6px!important}.live-buy{background:#d74e22!important}.catalog-tools button,.card-actions button{border-color:var(--line)!important;color:var(--ink)!important}.card-actions{font-size:.75rem!important}.catalog-tools button[aria-pressed=true],.card-actions button[aria-pressed=true]{background:#ffe8d6!important}.catalog-status{color:var(--muted)}
.utility-zone{margin:36px 0;padding:24px;background:#f3f6f9;border-radius:16px}.utility-zone h2{margin-top:0}.notice{padding:14px 0;margin:12px 0}.films{margin:36px 0}.films .film-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.film-card{padding:16px;border:1px solid var(--line);border-radius:12px;background:#fff}.film-card h3{margin:0 0 4px}.film-link{font-weight:650;color:var(--ink)}footer{border-top:1px solid var(--line);padding:24px 0 36px;color:var(--muted);font-size:.85rem;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
@media(max-width:820px){.header-main{grid-template-columns:1fr auto;gap:12px;padding:14px 0}.mast-search{grid-column:1/-1;grid-row:2}.mast-actions{gap:12px}.hero-market{grid-template-columns:1fr;gap:18px;padding:24px;min-height:auto}.hero-market h1{font-size:clamp(2.3rem,7vw,3.4rem)}.hero-visual{min-height:180px;grid-template-rows:repeat(2,90px)}.hero-tile img{padding:10px;max-height:80px}.hero-tile:first-child img{max-height:180px}.hero-tag{font-size:.62rem!important;padding:5px!important;bottom:5px!important;left:5px!important;right:5px!important}.hero-tag span{display:none}.trustline{grid-template-columns:1fr;gap:7px}.trustline div{display:flex;justify-content:space-between;gap:6px}.trustline strong{font-size:.8rem}.trustline span{font-size:.75rem}.department-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.department-card{font-size:.86rem;padding:12px 8px;gap:6px;min-height:116px}.department-icon{width:42px;height:42px}.department-icon svg{width:25px;height:25px}.department-card img{height:70px;max-height:70px}.department-card small{font-size:.68rem}.department-nav{gap:17px}.live-product-grid{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important}.live-product{padding:10px!important}.live-product h3{font-size:.87rem!important}.live-price{font-size:1.32rem!important}.live-image img{padding:3px!important}.card-actions button{padding:7px!important}.card-actions{gap:4px!important}.films .film-grid{grid-template-columns:1fr}.utility-zone{padding:15px}.mast-search button{padding-inline:16px}}
@media(max-width:350px){.live-product-grid{grid-template-columns:1fr!important}.brand{font-size:1.18rem}.mast-actions a:last-child{display:none}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style>"""

EDITORIAL_SCRIPT="""<script>(function(){
function fallback(img){let choices=[];try{choices=JSON.parse(img.dataset.fallbacks||'[]')}catch(e){}if(choices.length){img.dataset.fallbacks=JSON.stringify(choices.slice(1));img.src=choices[0];return}img.hidden=true;const p=img.parentElement;if(p&&!p.querySelector('.photo-empty')){const msg=document.createElement('span');msg.className='photo-empty';msg.textContent='Bild nicht verfügbar';p.append(msg)}}
function preferHD(img){if(img.dataset.qualityChecked||!img.naturalWidth)return;img.dataset.qualityChecked='1';const isHD=Math.max(img.naturalWidth,img.naturalHeight)>=1280&&Math.min(img.naturalWidth,img.naturalHeight)>=720;if(isHD){img.dataset.resolution='hd';return}let choices=[];try{choices=JSON.parse(img.dataset.fallbacks||'[]')}catch(e){}let bestArea=img.naturalWidth*img.naturalHeight;let best=img.currentSrc||img.src;const improve=(i)=>{if(i>=Math.min(choices.length,2))return;const probe=new Image();probe.referrerPolicy='no-referrer';probe.onload=()=>{const area=probe.naturalWidth*probe.naturalHeight;const hd=Math.max(probe.naturalWidth,probe.naturalHeight)>=1280&&Math.min(probe.naturalWidth,probe.naturalHeight)>=720;if(area>bestArea||hd){bestArea=area;best=choices[i];img.src=best;if(hd){img.dataset.resolution='hd';return}}improve(i+1)};probe.onerror=()=>improve(i+1);probe.src=choices[i]};improve(0)}
document.querySelectorAll('img[data-fallbacks]').forEach(img=>{img.addEventListener('error',()=>fallback(img));img.addEventListener('load',()=>preferHD(img));if(img.complete){if(img.naturalWidth)preferHD(img);else fallback(img)}});
function filter(category,query){const c=document.getElementById('product-category'),q=document.getElementById('product-search');if(c&&category&&Array.from(c.options).some(x=>x.value===category)){c.value=category;c.dispatchEvent(new Event('change'))}if(q&&query!==undefined){q.value=query;q.dispatchEvent(new Event('input'))}document.getElementById('produkte')?.scrollIntoView({block:'start'})}
document.querySelectorAll('[data-department]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();filter(a.dataset.department,'')}));
document.getElementById('mast-search')?.addEventListener('submit',e=>{e.preventDefault();filter('all',document.getElementById('mast-query').value)});
})();</script>"""

# Keep language navigation independent of catalog category and purchase state.
HOME_NAV_CSS = """<style>
.home-language{margin:0 0 8px;border:1px solid #d4dce5;border-radius:9px;background:#f8fafc;color:#142439}
.home-language summary{padding:9px 12px;font-weight:750;font-size:.86rem;cursor:pointer;min-height:40px}
.home-language summary:focus-visible,.shop-secondary summary:focus-visible{outline:3px solid #ed8b49;outline-offset:2px}
.home-language nav,.shop-secondary nav{display:flex;flex-wrap:wrap;gap:4px 12px;padding:8px 12px}
.home-language a,.shop-secondary a{display:inline-block;padding:6px 3px;color:#164a70;font-weight:650;text-underline-offset:3px;overflow-wrap:anywhere}
.home-language p{margin:0;padding:0 12px 9px;line-height:1.45;font-size:.78rem;color:#58687a}
.shop-secondary{margin:20px 0;border:1px solid #d4dce5;border-radius:12px;padding:12px 16px;background:#f8fafc}
.shop-secondary summary{cursor:pointer;font-weight:750;padding:5px 0}
.shop-secondary p{margin:7px 0;font-size:.84rem;line-height:1.5;color:#58687a}
.shop-secondary nav{padding:4px 0}
@media(max-width:480px){.home-language nav{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.home-language a{min-height:38px}.shop-secondary{padding:10px 12px}}
</style>"""

def home_language_navigation(page):
    from html import escape
    links=''.join('<a href="/'+lang+'" lang="'+lang+'" hreflang="'+lang+'">'+escape(label)+'</a>' for lang,label in europe.LANGS.items())
    picker=('<details class="home-language"><summary>Sprache / Language · Deutsch (10 Sprachen)</summary>'
            '<nav aria-label="Sprachen / Languages">'+links+'</nav>'
            '<p>Lokalisierte Einstiegsseiten und Rechner. Produktdetails können weiterhin auf Deutsch sein.</p></details>')
    return (page.replace('</head>',HOME_NAV_CSS+'</head>',1)
            .replace('</header>','</header>'+picker,1))

def secondary_shop_resources():
    from html import escape
    historical=''.join('<a href="/'+slug+'">'+escape(row[0])+'</a>' for slug,row in auswahl.GROUPS.items())
    guides=''.join('<a href="/'+slug+'">'+escape(row[0])+'</a>' for slug,row in kaufhilfe.GUIDES.items())
    return ('<section id="vergleich" class="shop-secondary" aria-label="Weitere Einkaufshilfen und historische Vorschauen">'
            '<details><summary>Einkaufshilfen &amp; historische Vorschauen</summary>'
            '<p>'+escape(auswahl.DATES)+'</p><nav aria-label="Historische Preisbeispiele">'+historical+'</nav>'
            '<nav aria-label="Einkaufstipps">'+guides+'<a href="/de#tools">Preis- und Reiserechner</a></nav>'
            '<p>Die freiwillige Konzeptstudie ist separat und nur mit Einladungscode zugänglich. '
            '<a href="/study" rel="nofollow">Zur Befragung</a></p></details></section>')

# Optional category-specific generated artwork belongs here after review.
# The list must be empty unless an authorized, relevant local artwork exists.
# Never use an illustration as a merchant product or duplicate the hero image.
OFFER_ILLUSTRATIONS = ()
def offer_illustration_assets():
    return {asset for _,asset,_ in OFFER_ILLUSTRATIONS if re.fullmatch(r"[a-z0-9-]+\.webp",asset) and asset!="hero-shopping.webp"}

def offer_illustrations(offers):
    from html import escape
    categories={o.get("category") for o in offers}
    cards=[]
    for category,asset,label in OFFER_ILLUSTRATIONS:
        if category not in categories or asset not in offer_illustration_assets():
            continue
        if not Path(__file__).with_name("ratgeber").joinpath(asset).is_file():
            continue
        cards.append('<figure style="width:min(100%,220px);margin:0"><img src="/ratgeber/'+escape(asset,quote=True)+'" width="360" height="240" style="width:100%;height:auto;object-fit:contain" loading="lazy" alt="'+escape(label,quote=True)+'"><figcaption>'+escape(label)+' · KI-Illustration, keine Produktdarstellung</figcaption></figure>')
    if not cards: return ''
    return '<aside aria-label="Illustrative Einkaufswelten" style="display:flex;flex-wrap:wrap;gap:10px;margin:12px 0">'+''.join(cards)+'</aside>'

def public_landing():
    from html import escape
    pilot=affiliate_pilot_enabled()
    catalogue=approved_offers(pilot_home=True) if pilot else approved_offers()
    offers=[o for o in catalogue if affiliate_purchase_allowed(o)] if pilot else catalogue
    offers=offers[:PUBLIC_CATALOG_LIMIT]
    live=commercial_ready()
    cats={}
    for o in offers:
        key=o.get("category","other")
        cats.setdefault(key,[]).append(o)
    def label(k): return CATEGORY_NAMES.get(k,k).split(" / ")[0]
    nav='<a href="#produkte" data-department="all">Alle Produkte</a>'+''.join('<a href="#produkte" data-department="'+escape(k,quote=True)+'">'+escape(label(k))+'</a>' for k in sorted(cats))
    hero=homepage_illustration()
    if affiliate_pilot_enabled():
        groups=eligible_department_counts(catalogue)
        nav=pilot_department_nav(groups)
        tiles=department_cards((),pilot=True,groups=groups)
    else:
        tiles=department_cards(offers)
    category_section='<section id="kategorien" class="department-section"><div class="section-title"><div><h2>Entdecke unsere Einkaufswelten</h2><p>Direkt zu den verfügbaren Kategorien.</p></div>'+('<a href="/produkte?buy=1">Alle ansehen →</a>' if affiliate_pilot_enabled() else '<a href="#produkte" data-department="all">Alle ansehen →</a>')+'</div>'+ (CATEGORY_PHOTO_NOTICE if any('class="department-photo"' in card for card in tiles) else '') +'<div class="department-grid">'+''.join(tiles)+'</div></section>' if tiles else ''
    page='<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AC GlobalShop – International shoppen &amp; Preise vergleichen</title><meta name="description" content="Entdecke aktuelle Produkte internationaler Händler. Finde passende Angebote, vergleiche Preise und erkunde unsere Einkaufswelten."><meta name="robots" content="index,follow"><link rel="canonical" href="__SITE__"><meta property="og:url" content="__SITE__"><meta property="og:title" content="AC GlobalShop – Shopping ohne Grenzen"><script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"AC GlobalShop","url":"__SITE__"}</script>'+APP_HEAD+PUBLIC_CATALOG_STYLE+EDITORIAL_STYLE+'</head><body>'
    page+='<div class="topline"><div class="wrap"><span>AC GlobalShop · International Shopping</span><span>EUR € · International</span></div></div><div class="wrap"><header class="header-main"><a href="/" class="brand" aria-label="AC GlobalShop Startseite"><span class="brand-mark">AC</span><span>Global<em>Shop</em></span></a><form id="mast-search" class="mast-search" action="#produkte"><input id="mast-query" type="search" aria-label="Produkte suchen" placeholder="Was suchst du? Produkte, Marken, Händler …"><button type="submit">Suchen</button></form><div class="mast-actions"><a href="#produkte">Produkte</a><a href="#ac-app">Preisrechner</a></div></header><nav class="department-nav" aria-label="Produktkategorien">'+nav+'</nav><main>'
    page+='<section class="hero-market"><div><div class="hero-eyebrow">SHOPPING OHNE GRENZEN</div><h1>Entdecken.<br>Vergleichen.<br>Auswählen.</h1><p>Eine Welt voller Produkte – entdecke aktuelle Preise und Angebote internationaler Händler an einem Ort.</p><a class="hero-cta" href="#produkte">Jetzt Produkte entdecken <span aria-hidden="true">→</span></a></div>'+hero+'</section>'
    page+='<div class="trustline"><div><strong>Originale Händlerdaten</strong><span>Produkte &amp; Preise aus den Datenfeeds</span></div><div><strong>Internationale Auswahl</strong><span>Mehrere Händler und Märkte</span></div><div><strong>Transparent vergleichen</strong><span>Versand und Zielmarkt beachten</span></div></div>'
    if affiliate_pilot_enabled(): page+='<aside class="editorial-note">Ausgewählte Partnerangebote: Kauf beim Händler. Andere Produkte bleiben Vorschau.</aside>'
    elif not live: page+='<aside class="editorial-note">Produktvorschau · Kaufvermittlung nach kommerzieller Freischaltung. In Vorbereitung sind ausschließlich die Kauf- und Provisionsfunktionen.</aside>'
    page+=public_catalog(catalogue,category_section=category_section)+international_catalog_link() if pilot else category_section+international_catalog_link()+public_catalog()
    if affiliate_pilot_enabled(): page+=secondary_shop_resources()+'<details class="shop-secondary"><summary>Weitere Rechner, Kaufberatung und Projektfilme</summary>'
    page+='<section class="utility-zone"><h2>Hilfreich vor dem Kauf</h2><p>Vergleiche den Gesamtpreis einschließlich Versand und nutze unsere Einkaufshilfen.</p>'+APP_PANEL+'</section>'
    # Keep legacy project films accessible in a secondary section; no distracting old ads in the hero.
    page+='<section class="films" aria-labelledby="film-title"><h2 id="film-title">Über AC GlobalShop</h2><details><summary>Projektfilme (DE / EN)</summary><div class="film-grid"><article class="film-card"><h3>Deutsch</h3><a class="film-link" href="https://static.metricool.com/planner/202612/8755326-file-11395565247585051582.mp4" target="_blank" rel="noopener noreferrer">Film ansehen</a></article><article class="film-card"><h3>English</h3><a class="film-link" href="https://static.metricool.com/planner/202612/8755326-file-4693082320010571927.mp4" target="_blank" rel="noopener noreferrer">Watch film</a></article></div></details></section>'
    if affiliate_pilot_enabled(): page+='</details>'
    page+='<section class="notice"><p>Preise und Verfügbarkeit können sich ändern. Maßgeblich sind die Angaben des jeweiligen Händlers. Die Bilder der Produkte stammen aus den Händlerdaten.</p></section></main><footer><strong>© AC GlobalShop</strong><a href="#produkte">Produkte</a><a href="#ratgeber">Kaufberatung</a><a href="/login" rel="nofollow">Owner login</a></footer></div>'+EDITORIAL_SCRIPT+'</body></html>'
    if affiliate_pilot_enabled():
        page=page.replace('id="mast-search" class="mast-search" action="#produkte"><input id="mast-query" type="search"', 'id="mast-global-search" class="mast-search" method="get" action="/produkte"><input type="hidden" name="buy" value="1"><input id="mast-query" name="q" type="search"',1)
        page=page.replace('<div class="mast-actions"><a href="#produkte">Produkte</a>', '<div class="mast-actions"><a href="/produkte?buy=1">Kaufbare Angebote</a>',1)
        page=page.replace('Entdecken.<br>Vergleichen.<br>Auswählen.','Finden.<br>Vergleichen.<br>Kaufen.',1)
        page=page.replace('Eine Welt voller Produkte – entdecke aktuelle Preise und Angebote internationaler Händler an einem Ort.','Entdecke aktuell kaufbare Angebote. Vergleiche Preise und Lieferinformationen und kaufe direkt beim jeweiligen Händler.',1)
        page=page.replace('<a class="hero-cta" href="#produkte">Jetzt Produkte entdecken','<a class="hero-cta" href="/produkte?buy=1">Kaufbare Angebote ansehen',1)
        page=page.replace('<h2 id="products-title">Entdecke aktuelle Produkte</h2>','<h2 id="products-title">Aktuell kaufbare Partnerangebote</h2>',1)
        page=page.replace(' EUR-Produkte und internationale Angebote durchsuchen →',' kaufbaren Partnerangebote durchsuchen →',1)
        page=page.replace('Ausgewählte Partnerangebote: Kauf beim Händler. Andere Produkte bleiben Vorschau.','Kauf und Zahlung direkt beim jeweiligen Händler. Weitere Produkte findest du im getrennten Vorschaukatalog.',1)
    verification=os.getenv("GOOGLE_SITE_VERIFICATION","")
    if re.fullmatch(r"[a-zA-Z0-9_-]{10,160}",verification): page=page.replace("</head>",'<meta name="google-site-verification" content="'+verification+'"></head>',1)
    page=add_guides(page)
    if affiliate_pilot_enabled():
        page=page.replace('</body>', '''<script>(function(){function reveal(){let id=location.hash.slice(1),node=document.getElementById(id);if(!node)return;for(let p=node.parentElement;p;p=p.parentElement){if(p.tagName==='DETAILS')p.open=true}}window.addEventListener('hashchange',reveal);reveal()})();</script></body>''',1)
    return home_language_navigation(page).replace("__SITE__",PUBLIC_URL).encode()

def study_catalog_landing():
    """Public, read-only preview using approved feed rows; study and payment locks stay active."""
    from html import escape
    pilot=affiliate_pilot_enabled()
    catalogue=approved_offers(pilot_home=True) if pilot else approved_offers()
    all_offers=catalogue[:PUBLIC_CATALOG_LIMIT]
    offers=[o for o in all_offers if affiliate_purchase_allowed(o)] if pilot else all_offers
    if not all_offers and not pilot:
        fallback=study_info_page()
        fallback=re.sub(rb'<section class="hero-market">.*?</section>',lambda _:preview_campaign().encode(),fallback,count=1,flags=re.S)
        fallback=fallback.replace(b'</head>',PREVIEW_CAMPAIGN_CSS.encode()+b'</head>',1)
        return (fallback.replace(b'</main>',(auswahl.home()+international_catalog_link()).encode()+b'</main>',1)
                .replace('Kein öffentlicher Produktkatalog, keine'.encode(), b'Preisbeispiele zum Vergleich. Keine'))
    cats={}
    for o in offers:
        cats.setdefault(o.get("category","other"),[]).append(o)
    def label(k): return CATEGORY_NAMES.get(k,k).split(" / ")[0]
    nav='<a href="#produkte" data-department="all">Alle Produkte</a>'+''.join('<a href="#produkte" data-department="'+escape(k,quote=True)+'">'+escape(label(k))+'</a>' for k in sorted(cats))
    if pilot:
        groups=eligible_department_counts(catalogue)
        nav=pilot_department_nav(groups)
        tiles=department_cards((),pilot=True,groups=groups)
    else:
        tiles=department_cards(offers)
    page='<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AC GlobalShop – Produktvorschau und Preisvergleich</title><meta name="description" content="AC GlobalShop: unverbindliche Produktvorschau mit Informationen aus zugelassenen Händlerdaten. Konzeptstudie ohne Kaufvermittlung, Bestellungen oder Zahlungen."><meta name="robots" content="index,follow"><link rel="canonical" href="__SITE__"><meta property="og:title" content="AC GlobalShop – Produktvorschau"><meta property="og:url" content="__SITE__"><meta name="theme-color" content="#13253c">'+PUBLIC_CATALOG_STYLE+EDITORIAL_STYLE+'</head><body>'
    page+='<div class="topline"><div class="wrap"><span>AC GlobalShop · International Shopping</span><span>Deutschland · Produktvorschau / Konzeptstudie</span></div></div><div class="wrap"><header class="header-main"><a href="/" class="brand" aria-label="AC GlobalShop Startseite"><span class="brand-mark">AC</span><span>Global<em>Shop</em></span></a><form id="mast-search" class="mast-search" action="#produkte"><input id="mast-query" type="search" aria-label="Produkte suchen" placeholder="Was suchst du? Produkte, Marken, Händler …"><button type="submit">Suchen</button></form><div class="mast-actions"><a href="#produkte">Produkte</a><a href="/study" rel="nofollow">Befragung</a></div></header><nav class="department-nav" aria-label="Produktkategorien">'+nav+'</nav><main>'
    if pilot:
        page=page.replace('Produktvorschau und Preisvergleich','Produkte entdecken und Preise vergleichen',1).replace('AC GlobalShop: unverbindliche Produktvorschau mit Informationen aus zugelassenen Händlerdaten. Konzeptstudie ohne Kaufvermittlung, Bestellungen oder Zahlungen.','Entdecke aktuelle Angebote, vergleiche Preise und Lieferinformationen. Kauf und Zahlung erfolgen beim jeweiligen Händler.',1).replace('Deutschland · Produktvorschau / Konzeptstudie','International shoppen · Angebote vergleichen',1).replace('AC GlobalShop – Produktvorschau','AC GlobalShop – Angebote vergleichen',1)
        page=page.replace('id="mast-search" class="mast-search" action="#produkte"><input id="mast-query" type="search"','id="mast-global-search" class="mast-search" method="get" action="/produkte"><input type="hidden" name="buy" value="1"><input id="mast-query" name="q" type="search"',1)
        page=page.replace('<div class="mast-actions"><a href="#produkte">Produkte</a><a href="/study" rel="nofollow">Befragung</a></div>','<div class="mast-actions"><a href="/produkte?buy=1">Angebote</a><a href="#kategorien">Kategorien</a></div>',1)
        hero=homepage_illustration()
        page+='<section class="hero-market"><div><div class="hero-eyebrow">SHOPPING OHNE GRENZEN</div><h1>Finden.<br>Vergleichen.<br>Kaufen.</h1><p>Entdecke die passenden Produkte, aktuelle Preise und Lieferinformationen. Wähle dein Angebot und bestelle beim Händler.</p><a class="hero-cta" href="/produkte?buy=1">Kaufbare Angebote ansehen <span aria-hidden="true">→</span></a><p style="font-size:.82rem;margin:14px 0 0">Werbung · Bei einem qualifizierten Kauf können wir eine Provision erhalten. Kauf und Zahlung beim jeweiligen Händler.</p></div>'+hero+'</section>'
    else:
        page+='<aside class="editorial-note"><strong>Unverbindliche Produktvorschau · Nichtkommerzielle Konzeptstudie.</strong> Produktinformationen und Preise dienen ausschließlich der Ansicht und dem Vergleich. Keine Kaufangebote durch AC GlobalShop, Bestellungen, Händlerweiterleitungen, Affiliate-Links oder Zahlungen.</aside>'
        page+=preview_campaign(len(offers))
    page+='<div class="trustline"><div><strong>Originale Händlerdaten</strong><span>Produkte &amp; Preise aus den Datenfeeds</span></div><div><strong>'+('Kauf beim Partner' if affiliate_pilot_enabled() else 'Produktvorschau')+'</strong><span>'+('Bestellung und Versand beim Händler' if affiliate_pilot_enabled() else 'Keine Bestellungen')+'</span></div><div><strong>Transparent vergleichen</strong><span>Versand und Datenstand beachten</span></div></div>'
    if not pilot: page+=auswahl.home()
    category_section='<section id="kategorien" class="department-section"><div class="section-title"><div><h2>Entdecke unsere Einkaufswelten</h2><p>Produktkategorien zur unverbindlichen Ansicht.</p></div>'+('<a href="/produkte?buy=1">Alle ansehen →</a>' if pilot else '<a href="#produkte" data-department="all">Alle ansehen →</a>')+'</div>'+ (CATEGORY_PHOTO_NOTICE if any('class="department-photo"' in card for card in tiles) else '') +'<div class="department-grid">'+''.join(tiles)+'</div></section>' if tiles else ''
    if not pilot: page+=category_section
    if pilot:
        page+=public_catalog(offers,category_section=category_section).replace('<h2 id="products-title">Entdecke aktuelle Produkte</h2>','<h2 id="products-title">Aktuelle Angebote</h2>',1).replace(' EUR-Produkte und internationale Angebote durchsuchen →',' kaufbaren Angebote durchsuchen →',1)
        page+=international_catalog_link()+secondary_shop_resources()
        page=page.replace('Produktkategorien zur unverbindlichen Ansicht.','Finde aktuell kaufbare Produkte nach Kategorie.',1)
    else:
        page+=kaufhilfe.nav()
        page+=international_catalog_link()+public_catalog(offers).replace('<div class="live-product-grid" id="product-grid">',auswahl.search_results()+'<div class="live-product-grid" id="product-grid">',1)
    if not pilot: page+='<section class="utility-zone"><h2>Freiwillige Konzeptstudie</h2><p>Die Befragung bleibt separat und ist nur mit Einladungscode zugänglich.</p><a class="hero-cta" href="/study" rel="nofollow">Zur Befragung →</a></section>'
    page+='<section class="notice"><p>Preise und Verfügbarkeit können sich ändern. Maßgeblich sind die Angaben des jeweiligen Händlers. Die Produktbilder stammen aus zugelassenen Händlerdaten.</p></section></main><footer><strong>© AC GlobalShop</strong><a href="#produkte">Produkte</a><a href="/study" rel="nofollow">Befragung</a></footer></div>'+EDITORIAL_SCRIPT+'</body></html>'
    verification=os.getenv("GOOGLE_SITE_VERIFICATION","")
    if re.fullmatch(r"[a-zA-Z0-9_-]{10,160}",verification): page=page.replace("</head>",'<meta name="google-site-verification" content="'+verification+'"></head>',1)
    if pilot: page=page.replace("</head>","<style>"+europe.SHOP_BACKDROP_CSS+"</style></head>",1)
    return home_language_navigation(page).replace("</head>",PREVIEW_CAMPAIGN_CSS+"</head>",1).replace("__SITE__",PUBLIC_URL).encode()

# The sitemap must never block on the external catalogue's initial download.
# A bounded last-known-public URL snapshot bridges a cold start. It is replaced
# only after a successful refresh, and never implies that a product is available.
_SITEMAP_SNAPSHOT=Path(os.getenv("TMPDIR","/tmp"))/"ac-globalshop-sitemap-ids.txt"
_SITEMAP_SEED=Path(__file__).with_name("sitemap-seed.txt")

def save_sitemap_snapshot():
    if not study_mode() or os.getenv("AC_CATALOG_APPROVED")!="yes" or not awin_configured():
        return
    state=sync_status().get("networks",{}).get("awin",{}).get("state")
    if state!="ok": return
    ids=sorted({product_path(o).rsplit("/",1)[-1] for o in approved_offers(scope="all")})
    import tempfile
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=_SITEMAP_SNAPSHOT.parent,delete=False) as f:
            tmp=Path(f.name)
            f.write(datetime.now(timezone.utc).isoformat()+"\n"+"\n".join(ids)+"\n")
        os.replace(tmp,_SITEMAP_SNAPSHOT)
    finally:
        if tmp is not None and tmp.exists(): tmp.unlink()

def startup_sitemap_ids():
    if not study_mode() or os.getenv("AC_CATALOG_APPROVED")!="yes" or not awin_configured() or _first_sync_complete.is_set():
        return []
    for path in (_SITEMAP_SNAPSHOT,_SITEMAP_SEED):
        try:
            snapshot_limit=1000+25*(PUBLIC_CATALOG_LIMIT+INTERNATIONAL_LIMIT)
            with path.open(encoding="utf-8") as f: raw=f.read(snapshot_limit+1)
            if len(raw)>snapshot_limit: continue
            stamp,*ids=raw.splitlines()
            dt=datetime.fromisoformat(stamp)
            now=datetime.now(timezone.utc)
            if not now-timedelta(hours=24)<=dt<=now+timedelta(minutes=5): continue
            return sorted({i for i in ids[:PUBLIC_CATALOG_LIMIT+INTERNATIONAL_LIMIT] if re.fullmatch(r"[a-f0-9]{24}",i)})
        except (OSError,ValueError,TypeError): continue
    return []

# This is a private local file, not a public route or a repository asset.
# It is usable only in the same approved, non-commercial preview configuration.
_PREVIEW_CACHE=Path(os.getenv("TMPDIR","/tmp"))/"ac-globalshop-preview-cache.json"
_PREVIEW_CACHE_LIMIT=24_000_000
_PREVIEW_CACHE_FIELDS=("network","market","merchant_id","gtin","offer_id","title","shop","category","price_cents","shipping_cents","currency","url","image_url","image_urls","brand","checked_at","_member")

def preview_cache_key():
    if not study_mode() or commercial_ready() or os.getenv("AC_CATALOG_APPROVED")!="yes" or not awin_configured(): return None
    keys=("AC_AWIN_MERCHANT_ID","AC_AWIN_FEED_URL","Awin Product Feed","AC_AWIN_FEEDS_JSON","AC_TARGET_GTINS_JSON","AC_APPROVED_LINK_HOSTS","AC_PREVIEW_IMAGE_HOSTS","AC_PREVIEW_LEGAL_APPROVED")
    return hashlib.sha256(json.dumps([os.getenv(k,"") for k in keys],separators=(",",":")).encode()).hexdigest()

def save_preview_cache():
    key=preview_cache_key()
    with _sync_lock:
        state=_sync_state["awin"].get("state")
        rows=list(_sync_rows["awin"])
    if not key or not rows:
        _PREVIEW_CACHE.unlink(missing_ok=True)
        return
    if state!="ok": return
    import tempfile
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=_PREVIEW_CACHE.parent,delete=False) as f:
            tmp=Path(f.name)
            json.dump({"key":key,"saved_at":datetime.now(timezone.utc).isoformat(),"rows":[{k:o[k] for k in _PREVIEW_CACHE_FIELDS if k in o} for o in rows[:PUBLIC_CATALOG_LIMIT+INTERNATIONAL_LIMIT]]},f,ensure_ascii=False,separators=(",",":"))
        if tmp.stat().st_size<=_PREVIEW_CACHE_LIMIT: os.replace(tmp,_PREVIEW_CACHE)
    finally:
        if tmp is not None and tmp.exists(): tmp.unlink()

def restore_preview_cache():
    key=preview_cache_key()
    if not key: return False
    try:
        with _PREVIEW_CACHE.open(encoding="utf-8") as f: raw=f.read(_PREVIEW_CACHE_LIMIT+1)
        if len(raw)>_PREVIEW_CACHE_LIMIT: return False
        saved=json.loads(raw); stamp=catalog_timestamp(saved.get("saved_at")); now=datetime.now(timezone.utc)
        if saved.get("key")!=key or not stamp or not now-timedelta(hours=6)<=stamp<=now+timedelta(minutes=5): return False
        rows=saved.get("rows",[])
        if not isinstance(rows,list) or not 0<len(rows)<=PUBLIC_CATALOG_LIMIT+INTERNATIONAL_LIMIT: return False
        # Every row still passes the existing approval, link, market, price,
        # and individual freshness filters before it is rendered. Never restore
        # membership as a commercial entitlement; commercial forwarding is off.
        rows=[dict(o,_member=False) for o in rows if isinstance(o,dict) and (checked:=catalog_timestamp(o.get("checked_at"))) and now-timedelta(hours=24)<=checked<=now+timedelta(minutes=5)]
        if not rows: return False
        with _sync_lock:
            _sync_rows["awin"]=rows
            _sync_state["awin"]={"state":"cached","count":len(rows),"updated_at":stamp.isoformat()}
        print("preview_cache_restored",len(rows),flush=True)
        return True
    except (OSError,ValueError,TypeError,AttributeError): return False

# Public preview detail lookup keeps only one immutable validated generation.
# Product requests no longer re-validate thousands of rows on every URL.
_product_index_lock=threading.Lock()
_product_index=None

def build_product_index():
    global _product_index
    key=preview_cache_key() if awin_merchant()=="auto" else None
    if not key: return None
    with _product_index_lock:
        with _sync_lock: source=_sync_rows["awin"]
        now=datetime.now(timezone.utc)
        if _product_index is not None and _product_index[0] is source and _product_index[1]==key and now<_product_index[2]:
            return _product_index
        # Release the old normalized rows before creating the replacement.
        _product_index=None
        catalogue=approved_offers(scope="all")
        if not catalogue: return None
        paths={}; related={}; matches={}; expiry=now+timedelta(minutes=15)
        for row in catalogue:
            path=product_path(row)
            paths.setdefault(path,row)
            group=related.setdefault((row["category"],row["market"],row["currency"]),[])
            if len(group)<5: group.append(row)
            g=row.get("gtin","")
            if gtin_ok(g): matches.setdefault((g.zfill(14),row["market"],row["currency"]),[]).append(row)
            stamp=catalog_timestamp(row.get("checked_at"))
            if stamp: expiry=min(expiry,stamp+timedelta(hours=24))
        # A concurrent source refresh/revocation must never publish an old index.
        with _sync_lock:
            if _sync_rows["awin"] is not source: return None
        if preview_cache_key()!=key or datetime.now(timezone.utc)>=expiry: return None
        _product_index=(source,key,expiry,paths,related,matches)
        return _product_index

def lookup_product(path):
    index=build_product_index()
    if index is None:
        rows=approved_offers(scope="all")
        return bool(rows),next((p for p in rows if product_path(p)==path),None),rows,rows
    _,_,_,paths,related,matches=index
    row=paths.get(path)
    if row is None: return bool(paths),None,[],[]
    g=row.get("gtin","")
    matched=matches.get((g.zfill(14),row["market"],row["currency"]),[]) if gtin_ok(g) else []
    return True,row,related.get((row["category"],row["market"],row["currency"]),[]),matched

def catalog_pending(timeout=0):
    if os.getenv("AC_CATALOG_APPROVED")!="yes" or not awin_configured(): return False
    if study_mode() and not commercial_ready() and sync_status().get("networks",{}).get("awin",{}).get("state") in ("cached","warming"): return False
    return not _first_sync_complete.wait(timeout=timeout)

def public_sitemap(startup_ids=(), include_images=True):
    from xml.etree.ElementTree import Element, SubElement, tostring
    root=Element("urlset",{"xmlns":"http://www.sitemaps.org/schemas/sitemap/0.9","xmlns:image":"http://www.google.com/schemas/sitemap-image/1.1"})
    SubElement(SubElement(root,"url"),"loc").text=PUBLIC_URL
    guides=[*europe.LANGS, *kaufhilfe.GUIDES, *auswahl.GROUPS, *("vergleich/"+k for k in auswahl.BY_ID), "produkte"] if study_mode() else []
    if preview_legal_ready(): guides.extend(path.lstrip("/") for path in PREVIEW_LEGAL_ROUTES)
    for guide in guides:
        SubElement(SubElement(root,"url"),"loc").text=PUBLIC_URL+guide
    paths=set()
    offers=approved_offers(scope="all")
    if any(o.get("currency") in INTERNATIONAL_CURRENCIES for o in offers):
        SubElement(SubElement(root,"url"),"loc").text=PUBLIC_URL+"international"
        guides.append("international")
    for o in offers:
        path=product_path(o)
        if path in paths: continue
        paths.add(path)
        node=SubElement(root,"url")
        SubElement(node,"loc").text=PUBLIC_URL.rstrip("/")+path
        # Feed timestamps reflect the supplier's data, not arbitrary page edits.
        # Do not publish an invented lastmod.
        if include_images:
            for picture in preview_image_list(o):
                SubElement(SubElement(node,"image:image"),"image:loc").text=picture
    # Use the URL-only snapshot only if the current import has no approved rows
    # yet. No images or price data are reused; the live catalogue remains authoritative.
    if not paths and not _first_sync_complete.is_set():
        for product_id in startup_ids:
            path="/product/"+product_id
            if path in paths: continue
            paths.add(path)
            SubElement(SubElement(root,"url"),"loc").text=PUBLIC_URL.rstrip("/")+path
    print("public_sitemap "+json.dumps({"product_urls":len(paths),"total_urls":len(paths)+1+len(guides),"sync_ready":_first_sync_complete.is_set()}),flush=True)
    return tostring(root,encoding="utf-8",xml_declaration=True)

def product_summary(o):
    title=o["title"]
    category=CATEGORY_NAMES.get(o["category"],o["category"]).split(" / ",1)[0]
    market=str(o.get("market","DE"))
    text=title+" – "+category+". Händler: "+o["shop"]+" ("+market+"). Preis und Versandinformationen."
    return text

def product_search_metadata(o):
    from html import escape
    canonical=PUBLIC_URL.rstrip("/")+product_path(o)
    images=preview_image_list(o)
    # Product snippets can describe third-party merchant prices even when
    # checkout is disabled. Only current, approved catalog rows reach this page.
    # Do not claim stock, ratings, discounts or that AC GlobalShop is the seller.
    data={"@context":"https://schema.org","@type":"Product","name":o["title"],"url":canonical,"image":images,"category":CATEGORY_NAMES.get(o["category"],o["category"]),"description":o.get("supplier_description") or product_summary(o)}
    checked=catalog_timestamp(o.get("checked_at"))
    now=datetime.now(timezone.utc)
    price=o.get("price_cents")
    if not offer_access_blocked(o) and checked and now-timedelta(hours=24)<=checked<=now+timedelta(minutes=5) and o.get("currency") in (INTERNATIONAL_CURRENCIES|{"EUR"}) and type(price) is int and 0<price<=100000000:
        data["offers"] = {
            "@type": "Offer", "priceCurrency": o["currency"],
            "price": format(Decimal(price) / 100, ".2f"),
            "seller": {"@type": "Organization", "name": o["shop"]},
        }
        # In study mode there is no purchase or merchant forwarding URL.
        if commercial_ready(): data["offers"]["url"]=canonical
    if o.get("brand"): data["brand"]={"@type":"Brand","name":o["brand"]}
    if gtin_ok(o.get("gtin","")): data["gtin"]=o["gtin"]
    # Escape HTML-significant characters within JSON-LD, including script terminators.
    serialized=json.dumps(data,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    og='<meta property="og:type" content="website"><meta property="og:title" content="'+escape(o["title"]+" | AC GlobalShop",quote=True)+'"><meta property="og:url" content="'+escape(canonical,quote=True)+'">'
    if images: og+='<meta property="og:image" content="'+escape(images[0],quote=True)+'">'
    catalog_url=PUBLIC_URL+("produkte" if o.get("currency")=="EUR" else "international")
    breadcrumbs={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"AC GlobalShop","item":PUBLIC_URL},
        {"@type":"ListItem","position":2,"name":"Produktkatalog" if o.get("currency")=="EUR" else "Internationale Angebote","item":catalog_url},
        {"@type":"ListItem","position":3,"name":o["title"],"item":canonical}]}
    trail=json.dumps(breadcrumbs,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return og+'<script type="application/ld+json">'+serialized+'</script><script type="application/ld+json">'+trail+'</script>'

def offer_money(o, cents):
    from html import escape
    if type(cents) is not int or cents<0: return "Nicht angegeben"
    return f"{cents//100},{cents%100:02d} "+("€" if o.get("currency")=="EUR" else escape(str(o.get("currency",""))))

# ROCKBROS published German shipping policy, verified 2026-12-24.
# The merchant applies the same standard Germany tariff from EU and China.
# It is a calculation scenario, not a cart/checkout quote. Do not mutate feed costs.
ROCKBROS_SHIPPING_POLICY_URL="https://rockbrosbike.de/pages/versandbedingungen"
# BESHAP published rates for Germany; verified 2026-12-24. No affiliate entitlement implied.
BESHAP_SHIPPING_POLICY_URL="https://www.beshap.com/pages/politique-de-livraison-et-d-expedition"

def shipping_destination(o):
    return o.get("shipping_country") if o.get("shipping_country") in ("DE","AT") else None

def scoped_shipping_cents(o):
    ship=o.get("shipping_cents")
    return ship if shipping_destination(o) and type(ship) is int and ship>=0 else None

def shipping_quote(o):
    checked=datetime(2026,12,24,tzinfo=timezone.utc)
    now=datetime.now(timezone.utc)
    rockbros=(o.get("merchant_id")=="122456" and o.get("market")=="DE"
              and o.get("currency")=="EUR")
    policy_current=rockbros and checked<=now<=checked+timedelta(days=7)
    holiday=policy_current and now.astimezone(ZoneInfo("Europe/Berlin")).date()<=checked.date()+timedelta(days=3)
    country=o.get("shipping_country")
    destination={"DE":"Deutschland","AT":"Österreich"}.get(country,"Lieferland beim Händler prüfen")
    ship=o.get("shipping_cents"); price=o.get("price_cents")
    known=type(ship) is int and ship>=0 and type(price) is int and price>0
    if known and shipping_destination(o):
        prefix="Ab " if rockbros else ""
        return dict(mode="feed",shipping=prefix+offer_money(o,ship),total=prefix+offer_money(o,price+ship),
                    shipping_label="Versand laut Händlerdaten",total_label="Gesamtpreis (1 Stück)",
                    destination=destination,note="Versandpreis und Lieferland beim Händler bestätigen.",
                    policy_current=policy_current,holiday=holiday)
    beshap=(o.get("shop","").strip().casefold()=="beshap (fr)" and o.get("market")=="FR" and o.get("currency")=="EUR")
    if beshap and checked<=now<=checked+timedelta(days=7) and country in (None,"","DE") and type(price) is int and 0<price<10000:
        return dict(mode="beshap_policy", shipping="6,99 € (Abholstelle) / 8,99 € (Express)",
                    total=offer_money(o,price+699)+" / "+offer_money(o,price+899),
                    shipping_label="Versand nach Deutschland",total_label="Gesamtpreis geschätzt (1 Stück)",
                    destination="Deutschland",note="Rechenbeispiel mit Händlerpreis und veröffentlichtem Tarif; Abholstelle bzw. Express. Aktionen, Warenkorb und Feiertage können abweichen.",policy_current=True,holiday=False)
    # Known complete bikes / explicitly oversized products have separate rates.
    special=bool(re.search(r"\b(?:komplettrad|sperrgut|großgerät|e-bike|faltrad|kinderfahrrad|gravelbike|mountainbike|rennrad)\b",str(o.get("title","")),re.I))
    if policy_current and o.get("_member") is True and country in (None,"","DE") and type(price) is int and price>0 and not special:
        shipping=499 if price<5900 else 0
        return dict(mode="standard",shipping=offer_money(o,shipping),total=offer_money(o,price+shipping),
                    shipping_label="Versand (Standard, DE)",total_label="Gesamtpreis geschätzt (1 Stück)",
                    destination="Deutschland",note="Rechenbeispiel nach Händler-Standardtarif. Sonderversand, Sperrgut und Warenkorb können abweichen.",
                    policy_current=True,holiday=holiday)
    if known:
        return dict(mode="unscoped_feed",shipping=offer_money(o,ship)+" (Lieferland offen)",
                    total="Nicht bestätigt – Lieferland fehlt",
                    shipping_label="Unbestätigte Versandangabe",total_label="Gesamtpreis (1 Stück)",
                    destination=destination,note="Der Händler-Feed nennt einen Versandbetrag ohne bestätigtes Zielland. Kein verbindlicher Gesamtpreis.",
                    policy_current=policy_current,holiday=holiday)
    return dict(mode="unknown",shipping="Beim Händler berechnen",total="Nicht berechenbar – Versandkosten fehlen",
                shipping_label="Versand",total_label="Gesamtpreis (1 Stück)",destination=destination,
                note="Abhängig von Produkt, Zielgebiet und Versandoption.",policy_current=policy_current,holiday=holiday)

def shipping_card_html(o):
    return europe.compact_shipping_html(shipping_quote(o),"de")

def shipping_summary(o):
    from html import escape
    money=lambda amount: offer_money(o,amount)
    q=shipping_quote(o)
    stock=offer_access_notice(o,"de") or ("Auf Lager (laut Händlerdaten)" if o.get("stock_status")=="in_stock" else "Beim Händler prüfen")
    carrier=escape(verified_text(o.get("shipping_method"),80)) or "Beim Händler wählen"
    delivery=escape(verified_text(o.get("delivery_time"),80)) or "Noch nicht angegeben"
    rockbros=o.get("merchant_id")=="122456" and o.get("market")=="DE" and o.get("currency")=="EUR"
    if rockbros and not o.get("shipping_method"): carrier="Mögliche Versandpartner: DHL, Hermes, UPS u. a."
    if rockbros and q["policy_current"] and not o.get("delivery_time"):delivery="Standard EU-Lager: meist 2–3 Werktage nach Versand"
    if q["mode"]=="beshap_policy":
        carrier="Abholstelle / Express-Hauszustellung"
        delivery="2–3 / 1–2 Werktage nach Versand (Händlerangabe)"
    if q["holiday"]: delivery+=". EU-Lager: Versand wieder ab 28.12."
    rows=[("Warenpreis",money(o.get("price_cents"))),(q["shipping_label"],q["shipping"]),(q["total_label"],q["total"]),("Lieferziel",escape(q["destination"])),("Versandart",carrier),("Lieferzeit",delivery),("Verfügbarkeit",stock),("Versandland / Lager","Nicht produktbezogen bestätigt")]
    parts=['<section class="shipping-summary" aria-label="Preis und Versand"><h2>Preis und Versand im Überblick</h2><dl>']
    for i,(label,value) in enumerate(rows):
        parts.append('<div'+(' class="shipping-total"' if i==2 else '')+'><dt>'+escape(label)+'</dt><dd>'+value+'</dd></div>')
    parts.append('</dl><p class="shipping-note">'+escape(q["note"])+'</p>')
    if rockbros:
        if q["policy_current"]:
            parts.append('<div class="shipping-policy"><strong>Standardversand nach Deutschland (Händlerangabe)</strong><p>Unter 59 € Warenwert: 4,99 €; ab 59 €: 0,00 €. Bei Versand aus dem EU-Lager meist 2–3 Werktage nach Versand. Sperrgut, Kompletträder, Vorbestellungen und andere Warenkörbe können abweichen.</p>')
            if q["holiday"]:parts.append('<p><strong>Feiertage:</strong> EU-Lager versendet erst wieder ab 28.12.2026 (Händlerangabe).</p>')
            parts.append('<small>Stand: 24.12.2026 · Preise und Lieferoptionen im Händler-Checkout maßgeblich.</small></div>')
        parts.append('<p><a href="'+ROCKBROS_SHIPPING_POLICY_URL+'" target="_blank" rel="noopener noreferrer">Versandbedingungen von ROCKBROS</a></p>')
    if q["mode"]=="beshap_policy":
        parts.append('<p><a href="'+BESHAP_SHIPPING_POLICY_URL+'" target="_blank" rel="noopener noreferrer">Versandbedingungen von BESHAP</a> · Stand: 24.12.2026</p>')
    if o.get("shop","").strip().casefold()=="sinocare" and q["mode"]=="unscoped_feed" and datetime(2026,12,24,tzinfo=timezone.utc)<=datetime.now(timezone.utc)<=datetime(2026,12,31,tzinfo=timezone.utc):
        parts.append('<div class="shipping-policy"><strong>Sinocare – Hinweise für Deutschland</strong><p>Deutschland wird laut Händler beliefert; kostenloser Versand ist für viele Länder angegeben, nicht für diese konkrete Bestellung bestätigt. Lieferfristen für Deutschland unterscheiden sich je nach Versandweg (veröffentlichte Angaben 5–15 Werktage). Verbindlich sind Ziel, Tarif und Frist im Händler-Checkout.</p><small>Stand: 24.12.2026 · <a href="https://en.sinocare.com/pages/shipping-policy" target="_blank" rel="noopener noreferrer">Versandbedingungen</a></small></div>')
    parts.append('<p class="shipping-note">Die tatsächlichen Versandkosten, Lieferzeit und Verfügbarkeit hängen vom Artikel und Lieferland ab. Maßgeblich ist die Bestellung beim Händler.</p></section>')
    return ''.join(parts)

def verified_offer_costs(o, catalogue, include_summary=True):
    from html import escape
    money=lambda amount: offer_money(o,amount)
    parts=[shipping_summary(o)] if include_summary else []
    parts.append('<section class="comparison-details" aria-label="Preisvergleich"><h2>Preisvergleich</h2>')
    g=o.get("gtin","")
    same={}
    if gtin_ok(g):
        for p in catalogue:
            if offer_access_blocked(p): continue
            pg=p.get("gtin","")
            if not gtin_ok(pg) or pg.zfill(14)!=g.zfill(14) or p.get("market")!=o.get("market") or p.get("currency")!=o.get("currency"): continue
            seller=" ".join(p["shop"].casefold().split())
            if seller not in same or p["checked_at"]>same[seller]["checked_at"]: same[seller]=p
    if len(same)>1:
        destinations={shipping_destination(p) for p in same.values()}
        comparable_destination=len(destinations)==1 and None not in destinations
        def ordering(p):
            sh=scoped_shipping_cents(p)
            return (sh is None,p["price_cents"]+(sh or 0)) if comparable_destination else (False,p["price_cents"])
        parts.append('<h3>Weitere Händler für dieselbe GTIN im selben Markt</h3><ul>')
        for p in sorted(same.values(),key=ordering)[:8]:
            sh=scoped_shipping_cents(p)
            total=money(p["price_cents"]+sh)+" ("+escape(shipping_destination(p))+")" if sh is not None else "Gesamtbetrag unbekannt"
            parts.append('<li><a href="'+product_path(p)+'">'+escape(p["shop"])+'</a>: '+money(p["price_cents"])+' · Versand '+money(sh)+' · '+total+'</li>')
        parts.append('</ul><p>Nur exakt übereinstimmende Produktkennungen vergleichen. Gesamtkosten sind nur bei gleichem bestätigtem Zielland vergleichbar. Keine Aussage über Angebote ausserhalb des Katalogs.</p>')
    else:
        parts.append('<p>In diesem Markt ist kein zweiter eindeutig übereinstimmender Händlerpreis verfügbar. Ein niedrigster Marktpreis kann deshalb nicht bestätigt werden.</p>')
    parts.append('<p><a href="/produkte">Alle Händlerangebote durchsuchen</a></p></section>')
    return ''.join(parts)

# Original buying guidance for exact, currently eligible ROCKBROS variants.
# Manufacturer specifications checked against the exact SKU/GTIN on 2026-12-25.
# Never infer fit, protection certification, stock, or shipping from these static notes.
def verified_bottle_variant(o):
    # Exact public identity, approved authenticated merchant market and retailer variant.
    if str(o.get("gtin",""))!="720073146978" or (str(o.get("merchant_id","")),o.get("market"),o.get("currency"))!=("122456","DE","EUR") or not affiliate_purchase_allowed(o) or product_path(o)!="/product/e22f9fad7cee24ca7c76cbde":
        return False
    try:
        link=urlsplit(o.get("url","")); dests=parse_qs(link.query,keep_blank_values=True).get("ued",[])
        if link.path!="/cread.php" or len(dests)!=1: return False
        dest=urlsplit(dests[0]); params=parse_qs(dest.query,keep_blank_values=True)
        return (dest.scheme,dest.netloc,dest.path,dest.fragment)==("https","rockbrosbike.de","/products/rockbros-trinkflasche-faltbare-wasserflasche-500ml-fur-laufen-wandern-radfahren","") and params=={"variant":["48184420270425"]}
    except (ValueError,TypeError): return False

def verified_bottle_titles(o):
    # Require the original reviewed title too; a changed feed title needs review.
    return europe.DETAIL_BOTTLE_TITLES if o.get("title")==europe.DETAIL_BOTTLE_TITLES["de"] and verified_bottle_variant(o) else {}

# Five exact merchant variants verified against the official ROCKBROS variant GTIN and image/options on 2026-12-28.
# Do not transfer these translations to other variants; preserve all source claims and merchant link unchanged.
_EXACT_VARIANT_TITLES = {('/product/56395efcaf9888c08ffe5e05', '733561604720', 'ROCKBROS Fahrrad Sattelbezug Gel Sattel Überzug Schwarz - Blau'): {'de': 'ROCKBROS '
                                                                                                                                 'Fahrrad '
                                                                                                                                 'Sattelbezug '
                                                                                                                                 'Gel '
                                                                                                                                 'Sattel '
                                                                                                                                 'Überzug '
                                                                                                                                 'Schwarz '
                                                                                                                                 '- '
                                                                                                                                 'Blau',
                                                                                                                           'en': 'ROCKBROS '
                                                                                                                                 'gel '
                                                                                                                                 'bicycle '
                                                                                                                                 'saddle '
                                                                                                                                 'cover '
                                                                                                                                 '– '
                                                                                                                                 'Blue',
                                                                                                                           'fr': 'Housse '
                                                                                                                                 'de '
                                                                                                                                 'selle '
                                                                                                                                 'vélo '
                                                                                                                                 'en '
                                                                                                                                 'gel '
                                                                                                                                 'ROCKBROS '
                                                                                                                                 '– '
                                                                                                                                 'Bleu',
                                                                                                                           'es': 'Funda '
                                                                                                                                 'de '
                                                                                                                                 'sillín '
                                                                                                                                 'de '
                                                                                                                                 'bicicleta '
                                                                                                                                 'de '
                                                                                                                                 'gel '
                                                                                                                                 'ROCKBROS '
                                                                                                                                 '– '
                                                                                                                                 'Azul',
                                                                                                                           'it': 'Coprisella '
                                                                                                                                 'bici '
                                                                                                                                 'in '
                                                                                                                                 'gel '
                                                                                                                                 'ROCKBROS '
                                                                                                                                 '– '
                                                                                                                                 'Blu',
                                                                                                                           'nl': 'ROCKBROS '
                                                                                                                                 'gel-fietszadelhoes '
                                                                                                                                 '– '
                                                                                                                                 'Blauw',
                                                                                                                           'pl': 'Żelowy '
                                                                                                                                 'pokrowiec '
                                                                                                                                 'na '
                                                                                                                                 'siodełko '
                                                                                                                                 'rowerowe '
                                                                                                                                 'ROCKBROS '
                                                                                                                                 '– '
                                                                                                                                 'Niebieski',
                                                                                                                           'pt': 'Capa '
                                                                                                                                 'de '
                                                                                                                                 'selim '
                                                                                                                                 'de '
                                                                                                                                 'bicicleta '
                                                                                                                                 'em '
                                                                                                                                 'gel '
                                                                                                                                 'ROCKBROS '
                                                                                                                                 '– '
                                                                                                                                 'Azul',
                                                                                                                           'ar': 'غطاء '
                                                                                                                                 'سرج '
                                                                                                                                 'دراجة '
                                                                                                                                 'من '
                                                                                                                                 'الجل '
                                                                                                                                 'ROCKBROS '
                                                                                                                                 '– '
                                                                                                                                 'أزرق',
                                                                                                                           'hi': 'ROCKBROS '
                                                                                                                                 'जेल '
                                                                                                                                 'साइकिल '
                                                                                                                                 'सैडल '
                                                                                                                                 'कवर '
                                                                                                                                 '– '
                                                                                                                                 'नीला'},
 ('/product/9cc4dfafe5b2ba4a086f4b2f', '758748265907', 'ROCKBROS Fahrradsattel Atmungsaktiv Sattelbezug Regenschutz Rot/Blau - Rot'): {'de': 'ROCKBROS '
                                                                                                                                             'Fahrradsattel '
                                                                                                                                             'Atmungsaktiv '
                                                                                                                                             'Sattelbezug '
                                                                                                                                             'Regenschutz '
                                                                                                                                             'Rot/Blau '
                                                                                                                                             '- '
                                                                                                                                             'Rot',
                                                                                                                                       'en': 'ROCKBROS '
                                                                                                                                             'breathable '
                                                                                                                                             'bicycle '
                                                                                                                                             'saddle '
                                                                                                                                             'cover '
                                                                                                                                             'with '
                                                                                                                                             'rain '
                                                                                                                                             'cover '
                                                                                                                                             '– '
                                                                                                                                             'Red',
                                                                                                                                       'fr': 'Housse '
                                                                                                                                             'de '
                                                                                                                                             'selle '
                                                                                                                                             'vélo '
                                                                                                                                             'respirante '
                                                                                                                                             'avec '
                                                                                                                                             'protection '
                                                                                                                                             'pluie '
                                                                                                                                             'ROCKBROS '
                                                                                                                                             '– '
                                                                                                                                             'Rouge',
                                                                                                                                       'es': 'Funda '
                                                                                                                                             'de '
                                                                                                                                             'sillín '
                                                                                                                                             'de '
                                                                                                                                             'bicicleta '
                                                                                                                                             'transpirable '
                                                                                                                                             'con '
                                                                                                                                             'cubierta '
                                                                                                                                             'para '
                                                                                                                                             'lluvia '
                                                                                                                                             'ROCKBROS '
                                                                                                                                             '– '
                                                                                                                                             'Rojo',
                                                                                                                                       'it': 'Coprisella '
                                                                                                                                             'bici '
                                                                                                                                             'traspirante '
                                                                                                                                             'con '
                                                                                                                                             'copertura '
                                                                                                                                             'antipioggia '
                                                                                                                                             'ROCKBROS '
                                                                                                                                             '– '
                                                                                                                                             'Rosso',
                                                                                                                                       'nl': 'ROCKBROS '
                                                                                                                                             'ademende '
                                                                                                                                             'fietszadelhoes '
                                                                                                                                             'met '
                                                                                                                                             'regenhoes '
                                                                                                                                             '– '
                                                                                                                                             'Rood',
                                                                                                                                       'pl': 'Oddychający '
                                                                                                                                             'pokrowiec '
                                                                                                                                             'na '
                                                                                                                                             'siodełko '
                                                                                                                                             'rowerowe '
                                                                                                                                             'z '
                                                                                                                                             'osłoną '
                                                                                                                                             'przeciwdeszczową '
                                                                                                                                             'ROCKBROS '
                                                                                                                                             '– '
                                                                                                                                             'Czerwony',
                                                                                                                                       'pt': 'Capa '
                                                                                                                                             'de '
                                                                                                                                             'selim '
                                                                                                                                             'de '
                                                                                                                                             'bicicleta '
                                                                                                                                             'respirável '
                                                                                                                                             'com '
                                                                                                                                             'proteção '
                                                                                                                                             'de '
                                                                                                                                             'chuva '
                                                                                                                                             'ROCKBROS '
                                                                                                                                             '– '
                                                                                                                                             'Vermelho',
                                                                                                                                       'ar': 'غطاء '
                                                                                                                                             'سرج '
                                                                                                                                             'دراجة '
                                                                                                                                             'قابل '
                                                                                                                                             'للتهوية '
                                                                                                                                             'مع '
                                                                                                                                             'غطاء '
                                                                                                                                             'مطر '
                                                                                                                                             'ROCKBROS '
                                                                                                                                             '– '
                                                                                                                                             'أحمر',
                                                                                                                                       'hi': 'ROCKBROS '
                                                                                                                                             'हवादार '
                                                                                                                                             'साइकिल '
                                                                                                                                             'सैडल '
                                                                                                                                             'कवर, '
                                                                                                                                             'रेन '
                                                                                                                                             'कवर '
                                                                                                                                             'सहित '
                                                                                                                                             '– '
                                                                                                                                             'लाल'},
 ('/product/e3b454b194d68f688f730795', '720073145612', 'ROCKBROS Gepäckträgertasche Gepäckträger für Vordergabel 2,7 L, Wasserdicht - Gepäckträger'): {'de': 'ROCKBROS '
                                                                                                                                                             'Gepäckträgertasche '
                                                                                                                                                             'Gepäckträger '
                                                                                                                                                             'für '
                                                                                                                                                             'Vordergabel '
                                                                                                                                                             '2,7 '
                                                                                                                                                             'L, '
                                                                                                                                                             'Wasserdicht '
                                                                                                                                                             '- '
                                                                                                                                                             'Gepäckträger',
                                                                                                                                                       'en': 'ROCKBROS '
                                                                                                                                                             'front '
                                                                                                                                                             'fork '
                                                                                                                                                             'luggage '
                                                                                                                                                             'rack '
                                                                                                                                                             '– '
                                                                                                                                                             'Rack '
                                                                                                                                                             'only',
                                                                                                                                                       'fr': 'Porte-bagages '
                                                                                                                                                             'de '
                                                                                                                                                             'fourche '
                                                                                                                                                             'avant '
                                                                                                                                                             'ROCKBROS '
                                                                                                                                                             '– '
                                                                                                                                                             'Support '
                                                                                                                                                             'seul',
                                                                                                                                                       'es': 'Portaequipajes '
                                                                                                                                                             'de '
                                                                                                                                                             'horquilla '
                                                                                                                                                             'delantera '
                                                                                                                                                             'ROCKBROS '
                                                                                                                                                             '– '
                                                                                                                                                             'Solo '
                                                                                                                                                             'soporte',
                                                                                                                                                       'it': 'Portapacchi '
                                                                                                                                                             'per '
                                                                                                                                                             'forcella '
                                                                                                                                                             'anteriore '
                                                                                                                                                             'ROCKBROS '
                                                                                                                                                             '– '
                                                                                                                                                             'Solo '
                                                                                                                                                             'portapacchi',
                                                                                                                                                       'nl': 'ROCKBROS '
                                                                                                                                                             'bagagedrager '
                                                                                                                                                             'voor '
                                                                                                                                                             'voorvork '
                                                                                                                                                             '– '
                                                                                                                                                             'Alleen '
                                                                                                                                                             'drager',
                                                                                                                                                       'pl': 'Bagażnik '
                                                                                                                                                             'na '
                                                                                                                                                             'przedni '
                                                                                                                                                             'widelec '
                                                                                                                                                             'ROCKBROS '
                                                                                                                                                             '– '
                                                                                                                                                             'Tylko '
                                                                                                                                                             'bagażnik',
                                                                                                                                                       'pt': 'Porta-bagagens '
                                                                                                                                                             'para '
                                                                                                                                                             'forqueta '
                                                                                                                                                             'dianteira '
                                                                                                                                                             'ROCKBROS '
                                                                                                                                                             '– '
                                                                                                                                                             'Apenas '
                                                                                                                                                             'suporte',
                                                                                                                                                       'ar': 'حامل '
                                                                                                                                                             'أمتعة '
                                                                                                                                                             'للشوكة '
                                                                                                                                                             'الأمامية '
                                                                                                                                                             'ROCKBROS '
                                                                                                                                                             '– '
                                                                                                                                                             'الحامل '
                                                                                                                                                             'فقط',
                                                                                                                                                       'hi': 'ROCKBROS '
                                                                                                                                                             'फ्रंट '
                                                                                                                                                             'फोर्क '
                                                                                                                                                             'लगेज '
                                                                                                                                                             'रैक '
                                                                                                                                                             '– '
                                                                                                                                                             'केवल '
                                                                                                                                                             'रैक'},
 ('/product/f0d7edd722435e66bf873eb9', '6938692431144', 'Fahrrad Handyhalterung 360° Drehbar für Handy 4.5~7.2" - Schwar - Stem'): {'de': 'Fahrrad '
                                                                                                                                          'Handyhalterung '
                                                                                                                                          '360° '
                                                                                                                                          'Drehbar '
                                                                                                                                          'für '
                                                                                                                                          'Handy '
                                                                                                                                          '4.5~7.2" '
                                                                                                                                          '- '
                                                                                                                                          'Schwar '
                                                                                                                                          '- '
                                                                                                                                          'Stem',
                                                                                                                                    'en': '360° '
                                                                                                                                          'rotating '
                                                                                                                                          'bicycle '
                                                                                                                                          'phone '
                                                                                                                                          'mount '
                                                                                                                                          'for '
                                                                                                                                          '4.5–7.2 '
                                                                                                                                          'inches '
                                                                                                                                          '– '
                                                                                                                                          'Black, '
                                                                                                                                          'Stem '
                                                                                                                                          'model',
                                                                                                                                    'fr': 'Support '
                                                                                                                                          'téléphone '
                                                                                                                                          'vélo '
                                                                                                                                          'rotatif '
                                                                                                                                          'à '
                                                                                                                                          '360° '
                                                                                                                                          'pour '
                                                                                                                                          '4,5–7,2 '
                                                                                                                                          'pouces '
                                                                                                                                          '– '
                                                                                                                                          'Noir, '
                                                                                                                                          'modèle '
                                                                                                                                          'Stem',
                                                                                                                                    'es': 'Soporte '
                                                                                                                                          'de '
                                                                                                                                          'móvil '
                                                                                                                                          'de '
                                                                                                                                          'bicicleta '
                                                                                                                                          'giratorio '
                                                                                                                                          '360° '
                                                                                                                                          'para '
                                                                                                                                          '4,5–7,2 '
                                                                                                                                          'pulgadas '
                                                                                                                                          '– '
                                                                                                                                          'Negro, '
                                                                                                                                          'modelo '
                                                                                                                                          'Stem',
                                                                                                                                    'it': 'Supporto '
                                                                                                                                          'telefono '
                                                                                                                                          'bici '
                                                                                                                                          'ruotabile '
                                                                                                                                          '360° '
                                                                                                                                          'per '
                                                                                                                                          '4,5–7,2 '
                                                                                                                                          'pollici '
                                                                                                                                          '– '
                                                                                                                                          'Nero, '
                                                                                                                                          'modello '
                                                                                                                                          'Stem',
                                                                                                                                    'nl': '360° '
                                                                                                                                          'draaibare '
                                                                                                                                          'fietstelefoonhouder '
                                                                                                                                          'voor '
                                                                                                                                          '4,5–7,2 '
                                                                                                                                          'inch '
                                                                                                                                          '– '
                                                                                                                                          'Zwart, '
                                                                                                                                          'Stem-model',
                                                                                                                                    'pl': 'Obrotowy '
                                                                                                                                          'uchwyt '
                                                                                                                                          'telefonu '
                                                                                                                                          'rowerowego '
                                                                                                                                          '360° '
                                                                                                                                          'do '
                                                                                                                                          '4,5–7,2 '
                                                                                                                                          'cala '
                                                                                                                                          '– '
                                                                                                                                          'Czarny, '
                                                                                                                                          'model '
                                                                                                                                          'Stem',
                                                                                                                                    'pt': 'Suporte '
                                                                                                                                          'de '
                                                                                                                                          'telemóvel '
                                                                                                                                          'de '
                                                                                                                                          'bicicleta '
                                                                                                                                          'rotativo '
                                                                                                                                          '360° '
                                                                                                                                          'para '
                                                                                                                                          '4,5–7,2 '
                                                                                                                                          'polegadas '
                                                                                                                                          '– '
                                                                                                                                          'Preto, '
                                                                                                                                          'modelo '
                                                                                                                                          'Stem',
                                                                                                                                    'ar': 'حامل '
                                                                                                                                          'هاتف '
                                                                                                                                          'للدراجة '
                                                                                                                                          'قابل '
                                                                                                                                          'للدوران '
                                                                                                                                          '360° '
                                                                                                                                          'لقياس '
                                                                                                                                          '4,5–7,2 '
                                                                                                                                          'بوصة '
                                                                                                                                          '– '
                                                                                                                                          'أسود، '
                                                                                                                                          'طراز '
                                                                                                                                          'Stem',
                                                                                                                                    'hi': '4.5–7.2 '
                                                                                                                                          'इंच '
                                                                                                                                          'के '
                                                                                                                                          'लिए '
                                                                                                                                          '360° '
                                                                                                                                          'घूमने '
                                                                                                                                          'वाला '
                                                                                                                                          'साइकिल '
                                                                                                                                          'फोन '
                                                                                                                                          'माउंट '
                                                                                                                                          '– '
                                                                                                                                          'काला, '
                                                                                                                                          'Stem '
                                                                                                                                          'मॉडल'},
 ('/product/17d20fa63582ccb01ef99957', '733561603976', 'ROCKBROS Fahrrad Lenkerband für MTB Rennrad Standardgröße Vier Farben - Schwarz-Blua'): {'de': 'ROCKBROS '
                                                                                                                                                       'Fahrrad '
                                                                                                                                                       'Lenkerband '
                                                                                                                                                       'für '
                                                                                                                                                       'MTB '
                                                                                                                                                       'Rennrad '
                                                                                                                                                       'Standardgröße '
                                                                                                                                                       'Vier '
                                                                                                                                                       'Farben '
                                                                                                                                                       '- '
                                                                                                                                                       'Schwarz-Blua',
                                                                                                                                                 'en': 'ROCKBROS '
                                                                                                                                                       'MTB/road '
                                                                                                                                                       'bike '
                                                                                                                                                       'handlebar '
                                                                                                                                                       'tape, '
                                                                                                                                                       'standard '
                                                                                                                                                       'size, '
                                                                                                                                                       'four-colour '
                                                                                                                                                       'range '
                                                                                                                                                       '– '
                                                                                                                                                       'Black-blue',
                                                                                                                                                 'fr': 'Ruban '
                                                                                                                                                       'de '
                                                                                                                                                       'guidon '
                                                                                                                                                       'VTT/route '
                                                                                                                                                       'ROCKBROS, '
                                                                                                                                                       'taille '
                                                                                                                                                       'standard, '
                                                                                                                                                       'gamme '
                                                                                                                                                       'quatre '
                                                                                                                                                       'couleurs '
                                                                                                                                                       '– '
                                                                                                                                                       'Noir-bleu',
                                                                                                                                                 'es': 'Cinta '
                                                                                                                                                       'de '
                                                                                                                                                       'manillar '
                                                                                                                                                       'MTB/carretera '
                                                                                                                                                       'ROCKBROS, '
                                                                                                                                                       'tamaño '
                                                                                                                                                       'estándar, '
                                                                                                                                                       'gama '
                                                                                                                                                       'de '
                                                                                                                                                       'cuatro '
                                                                                                                                                       'colores '
                                                                                                                                                       '– '
                                                                                                                                                       'Negro-azul',
                                                                                                                                                 'it': 'Nastro '
                                                                                                                                                       'manubrio '
                                                                                                                                                       'MTB/strada '
                                                                                                                                                       'ROCKBROS, '
                                                                                                                                                       'misura '
                                                                                                                                                       'standard, '
                                                                                                                                                       'gamma '
                                                                                                                                                       'quattro '
                                                                                                                                                       'colori '
                                                                                                                                                       '– '
                                                                                                                                                       'Nero-blu',
                                                                                                                                                 'nl': 'ROCKBROS '
                                                                                                                                                       'MTB/racefiets-stuurlint, '
                                                                                                                                                       'standaardmaat, '
                                                                                                                                                       'vier '
                                                                                                                                                       'kleurvarianten '
                                                                                                                                                       '– '
                                                                                                                                                       'Zwart-blauw',
                                                                                                                                                 'pl': 'Owijka '
                                                                                                                                                       'kierownicy '
                                                                                                                                                       'MTB/szosa '
                                                                                                                                                       'ROCKBROS, '
                                                                                                                                                       'rozmiar '
                                                                                                                                                       'standardowy, '
                                                                                                                                                       'gama '
                                                                                                                                                       'czterech '
                                                                                                                                                       'kolorów '
                                                                                                                                                       '– '
                                                                                                                                                       'Czarny-niebieski',
                                                                                                                                                 'pt': 'Fita '
                                                                                                                                                       'de '
                                                                                                                                                       'guiador '
                                                                                                                                                       'MTB/estrada '
                                                                                                                                                       'ROCKBROS, '
                                                                                                                                                       'tamanho '
                                                                                                                                                       'padrão, '
                                                                                                                                                       'gama '
                                                                                                                                                       'de '
                                                                                                                                                       'quatro '
                                                                                                                                                       'cores '
                                                                                                                                                       '– '
                                                                                                                                                       'Preto-azul',
                                                                                                                                                 'ar': 'شريط '
                                                                                                                                                       'مقود '
                                                                                                                                                       'دراجة '
                                                                                                                                                       'MTB '
                                                                                                                                                       'والطريق '
                                                                                                                                                       'ROCKBROS، '
                                                                                                                                                       'مقاس '
                                                                                                                                                       'قياسي، '
                                                                                                                                                       'أربع '
                                                                                                                                                       'درجات '
                                                                                                                                                       'لونية '
                                                                                                                                                       '– '
                                                                                                                                                       'أسود '
                                                                                                                                                       'وأزرق',
                                                                                                                                                 'hi': 'ROCKBROS '
                                                                                                                                                       'MTB/रोड '
                                                                                                                                                       'बाइक '
                                                                                                                                                       'हैंडलबार '
                                                                                                                                                       'टेप, '
                                                                                                                                                       'मानक '
                                                                                                                                                       'आकार, '
                                                                                                                                                       'चार '
                                                                                                                                                       'रंग '
                                                                                                                                                       'विकल्प '
                                                                                                                                                       '– '
                                                                                                                                                       'काला-नीला'}}

# Six 2-in-1 cycling trousers; exact official retailer variant/GTIN identified 2026-12-29.
_EXACT_VARIANT_TITLES.update({
    ('/product/fe36196cecdfb39426ef0e13', '709688667504', 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - 2XL'): {'de': 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - 2XL', 'en': 'ROCKBROS men’s 2-in-1 long cycling trousers with removable padded cycling underwear – 2XL', 'fr': 'Pantalon long de vélo homme 2-en-1 ROCKBROS avec sous-vêtement cycliste rembourré amovible – 2XL', 'es': 'Pantalón largo de ciclismo hombre 2 en 1 ROCKBROS con ropa interior ciclista acolchada extraíble – 2XL', 'it': 'Pantaloni lunghi ciclismo uomo 2 in 1 ROCKBROS con intimo ciclista imbottito rimovibile – 2XL', 'nl': 'ROCKBROS herenfietsbroek lang 2-in-1 met uitneembaar gevoerd fietsondergoed – 2XL', 'pl': 'Męskie długie spodnie rowerowe 2 w 1 ROCKBROS z wyjmowaną wyściełaną bielizną rowerową – 2XL', 'pt': 'Calças compridas de ciclismo masculinas 2 em 1 ROCKBROS com roupa interior de ciclismo acolchoada removível – 2XL', 'ar': 'سروال دراجة رجالي طويل ROCKBROS \u200f2 في 1 مع لباس داخلي مبطن قابل للإزالة – 2XL', 'hi': 'ROCKBROS पुरुषों की 2-इन-1 लंबी साइकलिंग पैंट, हटाने योग्य पैडेड साइकलिंग अंडरवियर सहित – 2XL'},
    ('/product/ccc7444f0d93cd43b550702a', '709688667511', 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - 3XL'): {'de': 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - 3XL', 'en': 'ROCKBROS men’s 2-in-1 long cycling trousers with removable padded cycling underwear – 3XL', 'fr': 'Pantalon long de vélo homme 2-en-1 ROCKBROS avec sous-vêtement cycliste rembourré amovible – 3XL', 'es': 'Pantalón largo de ciclismo hombre 2 en 1 ROCKBROS con ropa interior ciclista acolchada extraíble – 3XL', 'it': 'Pantaloni lunghi ciclismo uomo 2 in 1 ROCKBROS con intimo ciclista imbottito rimovibile – 3XL', 'nl': 'ROCKBROS herenfietsbroek lang 2-in-1 met uitneembaar gevoerd fietsondergoed – 3XL', 'pl': 'Męskie długie spodnie rowerowe 2 w 1 ROCKBROS z wyjmowaną wyściełaną bielizną rowerową – 3XL', 'pt': 'Calças compridas de ciclismo masculinas 2 em 1 ROCKBROS com roupa interior de ciclismo acolchoada removível – 3XL', 'ar': 'سروال دراجة رجالي طويل ROCKBROS \u200f2 في 1 مع لباس داخلي مبطن قابل للإزالة – 3XL', 'hi': 'ROCKBROS पुरुषों की 2-इन-1 लंबी साइकलिंग पैंट, हटाने योग्य पैडेड साइकलिंग अंडरवियर सहित – 3XL'},
    ('/product/4c5892aeac5ba2cbd0d9f859', '709688667528', 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - 4XL'): {'de': 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - 4XL', 'en': 'ROCKBROS men’s 2-in-1 long cycling trousers with removable padded cycling underwear – 4XL', 'fr': 'Pantalon long de vélo homme 2-en-1 ROCKBROS avec sous-vêtement cycliste rembourré amovible – 4XL', 'es': 'Pantalón largo de ciclismo hombre 2 en 1 ROCKBROS con ropa interior ciclista acolchada extraíble – 4XL', 'it': 'Pantaloni lunghi ciclismo uomo 2 in 1 ROCKBROS con intimo ciclista imbottito rimovibile – 4XL', 'nl': 'ROCKBROS herenfietsbroek lang 2-in-1 met uitneembaar gevoerd fietsondergoed – 4XL', 'pl': 'Męskie długie spodnie rowerowe 2 w 1 ROCKBROS z wyjmowaną wyściełaną bielizną rowerową – 4XL', 'pt': 'Calças compridas de ciclismo masculinas 2 em 1 ROCKBROS com roupa interior de ciclismo acolchoada removível – 4XL', 'ar': 'سروال دراجة رجالي طويل ROCKBROS \u200f2 في 1 مع لباس داخلي مبطن قابل للإزالة – 4XL', 'hi': 'ROCKBROS पुरुषों की 2-इन-1 लंबी साइकलिंग पैंट, हटाने योग्य पैडेड साइकलिंग अंडरवियर सहित – 4XL'},
    ('/product/9b2cb34c524682583e152cfb', '709688667481', 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - L'): {'de': 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - L', 'en': 'ROCKBROS men’s 2-in-1 long cycling trousers with removable padded cycling underwear – L', 'fr': 'Pantalon long de vélo homme 2-en-1 ROCKBROS avec sous-vêtement cycliste rembourré amovible – L', 'es': 'Pantalón largo de ciclismo hombre 2 en 1 ROCKBROS con ropa interior ciclista acolchada extraíble – L', 'it': 'Pantaloni lunghi ciclismo uomo 2 in 1 ROCKBROS con intimo ciclista imbottito rimovibile – L', 'nl': 'ROCKBROS herenfietsbroek lang 2-in-1 met uitneembaar gevoerd fietsondergoed – L', 'pl': 'Męskie długie spodnie rowerowe 2 w 1 ROCKBROS z wyjmowaną wyściełaną bielizną rowerową – L', 'pt': 'Calças compridas de ciclismo masculinas 2 em 1 ROCKBROS com roupa interior de ciclismo acolchoada removível – L', 'ar': 'سروال دراجة رجالي طويل ROCKBROS \u200f2 في 1 مع لباس داخلي مبطن قابل للإزالة – L', 'hi': 'ROCKBROS पुरुषों की 2-इन-1 लंबी साइकलिंग पैंट, हटाने योग्य पैडेड साइकलिंग अंडरवियर सहित – L'},
    ('/product/b1764d4d3eddad0a6b091adf', '709688667474', 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - M'): {'de': 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - M', 'en': 'ROCKBROS men’s 2-in-1 long cycling trousers with removable padded cycling underwear – M', 'fr': 'Pantalon long de vélo homme 2-en-1 ROCKBROS avec sous-vêtement cycliste rembourré amovible – M', 'es': 'Pantalón largo de ciclismo hombre 2 en 1 ROCKBROS con ropa interior ciclista acolchada extraíble – M', 'it': 'Pantaloni lunghi ciclismo uomo 2 in 1 ROCKBROS con intimo ciclista imbottito rimovibile – M', 'nl': 'ROCKBROS herenfietsbroek lang 2-in-1 met uitneembaar gevoerd fietsondergoed – M', 'pl': 'Męskie długie spodnie rowerowe 2 w 1 ROCKBROS z wyjmowaną wyściełaną bielizną rowerową – M', 'pt': 'Calças compridas de ciclismo masculinas 2 em 1 ROCKBROS com roupa interior de ciclismo acolchoada removível – M', 'ar': 'سروال دراجة رجالي طويل ROCKBROS \u200f2 في 1 مع لباس داخلي مبطن قابل للإزالة – M', 'hi': 'ROCKBROS पुरुषों की 2-इन-1 लंबी साइकलिंग पैंट, हटाने योग्य पैडेड साइकलिंग अंडरवियर सहित – M'},
    ('/product/e6ca8f6a624c04cf1e140d4e', '709688667498', 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - XL'): {'de': 'ROCKBROS Herren Radhose mit abnehmbarer gepolsterter - XL', 'en': 'ROCKBROS men’s 2-in-1 long cycling trousers with removable padded cycling underwear – XL', 'fr': 'Pantalon long de vélo homme 2-en-1 ROCKBROS avec sous-vêtement cycliste rembourré amovible – XL', 'es': 'Pantalón largo de ciclismo hombre 2 en 1 ROCKBROS con ropa interior ciclista acolchada extraíble – XL', 'it': 'Pantaloni lunghi ciclismo uomo 2 in 1 ROCKBROS con intimo ciclista imbottito rimovibile – XL', 'nl': 'ROCKBROS herenfietsbroek lang 2-in-1 met uitneembaar gevoerd fietsondergoed – XL', 'pl': 'Męskie długie spodnie rowerowe 2 w 1 ROCKBROS z wyjmowaną wyściełaną bielizną rowerową – XL', 'pt': 'Calças compridas de ciclismo masculinas 2 em 1 ROCKBROS com roupa interior de ciclismo acolchoada removível – XL', 'ar': 'سروال دراجة رجالي طويل ROCKBROS \u200f2 في 1 مع لباس داخلي مبطن قابل للإزالة – XL', 'hi': 'ROCKBROS पुरुषों की 2-इन-1 लंबी साइकलिंग पैंट, हटाने योग्य पैडेड साइकलिंग अंडरवियर सहित – XL'},
})

def verified_exact_titles(o):
    bottle=verified_bottle_titles(o)
    if bottle: return bottle
    if (str(o.get("merchant_id","")),o.get("market"),o.get("currency"))!=("122456","DE","EUR") or not affiliate_purchase_allowed(o):
        return {}
    return _EXACT_VARIANT_TITLES.get((product_path(o),str(o.get("gtin","")),o.get("title")),{})

# Refresh-only translation diagnostics. No public endpoint, network or catalog mutations.
_TITLE_COVERAGE_LOCK=threading.Lock()
_title_coverage={"state":"not_calculated"}
_TITLE_COVERAGE_STATUSES=("reviewed_translation","reviewed_same_text","source_language_review","literal_fallback_review","neutral_token_review","invalid_or_conflict")
_TITLE_COVERAGE_EXAMPLES=12

def title_coverage_snapshot():
    with _TITLE_COVERAGE_LOCK:
        # Copy only the bounded JSON-safe report, not the underlying catalog.
        return json.loads(json.dumps(_title_coverage))

def title_identity_signature(o):
    # Compare exact source identity without exposing any raw URL in a report.
    try:
        q=parse_qs(urlsplit(o.get("url","")).query,keep_blank_values=True)
        destination=q.get("ued") if urlsplit(o.get("url","")).path=="/cread.php" else q.get("p")
        return (o.get("title"),str(o.get("merchant_id","")),tuple(destination or ()))
    except (TypeError,ValueError): return (o.get("title"),str(o.get("merchant_id","")),())

def neutral_title_candidate(title,brand):
    # Conservative: exact brand alone, or only digit-bearing model codes/numbers.
    # A heuristic candidate is NOT a verified neutral translation or completed title.
    rest=title.strip()
    if isinstance(brand,str) and brand.strip() and rest.casefold().startswith(brand.strip().casefold()):
        if len(rest)==len(brand.strip()): return True
        if rest[len(brand.strip())] in " -/": rest=rest[len(brand.strip()):].strip(" -/")
    words=re.findall(r"[^\s,;:/()]+",rest)
    return bool(words and all(re.fullmatch(r"[A-Za-z0-9._+-]{1,40}",w) and any(c.isdigit() for c in w) for w in words))

def safe_title_example(path,title,market,reason):
    # Owner-only examples from public approved content; omit suspicious or overlong text.
    item={"path":path,"market":market if re.fullmatch(r"[A-Z]{2}",str(market or "")) else "unknown","reason":reason}
    if (isinstance(title,str) and 0<len(title)<=120 and not any(ord(c)<32 for c in title)
            and not re.search(r"@|https?://|www\.|(?:token|secret|password|apikey|api_key)\s*[=:]",title,re.I)):
        item["source_title"]=title
    return item

def compute_title_coverage(offers):
    # Same path and same commercial eligibility as the existing public catalogue.
    # Preview-only is the disjoint complement, not a claim of purchase eligibility.
    def empty():return {"unique_products":0,"duplicate_rows":0,"conflicting_paths":0,"locales":{lang:{key:0 for key in _TITLE_COVERAGE_STATUSES} for lang in europe.LANGS},"candidate_examples":[]}
    groups={"eligible":empty(),"preview_only":empty()};by_path={};invalid=0
    for o in offers:
        if not isinstance(o,dict) or not isinstance(o.get("title"),str) or not o["title"].strip():
            invalid+=1;continue
        try: path=product_path(o)
        except (TypeError,ValueError):invalid+=1;continue
        live=affiliate_purchase_allowed(o)
        by_path.setdefault(path,{"eligible":[],"preview_only":[]})["eligible" if live else "preview_only"].append(o)
    for path,sets in by_path.items():
        scope="eligible" if sets["eligible"] else "preview_only";rows=sets[scope];o=rows[0];result=groups[scope];result["unique_products"]+=1
        result["duplicate_rows"]+=len(sets["eligible"])+len(sets["preview_only"])-1
        signature=title_identity_signature(o);conflict=any(title_identity_signature(row)!=signature for row in rows[1:])
        if conflict:result["conflicting_paths"]+=1
        title=o["title"]; exact=verified_exact_titles(o) if not conflict else {}; mapped=title in europe.TITLE_MATCHES or title in europe.CARD_LABEL_MATCHES
        invalid_title=any(ord(c)<32 for c in title) or not any(c.isalnum() for c in title)
        candidate_reason=None
        for lang in europe.LANGS:
            if conflict or invalid_title: status="invalid_or_conflict";candidate_reason="conflict_or_invalid"
            elif lang=="de":status="source_language_review"
            elif lang in exact or mapped and lang in europe.TITLE_LANGS:
                translation=exact.get(lang,europe.localized_product_title(title,lang))
                status="reviewed_translation" if translation!=title else "reviewed_same_text"
            elif neutral_title_candidate(title,o.get("brand","")):status="neutral_token_review";candidate_reason=candidate_reason or "neutral_token_review"
            else:status="literal_fallback_review";candidate_reason=candidate_reason or "literal_fallback_review"
            result["locales"][lang][status]+=1
        if candidate_reason and len(result["candidate_examples"])<_TITLE_COVERAGE_EXAMPLES:
            result["candidate_examples"].append(safe_title_example(path,title,o.get("market"),candidate_reason))
    return {"eligible":groups["eligible"],"preview_only":groups["preview_only"],"unique_total":len(by_path),"invalid_rows_without_path":invalid,"registry_title_keys":len(set(europe.TITLE_MATCHES)|set(europe.CARD_LABEL_MATCHES)),"metric":"source_title_registry_only_not_live_render_or_description_coverage"}

def refresh_title_coverage():
    global _title_coverage
    source=sync_status()["networks"].get("awin",{}).get("state","unknown")
    try:
        report=compute_title_coverage(approved_offers(scope="all"))
        report.update({"state":"calculated","source_sync_state":source,"checked_at":datetime.now(timezone.utc).isoformat()})
    except Exception as exc:
        report={"state":"error","source_sync_state":source,"checked_at":datetime.now(timezone.utc).isoformat(),"error_type":type(exc).__name__}
    with _TITLE_COVERAGE_LOCK: _title_coverage=report
    # Non-sensitive aggregate only. No product title, raw URL, path, keys or examples in logs.
    aggregate={k:v for k,v in report.items() if k not in ("eligible","preview_only")}
    for scope in ("eligible","preview_only"):
        if scope in report: aggregate[scope]={k:v for k,v in report[scope].items() if k!="candidate_examples"}
    print("title_coverage "+json.dumps(aggregate),flush=True)


def localized_offer_title(o,lang):
    return verified_exact_titles(o).get(lang,europe.localized_product_title(o["title"],lang))

def verified_buyer_guide(o,lang="de"):
    from html import escape
    if (str(o.get("merchant_id","")),o.get("market"),o.get("currency"))!=("122456","DE","EUR") or not affiliate_purchase_allowed(o):
        return ""
    if str(o.get("gtin",""))=="709688669317":
        # Exact approved variant; original title, photos, source data and links are unchanged.
        if product_path(o)!="/product/6b9095cd9d86fcac2994a6ca" or lang not in europe.DETAIL_BOTTLE_750_GUIDE:
            return ""
        try:
            link=urlsplit(o.get("url","")); dests=parse_qs(link.query,keep_blank_values=True).get("ued",[])
            if link.path!="/cread.php" or len(dests)!=1: return ""
            dest=urlsplit(dests[0]); params=parse_qs(dest.query,keep_blank_values=True)
            if (dest.scheme,dest.netloc,dest.path,dest.fragment)!=("https","rockbrosbike.de","/products/rockbros-sport-trinkflasche-750ml-fahrrad-wasserflasche-bpa-frei","") or params!={"variant":["46956921586009"]}:
                return ""
        except (ValueError,TypeError): return ""
        guide=europe.DETAIL_BOTTLE_750_GUIDE[lang]
        safe=lambda value:escape(value,quote=True)
        return ('<section class="buyer-guide" lang="'+safe(lang)+'" dir="'+("rtl" if lang=="ar" else "ltr")+'" aria-label="'+safe(guide["heading"])+'"><h2>'+safe(guide["heading"])+'</h2><ul>'
                +''.join('<li>'+safe(point)+'</li>' for point in guide["points"])+'</ul><small>'+safe(guide["note"])+'</small></section>')
    if str(o.get("gtin",""))=="720073146978":
        if not verified_bottle_variant(o) or lang not in europe.DETAIL_BOTTLE_GUIDE:
            return ""
        guide=europe.DETAIL_BOTTLE_GUIDE[lang]
        safe=lambda value:escape(value,quote=True)
        return ('<section class="buyer-guide" lang="'+safe(lang)+'" dir="'+("rtl" if lang=="ar" else "ltr")+'" aria-label="'+safe(guide["heading"])+'"><h2>'+safe(guide["heading"])+'</h2><ul>'
                +''.join('<li>'+safe(point)+'</li>' for point in guide["points"])+'</ul><small>'+safe(guide["note"])+'</small></section>')
    if str(o.get("gtin",""))=="6938692434947":
        # Verify the exact black variant and destination independently of the offer title.
        # This is editorial text only: no new link, consent, price or eligibility change.
        if product_path(o)!="/product/2e6b15e673411ee066435fc9" or lang not in europe.DETAIL_PHONE_GUIDE:
            return ""
        try:
            link=urlsplit(o.get("url",""))
            dests=parse_qs(link.query,keep_blank_values=True).get("ued",[])
            if link.path!="/cread.php" or len(dests)!=1: return ""
            dest=urlsplit(dests[0]); params=parse_qs(dest.query,keep_blank_values=True)
            if (dest.scheme,dest.netloc,dest.path,dest.fragment)!=("https","rockbrosbike.de","/products/fahrrad-handyhalterung-360-drehbar-fur-4-5-7-2-zoll","") or params!={"variant":["54687611552089"]}:
                return ""
        except (ValueError,TypeError): return ""
        guide=europe.DETAIL_PHONE_GUIDE[lang]
        safe=lambda value:escape(value,quote=True)
        return ('<section class="buyer-guide" lang="'+safe(lang)+'" dir="'+("rtl" if lang=="ar" else "ltr")+'" aria-label="'+safe(guide["heading"])+'"><h2>'+safe(guide["heading"])+'</h2><p>'+safe(guide["intro"])+'</p><ul>'
                +''.join('<li>'+safe(point)+'</li>' for point in guide["points"])+'</ul><small>'+safe(guide["note"])+'</small></section>')
    items={
        "17908825":("30120141001","Oberrohrtasche für kurze Wege oder kleine Touren?",
            "0,9 Liter sind besonders interessant, wenn Schlüssel, ein Telefon oder ein kleines Reparaturset griffbereit am Rad bleiben sollen. Miss vor der Bestellung den verfügbaren Platz am Oberrohr und vergleiche die Maße deiner Ausrüstung. Für längere Touren mit zusätzlicher Kleidung ist eine größere Rahmentasche sinnvoller.",
            "Der Hersteller beschreibt einen Drehverschluss, verstellbare Klettbänder und eine etwa 6 cm breite Tasche. Prüfe, dass die Tasche bei der Fahrt nicht an den Beinen reibt und keine Züge behindert. Öffne sie erst beim Anhalten."),
        "8581708543577":("30110105001","Lenkertasche AS-160: passt die Befestigung zu deinem Rad?",
            "Mit 1,3 Litern bietet diese Tasche mehr Platz als eine kleine Oberrohrtasche, ohne gleich das Volumen einer großen Tourentasche zu benötigen. Für kleine Alltagsgegenstände und Snacks ist die Öffnung am Lenker praktisch; bei wenig Platz am Cockpit ist eine Rahmentasche die passendere Alternative.",
            "Laut Hersteller wiegt sie 159 g, hat einen Magnetdeckel, einen Schultergurt und 14 Befestigungspunkte. Prüfe vorab, dass Bremshebel, Leitungen, Licht und Lenkbewegung frei bleiben. Keine unabhängige Prüfung des Nässeschutzes."),
        "6978457616003":("30120135001","Rahmentasche AS-152: Platz für Werkzeug und Tourenzubehör",
            "Die Dreiecktasche mit etwa 1,9 Litern eignet sich eher für kleinere Pannenhelfer und Zubehör als für sperrige Kleidung. Wer Trinkflaschen im Rahmendreieck nutzt, sollte die verfügbare Fläche zuerst ausmessen. Vergleiche die Tasche mit einer Lenkertasche, wenn das Rahmendreieck schon belegt ist.",
            "Der Hersteller nennt eine innenliegende PP-Stützplatte, einen seitlichen Reißverschluss und drei Befestigungspunkte mit Klettbändern; er empfiehlt viele Rennrad- und Gravelrahmen ab Größe M. Das ist keine Passformgarantie. Prüfe Größe, Flaschenhalter und Bewegungsfreiheit."),
        "720073146855":("22210089001","Schaltpad oder Motorradstiefel?",
            "Dieses Schaltpad wird am vorhandenen Schuh befestigt. Es ist eine Option, wenn der Schaltkontakt am Schuh Spuren hinterlässt. Wer bereits einen passenden Motorradstiefel mit Schaltverstärkung hat, braucht möglicherweise kein zusätzliches Pad.",
            "Nach Herstellerangaben: etwa 30 g, 32 × 5,5 cm, PVC mit elastischen Bändern und Klettverschluss. Prüfe vor dem Kauf, ob das Band zu deinem Schuh passt. Das Pad ersetzt keine Motorradschutzbekleidung."),
        "720073143120":("14210004001","Welche Gläser passen zu deiner Radtour?",
            "Für wechselnde Lichtverhältnisse ist das selbsttönende Gläserpaar interessant; das polarisierte Paar ist eine Alternative bei hellem Licht und Spiegelungen. Wer häufig zwischen beiden Situationen wechselt, sollte vor der Fahrt auswählen, welches Paar er benötigt.",
            "Der Hersteller nennt zwei Gläserpaare und einen TR90-Rahmen mit abnehmbarem Unterteil. Prüfe die Passform mit deinem Helm; die Angaben sind keine unabhängige Prüfung der Schutzwirkung.")
    }
    item=items.get(str(o.get("gtin","")))
    if not item: return ""
    sku,heading,decision,details=item
    return '<section class="buyer-guide" aria-label="Kaufberatung"><h2>'+escape(heading)+'</h2><p>'+escape(decision)+'</p><p>'+escape(details)+'</p><small>Modell '+escape(sku)+' · Herstellerangaben: ROCKBROS, Stand 25.12.2026 · Eigene redaktionelle Kaufhilfe, kein Produkttest.</small></section>'


def localized_detail_href(path,lang="de",delivery=""):
    params={}
    if lang in europe.LANGS and lang!="de": params["lang"]=lang
    if re.fullmatch(r"[A-Z]{2}",delivery or ""): params["delivery"]=delivery
    return path+("?"+urlencode(params) if params else "")

PRODUCT_DETAIL_CSS=".buyer-guide[lang]{max-width:76ch;overflow-wrap:anywhere}.buyer-guide[lang] li{margin:.4rem 0}.buyer-guide[lang] ul{padding-inline-start:1.4rem}body{font:16px/1.6 system-ui;margin:0;background:#f7f9f6;color:#16382d}main{max-width:1050px;margin:auto;padding:20px}a{color:#126044}.product-detail{display:grid;grid-template-columns:1fr 1fr;gap:28px;background:white;border:1px solid #dce6de;border-radius:18px;padding:24px;margin-top:20px}.gallery img{width:100%;aspect-ratio:1;object-fit:contain}.thumbs{display:flex;flex-wrap:wrap;gap:10px}.thumbs button{width:76px;background:white;border:1px solid #dce6de;border-radius:8px;cursor:pointer}.price{font-size:2rem;font-weight:800}.buy{display:inline-block;background:#126044;color:white;padding:12px 20px;border-radius:10px;text-decoration:none}.offer-note{color:#38594c;margin:0 0 10px}.shipping-summary{border:1px solid #dce6de;background:#f8fbf9;border-radius:14px;padding:16px;margin:12px 0 18px;min-width:0}.shipping-summary h2{font-size:1.15rem;line-height:1.3;margin:0 0 10px}.shipping-summary dl{margin:0}.shipping-summary dl>div{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px;padding:7px 0;border-bottom:1px solid #e4ebe6;align-items:start}.shipping-summary dt{color:#38594c}.shipping-summary dd{font-weight:600;margin:0;text-align:right;overflow-wrap:anywhere}.shipping-summary .shipping-total{background:#e5f1e8;border-radius:8px;padding:9px 7px;color:#16382d}.shipping-policy{margin-top:12px;padding:10px;background:white;border-radius:8px;border:1px solid #dce6de}.shipping-policy p{margin:6px 0}.shipping-estimate{font-weight:600}.shipping-note,.shipping-policy small{font-size:.86rem;color:#38594c}.comparison-details{margin:20px 0}.product-detail>div{min-width:0}.product-detail h1{font-size:clamp(1.5rem,3vw,2.1rem);line-height:1.2;overflow-wrap:anywhere;margin:12px 0}.product-detail .price{margin:12px 0 2px}.gallery{align-self:start}@media(max-width:400px){.shipping-summary{padding:10px}.shipping-summary dl>div{grid-template-columns:1fr;gap:2px}.shipping-summary dd{text-align:left}}.affiliate-choice{background:#fff;border:1px solid #d7e0e8;border-radius:16px;padding:clamp(14px,2.5vw,22px);margin:14px 0 0;color:#14243a;box-shadow:0 3px 14px #152f4510;min-width:0}.affiliate-choice p{font-size:.91rem;line-height:1.48;color:#41566b;margin:6px 0 0;overflow-wrap:anywhere}.affiliate-kicker{font-size:.74rem;font-weight:750;letter-spacing:.03em;color:#38516b}.affiliate-disclosure h2{margin:5px 0 0;font-size:1.3rem;line-height:1.22;color:#14243a}.affiliate-actions{display:block;max-width:100%;margin:8px 0 0}.affiliate-actions .buy{display:flex;width:100%;align-items:center;justify-content:center;text-align:center;font-size:.9rem;line-height:1.3;font-weight:700;min-width:0;min-height:52px;padding:12px 10px;box-sizing:border-box;overflow-wrap:anywhere;border:1px solid #b84b21;border-radius:10px;background:#f36a32;color:#13263e;box-shadow:none}.affiliate-actions .buy:hover{background:#ff955a;color:#13263e}.affiliate-actions .buy:focus-visible{outline:3px solid #ed8b49;outline-offset:3px}@media(max-width:700px){.affiliate-actions .buy{min-height:50px}}dialog{width:min(94vw,900px);max-height:92vh;border:0;border-radius:12px}dialog img{width:100%;max-height:76vh;object-fit:contain}@media(max-width:700px){.product-detail{grid-template-columns:1fr;padding:14px}} "

# A cold-start preview is not an eligible purchase. Offer a manual same-page
# check only while the natural partner refresh is pending; never poll or track it.
_OFFER_UPDATE_COPY = {'de': ('Händlerangebote werden gerade aktualisiert. Die Kaufverfügbarkeit steht noch nicht fest.', 'Angebot erneut prüfen'), 'en': ('Retailer offers are being updated. Purchase availability is not yet confirmed.', 'Check this offer again'), 'fr': ('Les offres des marchands sont en cours de mise à jour. La possibilité d’achat reste à confirmer.', 'Vérifier cette offre à nouveau'), 'es': ('Las ofertas de los comercios se están actualizando. La posibilidad de compra aún no está confirmada.', 'Comprobar esta oferta de nuevo'), 'it': ('Le offerte dei rivenditori sono in aggiornamento. La disponibilità all’acquisto non è ancora confermata.', 'Controlla di nuovo questa offerta'), 'nl': ('De aanbiedingen van verkopers worden bijgewerkt. De aankoopmogelijkheid is nog niet bevestigd.', 'Controleer deze aanbieding opnieuw'), 'pl': ('Oferty sprzedawców są aktualizowane. Możliwość zakupu nie została jeszcze potwierdzona.', 'Sprawdź tę ofertę ponownie'), 'pt': ('As ofertas dos comerciantes estão a ser atualizadas. A possibilidade de compra ainda não está confirmada.', 'Verificar novamente esta oferta'), 'ar': ('يجري تحديث عروض التجار. لم تتأكد إمكانية الشراء بعد.', 'تحقق من هذا العرض مرة أخرى'), 'hi': ('विक्रेताओं के ऑफ़र अपडेट हो रहे हैं। खरीद की उपलब्धता की अभी पुष्टि नहीं हुई है।', 'इस ऑफ़र को फिर से जाँचें')}
def offer_update_notice(o,lang,delivery=""):
    if not affiliate_pilot_enabled() or lang not in _OFFER_UPDATE_COPY:
        return ""
    if (str(o.get("merchant_id","")),o.get("market")) not in _AFFILIATE_PILOT_PARTNERS or o.get("currency")!="EUR":
        return ""
    if sync_status().get("networks",{}).get("awin",{}).get("state") not in ("cached","warming"):
        return ""
    from html import escape
    message,label=_OFFER_UPDATE_COPY[lang]
    href=localized_detail_href(product_path(o),lang,delivery)
    return '<aside class="offer-update" role="status"><p>'+escape(message)+'</p><p><a href="'+escape(href,quote=True)+'">'+escape(label)+'</a></p></aside>'

def localized_product_detail(o,catalogue,comparable,lang,delivery=""):
    from html import escape
    d=europe.DETAIL_I18N[lang]; ui=europe.STORE_I18N[lang]; card=europe.SHIP_CARD_I18N[lang]
    safe=lambda v:escape(str(v),quote=True)
    direction="rtl" if lang=="ar" else "ltr"
    raw=o["title"]; name=localized_offer_title(o,lang)
    path=product_path(o); canonical=PUBLIC_URL.rstrip("/")+path
    country=verified_delivery_country(o)
    qualified=affiliate_purchase_allowed(o) and (not delivery or country==delivery)
    cat=europe.LOCAL_GROUPS[lang].get(catalog_group(o),o["category"])
    images=preview_image_list(o); q=shipping_quote(o)
    money=lambda amount: catalog_source_price(amount,o["currency"],lang) if type(amount) is int else d["unknown"]
    catalog_href=localized_detail_href("/produkte" if o["currency"]=="EUR" else "/international",lang,delivery)
    description=name+" · "+cat+" · "+ui["merchant"]+": "+o["shop"]+". "+d["shipping"]+"."
    parts=['<!doctype html><html lang="'+lang+'" dir="'+direction+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+safe(name)+' | AC GlobalShop</title><meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="'+safe(canonical)+'"><meta name="description" content="'+safe(description)+'"><style>'+PRODUCT_DETAIL_CSS+' .locale-detail-nav a{display:inline-block;padding:6px;overflow-wrap:anywhere}.shipping-summary .catalog-shipping{margin:8px 0}bdi{overflow-wrap:anywhere}[dir=rtl] .shipping-summary dd{text-align:start}</style></head><body><main>']
    parts.append('<nav class="locale-detail-nav" aria-label="'+safe(d["breadcrumb"])+'"><a href="/'+lang+'">AC GlobalShop</a> › <a href="'+safe(catalog_href)+'">'+safe(d["catalog"])+'</a> › <bdi>'+safe(name)+'</bdi></nav>')
    parts.append('<nav class="locale-detail-nav" aria-label="'+safe(ui["languages"])+'">'+''.join('<a href="'+safe(localized_detail_href(path,k,delivery))+'" lang="'+k+'" hreflang="'+k+'"'+(' aria-current="page"' if k==lang else '')+'>'+safe(label)+'</a>' for k,label in europe.LANGS.items())+'</nav>')
    parts.append('<article class="product-detail"><div class="gallery">')
    if images:
        parts.append('<button id="zoom" type="button" style="width:100%;border:0;background:white;cursor:zoom-in" aria-label="'+safe(d["zoom"])+'"><img id="main-image" src="'+safe(images[0])+'" alt="'+safe(name)+'" referrerpolicy="no-referrer"></button><div class="thumbs">')
        for image in images: parts.append('<button type="button" data-photo="'+safe(image)+'" aria-label="'+safe(d["photo"])+'"><img loading="lazy" src="'+safe(image)+'" alt="'+safe(name)+'" referrerpolicy="no-referrer"></button>')
        parts.append('</div><dialog id="photo-dialog"><form method="dialog"><button>'+safe(d["close"])+'</button></form><img id="zoom-image" alt="'+safe(name)+'" referrerpolicy="no-referrer"></dialog>')
    else: parts.append('<p>'+safe(d["missing"])+'</p>')
    parts.append('</div><div><p>'+safe(cat)+'</p><h1><bdi>'+safe(name)+'</bdi></h1>')
    if name==raw: parts.append('<small class="source-title-note">'+safe(card["original"])+'</small>')
    elif verified_exact_titles(o) or raw in europe.CARD_LABEL_MATCHES: parts.append('<small class="source-title-note">'+safe(card["original"])+': <bdi lang="de">'+safe(raw)+'</bdi></small>')
    if o.get("brand"): parts.append('<p>'+safe(d["brand"])+': <bdi>'+safe(o["brand"])+'</bdi></p>')
    parts.append('<p>'+safe(ui["merchant"])+': <bdi>'+safe(o["shop"])+'</bdi> · '+safe(d["market"])+': <bdi>'+safe(country_ui_label(str(o.get("market","DE")),lang))+'</bdi></p>')
    stamp=catalog_timestamp(o.get("checked_at"))
    price_date=stamp.astimezone(ZoneInfo("Europe/Berlin")).strftime("%Y-%m-%d %H:%M Europe/Berlin") if stamp else d["unknown"]
    parts.append('<p class="price"><bdi>'+safe(money(o["price_cents"]))+'</bdi></p><p class="offer-note"><small>'+safe(d["stamp"])+': <bdi>'+safe(price_date)+'</bdi></small></p>')
    if o.get("gtin"): parts.append('<p>GTIN: <bdi>'+safe(o["gtin"])+'</bdi></p>')
    parts.append('<section class="shipping-summary" aria-label="'+safe(d["shipping"])+'"><h2>'+safe(d["shipping"])+'</h2>'+europe.compact_shipping_html(q,lang))
    stock=offer_access_notice(o,lang) or (d["stock"] if o.get("stock_status")=="in_stock" else card["confirm"])
    destination=country_ui_label(country,lang) if country else d["unknown"]
    if delivery and country!=delivery: destination=country_ui_label(delivery,lang)+" · "+d["unknown"]
    parts.append('<dl>')
    for label,value in [(card["price"],money(o["price_cents"])),(d["destination"],destination),(d["method"],card["confirm"]),(d["time"],card["confirm"]),(d["availability"],stock),(d["warehouse"],d["unknown"])]:
        parts.append('<div><dt>'+safe(label)+'</dt><dd><bdi>'+safe(value)+'</bdi></dd></div>')
    parts.append('</dl><p class="shipping-note">'+safe(d["delivery_note"])+'</p>')
    if q["mode"] in ("standard","beshap_policy","unscoped_feed"): parts.append('<p class="shipping-note">'+safe(d["estimated"])+'</p>')
    supplied=[(d["method"],verified_text(o.get("shipping_method"),80)),(d["time"],verified_text(o.get("delivery_time"),80))]
    if any(v for _,v in supplied):
        parts.append('<details class="source-merchant-terms"><summary>'+safe(d["original_maker"])+'</summary><dl>'+''.join('<div><dt>'+safe(k)+'</dt><dd><bdi>'+safe(v)+'</bdi></dd></div>' for k,v in supplied if v)+'</dl></details>')
    if o.get("merchant_id")=="122456" and o.get("market")=="DE" and o.get("currency")=="EUR":
        parts.append('<p><a href="'+ROCKBROS_SHIPPING_POLICY_URL+'" rel="noopener noreferrer" target="_blank">'+safe(d["terms"])+' · ROCKBROS</a></p>')
    elif q["mode"]=="beshap_policy": parts.append('<p><a href="'+BESHAP_SHIPPING_POLICY_URL+'" rel="noopener noreferrer" target="_blank">'+safe(d["terms"])+' · BESHAP</a></p>')
    parts.append('</section>')
    if qualified:
        offer_url,language_matched,known_rockbros=verified_locale_destination(o,lang)
        opt_out,opt_in=affiliate_consent_urls(o,offer_url)
        consent=safe(opt_in);declined=safe(opt_out)
        locale_note="" if language_matched else ('<p class="retailer-language-note">'+safe(_ROCKBROS_AS160_LANG_NOTE.get(lang,_RETAILER_LANGUAGE_NOTE[lang]) if known_rockbros else _RETAILER_LANGUAGE_NOTE[lang])+'</p>')
        parts.append('<section aria-label="'+safe(d["partner"])+'" class="affiliate-choice"><div class="affiliate-disclosure"><span class="affiliate-kicker">'+safe(CATALOG_PAGE_I18N[lang]["ad_badge"])+'</span><h2>'+safe(d["selected"])+'</h2><p>'+safe(d["affiliate"].format(shop=o["shop"]))+'</p></div><div class="affiliate-actions"><a class="buy" href="'+declined+'" rel="sponsored nofollow noopener noreferrer" target="_blank" data-opt-in-url="'+consent+'" id="affiliate-offer-link" data-ac-awin-offer="" data-opt-out-url="'+declined+'">'+safe(d["offer"])+' →</a>'+locale_note+'</div></section>')
    elif commercial_ready() and not offer_access_blocked(o) and (not delivery or country==delivery):
        parts.append('<p>'+safe(d["affiliate"].format(shop=o["shop"]))+'</p><a class="buy" href="'+safe(o["url"])+'" rel="sponsored noopener noreferrer" target="_blank">'+safe(d["offer"])+' →</a>')
    else:
        parts.append('<p>'+safe(d["preview"])+'</p>')
        parts.append(offer_update_notice(o,lang,delivery))
        parts.append('<p><a href="'+safe(catalog_href)+'">'+safe(d["all_offers"])+' →</a></p>')
    parts.append('</div></article>')
    guide=verified_buyer_guide(o,lang)
    if guide:
        if str(o.get("gtin","")) in ("720073146978","709688669317"):
            if qualified: parts.append(guide)
        elif str(o.get("gtin",""))=="6938692434947": parts.append(guide)
        elif str(o.get("gtin",""))=="8581708543577":
            heading,decision,details=europe.DETAIL_AS160_GUIDE[lang]
            parts.append('<section class="buyer-guide" aria-label="'+safe(heading)+'"><h2>'+safe(heading)+'</h2><p>'+safe(decision)+'</p><p>'+safe(details)+'</p><small>AS-160 · 30110105001 · ROCKBROS · 25.12.2026</small></section>')
        else: parts.append('<details><summary>'+safe(d["original_guide"])+'</summary><div lang="de">'+guide+'</div></details>')
    if o.get("supplier_description"):
        parts.append('<details class="source-description"><summary>'+safe(d["supplier_desc"])+' · '+safe(d["original_maker"])+'</summary><p><bdi>'+safe(o["supplier_description"])+'</bdi></p><p><small>'+safe(d["source_note"])+'</small></p></details>')
    catalogue=approved_offers(scope="all") if catalogue is None else catalogue
    compare_catalogue=catalogue if comparable is None else comparable
    same={}; g=o.get("gtin","")
    if gtin_ok(g):
        for item in compare_catalogue:
            if offer_access_blocked(item): continue
            pg=item.get("gtin","")
            if not gtin_ok(pg) or pg.zfill(14)!=g.zfill(14) or item.get("market")!=o.get("market") or item.get("currency")!=o.get("currency"): continue
            if delivery and verified_delivery_country(item)!=delivery: continue
            seller=" ".join(item["shop"].casefold().split())
            if seller not in same or item["checked_at"]>same[seller]["checked_at"]: same[seller]=item
    parts.append('<section class="comparison-details" aria-label="'+safe(d["compare"])+'"><h2>'+safe(d["compare"])+'</h2>')
    if len(same)>1:
        dests={shipping_destination(item) for item in same.values()}; common=len(dests)==1 and None not in dests
        def ordering(item):
            sh=scoped_shipping_cents(item)
            return (sh is None,item["price_cents"]+(sh or 0)) if common else (False,item["price_cents"])
        parts.append('<h3>'+safe(d["same_gtin"])+'</h3><ul>')
        for item in sorted(same.values(),key=ordering)[:8]:
            sh=scoped_shipping_cents(item); total=money(item["price_cents"]+sh) if sh is not None else d["unknown"]
            parts.append('<li><a href="'+safe(localized_detail_href(product_path(item),lang,delivery))+'"><bdi>'+safe(item["shop"])+'</bdi></a>: '+safe(money(item["price_cents"]))+' · '+safe(card["unknown"])+' '+safe(money(sh))+' · '+safe(card["total"])+' '+safe(total)+'</li>')
        parts.append('</ul><p>'+safe(d["compare_note"])+'</p>')
    else: parts.append('<p>'+safe(d["no_second"])+'</p>')
    parts.append('<p><a href="'+safe(catalog_href)+'">'+safe(d["all_offers"])+'</a></p></section>')
    related=[p for p in catalogue if p["category"]==o["category"] and p["market"]==o["market"] and p["currency"]==o["currency"] and product_path(p)!=path and (not delivery or verified_delivery_country(p)==delivery)][:4]
    if related:
        parts.append('<h2>'+safe(d["related"])+'</h2><ul>')
        for item in related: parts.append('<li><a href="'+safe(localized_detail_href(product_path(item),lang,delivery))+'"><bdi>'+safe(localized_offer_title(item,lang))+'</bdi></a></li>')
        parts.append('</ul>')
    parts.append("""<script>(function(){const main=document.getElementById('main-image'),d=document.getElementById('photo-dialog'),z=document.getElementById('zoom-image');if(!main)return;document.querySelectorAll('[data-photo]').forEach(b=>b.addEventListener('click',()=>{main.src=b.dataset.photo}));document.getElementById('zoom').addEventListener('click',()=>{z.src=main.src;if(d.showModal)d.showModal()});})();</script></main></body></html>""")
    structured=dict(o,title=name,supplier_description=description)
    return ''.join(parts).replace("</head>",product_search_metadata(structured)+"</head>",1).encode()

# Exact historical HTTP-200 AC product identities, verified 2026-12-29
# against Wera article/GTIN and the reviewed ten-language registry.
# Only a missing current row may use this identity-only archive. No prices,
# images, links, purchase permission, additional sitemap entries or feed data.
_GETGOODS_WERA_ARCHIVE={
    "/product/20e4924317a234049dd92f79":("4013288173010","05003760001"),
    "/product/43a6527ee2a3d86681b42309":("4013288173027","05003765001"),
    "/product/c54ae796b212a62ec16794d4":("4013288210258","05004500001"),
    "/product/508f0e46fafda6c973f8f7ac":("4013288210241","05004502001"),
    "/product/c9879f7a45ae36bca9b50baa":("4013288210265","05004503001"),
    "/product/c96c7851f4c75f50af55ec7d":("4013288210272","05004504001"),
    "/product/57170cfb75c24ba3841b2dbd":("4013288210289","05004505001"),
    "/product/c18bd44689484f89a99857ff":("4013288210319","05004508001"),
    "/product/677df97f9af72ea05e52120b":("4013288210326","05004509001"),
    "/product/fc6c879f41ee32904665058a":("4013288210425","05004534001"),
    "/product/d0f044208fbbfb3d2af37012":("4013288210456","05004537001"),
    "/product/bc91851b0f31355b6e14f8a0":("4013288210463","05004538001"),
    "/product/6777d68ea0cb7b6c253e5043":("4013288210470","05004539001"),
    "/product/77213ca9a6b634ce0f472451":("4013288210487","05004540001"),
    "/product/015029b0d397daec471de8c6":("4013288210586","05004552001"),
    "/product/69b664c1715b893fd67fb419":("4013288210616","05004555001"),
    "/product/d83950e69bc017fda00ccbcd":("4013288184696","05020064001"),
    "/product/1325a309d884cfe612e43436":("4013288183910","05020066001"),
    "/product/29a77f887bed839f147558ef":("4013288184702","05020068001"),
    "/product/7a4e22454dc0fbfa6f507a0d":("4013288210647","05004558001"),
}
_GETGOODS_WERA_ARCHIVE_NOTICE={
 "de":"Für dieses Produkt liegt derzeit kein bestätigtes Händlerangebot vor. Preis, Lieferung und Kauf sind derzeit nicht verfügbar.",
 "en":"There is currently no confirmed retailer offer for this product. Price, delivery and purchase are currently unavailable.",
 "fr":"Aucune offre marchande n’est actuellement confirmée pour ce produit. Le prix, la livraison et l’achat sont indisponibles.",
 "es":"Actualmente no hay una oferta comercial confirmada para este producto. El precio, la entrega y la compra no están disponibles.",
 "it":"Al momento non è confermata alcuna offerta commerciale per questo prodotto. Prezzo, consegna e acquisto non sono disponibili.",
 "nl":"Er is momenteel geen bevestigd winkelaanbod voor dit product. Prijs, levering en aankoop zijn momenteel niet beschikbaar.",
 "pl":"Obecnie nie ma potwierdzonej oferty sprzedawcy dla tego produktu. Cena, dostawa i zakup są niedostępne.",
 "pt":"Não existe atualmente uma oferta confirmada de um comerciante para este produto. Preço, entrega e compra estão indisponíveis.",
 "ar":"لا يوجد حالياً عرض مؤكد من التاجر لهذا المنتج. السعر والتوصيل والشراء غير متاحة حالياً.",
 "hi":"इस उत्पाद के लिए फिलहाल किसी विक्रेता का पुष्ट ऑफ़र नहीं है। मूल्य, डिलीवरी और खरीद अभी उपलब्ध नहीं हैं."
}

def unavailable_getgoods_wera_page(path,lang="de",delivery=""):
    from html import escape
    known=_GETGOODS_WERA_ARCHIVE.get(path)
    if known is None: return None
    gtin,part=known
    # The historical identity must still match the precise public path
    # and the existing reviewed German source title.
    if not gtin_ok(gtin) or product_path({"market":"AT","gtin":gtin,"shop":"getgoods DE","currency":"EUR"})!=path: return None
    family=europe.CARD_LABEL_FAMILIES.get("wera-at-verified20-"+part)
    if not family or len(family)!=len(europe.CARD_LABEL_LANGS): return None
    original=family[europe.CARD_LABEL_LANGS.index("de")]
    if part not in original or not original.startswith("Wera "): return None
    lang=lang if lang in europe.LANGS else "de"
    direction="rtl" if lang=="ar" else "ltr"
    canonical=PUBLIC_URL.rstrip("/")+path
    title=europe.localized_product_title(original,lang)
    data={"@context":"https://schema.org","@type":"Product","name":title,
          "url":canonical,"brand":{"@type":"Brand","name":"Wera"},"gtin":gtin,"mpn":part}
    structured=json.dumps(data,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    safe=lambda x:escape(x,quote=True)
    label=CATALOG_PAGE_I18N[lang]["all_catalog"]
    return ('<!doctype html><html lang="'+lang+'" dir="'+direction+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow,max-image-preview:large"><title>'+safe(title)+' | AC GlobalShop</title><link rel="canonical" href="'+safe(canonical)+'"><script type="application/ld+json">'+structured+'</script><style>'+PRODUCT_DETAIL_CSS+'</style></head><body><main><nav><a href="'+safe("/"+lang if lang!="de" else "/")+'">AC GlobalShop</a></nav><h1>'+safe(title)+'</h1><p>GTIN: '+safe(gtin)+'</p><p role="status">'+safe(_GETGOODS_WERA_ARCHIVE_NOTICE[lang])+'</p><p><a href="'+safe(localized_detail_href("/produkte",lang,delivery))+'">'+safe(label)+' →</a></p></main></body></html>').encode()


def unavailable_known_product_page(lang="de"):
    """Existing public exact URL only, without a live offer/price or partner link."""
    from html import escape
    lang=lang if lang in europe.LANGS else "de"
    direction="rtl" if lang=="ar" else "ltr"
    canonical=PUBLIC_URL.rstrip("/")+rockbros_stock_guard.ARCHIVE_PATH
    title=europe.localized_product_title(rockbros_stock_guard.ARCHIVE_TITLE,lang)
    data={"@context":"https://schema.org","@type":"Product","name":title,"url":canonical,"brand":{"@type":"Brand","name":"Qunature"},"gtin":rockbros_stock_guard.ARCHIVE_GTIN}
    structured=json.dumps(data,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    safe=lambda x:escape(x,quote=True)
    label=CATALOG_PAGE_I18N[lang]["all_catalog"]
    return ('<!doctype html><html lang="'+lang+'" dir="'+direction+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow,max-image-preview:large"><title>'+safe(title)+' | AC GlobalShop</title><link rel="canonical" href="'+safe(canonical)+'"><script type="application/ld+json">'+structured+'</script><style>'+PRODUCT_DETAIL_CSS+'</style></head><body><main><nav><a href="/">AC GlobalShop</a></nav><h1>'+safe(title)+'</h1><p>GTIN: '+rockbros_stock_guard.ARCHIVE_GTIN+'</p><p role="status">'+safe(rockbros_stock_guard.archive_text(lang))+'</p><p><a href="'+safe(localized_detail_href("/produkte",lang))+'">'+safe(label)+' →</a></p></main></body></html>').encode()


def public_product_page(o, catalogue=None, comparable=None,lang="de",delivery=""):
    if lang in europe.DETAIL_I18N: return localized_product_detail(o,catalogue,comparable,lang,delivery)
    from html import escape
    title=escape(o["title"])
    price=o["price_cents"]
    region=escape(str(o.get("market","DE")))
    canonical=PUBLIC_URL.rstrip("/")+product_path(o)
    images=preview_image_list(o)
    parts=['<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+' | AC GlobalShop</title><meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="'+canonical+'"><meta name="description" content="'+escape(product_summary(o),quote=True)+'"><style>'+PRODUCT_DETAIL_CSS+'</style></head><body><main><nav aria-label="Brotkrumennavigation"><a href="/">AC GlobalShop</a> › <a href="/produkte">Produktkatalog</a> › '+title+'</nav><article class="product-detail"><div class="gallery">']
    if images:
        parts.append('<button id="zoom" type="button" style="width:100%;border:0;background:white;cursor:zoom-in" aria-label="Produktbild vergrößern"><img id="main-image" src="'+escape(images[0],quote=True)+'" alt="'+title+'" referrerpolicy="no-referrer"></button><div class="thumbs">')
        for image in images:
            parts.append('<button type="button" data-photo="'+escape(image,quote=True)+'" aria-label="Produktbild auswählen"><img loading="lazy" src="'+escape(image,quote=True)+'" alt="'+title+'" referrerpolicy="no-referrer"></button>')
        parts.append('</div><dialog id="photo-dialog"><form method="dialog"><button>Schließen</button></form><img id="zoom-image" alt="'+title+'" referrerpolicy="no-referrer"></dialog>')
    else: parts.append('<p>Produktbild nicht verfügbar</p>')
    parts.append('</div><div><p>'+escape(GROUP_LABELS.get(catalog_group(o),o["category"]) if affiliate_pilot_enabled() else CATEGORY_NAMES.get(o["category"],o["category"]))+'</p><h1>'+title+'</h1>')
    if o.get("brand"): parts.append('<p>Marke: '+escape(o["brand"])+'</p>')
    stamp=catalog_timestamp(o.get("checked_at"))
    price_date=stamp.astimezone(ZoneInfo("Europe/Berlin")).strftime("%d.%m.%Y, %H:%M Uhr (deutsche Zeit)") if stamp else "nicht bekannt"
    parts.append('<p>Händler: '+escape(o["shop"])+' · Markt '+region+'</p><p class="price">'+escape(price_label(o))+'</p><p class="offer-note"><small>Preisstand: '+escape(price_date)+'</small></p>')
    if o.get("gtin"): parts.append('<p>GTIN: '+escape(o["gtin"])+'</p>')
    parts.append(shipping_summary(o))
    if affiliate_purchase_allowed(o) and (not delivery or verified_delivery_country(o)==delivery): parts.append(affiliate_choice_html(o))
    elif commercial_ready() and not offer_access_blocked(o) and (not delivery or verified_delivery_country(o)==delivery): parts.append('<a class="buy" href="'+escape(o["url"],quote=True)+'" rel="sponsored noopener noreferrer" target="_blank">Zum Händler · Werbung</a><p>Bei einem qualifizierten Kauf können wir eine Provision erhalten.</p>')
    else:
        parts.append('<p><strong>Produktvorschau:</strong> Dieses Angebot dient aktuell zur Information. Ein Partnerlink zum Kauf ist noch nicht verfügbar.</p>')
        parts.append(offer_update_notice(o,"de",delivery))
        if affiliate_pilot_enabled(): parts.append('<p><a href="/produkte?buy=1">Aktuell kaufbare Partnerangebote ansehen →</a></p>')
    catalogue=approved_offers(scope="all") if catalogue is None else catalogue
    related=[p for p in catalogue if p["category"]==o["category"] and p["market"]==o["market"] and p["currency"]==o["currency"] and product_path(p)!=product_path(o)][:4]
    parts.append('</div></article>')
    if str(o.get("gtin","")) not in ("720073146978","709688669317") or not delivery or verified_delivery_country(o)==delivery:
        parts.append(verified_buyer_guide(o))
    if o.get("supplier_description"):
        parts.append('<section aria-label="Produktbeschreibung"><h2>Produktbeschreibung laut Händler</h2><p>'+escape(o["supplier_description"])+'</p><p><small>Quelle: '+escape(o["shop"])+', Händlerdaten. Angaben vor einem Kauf beim Händler prüfen.</small></p></section>')
    for slug,guide in kaufhilfe.GUIDES.items():
        if o.get("market")=="DE" and re.search(guide[-1],o["title"],flags=re.I):
            parts.append('<p><strong>Passender Einkaufsratgeber:</strong> <a href="/'+slug+'">'+escape(guide[0])+'</a></p>')
    parts.append(verified_offer_costs(o,catalogue if comparable is None else comparable,include_summary=False))
    if related:
        parts.append('<h2>Weitere Angebote dieser Kategorie im selben Markt</h2><ul>')
        for p in related: parts.append('<li><a href="'+product_path(p)+'">'+escape(p["title"])+'</a></li>')
        parts.append('</ul>')
    parts.append("""<script>(function(){const main=document.getElementById('main-image'),d=document.getElementById('photo-dialog'),z=document.getElementById('zoom-image');if(!main)return;document.querySelectorAll('[data-photo]').forEach(b=>b.addEventListener('click',()=>{main.src=b.dataset.photo}));document.getElementById('zoom').addEventListener('click',()=>{z.src=main.src;if(d.showModal)d.showModal()});})();</script></main></body></html>""")
    page=''.join(parts).replace("</head>",product_search_metadata(o)+"</head>",1)
    if o["currency"]!="EUR": page=page.replace('<a href="/produkte">Produktkatalog</a>','<a href="/international">Internationale Angebote</a>',1)
    return page.encode()

def marketing_drafts():
    if study_mode(): return {"state":"study_only","publication":"paused","launch_copy":{},"offer_drafts":[]}
    # Drafts only, no posting and no fabricated price or savings claims.
    messages = {
        "de": "Was kostet dein Einkauf mit Versand? AC GlobalShop bereitet den Preisvergleich für Deutschland vor. Entdecke die ersten Kategorien.",
        "en": "How much will you pay with shipping? We’re building AC GlobalShop to compare total prices in Germany. Explore the first categories.",
        "ar": "كم ستدفع بعد إضافة الشحن؟ نجهّز AC GlobalShop لمقارنة التكلفة الإجمالية في ألمانيا. اكتشف الأقسام الأولى.",
        "fr": "Quel prix paierez-vous avec la livraison ? AC GlobalShop prépare son comparateur de prix pour l’Allemagne. Découvrez les premières catégories.",
        "es": "¿Cuánto pagarás con el envío? Estamos preparando AC GlobalShop para comparar precios totales en Alemania. Explora las primeras categorías.",
        "it": "Quanto spenderai con la spedizione? Stiamo preparando AC GlobalShop per confrontare i prezzi totali in Germania. Scopri le prime categorie.",
        "pt": "Quanto vai pagar com os portes de envio? Estamos a preparar o AC GlobalShop para comparar preços totais na Alemanha. Explore as primeiras categorias.",
    }
    general = {lang: message + " " + PUBLIC_URL for lang, message in messages.items()}
    offers=[]
    if commercial_ready():
        for o in approved_offers()[:3]:
            # Unknown shipping is not an all-in price.
            if offer_access_blocked(o) or scoped_shipping_cents(o) is None: continue
            total=(o["price_cents"]+scoped_shipping_cents(o))/100
            offers.append({"title":o["title"],"caption_de":"Werbung / Affiliate-Link: "+o["title"]+" – Gesamtpreis "+format(total,".2f")+" EUR ("+shipping_destination(o)+") bei "+o["shop"]+". Stand: "+o["checked_at"]+". Preis und Verfügbarkeit können sich ändern. "+o["url"],"source_checked_at":o["checked_at"]})
    return {"state":"draft_only","publication":"not_connected","launch_copy":general,"offer_drafts":offers}

# The protected group view probes fixed public endpoints. No customer, payment
# or account identifiers are passed to a store when checking availability.
_GROUP_ENDPOINTS = (
    ("AC Digital Solutions", "https://vermillion-biscuit-45e99e.netlify.app/"),
    ("AC Electronic Shop", "https://www.acelectronic-shop.de/"),
)
_group_probe_lock = threading.Lock()
_group_probe_cache = None


def group_store_probes():
    """Cache both outcomes for five minutes to bound owner-triggered probes."""
    from concurrent.futures import ThreadPoolExecutor
    from urllib.request import urlopen

    def probe(endpoint):
        name, url = endpoint
        try:
            with urlopen(Request(url, method="HEAD", headers={"User-Agent":"ACGroupHealth/1.0"}), timeout=5) as response:
                code = response.status
        except HTTPError as error:
            code = error.code
        except (OSError, ValueError):
            code = None
        return name, url, code

    global _group_probe_cache
    with _group_probe_lock:
        current = time.monotonic()
        if _group_probe_cache and current - _group_probe_cache[0] < 300:
            return _group_probe_cache[1:]
        with ThreadPoolExecutor(max_workers=len(_GROUP_ENDPOINTS)) as pool:
            rows = tuple(pool.map(probe, _GROUP_ENDPOINTS))
        checked = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _group_probe_cache = (time.monotonic(), checked, rows)
        return checked, rows


def group_owner_page():
    from html import escape
    from owner_dashboard import berlin_time
    status = sync_status()["networks"]["awin"]
    checked, probes = group_store_probes()
    imported = status.get("count")
    if status.get("state") != "ok":
        catalog = "المزامنة الحالية غير مؤكدة"
    elif type(imported) is int:
        catalog = f"{imported:,} عرضًا مستوردًا"
        native = status.get("international_count")
        if type(native) is int:
            catalog += f" · {native:,} بعملات غير اليورو"
    else:
        catalog = "العدد غير متاح"
    rows = [("AC GlobalShop", PUBLIC_URL, "لوحة المالك تستجيب", catalog, berlin_time(status.get("updated_at")))]
    for name, url, code in probes:
        availability = "تعذّر الاتصال" if code is None else f"HTTP {code}"
        rows.append((name, url, availability, "بيانات الإدارة غير متاحة", berlin_time(checked)))
    body = "".join(
        "<tr><th scope=\"row\"><a rel=\"noreferrer\" href=\"" + escape(url, quote=True) + "\">"
        + escape(name) + "</a></th><td>" + escape(availability) + "</td><td>"
        + escape(details) + "</td><td>" + escape(updated) + "</td></tr>"
        for name, url, availability, details, updated in rows
    )
    return ("""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>إدارة المتاجر | AC GROUP</title>
<style>
body{font:16px/1.65 system-ui,sans-serif;background:#f3f6f6;color:#132c36;margin:0}
main{max-width:980px;margin:36px auto;padding:0 20px}a{color:#065f58}
section{background:white;border:1px solid #d9e4e5;border-radius:12px;padding:16px;margin:18px 0}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;min-width:610px}
th,td{text-align:start;padding:12px;border-bottom:1px solid #d9e4e5}
h1{font-size:clamp(1.45rem,5vw,2.25rem)}h2{font-size:1.1rem}
</style><main><a href="/owner">العودة إلى لوحة AC GlobalShop</a>
<h1>إدارة المتاجر · AC GROUP</h1>
<section class="scroll"><table><thead><tr><th>الموقع</th><th>الاستجابة</th><th>بيانات الكتالوج</th><th>آخر تحقق أو تحديث · برلين</th></tr></thead>
<tbody>""" + body + """</tbody></table></section>
<section><h2>المبيعات والعمولات والأرصدة</h2><p>بيانات المعاملات المالية والزيارات والفهرسة الفعلية غير متاحة من الاتصالات الحالية لهذه اللوحة.</p></section>
</main></html>""").encode()


# Four hundred simultaneous image/card requests must not create parallel
# full catalogue copies. Limit costly handlers without delaying health/legal pages.
_PUBLIC_HEAVY_REQUESTS=threading.BoundedSemaphore(2)
# Both sitemap endpoints share one slot; leave capacity for customer/catalog requests.
_SITEMAP_REQUESTS=threading.BoundedSemaphore(1)
_PRODUCT_REQUESTS=threading.BoundedSemaphore(6)

class Handler(BaseHTTPRequestHandler):
    def send_body(self,status,body,typ="text/plain; charset=utf-8",extra=None):
        path=urlsplit(self.path).path
        if status in (200, 400) and typ.startswith("text/html") and preview_public_path(path):
            lang="de"
            if path in ("/produkte","/international") or re.fullmatch(r"/product/[a-f0-9]{24}",path):
                try: lang=catalog_language(parse_qs(urlsplit(self.path).query,max_num_fields=8))
                except ValueError: pass
            body=preview_legal_links(body,lang)
            if status == 200 and path != "/study" and preview_legal_ready():
                lang=path[1:] if path[1:] in europe.LANGS else lang
                body=customer_support_links(body,lang)
                if affiliate_pilot_enabled():
                    body=awin_consent.decorate(body,lang)
        self.send_response(status)
        if status == 200 and len(body) >= 65536 and path in ("/", "/sitemap.xml", "/sitemap-urls.xml"):
            self.send_header("Vary", "Accept-Encoding")
            if "gzip" in [v.strip().lower() for v in self.headers.get("Accept-Encoding", "").split(",")]:
                body = gzip.compress(body, compresslevel=2)
                self.send_header("Content-Encoding", "gzip")
        headers={"Cache-Control":"no-store","X-Robots-Tag":"noindex, nofollow","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY"}
        if typ.startswith("text/html") and study_mode() and preview_legal_ready() and preview_public_path(path):
            hosts=[v.strip().lower() for v in os.getenv("AC_PREVIEW_IMAGE_HOSTS","").split(",")]
            allowed=["https://"+v for v in hosts if re.fullmatch(r"[a-z0-9]+(?:[.-][a-z0-9]+)+",v)]
            headers["Content-Security-Policy"]="img-src 'self' data: "+' '.join(sorted(set(allowed)))
        for k,v in {**headers,**(extra or {})}.items(): self.send_header(k,v)
        self.send_header("Content-Type",typ)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        if self.command!="HEAD":
            try: self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError): pass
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
    def do_HEAD(self):
        if urlsplit(self.path).path in ("/","/produkte","/international","/robots.txt","/sitemap.xml","/sitemap-urls.xml",*PREVIEW_LEGAL_ROUTES) or re.fullmatch(r"/(?:product/[a-f0-9]{24}|getgoods-image/[a-f0-9]{24}\.jpg)",urlsplit(self.path).path):
            return self.do_GET()
        if urlsplit(self.path).path[1:] in europe.LANGS and study_mode():
            return self.do_GET()
        if urlsplit(self.path).path in {"/ratgeber/"+asset for asset in offer_illustration_assets() | {"hero-shopping.webp",CATEGORY_PHOTO_ASSET}}:
            return self.do_GET()
        if urlsplit(self.path).path in {"/ratgeber/"+slug+".jpg" for slug in (*kaufhilfe.GUIDES,*auswahl.GROUPS,*europe.POSTERS)}:
            return self.do_GET()
        self.send_error(501)

    def log_request(self,code="-",size="-"):
        # Omit query strings, client addresses and paths on the campaign journey.
        path=getattr(self,"path","").split("?",1)[0]
        if path in ("/international","/produkte") or path.startswith(("/product/","/vergleich/","/getgoods-image/")) or path[1:] in (*kaufhilfe.GUIDES,*auswahl.GROUPS,*europe.LANGS,*('ratgeber/'+k+'.jpg' for k in europe.POSTERS)):
            return
        super().log_request(code,size)

    def do_GET(self):
        path=urlsplit(self.path).path
        detail=bool(re.fullmatch(r"/product/[a-f0-9]{24}",path))
        heavy=(path in ("/","/international","/produkte","/sitemap.xml","/sitemap-urls.xml") or path[1:] in kaufhilfe.GUIDES)
        if not (detail or heavy): return self._do_GET()
        # Detail lookups are now indexed and bounded independently so a sitemap
        # request or catalog page cannot starve crawler requests for products.
        gate=_PRODUCT_REQUESTS if detail and preview_cache_key() and awin_merchant()=="auto" else _PUBLIC_HEAVY_REQUESTS
        sitemap=path in ("/sitemap.xml","/sitemap-urls.xml")
        # Reserve only one of the two expensive-request slots for XML creation.
        # A second crawler sitemap request cannot block the public front page.
        # Waiting is short and bounded; never increase the overall concurrency limit.
        if sitemap and not _SITEMAP_REQUESTS.acquire(timeout=2):
            return self.send_body(503,b"Sitemap busy; please retry",extra={"Retry-After":"5"})
        try:
            if not gate.acquire(timeout=0.5 if gate is _PRODUCT_REQUESTS else 3):
                return self.send_body(503,b"Catalog busy; please retry",extra={"Retry-After":"5"})
            try: return self._do_GET()
            finally: gate.release()
        finally:
            if sitemap: _SITEMAP_REQUESTS.release()

    def _do_GET(self):
        path=urlsplit(self.path).path
        if path in {"/ratgeber/"+slug+".jpg" for slug in (*kaufhilfe.GUIDES,*auswahl.GROUPS,*europe.POSTERS)}:
            try: poster=(Path(__file__).parent/path[1:]).read_bytes()
            except OSError: return self.send_body(404,b"Not found")
            return self.send_body(200,poster,"image/jpeg",{"Cache-Control":"public, max-age=3600"})
        if path in {"/ratgeber/"+asset for asset in offer_illustration_assets() | {"hero-shopping.webp",CATEGORY_PHOTO_ASSET}}:
            try: img=(Path(__file__).parent/path[1:]).read_bytes()
            except OSError: return self.send_body(404,b"Not found")
            return self.send_body(200,img,"image/webp",{"Cache-Control":"public, max-age=604800"})
        if path=="/ratgeber/einkaufswelt.png":
            try: img=base64.b64decode((Path(__file__).parent/"ratgeber/einkaufswelt.b64").read_bytes(),validate=True)
            except (OSError,ValueError): return self.send_body(404,b"Not found")
            return self.send_body(200,img,"image/png",{"Cache-Control":"public, max-age=604800"})
        if path in APP_ASSETS: return self.send_body(200,*APP_ASSETS[path])
        if path=="/health": return self.send_body(200,b"ok")
        if path=="/international" or (path=="/produkte" and study_mode()):
            query=urlsplit(self.path).query
            if len(query)>1000: return self.send_body(400,b"Invalid query")
            try: params=parse_qs(query,max_num_fields=8)
            except ValueError: return self.send_body(400,b"Invalid query")
            pending=catalog_pending(timeout=8)
            body=international_catalog_page(params,pending,full=path=="/produkte")
            canonical_page=re.fullmatch(r"page=([2-9]|[1-9][0-9]{1,3})",query)
            exact_page=bool(canonical_page and ('rel="canonical" href="'+PUBLIC_URL.rstrip("/")+path+"?"+query+'"').encode() in body)
            return self.send_body(200,body,"text/html; charset=utf-8",{"X-Robots-Tag":"noindex, follow" if pending or (query and not exact_page) else "index, follow"})
        if path in PREVIEW_LEGAL_ROUTES:
            if not preview_legal_ready(): return self.send_body(404,b"Not found")
            return self.send_body(200,preview_legal_page(path),"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow"})
        if path in ("/sitemap.xml","/sitemap-urls.xml"):
            ids=startup_sitemap_ids()
            body=public_sitemap(ids,include_images=path=="/sitemap.xml")
            return self.send_body(200,body,"application/xml; charset=utf-8",{"X-Robots-Tag":"index, follow","Cache-Control":"public, max-age=60" if _first_sync_complete.is_set() else "no-store"})
        if path=="/"+INDEXNOW_KEY+".txt": return self.send_body(200,INDEXNOW_KEY.encode(),"text/plain; charset=utf-8")
        media_files={"/media/launch-de.mp4":"launch-video.b64","/media/ad-de.mp4":"ad-de.b64","/media/ad-en.mp4":"ad-en.b64"}
        if path in media_files:
            try: video=base64.b64decode(Path(__file__).with_name(media_files[path]).read_bytes(),validate=True)
            except (OSError,ValueError): return self.send_body(503,b"Media unavailable")
            return self.send_body(200,video,"video/mp4",{"Cache-Control":"public, max-age=3600"})
        if study_mode():
            if path=="/study": return self.send_body(200,study_page(),"text/html; charset=utf-8")
            if path[1:] in europe.LANGS:
                lang=path[1:]
                if self.command=="GET": europe.record(lang,urlsplit(self.path).query)
                pilot=affiliate_pilot_enabled()
                return self.send_body(200,europe.render(lang,PUBLIC_URL,buyable=pilot,storefront=localized_storefront_data() if pilot else None),"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow, max-image-preview:large"})
            if path[1:] in auswahl.GROUPS:
                slug=path[1:]
                tagged=kaufhilfe.tagged(urlsplit(self.path).query,slug)
                kaufhilfe.event(slug,"guide",tagged)
                return self.send_body(200,auswahl.guide(slug,PUBLIC_URL,tagged),"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow, max-image-preview:large"})
            if path.startswith("/vergleich/"):
                key=path.removeprefix("/vergleich/")
                if key not in auswahl.BY_ID:
                    return self.send_body(404,kaufhilfe.gone(),"text/html; charset=utf-8",{"X-Robots-Tag":"noindex, follow"})
                query=urlsplit(self.path).query
                via=parse_qs(query).get("via",[""])[0] if len(query)<1024 else ""
                origin=via.removesuffix("-tt")
                if origin not in auswahl.GROUPS: origin=""
                marked=bool(origin and via.endswith("-tt"))
                if origin: kaufhilfe.event(origin,"detail",marked)
                print("editorial_item "+key+(" tiktok" if marked else " other"),flush=True)
                return self.send_body(200,auswahl.detail(key,PUBLIC_URL,origin),"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow, max-image-preview:large"})
            if path[1:] in kaufhilfe.GUIDES:
                slug=path[1:]
                tagged=kaufhilfe.tagged(urlsplit(self.path).query,slug)
                pending=catalog_pending(timeout=2)
                page=kaufhilfe.render(slug,approved_offers(),product_path,editorial_picture,PUBLIC_URL,tagged,pending)
                if self.headers.get("X-AC-Refresh")!="catalog":
                    kaufhilfe.event(slug,"guide",tagged)
                return self.send_body(200,page,"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow, max-image-preview:large"})
            # Explicitly authorized public read-only catalogue; commercial_ready() remains false.
            if path=="/":
                pending=catalog_pending(timeout=8)
                page=study_catalog_landing().replace(b"</head>",b'<meta name="verification" content="f750631445fcf9d151896b6d311170d0" /></head>',1)
                if pending: page=page.replace(b"</head>",b'<meta http-equiv="refresh" content="5"></head>',1)
                return self.send_body(200,page,"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow"})
        if path == "/robots.txt":
            robots = f"User-agent: *\nAllow: /\nSitemap: {PUBLIC_URL}sitemap-urls.xml\n"
            return self.send_body(200, robots.encode(), "text/plain; charset=utf-8")
        if path == "/":
            # Wait briefly for the shared startup refresh, without another download.
            pending=False
            if os.getenv("AC_CATALOG_APPROVED")=="yes" and awin_configured():
                pending=not _first_sync_complete.wait(timeout=8)
            page=public_landing().replace(b"</head>",b'<meta name="verification" content="f750631445fcf9d151896b6d311170d0" /></head>',1)
            if pending:
                page=page.replace(b"</head>",b'<meta http-equiv="refresh" content="4"></head>',1)
            return self.send_body(200, page, "text/html; charset=utf-8",
                                  {"X-Robots-Tag": "index, follow"})
        m=re.fullmatch(r"/getgoods-image/([a-f0-9]{24})\.jpg",path)
        if m:
            if not (study_mode() and preview_legal_ready()): return self.send_body(404,b"Image unavailable")
            _,offer,_,_=lookup_product("/product/"+m.group(1))
            if offer is None or not getgoods_preview_image_source(offer): return self.send_body(404,b"Image unavailable")
            b=getgoods_image_bytes(offer)
            if not b: return self.send_body(503,b"Image temporarily unavailable",extra={"Retry-After":"60"})
            return self.send_body(200,b,"image/jpeg",{"Cache-Control":"public, max-age=3600","X-Robots-Tag":"index, follow"})
        if re.fullmatch(r"/product/[a-f0-9]{24}",path):
            if catalog_pending(timeout=8):
                return self.send_body(503,b"Catalog synchronizing","text/plain; charset=utf-8",{"Retry-After":"60"})
            available,offer,related,matching=lookup_product(path)
            # A successful source refresh can temporarily drop a verified
            # historic Wera identity. Keep its exact page reachable without
            # restoring the feed row or granting a purchase. A cold/error
            # sync still returns the existing 503, and current rows win.
            if (offer is None and path in _GETGOODS_WERA_ARCHIVE
                    and _first_sync_complete.is_set()
                    and sync_status().get("networks",{}).get("awin",{}).get("state")=="ok"
                    and os.getenv("AC_CATALOG_APPROVED")=="yes" and awin_configured()
                    and (study_mode() and preview_legal_ready() or commercial_ready())):
                try: archive_params=parse_qs(urlsplit(self.path).query,max_num_fields=8)
                except ValueError: archive_params={}
                archive_lang=catalog_language(archive_params)
                archive_delivery=str(archive_params.get("delivery",[""])[0]).upper()
                page=unavailable_getgoods_wera_page(path,archive_lang,archive_delivery)
                if page is not None:
                    return self.send_body(200,page,"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow, max-image-preview:large"})
            if study_mode() and not available:
                return self.send_body(503,b"Product preview temporarily unavailable",extra={"Retry-After":"300"})
            if offer is None:
                if not _first_sync_complete.is_set() and os.getenv("AC_CATALOG_APPROVED")=="yes" and awin_configured():
                    return self.send_body(503,b"Catalog synchronizing",extra={"Retry-After":"60"})
                if sync_status().get("networks",{}).get("awin",{}).get("state")=="error":
                    return self.send_body(503,b"Catalog temporarily unavailable",extra={"Retry-After":"300"})
                if (path==rockbros_stock_guard.ARCHIVE_PATH and _first_sync_complete.is_set()
                        and sync_status().get("networks",{}).get("awin",{}).get("state")=="ok"
                        and os.getenv("AC_CATALOG_APPROVED")=="yes" and awin_configured()
                        and (study_mode() and preview_legal_ready() or commercial_ready())):
                    try: archive_lang=catalog_language(parse_qs(urlsplit(self.path).query,max_num_fields=8))
                    except ValueError: archive_lang="de"
                    return self.send_body(200,unavailable_known_product_page(archive_lang),"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow, max-image-preview:large"})
                if study_mode():
                    return self.send_body(404,kaufhilfe.gone(),"text/html; charset=utf-8",{"X-Robots-Tag":"noindex, follow"})
                return self.send_body(404,b"Product unavailable")
            if study_mode():
                query=urlsplit(self.path).query
                via=parse_qs(query).get("via",[""])[0] if len(query)<1024 else ""
                kaufhilfe.event(via.removesuffix("-tt"),"detail",via.endswith("-tt"))
            try: detail_params=parse_qs(urlsplit(self.path).query,max_num_fields=8)
            except ValueError: detail_params={}
            detail_lang=catalog_language(detail_params)
            detail_delivery=str(detail_params.get("delivery",[""])[0]).upper()
            if not re.fullmatch(r"[A-Z]{2}",detail_delivery): detail_delivery=""
            return self.send_body(200,public_product_page(offer,related,matching,detail_lang,detail_delivery),"text/html; charset=utf-8",{"X-Robots-Tag":"index, follow, max-image-preview:large"})
        user,password=credentials()
        if not user or not password: return self.send_body(503,b"Private preview not configured")
        if path not in ("/demo","/login","/catalog","/api/offers","/ops","/marketing","/owner","/owner/group"): return self.send_body(404,b"Not found")
        if not self.authorized(password):
            if path=="/api/offers": return self.send_body(401,b'{"error":"unauthorized"}',"application/json")
            return self.login_page()
        if path=="/owner/group":
            return self.send_body(200,group_owner_page(),"text/html; charset=utf-8")
        if path in ("/owner","/login"):
            from owner_dashboard import render
            offers=approved_offers()
            dashboard=render(sync_status(),offers,marketing_drafts()).replace(b'<nav>',b'<p><a href="/owner/group">AC GROUP</a></p>'+comparison_panel(offers).encode()+b'<nav>',1)
            return self.send_body(200,dashboard,"text/html; charset=utf-8")
        if path=="/marketing": return self.send_body(200,json.dumps(marketing_drafts(),ensure_ascii=False,indent=2).encode(),"application/json; charset=utf-8")
        if path=="/ops":
            status=sync_status()
            status["valid_offers"]=len(approved_offers())
            status["international_offers"]=len(international_offers())
            status["title_coverage"]=title_coverage_snapshot()
            return self.send_body(200,json.dumps(status,ensure_ascii=False,indent=2).encode(),"application/json; charset=utf-8")
        if path=="/api/offers":
            try: q=parse_qs(urlsplit(self.path).query,max_num_fields=4).get("q",[""])[0][:160]
            except ValueError: return self.send_body(400,b'{"error":"invalid query"}',"application/json")
            return self.send_body(200,json.dumps({"offers":[dict(o,shipping_cents=scoped_shipping_cents(o)) for o in approved_offers(q)],"search_mode":"keywords_fallback"}).encode(),"application/json")
        return self.send_body(200,storefront(path=="/catalog"),"text/html; charset=utf-8")
    def do_POST(self):
        if urlsplit(self.path).path=="/study":
            if not study_open(): return self.send_body(403,b"Study closed")
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=2048: return self.send_body(400,b"Bad request")
                form=parse_qs(self.rfile.read(n).decode(),max_num_fields=4)
                ok=study_response(form)
            except (ValueError,UnicodeError): return self.send_body(400,b"Bad request")
            return self.send_body(200 if ok else 400,study_page("thanks" if ok else "invalid"),"text/html; charset=utf-8")
        if urlsplit(self.path).path == "/logout":
            return self.send_body(303, b"", extra={
                "Location": "/login",
                "Set-Cookie": "acpreview=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Strict"
            })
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
        return self.send_body(303,b"",extra={"Location":"/owner","Set-Cookie":"acpreview="+token(password)+"; Path=/; Max-Age=43200; Secure; HttpOnly; SameSite=Strict"})

# CJ read-only candidate discovery. No listings, orders, payments or public
# catalogue changes. The supplier's listing count is a demand proxy, not sales.
_CJ_BASE="https://developers.cjdropshipping.com/api2.0/v1"
_CJ_MARKETS=("DE","US","GB","CA","AU","CN","FR","ES","IT","PL")
_CJ_KEYWORDS=("drawer organizer","cable organizer","canvas tote","packing cubes","pet waste bag holder","desk organizer","tool organizer","storage bag")
_CJ_PATHS={"/authentication/getAccessToken","/shop/getShops","/product/listV2","/product/variant/query","/product/variant/queryByVid","/logistic/freightCalculate"}
def cj_read(path,token="",params=None,api_key=None,body=None):
    if path not in _CJ_PATHS or (api_key is not None)!=(path=="/authentication/getAccessToken"):
        raise ValueError("CJ operation not allowed")
    if (body is not None)!=(path=="/logistic/freightCalculate"):
        raise ValueError("CJ body not allowed")
    url=_CJ_BASE+path+("?" + urlencode(params) if params else "")
    headers={"Accept":"application/json"}
    data=None
    if api_key is not None:
        headers["Content-Type"]="application/json";data=json.dumps({"apiKey":api_key}).encode()
    elif token:
        headers["CJ-Access-Token"]=token
        if body is not None:
            headers["Content-Type"]="application/json";data=json.dumps(body).encode()
    else:
        raise ValueError("CJ token required")
    try:
        with _opener.open(Request(url,headers=headers,data=data),timeout=12) as response:
            raw=response.read(4_000_001)
            if len(raw)>4_000_000: raise ValueError("CJ response too large")
            response=json.loads(raw)
            if not isinstance(response,dict): raise ValueError("CJ response not object")
            return response
    except HTTPError as e:
        return {"code":e.code,"result":False}
def cj_success_payload(response):
    # Different CJ gateways may return result/success; only accept explicitly
    # successful documented numeric codes. Shape failures remain unconfirmed.
    if not isinstance(response,dict) or response.get("code") not in (0,200,"0","200"): return None
    if response.get("result") is False or response.get("success") is False: return None
    if response.get("result") is not True and response.get("success") is not True: return None
    return response.get("data")
def cj_shape(response):
    data=response.get("data")
    msg=str(response.get("message") or "").casefold()
    # Report only recognized categories, never raw message or response.
    category=next((x for x in ("success","unauthorized","not authorized","permission","expired","disabled","invalid","not found","busy","limit","error") if x in msg),"unknown")
    return {"code":response.get("code") if isinstance(response.get("code"),int) else "unknown","result_flag":response.get("result") if isinstance(response.get("result"),bool) else None,"success_flag":response.get("success") if isinstance(response.get("success"),bool) else None,"data_type":type(data).__name__,"data_present":data is not None,"message_category":category}
def cj_candidate(row,warehouse):
    if not isinstance(row,dict): return None
    pid=row.get("id"); sku=row.get("spu") or row.get("sku"); title=row.get("nameEn")
    if not isinstance(pid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",pid): return None
    if not isinstance(sku,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",sku): return None
    if not isinstance(title,str) or not title.strip(): return None
    if str(row.get("saleStatus"))!="3" or str(row.get("authorityStatus"))!="1": return None
    if row.get("myProduct") is True or str(row.get("isList"))=="1": return None
    if str(row.get("verifiedWarehouse"))!="1": return None
    try:
        stock=int(row.get("totalVerifiedInventory",0)); listed=int(row.get("listedNum",0))
        price=Decimal(str(row.get("sellPrice")))
        if stock<20 or not 0<price<=500 or not price.is_finite(): return None
    except (ValueError,TypeError,InvalidOperation): return None
    category=str(row.get("oneCategoryName") or row.get("threeCategoryName") or "")[:100]
    # Screening excludes categories requiring specialist review; remaining
    # candidates still need exact SKU/price, shipping, market rights and safety.
    if re.search(r"weapon|firearm|gun\b|ammunition|supplement|medicine|nicotine|tobacco|alcohol|adult|explosive|vape|cosmetic|battery",title+" "+category,re.I): return None
    return {"pid":pid,"sku":sku,"title":" ".join(title.split())[:200],"supplier_price_usd":str(price),"verified_stock":stock,"listed_count":max(0,listed),"warehouse_filter":warehouse,"category":category}
def cj_paced(path,token,**kwargs):
    time.sleep(1.15)
    response=cj_read(path,token=token,**kwargs)
    if str(response.get("code")) in ("429","401","403","1600014"):
        raise RuntimeError("CJ rate or authorization stop")
    return response

def cj_quote_eligible(c):
    # Conservative title/category gate; does not constitute safety approval.
    return bool(re.search(r"organizer|organiser|storage bag|packing cube|canvas bag|canvas tote|beanie|knitted hat|poop bag|waste bag|handbag",c["title"],re.I)) and not bool(re.search(r"electric|battery|medical|baby|child|cosmetic|makeup|nail|knife|weapon|jewelry|jewellery|heated|silicone food|food storage",c["title"]+" "+c["category"],re.I))

def cj_positive_price(value,allow_zero=False):
    try:
        price=Decimal(str(value))
        if price.is_finite() and (0<=price<=1000 if allow_zero else 0<price<=1000): return price
    except (ValueError,TypeError,InvalidOperation): pass
    return None

def cj_quote_candidate(c,token):
    origin=c["warehouse_filter"]
    variants=cj_success_payload(cj_paced("/product/variant/query",token,params={"pid":c["pid"],"countryCode":origin}))
    if not isinstance(variants,list): return None
    # Check actual supplier-managed inventory for the exact variant.
    valid=[]
    for v in variants[:50]:
        if not isinstance(v,dict) or str(v.get("pid"))!=c["pid"]: continue
        vid=v.get("vid"); sku=v.get("variantSku"); price=cj_positive_price(v.get("variantSellPrice"))
        if not isinstance(vid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",vid): continue
        if not isinstance(sku,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",sku) or price is None: continue
        valid.append((price,vid,sku))
    for base,vid,sku in sorted(valid)[:3]:
        detail=cj_success_payload(cj_paced("/product/variant/queryByVid",token,params={"vid":vid,"features":"enable_inventory"}))
        if not isinstance(detail,dict) or str(detail.get("vid"))!=vid or str(detail.get("pid"))!=c["pid"]: continue
        base=cj_positive_price(detail.get("variantSellPrice"))
        if base is None: continue
        stock=0
        for inv in detail.get("inventories") or []:
            if not isinstance(inv,dict) or inv.get("countryCode")!=origin or str(inv.get("verifiedWarehouse"))!="1": continue
            try: stock+=max(0,int(inv.get("cjInventory",0)))
            except (TypeError,ValueError): continue
        if stock<20: continue
        quotes=[]
        for dest in dict.fromkeys(("DE","US","GB","CA","AU",origin if origin!="CN" else "FR")):
            payload={"startCountryCode":origin,"endCountryCode":dest,"products":[{"quantity":1,"vid":vid}]}
            options=cj_success_payload(cj_paced("/logistic/freightCalculate",token,body=payload))
            available=[]
            if isinstance(options,list):
                for o in options:
                    if not isinstance(o,dict): continue
                    # Prefer total postage when actually supplied; otherwise
                    # separately identify costs that may remain unquoted.
                    quote=cj_positive_price(o.get("totalPostageFee"),allow_zero=True)
                    complete=quote is not None and quote>0
                    if not complete:
                        quote=cj_positive_price(o.get("logisticPrice"),allow_zero=True)
                        if quote is None: continue
                        for key in ("taxesFee","clearanceOperationFee"):
                            amount=cj_positive_price(o.get(key),allow_zero=True)
                            if amount is not None: quote+=amount
                    if quote<=0: continue
                    aging=str(o.get("logisticAging") or "")[:40]
                    method=str(o.get("logisticName") or "")[:80]
                    if not method: continue
                    available.append((quote,method,aging,complete))
            if available:
                price,method,aging,complete=min(available)
                quotes.append({"destination":dest,"shipping_usd":str(price),"supplier_plus_shipping_usd":str(base+price),"carrier":method,"shipping_time":aging,"quoted_total_postage":complete,"duties_and_local_tax_verified":False})
            else: quotes.append({"destination":dest,"shipping_usd":None})
        return {"pid":c["pid"],"variant_id":vid,"variant_sku":sku,"origin":origin,"verified_cj_stock":stock,"variant_cost_usd":str(base),"quotes":quotes,"profit_verified":False,"imported":False}
    return None

def cj_discover():
    # The configured API key is read only here and never logged or stored.
    key=os.getenv("CJ_API_KEY","")
    if not key or os.getenv("AC_CJ_DISCOVERY_ENABLED")!="yes": return
    if not _first_sync_complete.wait(timeout=180): return
    # Run at most once per UTC day per instance, even after a failed request.
    day=datetime.now(timezone.utc).date().isoformat()
    marker=Path(os.getenv("TMPDIR","/tmp"))/("ac-cj-discovery-"+day)
    try:
        fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
    except FileExistsError: return
    except OSError: return
    try:
        result=cj_read("/authentication/getAccessToken",api_key=key)
        data=cj_success_payload(result)
        token=data.get("accessToken") if isinstance(data,dict) else None
        if not isinstance(token,str) or not token:
            print("cj_discovery "+json.dumps({"stage":"auth","code":result.get("code")}),flush=True);return
        time.sleep(1.1)
        result=cj_read("/shop/getShops",token=token)
        shops=cj_success_payload(result)
        if isinstance(shops,dict):
            shops=next((shops[k] for k in ("shops","list","records","content") if isinstance(shops.get(k),list)),None)
        if not isinstance(shops,list):
            print("cj_discovery "+json.dumps({"stage":"shop_shape",**cj_shape(result)}),flush=True)
            if result.get("code") in (429,1600014): return
            shops=[]
        shopify=[x for x in shops if isinstance(x,dict) and str(x.get("type","")).casefold()=="shopify" and str(x.get("status"))=="1"]
        print("cj_discovery "+json.dumps({"stage":"shops","authorized_shopify_count":len(shopify),"shops":[{k:x.get(k) for k in ("id","name","aliasName","countryCode","currencyCode")} for x in shopify[:12]]}),flush=True)
        # Product discovery is read-only and independent of store authorization.
        # No shop match can never enable an import.
        pools={};seen=set()
        # First page of each local warehouse, then more depth in the populated
        # US/CN markets, and specific everyday goods without the trending flag.
        queries=[(w,1,None) for w in _CJ_MARKETS]
        queries.extend((w,p,None) for w in ("US","CN") for p in range(2,6))
        queries.extend((w,1,k) for k in _CJ_KEYWORDS for w in ("US","CN"))
        for warehouse,page,keyword in queries:
            params={"page":page,"size":60,"countryCode":warehouse,"startWarehouseInventory":20,"verifiedWarehouse":1,"orderBy":1,"sort":"desc","features":"enable_category"}
            if keyword: params["keyWord"]=keyword
            else: params["productFlag"]=0
            result=cj_paced("/product/listV2",token,params=params)
            data=cj_success_payload(result)
            if not isinstance(data,dict) or not isinstance(data.get("content"),list):
                print("cj_discovery "+json.dumps({"stage":"list","warehouse":warehouse,"page":page,"keyword":keyword,**cj_shape(result)}),flush=True)
                continue
            raw=[r for group in data["content"][:20] if isinstance(group,dict) for r in (group.get("productList") or [])[:60] if isinstance(r,dict)]
            candidates=[c for r in raw if (c:=cj_candidate(r,warehouse)) is not None]
            pools.setdefault(warehouse,[]).extend(candidates)
            print("cj_discovery "+json.dumps({"stage":"market","warehouse":warehouse,"page":page,"keyword":keyword,"rows":len(raw),"screened":len(candidates)}),flush=True)
        # Cross-market de-duplication before interleaving. Prefer straightforward
        # goods for freight tests, not cosmetics, electronics or medical items.
        for warehouse in pools:
            pools[warehouse]=sorted(pools[warehouse],key=lambda c:(not cj_quote_eligible(c),-c["listed_count"],-c["verified_stock"]))
        chosen=[]
        while len(chosen)<150 and any(pools.values()):
            for warehouse in list(pools):
                if pools[warehouse] and len(chosen)<150:
                    c=pools[warehouse].pop(0)
                    if c["pid"] not in seen: seen.add(c["pid"]);chosen.append(c)
        for i in range(0,len(chosen),5):
            print("cj_candidate_batch "+json.dumps({"candidates":chosen[i:i+5]},ensure_ascii=True),flush=True)
        print("cj_discovery "+json.dumps({"stage":"screened","unique_screened_candidates":len(chosen)}),flush=True)
        quoted=0
        # Bounded pilot. A freight quote is not a commercial activation or a
        # profitability guarantee. Quotes use market-level rates, not addresses.
        for c in [x for x in chosen if cj_quote_eligible(x)][:12]:
            result=cj_quote_candidate(c,token)
            if result:
                quoted+=sum(1 for q in result["quotes"] if q.get("shipping_usd") is not None)
                print("cj_freight "+json.dumps(result,ensure_ascii=True),flush=True)
        print("cj_discovery "+json.dumps({"stage":"done","unique_screened_candidates":len(chosen),"freight_quotes":quoted,"imported":0,"profit_verified":0}),flush=True)
    except Exception as e:
        # No exception text, full response, request headers or token in logs.
        print("cj_discovery "+json.dumps({"stage":"error","error_type":type(e).__name__}),flush=True)

def cj_daily_worker():
    # If the service remains running across days, run the next daily batch
    # without a redeploy. The existing runtime marker prevents repeated calls.
    while True:
        cj_discover()
        time.sleep(3600)

if __name__=="__main__":
    if restore_preview_cache(): build_product_index()
    threading.Thread(target=sync_worker,daemon=True,name="affiliate-sync").start()
    if os.getenv("AC_CJ_DISCOVERY_ENABLED")=="yes" and os.getenv("CJ_API_KEY"):
        threading.Thread(target=cj_daily_worker,daemon=True,name="cj-discovery").start()
    ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8080"))),Handler).serve_forever()

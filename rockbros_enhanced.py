"""Bounded Awin Enhanced feed pilot. Never prints the credential or raw feed.
Not wired into the live service until actual API authorization/schema are verified.
"""
import json, re
from datetime import datetime, timezone, timedelta
from urllib.request import Request
from urllib.parse import urlsplit, urlencode
from decimal import Decimal, InvalidOperation

PUBLISHER="3184717"
MERCHANT="122456"
ENDPOINT=f"https://api.awin.com/publishers/{PUBLISHER}/awinfeeds/download/{MERCHANT}-retail-de_DE.jsonl"
MAX_BYTES=32_000_000
MAX_LINE=100_000
MAX_ROWS=15_000
MAX_ACCEPTED=3000
HOSTS={"rockbrosbike.de","www.rockbrosbike.de"}

def safe_destination(value):
    if not isinstance(value,str) or len(value)>1800 or any(ord(c)<33 for c in value): return False
    try:
        u=urlsplit(value)
        return u.scheme=="https" and u.hostname in HOSTS and u.port in (None,443) and not (u.username or u.password or u.fragment) and "/products/" in u.path
    except ValueError: return False

def eur_cents(value):
    # Google requires explicit number and currency; never assume EUR.
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,2})? EUR",value): return None
    try: result=int(Decimal(value.split()[0])*100)
    except (InvalidOperation,ValueError): return None
    return result

def fields(row):
    # Published publisher API documents meta + product_basic and Google product attributes.
    # Merge only known top-level product sections; conflicting values are rejected.
    allowed={"id","title","description","link","image_link","additional_image_link","gtin","mpn","brand","availability","condition","price","adult","expiration_date","shipping","product_type","google_product_category","aw_deep_link"}
    merged={}
    for record in [row]+[v for k,v in row.items() if k.startswith("product_") and isinstance(v,dict)]:
        for key,val in record.items():
            if key not in allowed: continue
            if key in merged and merged[key]!=val: return {}
            merged[key]=val
    return merged

def parse_stream(stream, *, now, directory_updated, helpers):
    # Authenticated active DE membership and fresh directory metadata must be checked by caller.
    if not now-timedelta(hours=24)<=directory_updated<=now+timedelta(minutes=5): raise ValueError("stale directory")
    accepted=[]; seen=set(); bytes_seen=0; rows=0; counts={}
    while True:
        line=stream.readline(MAX_LINE+1)
        if not line: break
        bytes_seen+=len(line)
        if len(line)>MAX_LINE or bytes_seen>MAX_BYTES: raise ValueError("feed size limit")
        if not line.strip(): continue
        rows+=1
        if rows>MAX_ROWS: raise ValueError("feed row limit")
        row=json.loads(line)
        if not isinstance(row,dict) or "error" in row: raise ValueError("incomplete or malformed feed")
        meta=row.get("meta")
        if not isinstance(meta,dict) or str(meta.get("advertiser_id"))!=MERCHANT: raise ValueError("unexpected merchant")
        f=fields(row); ident=f.get("id",""); destination=f.get("link")
        if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,50}",ident) or not safe_destination(destination): continue
        if f.get("availability")!="in_stock" or f.get("condition")!="new" or f.get("adult") not in (None,"no",False): continue
        if f.get("expiration_date"):
            stamp=helpers.catalog_timestamp(f["expiration_date"])
            if not stamp or stamp<=now: continue
        price=eur_cents(f.get("price"))
        title=helpers.verified_text(f.get("title"))
        image=helpers.product_image_url(f.get("image_link"))
        gtin=f.get("gtin","")
        if not price or not title or not image: continue
        if not helpers.gtin_ok(gtin): continue
        key=gtin
        if key in seen: continue
        # Use the actual provider-supplied tracking URL; never issue tracking clicks.
        url=f.get("aw_deep_link","")
        if not helpers.valid_product_link(url,MERCHANT): continue
        ships=f.get("shipping")
        if isinstance(ships,dict): ships=[ships]
        matching=[(eur_cents(x.get("price")),helpers.verified_text(x.get("service"),80)) for x in ships if isinstance(x,dict) and x.get("country")=="DE"] if isinstance(ships,list) else []
        known=[(p,method) for p,method in matching if p is not None]
        shipping=min(p for p,_ in known) if known else None
        methods={method for p,method in known if p==shipping and method}
        shipping_method=next(iter(methods)) if len(methods)==1 else ""
        category=helpers.catalog_category(title,"ROCKBROS","sports")
        if category is None: continue
        seen.add(key)
        if len(accepted)<MAX_ACCEPTED:
            accepted.append({"network":"awin","market":"DE","merchant_id":MERCHANT,"gtin":gtin,"offer_id":MERCHANT+":enhanced:"+ident,"title":title,"shop":"ROCKBROS","category":category,"price_cents":price,"shipping_cents":shipping,"shipping_country":"DE" if shipping is not None else "","shipping_method":shipping_method,"stock_status":"in_stock","currency":"EUR","url":url,"image_url":image,"image_urls":[image],"brand":helpers.verified_text(f.get("brand"),100),"checked_at":directory_updated.isoformat(),"_member":True})
    if not rows: raise ValueError("empty feed")
    return accepted,{"rows":rows,"valid_unique":len(seen),"accepted":len(accepted),"bytes":bytes_seen}

def retrieve(token, opener, *, now, directory_updated, helpers):
    if not isinstance(token,str) or not 20<=len(token)<=4096 or any(ord(c)<33 or ord(c)>126 for c in token): raise ValueError("missing or invalid authorization")
    request=Request(ENDPOINT,headers={"Authorization":"Bearer "+token,"User-Agent":"AC-GlobalShop-Feed"})
    # Caller supplies existing no-redirect opener; the credential never leaves the official API host.
    with opener.open(request,timeout=25) as response:
        if response.status!=200: raise ValueError("non-success status")
        return parse_stream(response,now=now,directory_updated=directory_updated,helpers=helpers)

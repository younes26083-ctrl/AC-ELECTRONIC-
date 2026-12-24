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

# Official Awin enhanced product schema: shipping.country is an explicit
# delivery destination (not seller market or ships_from_country). Postal,
# region and merchant-defined location groups are *not* country-wide evidence.
# https://help.awin.com/apidocs/retail-publisher-productapidocumentation-1
# The existing public single-destination quote supports DE and AT only.
# Additional country or multi-country quote UX stays separate until the
# natural refresh diagnostics prove actual feed coverage. No extra downloads.
SHIPPING_SCOPE_FIELDS=("region","postal_code","location_id","location_group_name")
DELIVERY_COUNTRIES=("DE","AT")
SHIPPING_COUNTER_KEYS=("accepted_rows","shipping_present","shipping_missing","invalid_shape","invalid_country",
    "restricted_area","unknown_country_scope","unpriced_or_wrong_currency","out_of_range_cost",
    "whole_country_de","whole_country_at","both_supported_countries","selected_de","selected_at","no_verified_destination")

def shipping_evidence(value, helpers):
    """Return one exact source quote and fixed diagnostic flags for this variant.

    No feed market, general retailer policy, unscoped cost, shipping origin,
    restricted location, free-shipping inference, or currency conversion.
    Country, amount and service are taken from the same structured entry.
    DE is the existing view's preferred quote; choose AT only if DE unavailable.
    Diagnostics count *accepted rows*, not raw values, offer IDs or links.
    """
    flags=set()
    if value is None or value==[]:
        flags.add("shipping_missing")
        entries=[]
    elif isinstance(value,dict):
        flags.add("shipping_present")
        entries=[value]
    elif isinstance(value,list):
        flags.add("shipping_present")
        entries=value
    else:
        flags.update(("shipping_present","invalid_shape"))
        entries=[]
    quotes={country:[] for country in DELIVERY_COUNTRIES}
    for entry in entries:
        if not isinstance(entry,dict):
            flags.add("invalid_shape"); continue
        country=entry.get("country")
        if not isinstance(country,str) or not re.fullmatch(r"[A-Z]{2}",country):
            flags.add("invalid_country"); continue
        # If the field is present, even a malformed value cannot establish
        # country-wide delivery. Empty string/None are the only absent forms.
        if any(k in entry and entry[k] not in ("",None) for k in SHIPPING_SCOPE_FIELDS):
            flags.add("restricted_area"); continue
        if country not in DELIVERY_COUNTRIES:
            flags.add("unknown_country_scope"); continue
        amount=eur_cents(entry.get("price"))
        if amount is None:
            flags.add("unpriced_or_wrong_currency"); continue
        if amount>100000000:
            flags.add("out_of_range_cost"); continue
        method=helpers.verified_text(entry.get("service"),80)
        quotes[country].append((amount,method))
    if quotes["DE"]: flags.add("whole_country_de")
    if quotes["AT"]: flags.add("whole_country_at")
    if quotes["DE"] and quotes["AT"]: flags.add("both_supported_countries")
    destination=next((country for country in DELIVERY_COUNTRIES if quotes[country]),"")
    if not destination:
        flags.add("no_verified_destination")
        return None,"","",flags
    flags.add("selected_"+destination.lower())
    shipping=min(amount for amount,_ in quotes[destination])
    methods={method for amount,method in quotes[destination] if amount==shipping and method}
    return shipping,destination,next(iter(methods)) if len(methods)==1 else "",flags

def parse_stream(stream, *, now, directory_updated, helpers):
    # Authenticated active DE membership and fresh directory metadata must be checked by caller.
    if not now-timedelta(hours=24)<=directory_updated<=now+timedelta(minutes=5): raise ValueError("stale directory")
    accepted=[]; seen=set(); bytes_seen=0; rows=0; counts={k:0 for k in SHIPPING_COUNTER_KEYS}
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
        shipping,shipping_country,shipping_method,shipping_flags=shipping_evidence(ships,helpers)
        # Preserve the pre-existing downstream guard: a legacy minimum DE
        # shipping amount over the catalogue cap caused that variant to be
        # rejected. Do not silently turn this formerly rejected row buyable.
        legacy_entries=[ships] if isinstance(ships,dict) else ships if isinstance(ships,list) else []
        legacy_de=[amount for x in legacy_entries if isinstance(x,dict) and x.get("country")=="DE"
                   and (amount:=eur_cents(x.get("price"))) is not None]
        if legacy_de and min(legacy_de)>100000000:
            # Keep the snapshot's same acceptance/dedup ordering. The current
            # normalizer will reject this over-limit value, as it did before.
            shipping=min(legacy_de)
            shipping_country=shipping_method=""
            shipping_flags.difference_update(("selected_de","selected_at"))
            shipping_flags.add("no_verified_destination")
        category=helpers.catalog_category(title,"ROCKBROS","sports")
        if category is None: continue
        seen.add(key)
        if len(accepted)<MAX_ACCEPTED:
            counts["accepted_rows"]+=1
            for flag in shipping_flags:counts[flag]+=1
            accepted.append({"network":"awin","market":"DE","merchant_id":MERCHANT,"gtin":gtin,"offer_id":MERCHANT+":enhanced:"+ident,"title":title,"shop":"ROCKBROS","category":category,"price_cents":price,"shipping_cents":shipping,"shipping_country":shipping_country,"shipping_method":shipping_method,"stock_status":"in_stock","currency":"EUR","url":url,"image_url":image,"image_urls":[image],"brand":helpers.verified_text(f.get("brand"),100),"checked_at":directory_updated.isoformat(),"_member":True})
    if not rows: raise ValueError("empty feed")
    return accepted,{"rows":rows,"valid_unique":len(seen),"accepted":len(accepted),"bytes":bytes_seen,"shipping_evidence_rows":counts}

def retrieve(token, opener, *, now, directory_updated, helpers):
    if not isinstance(token,str) or not 20<=len(token)<=4096 or any(ord(c)<33 or ord(c)>126 for c in token): raise ValueError("missing or invalid authorization")
    request=Request(ENDPOINT,headers={"Authorization":"Bearer "+token,"User-Agent":"AC-GlobalShop-Feed"})
    # Caller supplies existing no-redirect opener; the credential never leaves the official API host.
    with opener.open(request,timeout=25) as response:
        if response.status!=200: raise ValueError("non-success status")
        return parse_stream(response,now=now,directory_updated=directory_updated,helpers=helpers)

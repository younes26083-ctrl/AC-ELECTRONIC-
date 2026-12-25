"""Deterministic non-personal, consent-only Awin placement references.
No click logging, network calls, visitor identity, order attribution claims or cookies.
Awin reports have a 20,000 unique reference limit; use an operator-approved,
fixed pilot cohort of <=5,000 canonical public product paths (not a catalog limit).
"""
import re
from functools import lru_cache
from urllib.parse import parse_qsl, urlsplit, urlunsplit, quote

MAX_COHORT = 5000
# Only the existing, expressly approved commercial partner/market pairs.
PARTNERS = frozenset({('122456','de'), ('17430','at')})
REF_RE = re.compile(r'ac1-([0-9]{1,6})-([a-z]{2})-web-([a-f0-9]{24})\Z')
PATH_RE = re.compile(r'[a-f0-9]{24}\Z')

@lru_cache(maxsize=2)
def cohort(raw):
    """Fail closed on malformed, duplicate or over-limit operator manifest."""
    if not raw or len(raw) > MAX_COHORT * 25:
        return frozenset()
    items = raw.split(',')
    if len(items)>MAX_COHORT or any(not PATH_RE.fullmatch(i) for i in items) or len(items)!=len(set(items)):
        return frozenset()
    return frozenset(items)

def placement_ref(path, merchant, market, approved_ids):
    """Merchant market is sourced from the offer, not inferred from language or destination."""
    if not isinstance(path,str) or not path.startswith('/product/'):
        return ''
    product_id=path.removeprefix('/product/')
    pair=(str(merchant),str(market).lower())
    if pair not in PARTNERS or not PATH_RE.fullmatch(product_id) or product_id not in approved_ids:
        return ''
    return f'ac1-{pair[0]}-{pair[1]}-web-{product_id}'

def parse_ref(ref, advertiser_id, approved_ids):
    """Map exact placement tags in the retained cohort; never infer purchased product or sale."""
    match=REF_RE.fullmatch(ref) if isinstance(ref,str) else None
    if not match or match.group(1)!=str(advertiser_id) or tuple(match.groups()[:2]) not in PARTNERS or match.group(3) not in approved_ids:
        return None
    merchant,market,product_id=match.groups()
    return {'advertiser_id':merchant,'merchant_market':market.upper(),'channel':'web','product_path':'/product/'+product_id}

def insert_ref(url,ref):
    """Preserve original raw query bytes; add only a valid placement ref before ued.
    Any partner ref, duplicate identity parameter or non-Awin URL is left unchanged.
    Called only for an affirmative consent URL for an eligible authenticated product.
    """
    if not isinstance(ref,str) or not REF_RE.fullmatch(ref): return url
    try:
        u=urlsplit(url); fields=parse_qsl(u.query,keep_blank_values=True)
        if u.scheme!='https' or u.hostname not in ('www.awin1.com','awin1.com') or u.username or u.password or u.port not in (None,443) or u.fragment:
            return url
        names=[k.casefold() for k,v in fields]
        if any(re.fullmatch(r'clickref(?:[0-9]+)?',k) for k in names): return url
        # Do not modify ambiguous URLs, including duplicate identity or query keys.
        if len(names)!=len(set(names)): return url
        args=dict(fields); merchant=REF_RE.fullmatch(ref).group(1)
        if args.get('cons')!='1': return url
        if u.path=='/pclick.php':
            if args.get('a')!='3184717' or args.get('m')!=merchant or not re.fullmatch(r'[0-9]{1,32}',args.get('p','')): return url
        elif u.path=='/cread.php':
            if args.get('awinaffid')!='3184717' or args.get('awinmid')!=merchant or not args.get('ued'): return url
        else: return url
        chunks=u.query.split('&'); idx=len(chunks)
        if u.path=='/cread.php':
            # Awin docs require the ref before the destination URL.
            idx=next(i for i,chunk in enumerate(chunks) if parse_qsl(chunk,keep_blank_values=True) and parse_qsl(chunk,keep_blank_values=True)[0][0]=='ued')
        chunks.insert(idx,'clickref='+quote(ref,safe='-'))
        return urlunsplit((u.scheme,u.netloc,u.path,'&'.join(chunks),''))
    except (ValueError,TypeError,AttributeError,StopIteration): return url

PRIVACY_NOTE = ('Bei einer ausdrücklichen Awin-Tracking-Einwilligung können ausgewählte Angebotslinks zusätzlich eine feste, '
                'nicht personenbezogene Referenz (ClickRef) zum Produkt, zum Händlermarkt und zur Platzierung auf unserer Website '
                'enthalten. Diese dient der zusammengefassten Auswertung der Partnerberichte. Wir erzeugen hierfür keine '
                'Besucher-, Sitzungs- oder individuelle Klickkennung. Ohne Einwilligung fügen wir keine solche Referenz hinzu.')

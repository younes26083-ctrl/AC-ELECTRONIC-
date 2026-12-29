"""Narrow, fail-closed direct-merchant availability guard for six exact variants.

Only the fixed public German ROCKBROS Shopify JSON endpoint is read, once per
existing sync cycle when the approved feed contains a covered variant. No
tracking links, redirects, user data, authentication or per-page network I/O.
A merchant result can only remove/reinstate an existing feed offer, never
invent an offer or grant commercial membership.
"""
from datetime import datetime, timezone, timedelta
import json
import threading
from urllib.parse import urlsplit,parse_qs
from urllib.request import Request

MERCHANT = "122456"
MARKET = "DE"
CURRENCY = "EUR"
PATH = "/products/qunature-skisocken-kinder-thermosocken-1-paar-winter"
ENDPOINT = "https://rockbrosbike.de" + PATH + ".js"
# Official merchant .js, checked 2026-12-29 11:38:57 UTC: all six unavailable.
VARIANTS = {
    "8581702384718":56536691802457,
    "8581702384817":56536691835225,
    "8581702384916":56536691867993,
    "8581702385012":56536691900761,
    "8581702385111":56536691933529,
    "8581702385210":56536691966297,
}
# Previously public exact detail URL, independently verified HTTP 200 at above check.
ARCHIVE_PATH = "/product/286353c6563f1be351351ebd"
ARCHIVE_GTIN = "8581702384916"
ARCHIVE_TITLE = "Qunature Skisocken Kinder Thermosocken 1 Paar Winter - Schwarz / 33-36"
MAX_BYTES=160_000
MAX_AGE=timedelta(minutes=30)
_lock=threading.Lock()
_snapshot=None

# Purchase unavailability is distinct from an unknown result or a price/destination mismatch.
COPY={
 "de":("Beim Händler derzeit nicht vorrätig. Der angezeigte Datenfeed-Preis ist keine kaufbare Offerte.","Verfügbarkeit oder Angebotsdetails derzeit nicht unabhängig bestätigt. Kein Kauf möglich.","Dieses Produkt ist derzeit nicht als aktives Partnerangebot verfügbar."),
 "en":("Currently out of stock at the retailer. The displayed feed price is not a purchasable offer.","Availability or offer details are not independently confirmed right now. Purchase unavailable.","This product is not currently available as an active partner offer."),
 "fr":("Actuellement en rupture de stock chez le commerçant. Le prix du flux affiché n’est pas une offre achetable.","La disponibilité ou les détails de l’offre ne sont pas confirmés indépendamment. Achat indisponible.","Ce produit n’est actuellement pas disponible en tant qu’offre partenaire active."),
 "es":("Actualmente agotado en el comercio. El precio del catálogo mostrado no es una oferta disponible para comprar.","La disponibilidad o los datos de la oferta no están confirmados de forma independiente. Compra no disponible.","Este producto no está disponible actualmente como oferta activa de un colaborador."),
 "it":("Attualmente esaurito presso il negozio. Il prezzo mostrato dal catalogo non è un’offerta acquistabile.","Disponibilità o dettagli dell’offerta non confermati in modo indipendente. Acquisto non disponibile.","Questo prodotto non è attualmente disponibile come offerta partner attiva."),
 "nl":("Momenteel niet op voorraad bij de winkel. De getoonde catalogusprijs is geen koopbare aanbieding.","Beschikbaarheid of aanbiedingsgegevens zijn momenteel niet onafhankelijk bevestigd. Aankoop niet beschikbaar.","Dit product is momenteel niet beschikbaar als actieve partneraanbieding."),
 "pl":("Obecnie brak towaru u sprzedawcy. Wyświetlana cena z katalogu nie jest ofertą dostępną do zakupu.","Dostępność lub dane oferty nie są obecnie niezależnie potwierdzone. Zakup niedostępny.","Ten produkt nie jest obecnie dostępny jako aktywna oferta partnera."),
 "pt":("Atualmente sem stock no comerciante. O preço apresentado do catálogo não é uma oferta disponível para compra.","A disponibilidade ou os dados da oferta não estão confirmados de forma independente. Compra indisponível.","Este produto não está atualmente disponível como oferta ativa de um parceiro."),
 "ar":("المنتج غير متوفر حالياً لدى التاجر. السعر المعروض من الكتالوج لا يمثل عرضاً متاحاً للشراء.","لم يُتحقق حالياً بصورة مستقلة من التوفر أو تفاصيل العرض. الشراء غير متاح.","هذا المنتج غير متاح حالياً كعرض شريك نشط."),
 "hi":("विक्रेता के पास अभी स्टॉक नहीं है। कैटलॉग में दिखाया गया मूल्य खरीद योग्य ऑफ़र नहीं है।","उपलब्धता या ऑफ़र के विवरण की फिलहाल स्वतंत्र पुष्टि नहीं हुई है। खरीद उपलब्ध नहीं है।","यह उत्पाद अभी सक्रिय पार्टनर ऑफ़र के रूप में उपलब्ध नहीं है।")
}

def target(o):
    """Exact scope only, independent of mutable titles or prices."""
    if (str(o.get("merchant_id","")),o.get("market"),o.get("currency"))!=(MERCHANT,MARKET,CURRENCY):
        return None
    gtin=str(o.get("gtin",""))
    return gtin if gtin in VARIANTS else None

def parse_payload(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES: raise ValueError("stock_response_size")
    body=json.loads(raw)
    if not isinstance(body,dict) or body.get("handle")!=PATH.rsplit("/",1)[-1]: raise ValueError("stock_wrong_product")
    rows=body.get("variants")
    if not isinstance(rows,list) or not 1<=len(rows)<=60: raise ValueError("stock_invalid_variants")
    result={}
    for row in rows:
        if not isinstance(row,dict): raise ValueError("stock_invalid_variant")
        gtin=row.get("barcode")
        if gtin not in VARIANTS: continue
        if gtin in result or type(row.get("id")) is not int or row["id"]!=VARIANTS[gtin] or type(row.get("available")) is not bool or type(row.get("price")) is not int or not 0<row["price"]<=100_000_000:
            raise ValueError("stock_variant_conflict")
        result[gtin]=(row["available"],row["price"])
    if set(result)!=set(VARIANTS): raise ValueError("stock_partial_variants")
    return result

def _destination_matches(o,gtin):
    # No inference for opaque pclick destinations: cannot independently prove exact variant.
    try:
        u=urlsplit(o.get("url",""))
        fields=parse_qs(u.query,keep_blank_values=True,max_num_fields=16)
        vals=fields.get("ued",[])
        if u.path!="/cread.php" or len(vals)!=1: return False
        dest=urlsplit(vals[0])
        params=parse_qs(dest.query,keep_blank_values=True,max_num_fields=3)
        return (dest.scheme,dest.netloc,dest.path,dest.fragment)==("https","rockbrosbike.de",PATH,"") and params=={"variant":[str(VARIANTS[gtin])]}
    except (TypeError,ValueError): return False

def refresh(rows,opener,*,now=None):
    """Single bounded read after the normal approved feed refresh; fail closed."""
    global _snapshot
    if not any(isinstance(o,dict) and target(o) for o in rows): return None
    # No redirect, tracking query, user agent/customer identity, cookies, or credentials.
    try:
        with opener.open(Request(ENDPOINT,headers={"User-Agent":"AC-GlobalShop-Stock-Check","Accept":"application/json","Cache-Control":"no-cache"}),timeout=12) as response:
            if response.status!=200: raise ValueError("stock_http_status")
            verified=parse_payload(response.read(MAX_BYTES+1))
        at=now or datetime.now(timezone.utc)
    except Exception as exc:
        # Preserve prior *negative* proof only while fresh; never preserve a positive
        # after a failed current recheck (a failed response cannot keep a buy link up).
        with _lock:
            prior=_snapshot
            _snapshot=(prior[0],{g:v for g,v in prior[1].items() if v[0] is False}) if prior else None
        print("rockbros_stock_guard "+json.dumps({"state":"unverified","reason":type(exc).__name__}),flush=True)
        return False
    with _lock: _snapshot=(at,verified)
    print("rockbros_stock_guard "+json.dumps({"state":"verified","variants":len(verified),"unavailable":sum(not v[0] for v in verified.values()),"checked_at":at.isoformat()}),flush=True)
    return True

def state(o,*,now=None):
    """Return unaffected, verified_available, out_of_stock, or unverified."""
    gtin=target(o)
    if not gtin: return "unaffected"
    now=now or datetime.now(timezone.utc)
    with _lock: snapshot=_snapshot
    if not snapshot or not now-MAX_AGE<=snapshot[0]<=now or gtin not in snapshot[1]: return "unverified"
    available,price=snapshot[1][gtin]
    if available is False: return "out_of_stock"
    if o.get("price_cents")!=price or not _destination_matches(o,gtin): return "unverified"
    return "verified_available"

def blocked(o):
    return state(o) in ("out_of_stock","unverified")

def status_text(o,lang="de"):
    status=state(o)
    if status not in ("out_of_stock","unverified"):return ""
    return COPY.get(lang,COPY["de"])[0 if status=="out_of_stock" else 1]

def archive_text(lang="de"):
    return COPY.get(lang,COPY["de"])[2]

"""Owner CLI only. python hertwill_costs.py [--authenticated]
Use a secure terminal for the optional hidden key prompt. Never pass keys as arguments.
No publication, purchases, file writes, or sales price assumptions.
"""
from decimal import Decimal
from getpass import getpass
import json
import sys
from urllib.request import build_opener, HTTPRedirectHandler, Request
from hertwill_de import IDS, inspect_product

class StopRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def read(path, key):
    headers = {'Authorization':'Bearer '+key} if key else {}
    req = Request('https://api.hertwill.com/v1/'+path, headers=headers)
    with build_opener(StopRedirect).open(req,timeout=20) as r:
        obj=json.loads(r.read(2000000),parse_float=Decimal)
    p=obj['meta']['pricing']
    if key and (p['authenticated'] is not True or p['included'] is not True):
        raise ValueError('Authentication required')
    return obj['data']

def eur(x, shipping=False):
    if type(x) not in (int,Decimal) or not Decimal(x).is_finite() or x<0 or (not shipping and x==0):
        return None
    return Decimal(x)

def shipping_rate(lists):
    rates=[eur(r['price'],True) for group in lists for r in group['shipping_prices']
           if r['origin_iso_code']=='EE' and r['dest_iso_code']=='DE' and r['id'] is not None]
    return rates[0] if len(rates)==1 else None

def cost(row):
    base=eur(row.get('price'))
    sale=eur(row.get('sale_price'))
    return min(base,sale) if base and sale else base

def review(key):
    rate=shipping_rate(read('brands/3/shipping-price-lists',key))
    rows=[]
    for i in IDS:
        item=read('products/'+str(i),key)
        if not inspect_product(item,i) or str(item['brand']['id'])!='3':
            continue
        for v in item.get('variations') or [item]:
            if v['stock_status']=='instock':
                rows.append(dict(product=i,record=v['id'],wholesale_ex_vat_eur=cost(v),
                                 shipping_lane_eur=rate,sale_enabled=False))
    return rows

if __name__=='__main__':
    try:
        key=''
        if sys.argv[1:]==['--authenticated']:
            if not sys.stdin.isatty():
                raise ValueError()
            key=getpass('Hertwill key: ').strip()
            if not key: raise ValueError()
        elif sys.argv[1:]:
            raise ValueError()
        print(json.dumps(review(key),default=str))
    except Exception:
        sys.exit('Review unavailable. Check access and supplier response privately.')

"""Owner-only product discovery. No cart, publication or price fallback."""
import time
import threading
from html import escape
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from hertwill_de import IDS, fetch

def card(i):
    try:
        row = fetch(i)
        if not row or not row['image'].startswith('https://assets.hertwill.com/'):
            return ''
        img = escape(row['image'], quote=True)
        name = escape(row['name'])
        return f"""<article style="background:white;border:1px solid #dae6e9;border-radius:16px;padding:14px;color:#142e40">
<img loading="lazy" style="width:100%;aspect-ratio:1;object-fit:contain" alt="{name}" referrerpolicy="no-referrer" src="{img}">
<h3 dir="ltr">{name}</h3><small dir="ltr">Papillon · #{i}</small>
<p style="color:#006653">متوفر لألمانيا وقت الفحص</p></article>"""
    except Exception:
        return ''

def snapshot():
    with ThreadPoolExecutor(max_workers=3) as pool:
        cards = list(filter(None, pool.map(card, IDS)))
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    count = len(cards)
    return f"""<section id="hertwill"><h2>Hertwill · معاينة المورد الخاصة</h2>
<p>تم التحقق من {count} من أصل {len(IDS)} · <bdi>{stamp}</bdi></p>
<p>الشحن من إستونيا إلى ألمانيا. أسعار الشراء والشحن غير مؤكدة. البيع معطّل.</p>
{'<p>أُخفيت المنتجات التي تعذّر تأكيدها.</p>' if count<len(IDS) else ''}
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,195px),1fr));gap:16px">{''.join(cards)}</div></section>"""

_lock = threading.Lock()
_cached = ''
_until = 0

def _refresh():
    global _cached, _until
    try:
        _cached = snapshot()
        _until = time.monotonic()+900
    finally:
        _lock.release()

def panel():
    if time.monotonic() < _until:
        return _cached
    if _lock.acquire(False):
        threading.Thread(target=_refresh, daemon=True).start()
    return '<section>جارٍ التحقق من Hertwill. حدّث لوحة المالك بعد قليل.</section>'

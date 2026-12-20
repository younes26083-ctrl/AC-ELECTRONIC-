"""Read-only operations view for the signed-in storefront owner."""
from html import escape
from datetime import datetime
from zoneinfo import ZoneInfo


def berlin_time(value):
    if not value:
        return "لم تُسجّل بعد"
    return datetime.fromisoformat(value).astimezone(ZoneInfo("Europe/Berlin")).strftime("%Y-%m-%d %H:%M %Z")


def render(status, offers, marketing):
    feed = status["networks"]["awin"]
    states = {"ok": "اكتملت المزامنة", "error": "تعذّرت المزامنة", "not_configured": "الاستيراد غير مفعّل"}
    metrics = [
        ("المنتجات المتاحة", len({o["gtin"].zfill(14) for o in offers})),
        ("العروض الصالحة", len(offers)),
        ("متاجر لديها عروض", len({o["shop"] for o in offers})),
        ("عروض بتكلفة شحن معروفة", sum(o["shipping_cents"] is not None for o in offers)),
    ]
    cards = "".join(f"<article><span>{label}</span><strong>{count}</strong></article>" for label, count in metrics)
    error = ""
    if feed.get("state") == "error":
        code = feed.get("http_status")
        reason = "رفض المصدر صلاحية الوصول." if code in (401, 403) else "تعذّر تحديث الملف. راجع تفاصيل المزامنة."
        error = f'<p class="issue" role="status">{reason}</p>'
    languages = {"de":"Deutsch", "en":"English", "ar":"العربية", "fr":"Français",
                 "es":"Español", "it":"Italiano", "pt":"Português"}
    previews = []
    for lang, caption in marketing.get("launch_copy", {}).items():
        if lang in languages:
            previews.append(f'<details><summary>{languages[lang]}</summary>'
                            f'<p lang="{lang}" dir="auto">{escape(caption)}</p></details>')
    drafts = marketing["offer_drafts"]
    content = "".join("<li>"+escape(d["caption_de"])+"</li>" for d in drafts)
    campaign = '<ul lang="de" dir="ltr">'+content+'</ul>' if drafts else "<p>لا توجد مسودات عروض جاهزة حالياً.</p>"
    state = states.get(feed.get("state"), "غير معروف")
    latest = escape(berlin_time(status.get("last_cycle")))
    return f"""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>لوحة المالك · AC GlobalShop</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#f4f6f1;color:#172e28;font:17px/1.65 system-ui,sans-serif}}main{{max-width:980px;margin:auto;padding:clamp(18px,4vw,48px)}}h1{{margin:.2em 0}}h2{{margin:0 0 .4em;font-size:1.2em}}header{{padding:24px;background:#163b31;color:white;border-radius:16px}}header span{{letter-spacing:.04em}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:18px 0}}article,section{{background:#fff;border:1px solid #d5dfd9;padding:18px;border-radius:12px}}article strong{{display:block;font-size:2em}}section{{margin:14px 0}}p{{margin:.3em 0}}a{{color:#125743}}nav{{display:flex;flex-wrap:wrap;gap:18px;margin:14px 0}}li{{overflow-wrap:anywhere}}.issue{{color:#8e2d15}}details{{padding:10px 0;border-block-start:1px solid #d5dfd9}}summary{{cursor:pointer;font-weight:600}}details p{{overflow-wrap:anywhere;user-select:all;padding:12px;background:#f4f6f1}}button{{padding:8px 16px;background:#fff;color:#163b31;border:1px solid #acbeb7;border-radius:10px;font:inherit;cursor:pointer}}header{{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}}@media(max-width:480px){{.grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}article{{padding:12px;font-size:15px}}h1{{font-size:24px}}}}</style>
<main><header><div><span dir="ltr">AC GlobalShop · DE</span><h1>لوحة المالك</h1></div><form method="post" action="/logout"><button>تسجيل الخروج</button></form></header>
<div class="grid">{cards}</div>{research_section(offers)}<section><h2>استيراد منتجات Awin</h2><p>{state}</p><p>آخر دورة فحص بتوقيت ألمانيا <bdi>{latest}</bdi></p>{error}<a href="/ops">تفاصيل المزامنة</a></section>
<section><h2>حملة ما قبل الإطلاق</h2><p>اختر اللغة لمراجعة النص ونسخه. النشر الخارجي متوقف.</p>{"".join(previews)}</section>
<section><h2>مسودات العروض</h2>{campaign}<a href="/marketing">عرض نصوص الحملات</a></section>
<section><h2>العمولات والمصاريف</h2><p>مصدر الحسابات المالية غير مربوط بهذه اللوحة.</p></section>
<nav><a href="/catalog">الكتالوج الخاص</a><a href="/demo">واجهة الاختبار</a><a href="/owner">تحديث اللوحة</a></nav></main></html>""".encode()


def _research_data():
    """Read the optional private market snapshot separately from sellable offers."""
    import os, base64, zlib, json
    packed = ''.join(os.environ.get(f'AC_DE_RESEARCH_{n:02}', '') for n in range(12))
    if not packed:
        return []
    try:
        rows = json.loads(zlib.decompress(base64.b64decode(packed, validate=True)))
        if not all(isinstance(q, str) and isinstance(label,str) and isinstance(cat,str)
                   and isinstance(freq,int) and ads and
                   all(isinstance(i,str) and i.isdigit() and isinstance(n,int) and isinstance(p,int)
                       for i,n,p in ads) for cat,label,q,freq,ads in rows):
            return []
        return rows
    except (TypeError, ValueError, zlib.error):
        return []


_RESEARCH = _research_data()
if _RESEARCH:
    print("owner_research_loaded",len(_RESEARCH),sum(len(r[4]) for r in _RESEARCH),flush=True)


def research_section(offers):
    if not _RESEARCH:
        return ''
    import re
    catalog = [(o['title'],o['title'].casefold()) for o in offers if o.get('market')=='DE']
    parts=[]
    for category, label, query, freq, ads in _RESEARCH:
        terms = re.findall(r'\w+',query.casefold())
        matches = [title for title, low in catalog if terms and all(word in low for word in terms)]
        examples = ''.join(
            f'<li><a href="https://www.ebay.de/itm/{code}" target="_blank" rel="noreferrer">{code}</a>'
            f' · {sold:,} بيع · <bdi>{cents/100:.2f} €</bdi></li>' for code,sold,cents in ads)
        related = ''.join('<li dir="auto">'+escape(t)+'</li>' for t in matches[:5])
        parts.append(f"""<details class="candidate" data-repeat="{int(freq>=3)}" data-match="{int(bool(matches))}">
<summary>{escape(label)} · {escape(category)} · <bdi>{escape(query)}</bdi> — {len(ads)} إعلان</summary>
<div>عدد الإعلانات بألف بيع فأكثر <b>{freq}</b> · نتائج مشابهة من الكتالوج الألماني <b>{len(matches)}</b></div>
<ul>{related}</ul><ol>{examples}</ol></details>""")
    return f"""<section id="sourcing"><h2>مرشحات التوريد من eBay ألمانيا</h2>
<p>20 ديسمبر 2026 · {len(parts)} نوعاً · {sum(len(row[4]) for row in _RESEARCH):,} إعلاناً مرجعياً</p>
<p>للمراجعة فقط. المبيعات تراكمية والأسعار تاريخية وقد تخص خيارات مختلفة. تشابه كلمات العنوان مع عروض Awin لا يثبت تطابق المنتج أو وجود اتفاق توريد.</p>
<div style="display:flex;gap:8px;flex-wrap:wrap;margin:12px 0">
<input type="search" style="font:inherit;width:100%;padding:9px" placeholder="ابحث باسم النوع أو رقم الإعلان" aria-label="بحث المرشحات">
<label><input type="checkbox" id="rs-hot"> 3 إعلانات فأكثر بألف بيع لكل منها</label>
<label><input type="checkbox" id="rs-hit"> تشابه مع الكتالوج</label>
<output aria-live="polite"></output></div>
<div style="max-height:60vh;overflow:auto;overflow-wrap:anywhere">{''.join(parts)}</div>
<script>(()=>{{
 const s=document.getElementById('sourcing'),a=[...s.querySelectorAll('.candidate')];
 function filter(){{
 let count=0,q=s.querySelector('input').value.trim().toLowerCase();
 for(const d of a){{
 d.hidden=(s.querySelector('#rs-hot').checked && d.dataset.repeat!=='1')||
 (s.querySelector('#rs-hit').checked && d.dataset.match!=='1')||!d.textContent.toLowerCase().includes(q);
 if(!d.hidden) count++;
 }}
 s.querySelector('output').textContent='النتائج '+count;
 }}
 s.addEventListener('input',filter);filter();
}})()</script></section>"""

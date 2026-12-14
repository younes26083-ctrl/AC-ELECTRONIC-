"""Read-only operations view for the signed-in storefront owner."""
from html import escape
from shopify_preview import preview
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
<div class="grid">{cards}</div><section><h2>استيراد منتجات Awin</h2><p>{state}</p><p>آخر دورة فحص بتوقيت ألمانيا <bdi>{latest}</bdi></p>{error}<a href="/ops">تفاصيل المزامنة</a></section>
<section><h2>Shopify · معاينة خاصة</h2><p>عينة من أول 12 منتجاً وحتى 5 خيارات لكل منتج. البيع متوقف.</p><div>{preview()}</div></section>
<section><h2>حملة ما قبل الإطلاق</h2><p>اختر اللغة لمراجعة النص ونسخه. النشر الخارجي متوقف.</p>{"".join(previews)}</section>
<section><h2>مسودات العروض</h2>{campaign}<a href="/marketing">عرض نصوص الحملات</a></section>
<section><h2>العمولات والمصاريف</h2><p>مصدر الحسابات المالية غير مربوط بهذه اللوحة.</p></section>
<nav><a href="/catalog">الكتالوج الخاص</a><a href="/demo">واجهة الاختبار</a><a href="/owner">تحديث اللوحة</a></nav></main></html>""".encode()

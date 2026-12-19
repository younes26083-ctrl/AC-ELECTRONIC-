"""German shopping guides. All numbers entered into the tools stay in the browser."""
import re
import auswahl
from html import escape
from urllib.parse import parse_qs

GUIDES = {
    "reise": (
        "eSIM für die Reise", "Wie viel Datenvolumen brauchst du im Urlaub?",
        "Schätze den Verbrauch für deine Reise und prüfe, ob das Datenpaket bis zum letzten Tag reicht.",
        "Tage unterwegs", "MB pro Tag", 7, 500,
        "3,5 GB", "7 Tage × 500 MB ergeben 3.500 MB. Hier entspricht 1 GB genau 1.000 MB.",
        [
            ("Bisherigen Verbrauch prüfen", "Schau in den Mobilfunkeinstellungen nach, wie viele mobile Daten du in einem bekannten Zeitraum verbraucht hast. Teile die Menge durch die Zahl der Tage. WLAN zählt hier nicht mit."),
            ("Vorhandenen Tarif mitrechnen", "Prüfe zuerst, ob dein Mobilfunktarif das Reiseziel und die benötigte Datenmenge bereits abdeckt. Eine zusätzliche eSIM kann dann überflüssig sein."),
            ("Laufzeit und Start vergleichen", "Ein Paket für sieben Tage kann für acht Reisetage zu kurz sein. Prüfe, wann die Laufzeit beginnt, ob dein Gerät eSIM unterstützt und ob das Netz am Ziel passt."),
        ], "eSIM-Pakete für Österreich", r"\baustria\s+esim\b"),
    "hose": (
        "Hosenlänge messen", "Welche Hosenlänge passt dir?",
        "Vergleiche die Innenbeinlänge deiner Lieblingshose mit der Maßtabelle und rechne Zentimeter in Inch um.",
        "Deine Hose in cm", "Vergleichshose in cm", 81, 76,
        "5 cm kürzer", "Die Vergleichshose hat bei 76 cm statt 81 cm ein 5 cm kürzeres Innenbein.",
        [
            ("Eine passende Hose auslegen", "Lege eine Hose mit ähnlichem Schnitt glatt und ohne Zug auf einen Tisch. Falte ein Bein zur Seite, damit die innere Naht sichtbar ist."),
            ("Von der Kreuznaht bis zum Saum", "Setze das Maßband dort an, wo die Beinnähte im Schritt zusammentreffen. Folge der Innennaht bis zur Unterkante. Die Länge ab dem Bund ist ein anderes Maß."),
            ("Auf die Einheit achten", "L32 steht bei einer Inch-Angabe für 32 Zoll, also rund 81,3 cm. Vergleiche gleiche Maße. Schnitt, Bundhöhe und Stoff können den Sitz zusätzlich verändern."),
        ], "Hosen aus dem deutschen Katalog", r"\b(?:trousers|pants|hose|hosen|jeanshose)\b"),
    "tasten": (
        "Tastaturlayout prüfen", "QWERTZ oder QWERTY?",
        "Finde heraus, welche Buchstaben auf deiner Tastatur stehen und wie du deutsche Tastenbeschriftungen erkennst.",
        None, None, None, None, None, None,
        [
            ("Sechste Buchstabentaste finden", "Lies die obere Buchstabenreihe von links. Auf Q, W, E, R und T folgt bei QWERTZ ein Z. Bei QWERTY steht an dieser Position ein Y."),
            ("Die genaue Variante prüfen", "Auch andere Länder nutzen QWERTZ. Achte für Deutschland auf die Angabe DE und die Tasten für Ä, Ö, Ü und ß. ISO allein beschreibt die Bauform und legt die Sprache nicht fest."),
            ("Beschriftung und Eingabe abgleichen", "Steht auf der Taste Z, aber beim Tippen erscheint Y? Prüfe zuerst das aktive Tastaturlayout im Betriebssystem. Ein Wechsel ändert die Eingabe, die aufgedruckten Buchstaben bleiben gleich."),
        ], "Tastaturen im Überblick", r"\b(?:keyboard|tastatur)\b")
}

def nav(active=""):
    return '<nav class="ac-tips" aria-label="Einkaufstipps" style="display:flex;align-items:center;gap:10px 20px;flex-wrap:wrap;padding:15px 0;font-size:15px;line-height:1.6;color:#12263d"><strong>Einkaufstipps</strong>'+''.join(
        f'<a style="color:#164a70;text-decoration:underline;text-underline-offset:4px" href="/{key}">{row[0]} →</a>'
        for key,row in GUIDES.items() if key != active)+'</nav>'

def tagged(query, slug):
    if len(query)>1024: return False
    q=parse_qs(query)
    return all(q.get(k)==[v] for k,v in (
        ("utm_source","tiktok"), ("utm_medium","organic"),
        ("utm_campaign","vergleich_de"), ("utm_content",slug)))

def event(slug,step,from_tiktok):
    if (slug in GUIDES or slug in auswahl.GROUPS) and step in ("guide","detail"):
        # Never record user input, arbitrary query parameters or device identifiers.
        channel="tiktok" if from_tiktok else "other"
        print(f"guide_event {slug} {step} {channel}", flush=True)

def selection(slug,offers,path):
    pattern=re.compile(GUIDES[slug][-1],re.I)
    seen=set()
    for o in offers:
        title=o["title"]
        if not pattern.search(title): continue
        if slug=="hose" and (o.get("market")!="DE" or "shorts" in title.lower()): continue
        if slug=="tasten" and re.search(r"case|cover|cable|puller|bag|keycap|stand|switches|tape",title,re.I): continue
        identity=title.casefold().strip()
        url=path(o)
        if identity in seen or url in seen: continue
        seen.update([identity,url])
        yield o
        if len(seen)>=24: return

CSS="""
*{box-sizing:border-box}body{margin:0;color:#13253c;font:16px/1.55 system-ui,sans-serif;background:#fcfcfb}
a{color:inherit;text-underline-offset:4px}header,main,footer{width:min(1100px,92%);margin:auto}header,.row{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
header{padding:18px 0;font-size:14px}header b{color:#c24515}header a:first-child{font-size:23px;letter-spacing:-1px;font-weight:800;text-decoration:none}
.hero{background:#11273f;color:white;padding:clamp(22px,4vw,50px);border-radius:22px;display:grid;grid-template-columns:1.1fr 1fr;align-items:center;gap:24px}
h1,h2,h3,p{margin:0 0 .7em}h1{font-size:clamp(32px,4.1vw,58px);letter-spacing:-.043em;line-height:1.06}
h2{font-size:clamp(25px,3vw,34px);line-height:1.15;letter-spacing:-.03em}h3{font-size:18px;line-height:1.3}
.kicker{font-size:12px;color:#ffb887;font-weight:750;letter-spacing:.12em;text-transform:uppercase}
.jump,button{display:inline-block;background:#ffab70;color:#12263d;padding:12px 17px;border:0;border-radius:9px;text-decoration:none;font-weight:750;cursor:pointer;font-size:15px;margin-top:6px}
.tool{padding:22px;border-radius:15px;background:#fff4e8;color:#142539}.tool label{display:block;font-weight:650;font-size:15px;margin-bottom:10px}
input{display:block;font:inherit;width:100%;margin-top:5px;border:1px solid #9d9e9f;padding:9px;border-radius:7px;color:#12263d;background:white}
output{display:block;font-size:25px;font-weight:800;letter-spacing:-.02em;margin:9px 0}
.hint,small{color:#46586a;font-size:14px}.tool p:last-child{margin:0}button{background:white;border:1px solid #b89577;margin-right:6px}button[aria-pressed=true]{background:#11273f;color:white}
section{margin:32px 0}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.card,.step{padding:18px;border-radius:14px;background:white;border:1px solid #d9e0e7;overflow-wrap:anywhere}
.card{display:flex;flex-direction:column;text-decoration:none;gap:8px}.card:hover{border-color:#cd561f}.card strong{margin-top:auto;font-size:21px}
.card img,.fallback{width:100%;height:175px;object-fit:contain;background:white}.card span{font-size:14px;color:#155681;text-decoration:underline}
.step b{display:block;color:#b64515;margin-bottom:9px}.step p{margin:0}footer{border-top:1px solid #d9e0e7;padding-bottom:36px}
:focus-visible{outline:3px solid #ef7822;outline-offset:3px}
@media(max-width:750px){.hero,.grid{grid-template-columns:1fr}.hero{gap:18px;padding:20px}.tool{padding:16px}.card{display:grid;grid-template-columns:28% 1fr;gap:5px 13px;padding:12px;align-items:center}.card img,.fallback{grid-column:1;grid-row:1/6;height:105px}.card h3{font-size:16px;margin:0}.card strong{font-size:18px}.card small{font-size:12px}.card span{font-size:14px}header a:first-child{font-size:20px}.step{padding:14px}.jump{padding:10px 13px}.hero p{font-size:15px}}
"""
def tool(slug):
    if slug=="tasten":
        return """<div class="tool"><h3>Welche Taste folgt auf Q W E R T?</h3>
<button type="button" aria-pressed="false">Z</button><button type="button" aria-pressed="false">Y</button>
<output aria-live="polite">Z oder Y wählen</output><p class="hint">Vergleiche die aufgedruckten Buchstaben mit der eingestellten Sprache.</p></div>
<script>document.querySelectorAll('.tool button').forEach(b=>b.onclick=()=>{
document.querySelectorAll('.tool button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
document.querySelector('output').textContent='QWERT'+b.textContent;});</script>"""
    a,b,x,y,initial,hint=GUIDES[slug][3:9]
    days=slug=="reise"
    return f"""<div class="tool"><label>{a}<input type="number" id="a" min="1" max="{365 if days else 200}" step="{1 if days else 0.1}" value="{x}"></label>
<label>{b}<input type="number" id="b" min="1" max="{100000 if days else 200}" step="{1 if days else 0.1}" value="{y}"></label>
<output for="a b" aria-live="polite">{initial}</output><p class="hint" id="hint">{hint}</p></div>
<script>(()=>{{const travel={str(days).lower()},a=document.querySelector('#a'),b=document.querySelector('#b'),o=document.querySelector('output'),h=document.querySelector('#hint');
const fmt=(v,n=1)=>v.toLocaleString('de-DE',{{maximumFractionDigits:n}});
function run(){{const x=a.valueAsNumber,y=b.valueAsNumber;
if(!a.value||!b.value||!a.validity.valid||!b.validity.valid){{o.textContent='Bitte beide Werte prüfen.';h.textContent=travel?'1 bis 365 Tage und 1 bis 100.000 MB pro Tag.':'1 bis 200 cm mit höchstens einer Nachkommastelle.';return}}
if(travel){{o.textContent=fmt(x*y/1000,3)+' GB';h.textContent=fmt(x)+' × '+fmt(y)+' MB = '+fmt(x*y)+' MB. Schätzung ohne Reserve.'}}
else{{o.textContent=x===y?'Gleich lang':fmt(Math.abs(x-y))+' cm '+(x>y?'kürzer':'länger');h.textContent='Deine Hose: '+fmt(x/2.54)+' Inch. Vergleichshose: '+fmt(y/2.54)+' Inch.'}}
}}a.oninput=b.oninput=run;run()}})();</script>"""

def render(slug,offers,path,picture,base,source=False,pending=False):
    short,title,intro,*_,steps,section,pattern=GUIDES[slug]
    canonical=base+slug
    suffix="?via="+slug+("-tt" if source else "")
    cards=[]
    for o in selection(slug,offers,path):
        img=picture(o,not cards) if o.get("image_url") or o.get("image_urls") else ""
        if not img.startswith("<img"): img='<div class="fallback">Ohne Bild</div>'
        price=o["price_cents"]
        stamp=escape(str(o["checked_at"])[:10])
        cards.append(f'<a class="card" href="{path(o)}{suffix}">{img}<small>{escape(o["shop"])} · Markt {escape(o.get("market",""))}</small><h3>{escape(o["title"])}</h3><strong>{price//100},{price%100:02d} €</strong><small>Stand {stamp}</small><span>Details ansehen →</span></a>')
    products='<div class="grid">'+"".join(cards)+'</div>'
    if not cards:
        msg="Der Katalog wird gerade geladen." if pending else "Zu diesem Thema sind aktuell keine passenden Produkte verfügbar."
        products=f'<p>{msg} <a href="/{slug}#auswahl">Erneut prüfen</a> · <a href="/#produkte">Zum Katalog</a></p>'
    refresh="" if not pending or cards else """<script>
(async()=>{for(const delay of [4500,9000,15000]){
await new Promise(done=>setTimeout(done,delay));
try{
const response=await fetch(location.href,{headers:{"X-AC-Refresh":"catalog"}});
if(!response.ok)continue;
const doc=new DOMParser().parseFromString(await response.text(),"text/html");
const result=doc.getElementById("auswahl");
if(result && result.querySelector(".card")){
document.getElementById("auswahl").replaceWith(result);break;
}
}catch{}
}})()</script>"""
    notes=''.join(f'<article class="step"><b>0{i}</b><h3>{heading}</h3><p>{text}</p></article>' for i,(heading,text) in enumerate(steps,1))
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{short} – {title} | AC GlobalShop</title><meta name="description" content="{intro}">
<link rel="canonical" href="{canonical}"><meta property="og:url" content="{canonical}"><meta property="og:type" content="article">
<meta property="og:title" content="{title}"><meta property="og:description" content="{intro}"><meta property="og:image" content="{base}ratgeber/{slug}.jpg">
<style>{CSS}</style></head><body><header><a href="/"><b>AC</b> GlobalShop</a><a href="/#produkte">Alle Produkte →</a></header>
<main><div class="hero"><div><p class="kicker">Einkaufstipps · {short}</p><h1>{title}</h1><p>{intro}</p><a class="jump" href="#auswahl">Zur Produktauswahl ↓</a></div>{tool(slug)}</div>
<section id="auswahl"><h2>{section}</h2><p class="hint">Produktvorschau ohne Verkauf. Preise laut Händlerdaten. Prüfe Zielmarkt, Verfügbarkeit und mögliche Zusatzkosten.</p>{products}</section>
<section><h2>Worauf du achten kannst</h2><div class="grid">{notes}</div></section>
</main><footer>{nav(slug)}<small>AC GlobalShop · Unverbindliche Vorschau. Deine Eingaben bleiben auf diesem Gerät.</small></footer>
<script>document.querySelectorAll('.card img').forEach(i=>{{const fail=()=>{{const d=document.createElement('div');d.className='fallback';d.textContent='Bild nicht verfügbar';i.replaceWith(d)}};i.onerror=fail;if(i.complete&&!i.naturalWidth)fail()}})</script>{refresh}</body></html>""".encode()

def gone():
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Produkt nicht verfügbar | AC GlobalShop</title><style>{CSS}</style></head>
<body><header><a href="/"><b>AC</b> GlobalShop</a></header><main><section><h1>Dieses Produkt ist zurzeit nicht verfügbar.</h1>
<p>Im Katalog kannst du nach ähnlichen Produkten suchen.</p><a class="jump" href="/#produkte">Aktuelle Produkte ansehen →</a></section>{nav()}</main></body></html>""".encode()

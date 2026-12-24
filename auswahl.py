"""Dated German editorial comparisons, deliberately separate from purchasable inventory."""
from html import escape
from urllib.parse import urlsplit


# Sources checked 19 December 2026. No affiliate or redirect links.
ITEMS = [
    {"slug":"garmin-fenix-8-pro-47","kind":"uhren","name":"Garmin fēnix 8 Pro · 47 mm","cents":99900,"code":"010-03198-40","tag":"47 mm","focus":"Bis zu 15 Tage im Smartwatch-Modus ohne dauerhaft aktives Display","note":"Für lange Touren zählt die GPS-Laufzeit. Hier sind es laut Anbieter bis zu 44 Stunden ohne Always-On. Das größere Schwestermodell kommt im gleichen Modus auf bis zu 78 Stunden.","src":"https://www.uhrcenter.de/produkt/garmin-fenix-8pro-smartwatch-47mm-010-03198-40/"},
    {"slug":"garmin-fenix-8-pro-51","kind":"uhren","name":"Garmin fēnix 8 Pro · 51 mm","cents":99900,"code":"010-03199-40","tag":"51 mm","focus":"Bis zu 27 Tage im Smartwatch-Modus ohne dauerhaft aktives Display","note":"Vier Millimeter mehr Durchmesser als beim 47-mm-Modell. Im GPS-Modus ohne Always-On nennt der Anbieter bis zu 78 Stunden. Prüfe, ob das größere Gehäuse bequem unter den Ärmel passt.","src":"https://www.uhrcenter.de/produkt/garmin-fenix-8pro-smartwatch-010-03199-40/"},
    {"slug":"garmin-venu-x1","kind":"uhren","name":"Garmin Venu X1 · Schwarz","cents":69900,"code":"010-02980-02","tag":"AMOLED","focus":"Touchdisplay und mehr als 100 Sport-Apps","note":"Das flache Gehäuse ist interessant, wenn du die Uhr auch im Alltag trägst. Für den Vergleich mit Outdoor-Uhren sind der gewählte GPS-Modus und die Anzeigeeinstellungen wichtig.","src":"https://www.uhrcenter.de/produkt/garmin-venu-x1-fitness-smartwatch-010-02980-02/"},
    {"slug":"garmin-fenix-9-pro-47","kind":"uhren","name":"Garmin fēnix 9 Pro · 47 mm","cents":115590,"code":"010-04336-41","tag":"47 mm","focus":"AMOLED mit 454 × 454 Pixeln und Titan-Elementen","note":"Bei dauerhaft aktivem Display sind laut Anbieter bis zu 37 Stunden im GPS-Modus möglich. Werte anderer Uhren mit ausgeschaltetem Always-On sind nur bedingt vergleichbar.","src":"https://www.uhrcenter.de/produkt/garmin-fenix-9-pro-smartwatch-inreach-010-04336-41/"},
    {"slug":"sector-s03-pro-light","kind":"uhren","name":"Sector S-03 Pro Light","cents":9900,"code":"R3251171003","tag":"AMOLED","focus":"Rechteckiges Gehäuse und Bedienung über Krone und Touchscreen","note":"Wenn dir Benachrichtigungen, Musiksteuerung und ein anpassbares Zifferblatt wichtig sind, prüfe zuerst die Kompatibilität mit deinem Smartphone.","src":"https://www.uhrcenter.de/produkt/sector-s-03-pro-light-smart-smartwatch-r3251171003/"},
    {"slug":"soundcore-q20i","kind":"audio","name":"soundcore Q20i","cents":4999,"code":"A3004G11","tag":"Over-Ear","focus":"Bis zu 40 Stunden mit Geräuschunterdrückung","note":"Ohne Geräuschunterdrückung nennt der Hersteller bis zu 60 Stunden. Für Pendler ist der kürzere Wert meist der passendere Vergleich. Der Transparenzmodus lässt Umgebungsgeräusche durch.","src":"https://www.anker.com/de/products/q20i-a3004g11"},
    {"slug":"soundcore-p30i","kind":"audio","name":"soundcore P30i","cents":5999,"code":"A3959","tag":"In-Ear","focus":"10-mm-Treiber und ein Ladecase mit Standfunktion","note":"Bis zu 10 Stunden mit einer Ladung und bis zu 45 Stunden inklusive Ladecase laut Hersteller. Die längere Angabe setzt Ladepausen voraus.","src":"https://www.anker.com/de/products/a3959-p30i-true-wireless-earbuds"},
    {"slug":"soundcore-liberty-5","kind":"audio","name":"soundcore Liberty 5","cents":9999,"code":"A3957","tag":"In-Ear","focus":"Bis zu 8 Stunden mit aktiver Geräuschunterdrückung","note":"Ohne Nachladen nennt der Hersteller bis zu 12 Stunden im Normalmodus. Mit Ladecase sind es insgesamt bis zu 48 Stunden oder bis zu 32 Stunden mit Geräuschunterdrückung.","src":"https://www.anker.com/de/products/a3957-liberty-5-tws-earbuds"},
    {"slug":"soundcore-space-one-pro","kind":"audio","name":"soundcore Space One Pro","cents":19999,"code":"A3062","tag":"Over-Ear","focus":"Faltbarer Bügel und aktive Geräuschunterdrückung","note":"Bis zu 40 Stunden mit aktiver Geräuschunterdrückung und bis zu 60 Stunden ohne. Vergleiche mit dem Q20i vor allem Faltmaß und Sitz, wenn du viel mit Handgepäck reist.","src":"https://www.anker.com/de/products/a3062-noise-cancelling-headphones-one"},
    {"slug":"fruehstueck-bremen","kind":"zeit","name":"Frühstück für zwei in Bremen","cents":3990,"code":"PSO3V","tag":"Bremen","focus":"Frühstücksbuffet für zwei im Nena Hotel Bremen","note":"Zum Gutschein gehören zwei Plätze am Buffet. Prüfe vorab die angebotenen Termine und die Frühstückszeiten am gewünschten Wochentag. Die Anreise kommt hinzu.","src":"https://www.jochen-schweizer.de/essen-trinken/fruehstueck-in-bremen-fuer-zwei/p/pso3v"},
    {"slug":"dinner-muenchen","kind":"zeit","name":"Candle-Light-Dinner für zwei","cents":11990,"code":"Q9G7K","tag":"München","focus":"Drei Gänge für zwei Personen in rund zwei Stunden","note":"Das Menü enthält einen Aperitif. Weitere Getränke sind extra zu bezahlen. Das Erlebnis richtet sich an Erwachsene ab 18 Jahren. Stimme den Termin vor der Anreise ab.","src":"https://www.jochen-schweizer.de/essen-trinken/candle-light-dinner-fuer-zwei-muenchen/p/q9g7k"},
    {"slug":"kurzurlaub-groeditz","kind":"zeit","name":"Übernachtung mit Dinner für zwei","cents":14990,"code":"U4D6X","tag":"Gröditz","focus":"Eine Nacht im Hotel Spanischer Hof mit Frühstück","note":"Das mediterrane Drei-Gänge-Menü ist für den Anreiseabend vorgesehen. Prüfe deshalb, ob die geplante Ankunftszeit zum Abendessen passt und der Wunschtermin verfügbar ist.","src":"https://www.jochen-schweizer.de/kurzurlaub/kurzreiese-groeditz/p/u4d6x"}
]
BY_ID = {x["slug"]: x for x in ITEMS}

BENCHMARKS = {
    "garmin-fenix-8-pro-47": (80475, "https://www.preisgenau.de/5373793438-product"),
    "garmin-fenix-8-pro-51": (84148, "https://www.quandu.de/produkt/garmin-smartwatch-fenix-8-pro-51-mm-amoled-010-03199-40-grau-0753759362430"),
    "garmin-venu-x1": (45900, "https://www.preisgenau.de/5305827926-product"),
    "garmin-fenix-9-pro-47": (115580, "https://www.idealo.de/preisvergleich/OffersOfProduct/213579954_-fenix-9-pro-47mm-titan-mit-leder-armband-walnuss-lte-garmin.html"),
    "sector-s03-pro-light": (9900, "https://www.idealo.de/preisvergleich/OffersOfProduct/214364664_-s-03-pro-light-smartwatch-schwarz-bluetooth-r3251171003-sector.html"),
    "soundcore-q20i": (2999, "https://www.idealo.de/preisvergleich/OffersOfProduct/203978281_-q20i-soundcore.html"),
    "soundcore-p30i": (2799, "https://www.idealo.de/preisvergleich/OffersOfProduct/204577932_-p30i-black-soundcore.html"),
    "soundcore-liberty-5": (6500, "https://www33.guenstiger.de/Produkt/Soundcore/Liberty_5_2.html"),
    "soundcore-space-one-pro": (12255, "https://www.idealo.de/preisvergleich/OffersOfProduct/205528087_-space-one-pro-soundcore.html"),
}

def benchmark(x,detail=False):
    if x["slug"] not in BENCHMARKS: return ""
    price,url=BENCHMARKS[x["slug"]]
    site=escape(urlsplit(url).hostname.removeprefix("www.").removeprefix("www33."))
    if not detail:
        return f'<small style="border-top:1px solid #dce5ec;padding-top:8px">Auch gesehen · {money(price)} inkl. Versand über {site}</small>'
    return (f'<div class="acpanel" style="margin-top:15px"><small>Weiterer Gesamtpreis in Deutschland · 19.12.2026</small>'
            f'<strong>{money(price)} inkl. Versand</strong> · {site}'
            '<small>Preisbeispiel aus einem Preisvergleich. Prüfe vor dem Vergleich Variante, Lieferumfang und Versandbedingungen.</small></div>')

GROUPS = {
    "uhren": ("Smartwatches", "47 oder 51 Millimeter?", "Vergleiche Gehäuse und Akkulaufzeit. Bei der fēnix 8 Pro stehen für die beiden Größen im GPS-Modus bis zu 44 bzw. 78 Stunden in den Datenblättern. Beide Angaben gelten ohne dauerhaft aktives Display."),
    "audio": ("Kopfhörer", "In-Ear oder Over-Ear?", "Für die Fahrt zur Arbeit zählt die Laufzeit mit aktiver Geräuschunterdrückung (ANC). Bei In-Ears ist die Zeit mit dem Ladecase eine Summe über mehrere Ladezyklen. Sie ist länger als die Zeit am Stück."),
    "zeit": ("Zeit zu zweit", "Frühstück, Dinner oder eine Nacht im Hotel?", "Drei Erlebnisse für jeweils zwei Personen. Vergleiche die enthaltenen Leistungen und plane die Anreise mit ein. Der Termin muss beim jeweiligen Veranstalter verfügbar sein."),
    "geschenke": ("Geschenkbudget", "Was passt in dein Budget?", "Lege zuerst den Gesamtbetrag fest. Zieh die erwarteten Nebenkosten für Versand oder Anreise ab. So siehst du, welche der zwölf Ideen preislich passen."),
    "gutschein": ("Gutscheinrechner", "Wie viel bleibt zu zahlen?", "Probiere einen Warenwert und den Betrag deines Gutscheins aus. Die Rechnung setzt voraus, dass der Gutschein für den Artikel gilt und der Versand separat bezahlt wird. Hier werden keine Gutscheine ausgegeben.")
}

DATES = 'Historische Preisbeispiele vom 19.12.2026. Keine aktuellen Live-Preise oder Verfügbarkeitszusagen. Nur redaktionelle Vorschau, kein Verkauf.'
SHORT = {"uhren":"Smartwatch", "audio":"Kopfhörer", "zeit":"Erlebnis für zwei"}
def money(cents):
    return f"{cents//100:,}".replace(",", ".")+f",{cents%100:02d} €"

def source(x):
    return escape(urlsplit(x["src"]).hostname.removeprefix("www."))

def live_catalog_cta():
    # The editorial pages never hand off to an unapproved merchant, checkout
    # or tracking URL. The distinct buy=1 catalogue enforces live eligibility.
    return ('<aside class="accta" aria-label="Aktuelle Partnerangebote"><strong>Vorschau – hier nicht kaufbar</strong>'
            '<p>Die Beispiele sind redaktionell. Hier sind keine Bestellung, Buchung oder Zahlung möglich.</p>'
            '<nav class="acnav" aria-label="Zum aktuellen Shop"><a class="accta-primary" href="/produkte?buy=1">Aktuell kaufbare Partnerangebote ansehen →</a>'
            '<a href="/">Zum aktuellen AC GlobalShop</a></nav></aside>')

def delivery_note(x):
    if x["slug"]=="dinner-muenchen":
        return ('<small class="acnote">Anbieterinformation geprüft am 24.12.2026: Der Gutschein ist als PDF per E-Mail '
                'kostenfrei erhältlich; bei physischem Versand können Versandkosten anfallen. Termine sind beim Veranstalter zu prüfen.</small>')
    if x["kind"]=="zeit":
        return '<small class="acnote">Gutscheinzustellung, mögliche Zusatzkosten und Wunschtermin sind beim Anbieter zu prüfen.</small>'
    return '<small class="acnote">Bei physischen Waren können Versandkosten hinzukommen. Aktuellen Gesamtpreis beim Händler prüfen.</small>'

CSS = """
.acx{font:16px/1.58 system-ui,-apple-system,sans-serif;color:#132c43;--blue:#133958;--teal:#006a66;--border:#d9e2ea;overflow-wrap:anywhere}
.acx *{box-sizing:border-box}.acx [hidden]{display:none!important}.acx h1,.acx h2,.acx h3,.acx p{margin:0}
.acx a{color:var(--teal);font-weight:680;text-decoration:none}.acx a:hover{text-decoration:underline;text-underline-offset:4px}.acx a:focus-visible,.acx input:focus-visible,.acx select:focus-visible{outline:3px solid #048a88;outline-offset:4px}
.acx p{color:#465f73}.acx .kicker{color:var(--teal);font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.11em}
.acx h1{font-size:clamp(30px,5vw,55px);line-height:1.09;letter-spacing:-.045em;max-width:24ch;margin:9px 0 15px}
.acx h2{font-size:clamp(22px,3.5vw,31px);line-height:1.18;letter-spacing:-.03em;margin:6px 0 15px}
.acx .acgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px}
.acx .acgrid>a{display:flex;flex-direction:column;padding:19px;background:white;gap:8px;border-radius:16px;border:1px solid var(--border);text-decoration:none;overflow:hidden}
.acx .acgrid>a:hover{border-color:#048a88;box-shadow:0 6px 18px #153e5610}.acx .acgrid strong{font-size:19px;line-height:1.28;color:#12293f}
.acx .acgrid span{font-weight:450;font-size:15px;color:#455d70}.acx .acgrid b{margin-top:auto;padding-top:8px}
.acx .acgrid b i{float:right;font-weight:600;font-size:14px;font-style:normal}.acx small{display:block;color:#536879;font-size:13px;font-weight:500}
.acx .acgrid img,.acx .acpic{width:100%;object-fit:cover;object-position:50% 60%;aspect-ratio:2.65;display:block}
.acx .acgrid img{margin:-19px -19px 6px;width:calc(100% + 38px);max-width:none;border-radius:0;height:auto}
.acx .acnav{display:flex;align-items:center;gap:10px 20px;flex-wrap:wrap;margin:15px 0}.acx .acnav a{font-size:15px}
.acx .acnav a[aria-current]{font-weight:bold;color:#153c55;border-bottom:3px solid #088a82}
.acx .achead{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:20px 0;border-bottom:1px solid var(--border)}
.acx .aclogo{font-size:22px;letter-spacing:-.03em;color:#15334d}.acx .aclogo span{padding:6px 8px;background:var(--blue);color:white;border-radius:9px;margin-right:7px}
.acx .acintro{padding:clamp(20px,4vw,44px) 0 19px;max-width:840px}.acx .acintro p{max-width:74ch;font-size:17px}
.acx .accta{padding:16px 20px;border:2px solid #006a66;background:#fff;border-radius:14px;margin:18px 0}
.acx .accta>strong{font-size:18px;color:#15334d}.acx .accta p{margin:4px 0 0}.acx .accta .acnav{margin:12px 0 0}
.acx a.accta-primary{display:inline-block;background:#006a66;color:white;padding:10px 16px;border-radius:9px;max-width:100%;white-space:normal;text-align:center}
.acx .acpanel{padding:22px 24px;border:1px solid #ccdfe5;border-radius:16px;background:#e8f3f5;margin-bottom:16px}
.acx .acform{display:flex;gap:12px 22px;align-items:end;flex-wrap:wrap}.acx .acform label{font-size:14px;font-weight:650;flex:1 1 145px}
.acx select,.acx input{display:block;background:white;color:#132c43;min-height:46px;border:1px solid #93abb8;font:inherit;font-size:17px;border-radius:8px;padding:9px 12px;margin-top:5px;width:100%}
.acx output{display:block;font-size:21px;color:#005a56;font-weight:780;line-height:1.3;padding:10px 0 3px;flex:2 1 255px}
.acx .acnote{margin:12px 0 18px;max-width:90ch}.acx .acprice{font-size:32px;letter-spacing:-.04em;color:#00605a;font-weight:770}
.acx .acitem{padding:clamp(20px,4vw,37px);background:white;border-radius:18px;border:1px solid var(--border);max-width:860px;margin:28px 0}
.acx .acitem p{max-width:66ch;margin:12px 0 16px}.acx .acitem h2{font-size:22px;margin-top:24px}.acx .acbottom{border-top:1px solid var(--border);margin-top:40px;padding:20px 0}
@media(max-width:840px){.acx .acgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:590px){.acx .acgrid{grid-template-columns:1fr}.acx .acpanel{padding:16px}.acx .acgrid>a{gap:5px}.acx .acnav{gap:8px 16px}}
"""

def links(active=""):
    return '<nav class="acnav" aria-label="Vergleiche und Rechner">'+''.join(
        '<a href="/'+key+'"'+(' aria-current="page"' if key==active else '')+'>'+v[0]+'</a>'
        for key,v in GROUPS.items())+'</nav>'

def home():
    tiles=[]
    for k,tag in [("uhren","5 Modelle"),("audio","4 Modelle"),("zeit","3 Erlebnisse")]:
        title,q,_=GROUPS[k]
        tiles.append(f'<a href="/{k}"><img loading="lazy" src="/ratgeber/{k}.jpg" alt="Symbolbild · {title}"><small>{tag} · {title}</small><strong>{q}</strong><b>Preisbeispiele ansehen →</b></a>')
    return ('<style>'+CSS+'</style><section class="acx" id="vergleich" style="margin:30px 0"><div class="kicker">Redaktionelle Vorschau · keine Kaufangebote</div><h2>Historische Vergleichsbeispiele für Technik und Erlebnisse</h2>'+live_catalog_cta()+'<div class="acgrid">'+''.join(tiles)+'</div><nav class="acnav" aria-label="Preisrechner"><a href="/geschenke">Geschenkbudget prüfen →</a><a href="/gutschein">Restbetrag mit Gutschein berechnen →</a></nav><small>Symbolbilder · '+DATES+'</small></section>')

def card(x,via=""):
    title=escape(x["name"])
    ref='/vergleich/'+x["slug"]+('?via='+via if via else '')
    label=escape(x["tag"])
    extra="" if via.startswith(("geschenke","gutschein")) else benchmark(x)
    return (f'<a href="{ref}" data-cost="{x["cents"]}" data-group="{label}" data-kind="{x["kind"]}">'
            f'<small>Vorschau · {SHORT[x["kind"]]} · {label}</small><strong>{title}</strong><span>{escape(x["focus"])}</span>'
            f'<b>Preisbeispiel: {money(x["cents"])} <i>Details →</i></b><small>{source(x)} · {escape(x["code"])}</small>{extra}</a>')

def search_results():
    return ("""<div class="acx" id="acx-suche" hidden><h2>Passende historische Vergleichsbeispiele – keine Kaufangebote</h2>"""+live_catalog_cta()+'<small class="acnote">'+DATES+
            '</small><div class="acgrid">'+''.join(card(x) for x in ITEMS)+"""</div></div>
<script>(function(){
const q=document.getElementById("product-search"),c=document.getElementById("product-category"),box=document.getElementById("acx-suche");
if(!q||!c||!box)return;
function apply(){
 const terms=q.value.toLocaleLowerCase("de").trim().split(/\\s+/).filter(Boolean);let n=0;
 for(const a of box.querySelectorAll("a[data-kind]")){
  const txt=(a.innerText||a.textContent).toLocaleLowerCase("de")+" "+a.dataset.kind+" "+a.getAttribute("href");
  a.hidden=!terms.length || c.value!=="all" || !terms.every(t=>txt.includes(t));
  if(!a.hidden)n++;
 }
 box.hidden=n===0;
}
q.addEventListener('input',apply);c.addEventListener('change',apply);apply();
})();</script>""")

def field(ident,label,amount):
    return f'<label>{label} (€)<input id="{ident}" type="number" min="0" max="100000" step="0.01" inputmode="decimal" required value="{amount}"></label>'

def controls(key,rows):
    if key=="geschenke":
        form=field("amount","Gesamtbudget",50)+field("fee","Nebenkosten",5)
        label="45,00 € für das Geschenk"
    elif key=="gutschein":
        form=field("amount","Artikelpreis","39.90")+field("credit","Gutscheinwert",25)+field("fee","Versand",5)
        label="19,90 € verbleiben"
    else:
        options=''.join(f'<option>{escape(t)}</option>' for t in dict.fromkeys(x['tag'] for x in rows))
        form='<label>'+{"uhren":"Gehäusegröße oder Display","audio":"Bauform","zeit":"Ort"}[key]+'<select id="style"><option value="">Alle anzeigen</option>'+options+'</select></label>'
        label=f'{len(rows)} Beispiele'
    return '<section class="acpanel"><div class="acform">'+form+'<output aria-live="polite">'+label+'</output></div></section>'

SCRIPT = """<script>(function(){
const doc=document, panel=doc.querySelector(".acpanel"), result=panel.querySelector("output"), list=[...doc.querySelectorAll("a[data-cost]")];
const fmt=new Intl.NumberFormat("de-DE",{style:"currency",currency:"EUR"}), euro=c=>fmt.format(c/100);
function update(){
 const get=id=>doc.getElementById(id), cents=id=>Math.round(get(id).valueAsNumber*100);
 const select=get("style");let n=0;
 if(panel.querySelector(":invalid")){result.textContent="Bitte Beträge zwischen 0 und 100.000 € mit höchstens zwei Nachkommastellen eintragen.";list.forEach(a=>a.hidden=false);return}
 if(get("credit")){const net=Math.max(0,cents("amount")-cents("credit"))+cents("fee");result.textContent=euro(net)+" verbleiben";return}
 const limit=select?0:cents("amount")-cents("fee");
 list.forEach(a=>{a.hidden=select?(!!select.value&&a.dataset.group!==select.value):Number(a.dataset.cost)>limit;if(!a.hidden)n++});
 const count=n===1?"1 Beispiel":n+" Beispiele";
 result.textContent=select?count:limit<0?"Nebenkosten über dem Budget":euro(limit)+" für das Geschenk · "+count;
}
panel.addEventListener("input",update);panel.addEventListener("change",update);update();
})();</script>"""

def layout(path,key,title,desc,body,base):
    base=base.rstrip("/")+"/"
    return (f'''<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | AC GlobalShop</title><meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{base}{path}"><meta property="og:type" content="article"><meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{base}{path}">
<meta property="og:image" content="{base}ratgeber/{key}.jpg"><meta property="og:locale" content="de_DE">
<style>body{{background:#f5f8fa;margin:0 auto;width:min(92%,1120px)}}{CSS}</style></head>
<body class="acx"><header class="achead"><a class="aclogo" href="/"><span>AC</span>GlobalShop</a><small>Deutschland · Vorschau ohne Verkauf</small></header>
{links(key)}<main>{live_catalog_cta()}{body}</main><footer class="acbottom"><a href="/#vergleich">Alle Themen →</a><small class="acnote">AC GlobalShop · Redaktioneller Vergleich. Hier sind keine Käufe, Buchungen oder Zahlungen möglich.</small></footer></body></html>''').encode()

def guide(key,base,tagged=False):
    label,q,desc=GROUPS[key]
    rows=[x for x in ITEMS if key==x["kind"] or key not in SHORT]
    if key not in SHORT: rows.sort(key=lambda x:x["cents"])
    via=key+("-tt" if tagged else "")
    body=f'<div class="acintro"><div class="kicker">{label}</div><h1>{q}</h1><p>{desc}</p></div>'+controls(key,rows)
    if key=="gutschein":
        body+='<small class="acnote">Ein möglicher Restwert wird hier nicht ausgezahlt. Mindestbestellwert, Teilbeträge und Ausschlüsse hängen vom Anbieter ab. Die folgenden Beispiele sind unabhängig vom Rechner.</small>'
        body+='<h2>Preisbeispiele zum Ausprobieren</h2>'
    if key=="geschenke":
        body+='<small>Der Rechner nutzt den jeweiligen Artikelpreis plus deine Nebenkosten. Weitere Gesamtpreise auf den Detailseiten bleiben dabei außen vor.</small>'
    body+='<small class="acnote">'+DATES+'</small><div class="acgrid">'+''.join(card(x,via) for x in rows)+'</div>'+SCRIPT
    return layout(key,key,label+" – "+q,desc,body,base)

def detail(slug,base,origin=""):
    x=BY_ID[slug]
    k=x["kind"]
    back=origin if origin in GROUPS else k
    others=[y for y in ITEMS if y["kind"]==k and y!=x]
    name=escape(x["name"])
    body=(f'<article class="acitem"><div class="kicker">{SHORT[k]} · {escape(x["tag"])}</div><h1>{name}</h1>'
          f'<small>Historischer Artikelpreis · {source(x)} · Stand 19.12.2026</small><div class="acprice">{money(x["cents"])}</div><small>{DATES}</small>{delivery_note(x)}{benchmark(x,True)}<h2>{escape(x["focus"])}</h2><p>{escape(x["note"])}</p>'
          f'<small>Quelle der Preis- und Produktangaben · {source(x)} · Referenz {escape(x["code"])} · 19.12.2026</small>'
          f'<nav class="acnav"><a href="/{back}">← {GROUPS[back][0]}</a></nav></article><h2>Weitere {GROUPS[k][0] if k!="zeit" else "Erlebnisse"}</h2>')
    body+='<div class="acgrid">'+''.join(card(y) for y in others)+'</div>'
    return layout("vergleich/"+slug,k,x["name"]+" – Preisbeispiel",x["focus"]+". "+x["note"],body,base)

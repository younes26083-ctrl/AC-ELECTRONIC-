"""Localized shopping entry points and secondary editorial calculators."""
from html import escape
import json
from string import Template
from urllib.parse import parse_qs

LANGS = dict(de="Deutsch", en="English", fr="Français", es="Español", it="Italiano",
             nl="Nederlands", pl="Polski", pt="Português", ar="العربية", hi="हिन्दी")
POSTERS = tuple("eu-"+k for k in LANGS if k not in ("de", "pt", "ar", "hi"))
# 19.12.2026. GB, days, cents. Single-destination rows are from Simbye, in EUR.
PLANS = {
    "DE": [[1,7,195],[3,30,495],[5,30,695],[10,30,1095],[20,30,1995],[50,180,3995]],  # https://simbye.com/products/esim-germany
    "FR": [[1,7,195],[3,30,495],[5,30,695],[10,30,1095],[20,30,1995],[50,180,3995]],  # https://simbye.com/products/esim-france
    "ES": [[1,7,195],[3,30,495],[5,30,695],[10,30,1295],[20,30,1995],[50,180,3995]],  # https://simbye.com/products/esim-spain
    "IT": [[1,7,195],[3,30,495],[5,30,695],[10,30,1295],[20,30,1995],[50,180,3995]],  # https://simbye.com/products/esim-italy
    "AT": [[1,7,195],[3,30,595],[5,30,695],[10,30,1095],[20,30,1995],[50,180,4095]],  # https://simbye.com/products/esim-austria
    "AL": [[1,7,195],[3,30,595],[5,30,795],[10,30,1295],[20,30,2095],[50,180,4495]],  # https://simbye.com/products/esim-albania
    "TR": [[1,7,195],[3,30,495],[5,30,695],[10,30,1295],[20,30,1995],[50,180,3995]],  # https://simbye.com/products/esim-turkey
    "LT": [[1,7,195],[3,30,595],[5,30,795],[10,30,995],[20,30,2095],[50,30,4595]],  # https://simbye.com/products/esim-lithuania
    "GE": [[1,7,195],[3,30,595],[5,30,795],[10,30,1295],[20,30,2095],[50,30,4495]],  # https://simbye.com/products/esim-georgia
    "XK": [[1,7,595],[3,15,1495],[5,30,2295]],  # https://simbye.com/products/esim-kosovo
    # Regional coverage differs by plan. Do not sort different currencies together.
    "EU": [[20,30,3095],[50,30,4595],[100,30,4995],   # simbye.com/products/esim-europe
           [10,30,2825,"USD"],[20,30,3925,"USD"]],  # Sim Local ESFX-0477-SL1 / ESFX-0480-SL1
}
# Market, base in minor units, shipping, currency, comparison service, voucher required.
AUDIO = [
    ["DE",2999,0,"EUR","idealo.de",False],
    ["FR",3349,299,"EUR","idealo.fr",False],
    ["ES",2999,0,"EUR","idealo.es",False],
    ["IT",2799,0,"EUR","idealo.it",False],
    ["GB",3199,0,"GBP","idealo.co.uk",True],
    ["PL",11900,0,"PLN","Ceneo.pl",False],
    ["PT",4739,0,"EUR","KuantoKusta.pt",False],
]

KEYS = ("title intro shopping mobile demo price ship currency save tie single travel days daily destination "
        "region need match missing advice domestic coupon note other invalid js cover").split()
LABELS = {
"de": """Preise und Reisedaten vergleichen|Wie viel kostet deine Bestellung mit Versand? Wie viel Datenvolumen brauchst du unterwegs?|Gesamtpreis mit Versand|Datenbedarf für die Reise|Rechenbeispiel · Keine Verkäufe auf dieser Seite|Artikelpreis|Versand|Währung|Ersparnis|Beide kosten gleich viel|Nutze dieselbe Währung und rechne Steuern oder Zoll in den Artikelpreis ein. Keine Umrechnung.|eSIM für unterwegs|Reisetage|MB pro Tag|Reiseziel|Europa · mehrere Länder|Datenbedarf|Deckt Dauer und Datenbedarf ab|Kein passendes Beispiel für diese Angaben|Prüfe zuerst dein Roaming, die eSIM-Unterstützung des Geräts und die abgedeckten Länder. Die Tarife können unterschiedliche Leistungen enthalten.|Preis mit Inlandsversand|Gutscheincode nötig|Preisbeispiele vom 19.12.2026. Preis, Variante und Verfügbarkeit können sich ändern. Kein grenzüberschreitender Versand zugesichert.|Zum deutschen Katalog|Eingaben prüfen|Für die Rechner bitte JavaScript aktivieren.|Tage""",
"en": """Compare shopping costs and travel data|What will you pay with delivery? How much mobile data will your trip take?|Price with delivery|Trip data calculator|Worked examples · No sales on this site|Item price|Delivery|Currency|Saving|Same total|Use one currency. Include any tax and customs charges in the item price. No currency conversion.|Travel eSIM|Trip length in days|MB per day|Destination|Europe · multiple countries|Estimated data|Covers your data and trip length|No example covers both needs|Check your existing roaming allowance, device compatibility and country coverage first. Plan features vary.|Price with domestic delivery|Voucher code required|Price examples recorded on 19 Dec 2026. Prices, versions and availability may change. Cross-border delivery is unconfirmed.|Browse the German catalogue|Check your entries|Enable JavaScript to use the calculators.|Days""",
"fr": """Comparer les prix et prévoir sa consommation mobile|Quel est le coût total avec livraison ? Combien de données prévoir en voyage ?|Prix avec livraison|Données en voyage|Exemples de calcul · Aucun achat sur le site|Prix de l’article|Livraison|Devise|Économie|Même prix total|Utilisez une seule devise et ajoutez les éventuelles taxes et droits de douane au prix de l’article. Aucune conversion.|eSIM de voyage|Durée en jours|Mo par jour|Destination|Europe · plusieurs pays|Volume estimé|Durée et volume suffisants|Aucun exemple ne couvre les deux besoins|Vérifiez d’abord les données à l’étranger incluses dans votre forfait, la compatibilité eSIM et les pays couverts. Les services varient selon le forfait.|Prix livré dans le pays indiqué|Code promo requis|Exemples relevés le 19/12/2026. Les prix, les versions et les stocks peuvent changer. Livraison transfrontalière à vérifier.|Voir le catalogue en allemand|Vérifiez les valeurs saisies|Activez JavaScript pour utiliser les calculateurs.|Jours""",
"es": """Compara precios y calcula los datos de tu viaje|¿Cuánto pagarás con el envío? ¿Cuántos datos necesitas para viajar?|Precio con envío|Datos para el viaje|Ejemplos de cálculo · Sin ventas en la web|Precio del artículo|Envío|Moneda|Ahorro|Mismo precio total|Usa la misma moneda e incluye los impuestos y aranceles en el precio del artículo. Sin conversión de divisas.|eSIM de viaje|Días de viaje|MB al día|Destino|Europa · varios países|Datos estimados|Cubre la duración y los datos|Ningún ejemplo cubre ambas necesidades|Comprueba primero la itinerancia incluida en tu tarifa, la compatibilidad con eSIM y los países cubiertos. Los servicios varían según el plan.|Precio con envío nacional|Requiere cupón|Ejemplos del 19/12/2026. Los precios, las versiones y la disponibilidad pueden cambiar. Confirma los envíos internacionales.|Ver el catálogo en alemán|Revisa los valores|Activa JavaScript para usar las calculadoras.|Días""",
"it": """Confronta i prezzi e stima i giga in viaggio|Quanto pagherai con la spedizione? Quanti dati ti serviranno in viaggio?|Prezzo con spedizione|Giga per il viaggio|Esempi di calcolo · Nessuna vendita sul sito|Prezzo del prodotto|Spedizione|Valuta|Risparmio|Totale identico|Usa la stessa valuta e includi imposte e dazi nel prezzo del prodotto. Nessuna conversione.|eSIM da viaggio|Giorni di viaggio|MB al giorno|Destinazione|Europa · più paesi|Dati stimati|Durata e dati sufficienti|Nessun esempio copre entrambe le esigenze|Controlla prima il roaming incluso nella tua tariffa, la compatibilità con eSIM e i paesi coperti. I servizi variano in base al piano.|Prezzo con spedizione nazionale|Serve un codice sconto|Esempi del 19/12/2026. Prezzi, versioni e disponibilità possono cambiare. Verifica la spedizione internazionale.|Vedi il catalogo in tedesco|Verifica i valori inseriti|Attiva JavaScript per i calcolatori.|Giorni""",
"nl": """Vergelijk prijzen en schat je dataverbruik|Wat betaal je inclusief bezorging? Hoeveel data heb je op reis nodig?|Prijs inclusief verzending|Data voor je reis|Rekenvoorbeelden · Geen verkoop op de site|Artikelprijs|Verzending|Valuta|Besparing|Zelfde totaalprijs|Gebruik één valuta en tel eventuele belastingen en invoerrechten op bij de artikelprijs. Geen omrekening.|eSIM voor op reis|Reisdagen|MB per dag|Bestemming|Europa · meerdere landen|Geschat verbruik|Voldoende data en geldigheidsduur|Geen voorbeeld voldoet aan beide eisen|Controleer eerst de roaming in je bundel, of je toestel eSIM ondersteunt en in welke landen het abonnement werkt. De diensten verschillen per bundel.|Prijs inclusief binnenlandse verzending|Kortingscode vereist|Prijsvoorbeelden van 19-12-2026. Prijzen, uitvoeringen en voorraad kunnen veranderen. Controleer of de verkoper over de grens levert.|Bekijk de Duitse catalogus|Controleer je invoer|Schakel JavaScript in voor de rekenhulpen.|Dagen""",
"pl": """Porównaj ceny i oszacuj zużycie danych|Ile zapłacisz z dostawą? Ile danych potrzebujesz w podróży?|Cena z dostawą|Dane w podróży|Przykładowe obliczenia · Strona nie prowadzi sprzedaży|Cena produktu|Dostawa|Waluta|Oszczędność|Taka sama cena łączna|Użyj jednej waluty. Uwzględnij podatki i cło w cenie produktu. Kalkulator nie przelicza walut.|eSIM na wyjazd|Liczba dni|MB dziennie|Cel podróży|Europa · kilka krajów|Szacowane zużycie|Wystarczająca ilość danych i okres ważności|Żaden przykład nie spełnia obu warunków|Najpierw sprawdź roaming w swoim abonamencie, obsługę eSIM w telefonie i listę krajów. Zakres usług zależy od pakietu.|Cena z dostawą krajową|Wymagany kod rabatowy|Przykładowe ceny z 19.12.2026. Ceny, warianty i dostępność mogą się zmienić. Sprawdź możliwość dostawy za granicę.|Zobacz niemiecki katalog|Sprawdź wpisane wartości|Włącz JavaScript, aby użyć kalkulatorów.|Dni""",
"pt": """Compare preços e calcule os dados para a viagem|Quanto vai pagar com os portes? De quantos dados móveis vai precisar na viagem?|Preço com portes|Dados para a viagem|Exemplos de cálculo · Sem vendas neste site|Preço do artigo|Portes|Moeda|Poupança|Mesmo total|Use a mesma moeda e inclua impostos e direitos aduaneiros no preço do artigo. Sem conversão de moeda.|eSIM de viagem|Dias de viagem|MB por dia|Destino|Europa · vários países|Consumo estimado|Duração e dados suficientes|Nenhum exemplo cobre ambas as necessidades|Verifique primeiro o roaming do seu tarifário, a compatibilidade com eSIM e os países abrangidos. Os serviços variam consoante o plano.|Preço com portes nacionais|Requer código de desconto|Exemplos de 19/12/2026. Os preços, as versões e a disponibilidade podem mudar. Confirme os envios internacionais.|Ver catálogo em alemão|Verifique os valores|Ative o JavaScript para usar as calculadoras.|Dias""",
"ar": "قارن أسعار التسوق وبيانات السفر|كم ستدفع مع التوصيل؟ وكم تحتاج من بيانات الهاتف أثناء الرحلة؟|السعر مع التوصيل|حاسبة بيانات السفر|أمثلة حسابية · لا بيع على هذه الصفحة|سعر المنتج|التوصيل|العملة|التوفير|التكلفة الإجمالية متساوية|استخدم عملة واحدة وأضف الضرائب أو الرسوم الجمركية إلى سعر المنتج. لا يتم تحويل العملات.|شريحة eSIM للسفر|عدد أيام السفر|ميغابايت يومياً|وجهة السفر|أوروبا · عدة دول|البيانات المقدرة|يغطي مدة الرحلة وحاجتها من البيانات|لا يوجد مثال يغطي الحاجتين|تحقق أولاً من التجوال المتاح في باقتك وتوافق جهازك مع eSIM والدول المشمولة. تختلف الخدمات بحسب الباقة.|السعر شاملاً التوصيل داخل البلد|يتطلب رمز خصم|أمثلة أسعار مسجلة في 19/12/2026. قد تتغير الأسعار والإصدارات والتوفر. لم يتم تأكيد التوصيل عبر الحدود.|تصفح الكتالوج باللغة الألمانية|تحقق من القيم المدخلة|فعّل JavaScript لاستخدام الحاسبات.|أيام",
"hi": "खरीदारी की कीमतों और यात्रा के डेटा की तुलना करें|डिलीवरी सहित कितना खर्च होगा? यात्रा के लिए कितना मोबाइल डेटा चाहिए?|डिलीवरी सहित कीमत|यात्रा डेटा कैलकुलेटर|गणना के उदाहरण · इस पेज पर बिक्री नहीं|उत्पाद की कीमत|डिलीवरी|मुद्रा|बचत|कुल कीमत समान है|एक ही मुद्रा का उपयोग करें। लागू कर और सीमा शुल्क उत्पाद की कीमत में जोड़ें। मुद्रा परिवर्तन नहीं होता।|यात्रा के लिए eSIM|यात्रा के दिन|प्रतिदिन MB|गंतव्य|यूरोप · कई देश|अनुमानित डेटा|यात्रा अवधि और डेटा की ज़रूरत के लिए पर्याप्त|कोई उदाहरण दोनों ज़रूरतें पूरी नहीं करता|पहले अपने मौजूदा रोमिंग पैक, डिवाइस की eSIM संगतता और शामिल देशों की जाँच करें। पैक के अनुसार सेवाएँ बदलती हैं।|देश के भीतर डिलीवरी सहित कीमत|कूपन कोड आवश्यक|19/12/2026 को दर्ज कीमतों के उदाहरण। कीमत, संस्करण और उपलब्धता बदल सकते हैं। सीमा पार डिलीवरी की पुष्टि नहीं है।|जर्मन कैटलॉग देखें|भरी गई जानकारी जाँचें|कैलकुलेटर के लिए JavaScript चालू करें।|दिन"
}
I18N = {k: dict(zip(KEYS, v.split("|"), strict=True)) for k, v in LABELS.items()}

SHOPPING_KEYS = ("headline","intro","active_cta","preview_cta","search_label","placeholder","search_button","active_notice","preview_notice","merchant_notice","tools")
SHOPPING_LABELS = {
    "de": [
        "Produkte finden. Preise vergleichen.",
        "Entdecken Sie Produkte und vergleichen Sie Händlerangebote.",
        "Aktuell kaufbare Partnerangebote ansehen",
        "Katalogvorschau ansehen",
        "Produkte oder Händler suchen",
        "z. B. Kopfhörer, Werkzeug",
        "Suchen",
        "Bestellung und Bezahlung erfolgen beim jeweiligen Partnerhändler. Bei berechtigten Käufen können wir eine Provision erhalten.",
        "Katalogvorschau: Bestellungen und Zahlungen sind nicht aktiviert.",
        "Prüfen Sie Preis, Lieferkosten und Verfügbarkeit beim Händler. Katalog und Produktdetails können auf Deutsch angezeigt werden.",
        "Rechner und historische Preisbeispiele"
    ],
    "en": [
        "Find products. Compare prices.",
        "Discover products and compare retailer offers.",
        "View available partner offers",
        "Browse catalogue preview",
        "Search products or retailers",
        "e.g. headphones, tools",
        "Search",
        "Ordering and payment take place on the partner retailer’s site. We may earn a commission on eligible purchases.",
        "Catalogue preview: ordering and payments are not enabled.",
        "Check final price, delivery costs and availability with the retailer. The catalogue and product details may be in German.",
        "Calculators and historical price examples"
    ],
    "fr": [
        "Trouvez vos produits. Comparez les prix.",
        "Découvrez les produits et comparez les offres des marchands.",
        "Voir les offres partenaires disponibles",
        "Voir l’aperçu du catalogue",
        "Rechercher un produit ou un marchand",
        "p. ex. écouteurs, outils",
        "Rechercher",
        "La commande et le paiement se font sur le site du marchand partenaire. Nous pouvons toucher une commission sur les achats éligibles.",
        "Aperçu du catalogue : les commandes et les paiements ne sont pas activés.",
        "Vérifiez le prix final, les frais de livraison et la disponibilité auprès du marchand. Le catalogue et les fiches produits peuvent être en allemand.",
        "Calculateurs et exemples de prix historiques"
    ],
    "es": [
        "Encuentra productos. Compara precios.",
        "Descubre productos y compara las ofertas de los comercios.",
        "Ver ofertas de socios disponibles",
        "Ver el catálogo de muestra",
        "Busca productos o comercios",
        "p. ej. auriculares, herramientas",
        "Buscar",
        "El pedido y el pago se realizan en la web del comercio asociado. Podemos recibir una comisión por las compras que cumplan los requisitos.",
        "Catálogo de muestra: los pedidos y pagos no están habilitados.",
        "Comprueba el precio final, el coste del envío y la disponibilidad con el comercio. El catálogo y las fichas pueden estar en alemán.",
        "Calculadoras y ejemplos de precios históricos"
    ],
    "it": [
        "Trova prodotti. Confronta i prezzi.",
        "Scopri i prodotti e confronta le offerte dei negozi.",
        "Vedi le offerte disponibili dei partner",
        "Vedi l’anteprima del catalogo",
        "Cerca prodotti o negozi",
        "ad es. cuffie, utensili",
        "Cerca",
        "Ordine e pagamento avvengono sul sito del negozio partner. Potremmo ricevere una commissione sugli acquisti idonei.",
        "Anteprima del catalogo: ordini e pagamenti non sono abilitati.",
        "Verifica il prezzo finale, i costi di spedizione e la disponibilità con il negozio. Il catalogo e le schede potrebbero essere in tedesco.",
        "Calcolatori ed esempi di prezzi storici"
    ],
    "nl": [
        "Vind producten. Vergelijk prijzen.",
        "Ontdek producten en vergelijk aanbiedingen van winkels.",
        "Bekijk beschikbare partneraanbiedingen",
        "Bekijk de catalogusvoorvertoning",
        "Zoek producten of winkels",
        "bijv. koptelefoon, gereedschap",
        "Zoeken",
        "Bestellen en betalen doe je bij de aangesloten winkel. Wij kunnen een commissie ontvangen voor aankopen die daarvoor in aanmerking komen.",
        "Catalogusvoorvertoning: bestellen en betalen zijn niet ingeschakeld.",
        "Controleer eindprijs, verzendkosten en beschikbaarheid bij de winkel. De catalogus en productdetails kunnen in het Duits zijn.",
        "Rekenhulpen en historische prijsvoorbeelden"
    ],
    "pl": [
        "Znajdź produkty. Porównaj ceny.",
        "Odkrywaj produkty i porównuj oferty sklepów.",
        "Zobacz dostępne oferty partnerów",
        "Zobacz podgląd katalogu",
        "Szukaj produktów lub sklepów",
        "np. słuchawki, narzędzia",
        "Szukaj",
        "Zamówienie i płatność odbywają się w sklepie partnerskim. Możemy otrzymać prowizję od kwalifikujących się zakupów.",
        "Podgląd katalogu: zamówienia i płatności nie są włączone.",
        "Sprawdź cenę końcową, koszty dostawy i dostępność u sprzedawcy. Katalog i szczegóły mogą być po niemiecku.",
        "Kalkulatory i historyczne przykłady cen"
    ],
    "pt": [
        "Encontre produtos. Compare preços.",
        "Descubra produtos e compare as ofertas dos comerciantes.",
        "Ver ofertas de parceiros disponíveis",
        "Ver pré-visualização do catálogo",
        "Pesquisar produtos ou comerciantes",
        "p. ex. auscultadores, ferramentas",
        "Pesquisar",
        "A encomenda e o pagamento são feitos no site do comerciante parceiro. Podemos receber uma comissão pelas compras elegíveis.",
        "Pré-visualização do catálogo: encomendas e pagamentos não estão ativados.",
        "Confirme o preço final, os portes e a disponibilidade junto do comerciante. O catálogo e as fichas podem estar em alemão.",
        "Calculadoras e exemplos históricos de preços"
    ],
    "ar": [
        "اعثر على المنتجات. قارن الأسعار.",
        "اكتشف المنتجات وقارن عروض المتاجر.",
        "عرض عروض الشركاء المتاحة",
        "تصفح معاينة الكتالوج",
        "ابحث عن المنتجات أو المتاجر",
        "مثلاً سماعات، أدوات",
        "بحث",
        "يتم الطلب والدفع في موقع المتجر الشريك. قد نحصل على عمولة من المشتريات المؤهلة.",
        "معاينة الكتالوج: الطلبات والدفع غير مفعّلين.",
        "تحقق من السعر النهائي وتكاليف التوصيل والتوفر لدى المتجر. قد يظهر الكتالوج وتفاصيل المنتجات باللغة الألمانية.",
        "الحاسبات وأمثلة الأسعار التاريخية"
    ],
    "hi": [
        "उत्पाद खोजें। कीमतों की तुलना करें।",
        "उत्पाद देखें और दुकानों के ऑफ़र की तुलना करें।",
        "उपलब्ध पार्टनर ऑफ़र देखें",
        "कैटलॉग का पूर्वावलोकन देखें",
        "उत्पाद या दुकानें खोजें",
        "जैसे हेडफ़ोन, औज़ार",
        "खोजें",
        "ऑर्डर और भुगतान पार्टनर विक्रेता की वेबसाइट पर होता है। योग्य खरीदारी पर हमें कमीशन मिल सकता है।",
        "कैटलॉग पूर्वावलोकन: ऑर्डर और भुगतान सक्षम नहीं हैं।",
        "अंतिम कीमत, डिलीवरी शुल्क और उपलब्धता विक्रेता से जाँचें। कैटलॉग और उत्पाद विवरण जर्मन में हो सकते हैं।",
        "कैलकुलेटर और पुराने मूल्य उदाहरण"
    ]
}
SHOPPING_I18N = {k: dict(zip(SHOPPING_KEYS, v, strict=True)) for k, v in SHOPPING_LABELS.items()}

def home():
    links = ''.join(f'<a style="font-weight:700;color:#1554a5;padding:6px" href="/{k}" lang="{k}" hreflang="{k}">{v}</a>' for k,v in LANGS.items())
    return ('<nav style="display:flex;flex-wrap:wrap;align-items:center;gap:2px 7px;margin:12px 0;padding:9px 14px;'
            'background:#eef6ff;color:#13253c;border-radius:13px;font-size:14px" aria-label="Europa">'
            '<strong>Sprachen · Languages</strong>'+links+'</nav>')

def record(lang, query):
    try:
        args = parse_qs(query, max_num_fields=30)
    except ValueError:
        args = {}
    tagged = all(args.get(k)==[v] for k,v in dict(utm_source="tiktok",utm_medium="organic",
                 utm_campaign="europe_26",utm_content=lang).items())
    if lang == "de" and tagged:
        # Only count the seven campaign identifiers. Keep raw query strings out of logs.
        clip = args.get("clip", [])
        if len(clip) == 1 and clip[0] in ("1","2","3","4","5","6","7"):
            print("shopping_video de "+clip[0]+" tiktok", flush=True)
    if lang in LANGS:
        print("europe_event "+lang+" view "+("tiktok" if tagged else "other"), flush=True)

CSS = """*{box-sizing:border-box}body{font:16px/1.5 system-ui,sans-serif;color:#102841;background:#f2f6fc;margin:0}
header{background:white;border-bottom:1px solid #dde6f3}main,header>div,footer{width:min(1070px,94%);margin:auto}
header>div,nav,.inline,.inputs,.jump{display:flex;flex-wrap:wrap;align-items:center;gap:9px}
header>div{padding:14px 0;justify-content:space-between}a{color:#114daa;font-weight:680;text-decoration:none}
.logo{color:#0d2848;font-weight:900;font-size:21px;letter-spacing:-.6px}.logo span{background:#1357bb;color:white;border-radius:11px;padding:6px}.logo b{color:#1357bb}
nav a{font-size:.91rem;padding:7px}nav a[aria-current],a:hover{background:#e5effe;border-radius:9px}
.hero{background:#0d2747;color:white;display:grid;grid-template-columns:1.2fr 1fr;border-radius:24px;margin:20px 0;overflow:hidden}
.hero>div{padding:clamp(20px,3.6vw,42px)}.hero figure{margin:0;min-height:150px;background-size:cover;background-position:50% 44%;container-type:size;position:relative}
@supports (width:1cqh){.hero figure:after{content:"";position:absolute;inset:0;background-image:inherit;background-size:max(102cqw,205cqh) auto;background-position:50% 44%}}
h1,h2,h3,p{margin:0 0 12px}h1{font-size:clamp(29px,4vw,43px);line-height:1.08;letter-spacing:-.04em;max-width:20ch}
h2{font-size:clamp(21px,3vw,30px);line-height:1.17;letter-spacing:-.025em}h3{margin:26px 0 8px;font-size:20px}
.hero p{color:#deebfb;margin:0}.hero.simple{grid-template-columns:1fr}.shophero{background:#fff;border:1px solid #c5d6eb;padding:clamp(20px,4vw,42px);margin:20px 0}
.shophero h1{max-width:24ch}.shophero>p{max-width:72ch}.shophero .kicker{color:#1756a3}
.shop-primary,.shop-search button{background:#1357bb;color:white;border:0;border-radius:10px;padding:12px 18px;font:inherit;font-weight:750;text-decoration:none;display:inline-block;text-align:center}
.shop-primary:hover,.shop-primary:focus-visible,.shop-search button:hover{background:#0c438d;color:white}
.shop-search{display:flex;align-items:flex-end;flex-wrap:wrap;gap:10px;margin:16px 0}
.shop-search label{flex:1 1 245px;max-width:640px}.shop-search button{min-height:47px;cursor:pointer}
.shopnotice{font-size:.94rem;color:#465f77;margin:12px 0 0}
@media(max-width:480px){.shop-search label,.shop-search button{flex:1 1 100%}.shop-primary{width:100%}}
.kicker{display:block;font-size:13px;font-weight:700;color:#97e3dd;margin-bottom:12px}
.jump a{font-size:15px;padding:10px 15px;border-radius:50px;background:#dce9fe}.jump a:first-child{background:#1357bb;color:white}
section{margin:16px 0;background:white;padding:clamp(17px,3vw,32px);border:1px solid #dce6f2;border-radius:20px;scroll-margin-top:12px}
small,.muted,footer{color:#465f77;font-size:.93rem}.inline{justify-content:space-between}.inputs{margin:12px 0;align-items:end}
label{display:block;font-weight:600;color:#334e6e;font-size:14px;min-width:0}.inputs label{flex:1 1 116px}
input,select{border-radius:10px;border:1px solid #9cb0c8;padding:11px 8px;width:100%;display:block;margin-top:5px;min-width:0;background:#f9fbff;color:#0d2848;font:inherit;font-size:16px}
.inputs>strong{min-width:21px;line-height:46px}.money{max-width:150px}output{display:block;background:#e0f7ef;color:#0c5844;padding:15px;font-size:18px;font-weight:730;border-radius:11px;margin:16px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(196px,100%),1fr));gap:10px;margin:14px 0}
article{border:1px solid #d9e2ee;padding:14px;border-radius:13px;display:grid;align-content:start;gap:4px}article b{font-size:1.16rem;letter-spacing:-.02em}
article.ok{background:#effbf7;border-color:#65b299}article.ok small:last-child{color:#075844;font-weight:650}
footer{padding:10px 6px 42px}a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #db8421}
@media(max-width:720px){.hero{grid-template-columns:1fr}.hero figure{min-height:0;aspect-ratio:2.95}.inputs label{flex:1 1 90px}nav{gap:1px}nav a{padding:6px;font-size:14px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}article{padding:10px;overflow-wrap:anywhere}article small{font-size:13px}}
@media(max-width:355px){.grid{grid-template-columns:1fr}}"""

SHOP = Template("""<section id="cost"><div class="inline"><h2>$shopping</h2>
<label class="money">$currency<select id="currency">$currencies</select></label></div>
<p class="muted">$single</p>$inputpairs<output id="sum" aria-live="polite"></output>
<h3>Soundcore Q20i · $domestic</h3><p class="muted">$note</p><div id="prices" class="grid">$prices</div></section>""")
TRAVEL = Template("""<section id="data"><h2>$travel</h2><p class="muted">$advice</p>
<div class="inputs"><label>$days<input type="number" inputmode="numeric" min="1" max="365" step="1" id="days" value="$d"></label>
<label>$daily<input type="number" inputmode="numeric" min="1" max="100000" step="1" id="mb" value="$mb"></label>
<label>$destination<select id="dest">$destinations</select></label></div>
<output id="volume" aria-live="polite"></output><div class="grid" id="plans"></div>
<p class="muted">$note</p><small>Simbye · EUR &nbsp; / &nbsp; Sim Local · USD &nbsp; / &nbsp; 1 $gb = 1 000 $unit</small></section>""")

SCRIPT = """
const el=id=>document.getElementById(id), locale=document.documentElement.lang;
const number=x=>x.toLocaleString(locale,{maximumFractionDigits:3});
const money=(c,unit)=> (c/100).toLocaleString(locale,{style:'currency',currency:unit,currencyDisplay:'code',minimumFractionDigits:2,maximumFractionDigits:2});
const names=typeof Intl.DisplayNames==='function'?new Intl.DisplayNames([locale],{type:'region'}):null;
for(const o of el('dest').options)if(o.value!=='EU')o.text=names?.of(o.value)||o.value;
for(const x of document.querySelectorAll('[data-market]'))x.textContent=names?.of(x.dataset.market)||x.dataset.market;
function compare(){
 const fields=['a','as','b','bs'].map(el);
 if(fields.some(i=>!i.checkValidity()||i.value==='')){el('sum').textContent=t.invalid;return}
 const [a,x,b,y]=fields.map(f=>Math.round(f.valueAsNumber*100)),u=el('currency').value;
 const A=a+x,B=b+y;
 el('sum').textContent='A '+money(A,u)+'   ·   B '+money(B,u)+'   →   '+(A===B?t.tie:(A<B?'A':'B')+' · '+t.save+' '+money(Math.abs(A-B),u));
}
function trip(){
 const box=el('plans');box.replaceChildren();
 if([el('mb'),el('days')].some(i=>!i.checkValidity()||!i.value)){el('volume').textContent=t.invalid;return}
 const d=el('days').valueAsNumber,v=d*el('mb').valueAsNumber;
 let found=false;
 for(const [g,n,p,cur='EUR'] of plans[el('dest').value]){
    const ok=g*1000>=v&&n>=d;
    found=found||ok;
    const item=document.createElement('article');
    if(ok)item.classList.add('ok');
    const add=(type,words)=>{const child=document.createElement(type);child.textContent=words;item.append(child)};
    add('small',cur==='EUR'?'Simbye':'Sim Local');
    add('strong',g+' '+t.gb+' · '+t.cover+' '+n);
    add('b',money(p,cur));if(ok)add('small','✓ '+t.match);box.append(item);
 }
 el('volume').textContent=t.need+' · '+number(v/1000)+' '+t.gb+(found?'':' — '+t.missing);
}
el('cost').addEventListener('input',compare);el('data').addEventListener('input',trip);
el('dest').addEventListener('change',trip);el('currency').addEventListener('change',compare);
compare(); trip();
"""

def render(lang, url, *, buyable=False):
    title = I18N[lang]["title"]
    base = escape(url, quote=True)
    alternates = ''.join(f'<link rel="alternate" hreflang="{k}" href="{base}{k}">' for k in LANGS)
    nav = ''.join('<a href="/'+k+'" lang="'+k+'" hreflang="'+k+'"'+(' aria-current="page"' if k==lang else '')+'>'+v+'</a>' for k,v in LANGS.items())
    photo = "" if lang in ("ar","hi") else ("eu-"+lang if "eu-"+lang in POSTERS else ("eu-en" if lang=="de" else "eu-es"))
    poster_meta=f'<meta property="og:image" content="{base}ratgeber/{photo}.jpg">' if photo else ""
    poster_html=f'<figure style="background-image:url(\'/ratgeber/{photo}.jpg\')"></figure>' if photo else ""
    tool_class="hero" if photo else "hero simple"
    shop=SHOPPING_I18N[lang]
    shop_label=escape(shop["active_cta"] if buyable else shop["preview_cta"])
    shop_notice=escape(shop["active_notice"] if buyable else shop["preview_notice"])
    buy_filter="1" if buyable else "0"
    direction="rtl" if lang=="ar" else "ltr"
    shopping_title=escape(shop["headline"])
    shopping_intro=escape(shop["intro"])
    shopping_hero=(f'<section class="shophero" aria-label="{shopping_title}"><span class="kicker">AC GlobalShop</span>'
                   f'<h1>{shopping_title}</h1><p>{shopping_intro}</p>'
                   f'<a class="shop-primary" href="/produkte?buy={buy_filter}">{shop_label} →</a>'
                   f'<form class="shop-search" method="get" action="/produkte"><input type="hidden" name="buy" value="{buy_filter}">'
                   f'<label>{escape(shop["search_label"])}<input type="search" name="q" maxlength="160" placeholder="{escape(shop["placeholder"],quote=True)}"></label>'
                   f'<button type="submit">{escape(shop["search_button"])}</button></form>'
                   f'<p class="shopnotice">{shop_notice}</p><p class="shopnotice">{escape(shop["merchant_notice"])}</p></section>')
    labels = dict(I18N[lang],gb="Go" if lang=="fr" else "GB",unit="Mo" if lang=="fr" else "MB")
    currency = "PLN" if lang=="pl" else "EUR"
    currencies = ''.join(f'<option>{c}</option>' for c in dict.fromkeys((currency,*"EUR GBP CHF PLN CZK DKK SEK NOK ISK RON HUF TRY ALL BAM GEL MDL MKD RSD UAH AMD AZN USD".split())))
    values = {"fr":(32,8,37),"es":(38,6,42),"nl":(29,6,33),"pl":(105,20,119)}.get(lang,(32,8,37))
    pairs = ""
    for k,x,y in (("a",values[0],values[1]), ("b",values[2],0)):
        row = f'<div class="inputs"><strong>{k.upper()}</strong>'
        for key,ident,val in (("price",k,x),("ship",k+"s",y)):
            label = labels[key]
            row += (f'<label>{label}<input aria-label="{k.upper()} · {label}" type="number" inputmode="decimal" '
                    f'id="{ident}" min="0" max="10000000" step="0.01" value="{val}"></label>')
        pairs += row+"</div>"
    prices = ""
    for market,price,ship,cur,src,coupon in AUDIO:
        total = f'{(price+ship)/100:.2f}'
        if lang!="en": total=total.replace(".",",")
        extra = '<small>'+labels["coupon"]+'</small>' if coupon else ''
        prices += f'<article><strong data-market="{market}">{market}</strong><b>{total} {cur}</b><small>{src}</small>{extra}</article>'
    shopping = SHOP.substitute(labels,currencies=currencies,inputpairs=pairs,prices=prices)
    d,mb = {"pl":(6,500),"it":(5,800)}.get(lang,(7,500))
    first={"en":"ES","fr":"IT","de":"AT","es":"FR","it":"ES","pt":"ES","nl":"DE","pl":"DE","ar":"DE","hi":"DE"}[lang]
    dest = ''.join(f'<option value="{k}">{k}</option>' for k in dict.fromkeys((first,*PLANS)))
    dest = dest.replace('value="EU">EU<','value="EU">'+labels["region"]+'<')
    travel = TRAVEL.substitute(labels,d=d,mb=mb,destinations=dest)
    blocks = [("cost",labels["shopping"],shopping),("data",labels["mobile"],travel)]
    # Price comparison precedes travel examples; both remain available.
    jump = ''.join(f'<a href="#{k}">{v} ↓</a>' for k,v,_ in blocks)
    content = ''.join(b[2] for b in blocks)
    script = "const t="+json.dumps(labels)+",plans="+json.dumps(PLANS)+";"+SCRIPT
    return f"""<!doctype html><html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{shopping_title} | AC GlobalShop</title>
<meta name="description" content="{shopping_intro} {shop_notice}"><meta name="robots" content="index,follow">
<link rel="canonical" href="{base}{lang}">{alternates}<link rel="alternate" hreflang="x-default" href="{base}en">
<meta property="og:title" content="{shopping_title}"><meta property="og:url" content="{base}{lang}">
{poster_meta}<style>{CSS}</style></head>
<body><header><div><a class="logo" href="/"><span>AC</span> Global<b>Shop</b></a><nav>{nav}</nav></div></header>
<main>{shopping_hero}<div class="{tool_class}" id="tools"><div><span class="kicker">{escape(shop['tools'])}</span><h2>{title}</h2><p>{labels['intro']}</p><p>{labels['demo']}</p></div>
{poster_html}</div>
<div class="jump">{jump}</div><noscript>{labels['js']}</noscript>{content}</main>
<footer><a href="/#produkte" hreflang="de">{labels["other"]} →</a><p>© AC GlobalShop · {labels['demo']}</p></footer>
<script>{script}</script></body></html>""".encode()

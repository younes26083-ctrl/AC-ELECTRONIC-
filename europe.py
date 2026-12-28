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


# Localized storefront navigation labels, independent of supplier titles.
GROUP_KEYS = ("sport-clothing","sport-other","sport-bags","sport-parts","sport-protection","sport-bikes","sport-tools","sport-tech",
              "electronics","fashion","home","garden","sports","tools","beauty","books","office","kids","pets","auto","food","other")
GROUP_TEXT = {
    "de": ("Sportbekleidung & Handschuhe","Weitere Sportartikel","Taschen & Transport","Fahrradteile & Zubehör","Helme, Brillen & Zubehör","Fahrräder & Laufräder","Pumpen, Werkzeug & Pflege","Licht, Navigation & Zubehör","Elektronik","Mode & Accessoires","Wohnen & Haushalt","Garten","Sport & Freizeit","Werkzeug & DIY","Beauty & Pflege","Bücher & Medien","Büro & Schule","Spielzeug & Familie","Haustierbedarf","Auto & Zubehör","Lebensmittel","Weitere Produkte"),
    "en": ("Sports clothing & gloves","Other sporting goods","Bags & transport","Bicycle parts & accessories","Helmets, glasses & accessories","Bikes & balance bikes","Pumps, tools & care","Lights, navigation & accessories","Electronics","Fashion & accessories","Home & household","Garden","Sports & leisure","Tools & DIY","Beauty & care","Books & media","Office & school","Toys & family","Pet supplies","Auto & accessories","Food","More products"),
    "fr": ("Vêtements de sport et gants","Autres articles de sport","Sacs et transport","Pièces et accessoires vélo","Casques, lunettes et accessoires","Vélos et draisiennes","Pompes, outils et entretien","Éclairage, navigation et accessoires","Électronique","Mode et accessoires","Maison et ménage","Jardin","Sport et loisirs","Outillage et bricolage","Beauté et soins","Livres et médias","Bureau et école","Jouets et famille","Articles pour animaux","Auto et accessoires","Alimentation","Autres produits"),
    "es": ("Ropa deportiva y guantes","Otros artículos deportivos","Bolsas y transporte","Piezas y accesorios de bicicleta","Cascos, gafas y accesorios","Bicicletas y bicis de equilibrio","Bombas, herramientas y cuidado","Luces, navegación y accesorios","Electrónica","Moda y accesorios","Hogar y menaje","Jardín","Deporte y ocio","Herramientas y bricolaje","Belleza y cuidado","Libros y medios","Oficina y escuela","Juguetes y familia","Productos para mascotas","Auto y accesorios","Alimentación","Otros productos"),
    "it": ("Abbigliamento sportivo e guanti","Altri articoli sportivi","Borse e trasporto","Ricambi e accessori per bici","Caschi, occhiali e accessori","Biciclette e bici senza pedali","Pompe, attrezzi e manutenzione","Luci, navigazione e accessori","Elettronica","Moda e accessori","Casa e casalinghi","Giardino","Sport e tempo libero","Utensili e fai da te","Bellezza e cura","Libri e media","Ufficio e scuola","Giocattoli e famiglia","Articoli per animali","Auto e accessori","Alimentari","Altri prodotti"),
    "nl": ("Sportkleding en handschoenen","Overige sportartikelen","Tassen en vervoer","Fietsonderdelen en accessoires","Helmen, brillen en accessoires","Fietsen en loopfietsen","Pompen, gereedschap en onderhoud","Verlichting, navigatie en accessoires","Elektronica","Mode en accessoires","Wonen en huishouden","Tuin","Sport en vrije tijd","Gereedschap en doe-het-zelf","Beauty en verzorging","Boeken en media","Kantoor en school","Speelgoed en gezin","Dierenbenodigdheden","Auto en accessoires","Voeding","Overige producten"),
    "pl": ("Odzież sportowa i rękawiczki","Pozostałe artykuły sportowe","Torby i transport","Części i akcesoria rowerowe","Kaski, okulary i akcesoria","Rowery i rowerki biegowe","Pompki, narzędzia i pielęgnacja","Oświetlenie, nawigacja i akcesoria","Elektronika","Moda i akcesoria","Dom i gospodarstwo domowe","Ogród","Sport i rekreacja","Narzędzia i majsterkowanie","Uroda i pielęgnacja","Książki i media","Biuro i szkoła","Zabawki i rodzina","Artykuły dla zwierząt","Auto i akcesoria","Żywność","Pozostałe produkty"),
    "pt": ("Roupa desportiva e luvas","Outros artigos desportivos","Malas e transporte","Peças e acessórios de bicicleta","Capacetes, óculos e acessórios","Bicicletas e bicicletas de equilíbrio","Bombas, ferramentas e manutenção","Luzes, navegação e acessórios","Eletrónica","Moda e acessórios","Casa e utilidades","Jardim","Desporto e lazer","Ferramentas e bricolage","Beleza e cuidados","Livros e meios de comunicação","Escritório e escola","Brinquedos e família","Artigos para animais","Automóvel e acessórios","Alimentação","Outros produtos"),
    "ar": ("ملابس وقفازات رياضية","مستلزمات رياضية أخرى","الحقائب والنقل","قطع وإكسسوارات الدراجات","الخوذ والنظارات والإكسسوارات","الدراجات ودراجات التوازن","المضخات والأدوات والصيانة","الإضاءة والملاحة والإكسسوارات","الإلكترونيات","الأزياء والإكسسوارات","المنزل والمستلزمات المنزلية","الحديقة","الرياضة والترفيه","الأدوات والأشغال اليدوية","الجمال والعناية","الكتب والوسائط","المكتب والمدرسة","الألعاب والعائلة","مستلزمات الحيوانات الأليفة","السيارات والإكسسوارات","الأغذية","منتجات أخرى"),
    "hi": ("खेल के कपड़े और दस्ताने","अन्य खेल सामग्री","बैग और परिवहन","साइकिल के पुर्ज़े और एक्सेसरी","हेलमेट, चश्मे और एक्सेसरी","साइकिल और बैलेंस बाइक","पंप, औज़ार और रखरखाव","लाइट, नेविगेशन और एक्सेसरी","इलेक्ट्रॉनिक्स","फ़ैशन और एक्सेसरी","घर और घरेलू सामान","बगीचा","खेल और मनोरंजन","औज़ार और DIY","सौंदर्य और देखभाल","किताबें और मीडिया","कार्यालय और स्कूल","खिलौने और परिवार","पालतू जानवरों का सामान","वाहन और एक्सेसरी","खाद्य सामग्री","अन्य उत्पाद"),
}
LOCAL_GROUPS={lang:dict(zip(GROUP_KEYS,values,strict=True)) for lang,values in GROUP_TEXT.items()}
STORE_KEYS=("languages","offers","count","categories","art","hero_art","samples","merchant","market","source_price","details","empty","source_note","search_home","image_missing")
STORE_LABELS={
    "de": ("Sprache","Aktuelle Angebote","Angebote","Verfügbare Einkaufswelten","KI-Illustrationen · keine konkreten Produktabbildungen","KI-Illustration eines Einkaufswagens · keine Produktdarstellung","Ausgewählte Partnerangebote","Händler","Angebotsmarkt","Artikelpreis (Versand nicht enthalten)","Produktdetails ansehen","Aktuelle Partnerangebote werden synchronisiert. Bitte später erneut prüfen.","Händlertitel und -bilder aus freigegebenen Daten. Produktdetails können auf Deutsch sein. Lieferbedingungen beim Händler prüfen.","Startseite","Kein freigegebenes Händlerbild"),
    "en": ("Language","Current offers","offers","Shop by category","AI illustrations · not actual product images","AI illustration of a shopping cart · not a product image","Selected partner offers","Retailer","Offer market","Item price (shipping not included)","View product details","Current partner offers are being synchronized. Please check again later.","Localized titles where available; original retailer images. Product details may be in German. Check delivery conditions with the retailer.","Home","No approved retailer image"),
    "fr": ("Langue","Offres actuelles","offres","Nos catégories","Illustrations IA · pas de photos des produits réels","Illustration IA d’un chariot · pas une photo de produit","Offres partenaires sélectionnées","Marchand","Marché de l’offre","Prix de l’article (hors livraison)","Voir la fiche produit","Les offres partenaires sont en cours de synchronisation. Revenez plus tard.","Titres traduits si disponibles ; images originales des marchands. Les fiches peuvent être en allemand. Vérifiez les conditions de livraison auprès du marchand.","Accueil","Aucune image autorisée du marchand"),
    "es": ("Idioma","Ofertas actuales","ofertas","Categorías de compra","Ilustraciones de IA · no son imágenes de productos reales","Ilustración de IA de un carrito · no es una imagen de producto","Ofertas seleccionadas de socios","Comercio","Mercado de la oferta","Precio del artículo (sin envío)","Ver detalles del producto","Las ofertas de socios se están sincronizando. Vuelve a comprobarlo más tarde.","Títulos traducidos cuando están disponibles e imágenes originales del comercio. Las fichas pueden estar en alemán. Comprueba las condiciones de entrega con el comercio.","Inicio","No hay imagen autorizada del comercio"),
    "it": ("Lingua","Offerte attuali","offerte","Categorie di acquisto","Illustrazioni IA · non sono immagini di prodotti reali","Illustrazione IA di un carrello · non è una foto del prodotto","Offerte selezionate dei partner","Negozio","Mercato dell’offerta","Prezzo dell’articolo (spedizione esclusa)","Vedi dettagli del prodotto","Le offerte dei partner sono in sincronizzazione. Riprova più tardi.","Titoli tradotti ove disponibili; immagini originali del negozio. Le schede potrebbero essere in tedesco. Verifica le condizioni di consegna presso il negozio.","Home","Nessuna immagine autorizzata del negozio"),
    "nl": ("Taal","Actuele aanbiedingen","aanbiedingen","Winkel per categorie","AI-illustraties · geen afbeeldingen van echte producten","AI-illustratie van een winkelwagen · geen productfoto","Geselecteerde partneraanbiedingen","Winkel","Aanbiedingsmarkt","Artikelprijs (exclusief verzending)","Bekijk productdetails","Actuele partneraanbiedingen worden gesynchroniseerd. Controleer het later opnieuw.","Vertaalde titels waar beschikbaar; originele winkelafbeeldingen. Productdetails kunnen Duits zijn. Controleer bezorgvoorwaarden bij de winkel.","Startpagina","Geen goedgekeurde winkelafbeelding"),
    "pl": ("Język","Aktualne oferty","ofert","Kategorie zakupów","Ilustracje AI · nie są zdjęciami rzeczywistych produktów","Ilustracja AI wózka zakupowego · nie jest zdjęciem produktu","Wybrane oferty partnerów","Sprzedawca","Rynek oferty","Cena produktu (bez dostawy)","Zobacz szczegóły produktu","Trwa synchronizacja ofert partnerów. Sprawdź ponownie później.","Przetłumaczone tytuły, jeśli dostępne; oryginalne zdjęcia sprzedawców. Szczegóły mogą być po niemiecku. Sprawdź warunki dostawy u sprzedawcy.","Strona główna","Brak zatwierdzonego zdjęcia sprzedawcy"),
    "pt": ("Idioma","Ofertas atuais","ofertas","Categorias de compras","Ilustrações de IA · não são imagens de produtos reais","Ilustração de IA de um carrinho · não é uma foto do produto","Ofertas selecionadas de parceiros","Comerciante","Mercado da oferta","Preço do artigo (sem portes)","Ver detalhes do produto","As ofertas dos parceiros estão a ser sincronizadas. Volte a verificar mais tarde.","Títulos traduzidos quando disponíveis; imagens originais dos comerciantes. As fichas podem estar em alemão. Confirme as condições de entrega com o comerciante.","Início","Sem imagem autorizada do comerciante"),
    "ar": ("اللغة","العروض الحالية","عرض","تسوق حسب الفئة","رسوم توضيحية بالذكاء الاصطناعي · ليست صوراً لمنتجات فعلية","رسم توضيحي لعربة التسوق بالذكاء الاصطناعي · ليس صورة لمنتج","عروض شركاء مختارة","المتجر","سوق العرض","سعر المنتج (لا يشمل الشحن)","عرض تفاصيل المنتج","جاري مزامنة عروض الشركاء الحالية. الرجاء التحقق لاحقاً.","العناوين مترجمة عند توفرها، والصور أصلية من المتاجر. قد تظهر التفاصيل بالألمانية. تحقق من شروط التوصيل لدى المتجر.","الرئيسية","لا توجد صورة متجر مصرح بها"),
    "hi": ("भाषा","वर्तमान ऑफ़र","ऑफ़र","श्रेणी के अनुसार खरीदारी","AI चित्र · असली उत्पादों की तस्वीरें नहीं","शॉपिंग कार्ट का AI चित्र · उत्पाद की तस्वीर नहीं","चुनिंदा पार्टनर ऑफ़र","विक्रेता","ऑफ़र का बाज़ार","उत्पाद की कीमत (डिलीवरी शामिल नहीं)","उत्पाद विवरण देखें","वर्तमान पार्टनर ऑफ़र सिंक हो रहे हैं। बाद में फिर जाँचें।","जहाँ उपलब्ध हों, अनुवादित शीर्षक और विक्रेता की मूल तस्वीरें। उत्पाद विवरण जर्मन में हो सकते हैं। डिलीवरी की शर्तें विक्रेता से जाँचें।","मुखपृष्ठ","स्वीकृत विक्रेता की तस्वीर उपलब्ध नहीं"),
}
STORE_I18N={lang:dict(zip(STORE_KEYS,values,strict=True)) for lang,values in STORE_LABELS.items()}
CONTROL_KEYS=("all_categories","all_markets","sort","recommended","price_asc","price_desc","name","save","saved","compare","favorites","compare_title","compare_note","of_count","buy","shipping_source","checked","preview_link","catalog_search_note")
CONTROL_LABELS={
"de": ("Alle Kategorien","Alle Märkte","Sortieren","Empfohlen","Preis aufsteigend","Preis absteigend","Name A–Z","Merken","Gemerkt","Vergleichen","Merkliste","Ausgewählte Produkte vergleichen","Versand und Zielland beim Händler prüfen.","von","Jetzt kaufen","Versanddetails (Originalangaben auf Deutsch)","Datenstand","Gesamtkatalog inkl. Vorschau","Auf dieser Seite: ausgewählte Produkte je Kategorie; vollständige Suche im Katalog."),
"en": ("All categories","All markets","Sort by","Recommended","Price: low to high","Price: high to low","Name A–Z","Save","Saved","Compare","Saved items","Compare selected products","Check shipping and destination with the retailer.","of","Buy from retailer","Shipping details (original information in German)","Data timestamp","Full catalogue including preview","This page shows selected products by category; use the full catalogue to search all offers."),
"fr": ("Toutes les catégories","Tous les marchés","Trier","Recommandé","Prix croissant","Prix décroissant","Nom A–Z","Enregistrer","Enregistré","Comparer","Favoris","Comparer les produits sélectionnés","Vérifiez la livraison et la destination auprès du marchand.","sur","Acheter chez le marchand","Détails de livraison (informations d’origine en allemand)","Données au","Catalogue complet avec aperçu","Cette page montre une sélection par catégorie ; recherchez l’ensemble des offres dans le catalogue."),
"es": ("Todas las categorías","Todos los mercados","Ordenar","Recomendado","Precio ascendente","Precio descendente","Nombre A–Z","Guardar","Guardado","Comparar","Favoritos","Comparar productos seleccionados","Comprueba el envío y destino con el comercio.","de","Comprar en el comercio","Detalles de envío (información original en alemán)","Datos del","Catálogo completo con vista previa","En esta página se muestran productos seleccionados por categoría; busca todas las ofertas en el catálogo."),
"it": ("Tutte le categorie","Tutti i mercati","Ordina","Consigliati","Prezzo crescente","Prezzo decrescente","Nome A–Z","Salva","Salvato","Confronta","Preferiti","Confronta i prodotti selezionati","Verifica spedizione e destinazione presso il negozio.","di","Acquista dal negozio","Dettagli di spedizione (informazioni originali in tedesco)","Dati del","Catalogo completo con anteprima","Qui trovi una selezione per categoria; cerca tutte le offerte nel catalogo completo."),
"nl": ("Alle categorieën","Alle markten","Sorteren","Aanbevolen","Prijs laag naar hoog","Prijs hoog naar laag","Naam A–Z","Bewaren","Bewaard","Vergelijken","Bewaarde items","Geselecteerde producten vergelijken","Controleer verzending en bestemming bij de winkel.","van","Kopen bij de winkel","Verzenddetails (oorspronkelijke informatie in het Duits)","Gegevens van","Volledige catalogus inclusief voorvertoning","Hier staan geselecteerde producten per categorie; doorzoek alle aanbiedingen in de volledige catalogus."),
"pl": ("Wszystkie kategorie","Wszystkie rynki","Sortuj","Polecane","Cena rosnąco","Cena malejąco","Nazwa A–Z","Zapisz","Zapisano","Porównaj","Zapisane produkty","Porównaj wybrane produkty","Sprawdź wysyłkę i kraj dostawy u sprzedawcy.","z","Kup u sprzedawcy","Szczegóły dostawy (oryginalne informacje po niemiecku)","Stan danych","Pełny katalog z podglądem","Tutaj znajdziesz wybrane produkty według kategorii; przeszukaj wszystkie oferty w pełnym katalogu."),
"pt": ("Todas as categorias","Todos os mercados","Ordenar","Recomendado","Preço crescente","Preço decrescente","Nome A–Z","Guardar","Guardado","Comparar","Favoritos","Comparar os produtos selecionados","Confirme o envio e o destino com o comerciante.","de","Comprar no comerciante","Detalhes do envio (informação original em alemão)","Dados de","Catálogo completo com pré-visualização","Esta página apresenta produtos selecionados por categoria; pesquise todas as ofertas no catálogo completo."),
"ar": ("جميع الفئات","جميع الأسواق","الترتيب","موصى به","السعر تصاعدياً","السعر تنازلياً","الاسم أبجدياً","حفظ","تم الحفظ","مقارنة","المحفوظات","مقارنة المنتجات المختارة","تحقق من الشحن وبلد التوصيل لدى المتجر.","من","شراء لدى المتجر","تفاصيل الشحن (المعلومات الأصلية بالألمانية)","تاريخ البيانات","الكتالوج الكامل مع المعاينة","تظهر هنا منتجات مختارة حسب الفئة؛ ابحث في الكتالوج الكامل لجميع العروض."),
"hi": ("सभी श्रेणियाँ","सभी बाज़ार","क्रमबद्ध करें","अनुशंसित","कीमत कम से अधिक","कीमत अधिक से कम","नाम A–Z","सहेजें","सहेजा गया","तुलना करें","सहेजे गए उत्पाद","चुने हुए उत्पादों की तुलना करें","विक्रेता से शिपिंग और गंतव्य की पुष्टि करें।","में से","विक्रेता से खरीदें","शिपिंग विवरण (मूल जानकारी जर्मन में)","डेटा समय","पूरा कैटलॉग और पूर्वावलोकन","यहाँ हर श्रेणी के चुनिंदा उत्पाद हैं; सभी ऑफ़र के लिए पूरा कैटलॉग खोजें।"),
}
CONTROL_I18N={lang:dict(zip(CONTROL_KEYS,values,strict=True)) for lang,values in CONTROL_LABELS.items()}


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

# Active locale pages share the German storefront's navy/orange palette and
# exact authorized hero and sprite assets; calculator styling stays secondary.
# Consistent bounded product-card photography on the home, localized home and
# catalog list. Dedicated product detail galleries are intentionally excluded.
PRODUCT_CARD_PHOTO_CSS = """
.live-product .live-image,.local-product .local-product-photo,.product .photo{
 display:flex;align-items:center;justify-content:center;width:100%;height:clamp(140px,18vw,220px)!important;max-height:220px!important;
 min-height:0;aspect-ratio:auto!important;flex:0 0 auto;overflow:hidden;border-radius:9px;background:#fff;box-sizing:border-box}
.live-product .live-image img,.local-product .local-product-photo img,.product .photo img{
 display:block;width:100%!important;height:100%!important;max-height:220px!important;min-height:0;aspect-ratio:auto!important;
 object-fit:contain!important;object-position:center;box-sizing:border-box;margin:0!important}
.local-product .local-product-photo .no-photo{width:100%;height:100%;min-height:0;aspect-ratio:auto}
@media(max-width:820px){
 .live-product .live-image,.local-product .local-product-photo,.product .photo{height:clamp(128px,37vw,160px)!important;max-height:160px!important}
 .live-product .live-image img,.local-product .local-product-photo img,.product .photo img{max-height:160px!important}
}
"""
SHOP_BACKDROP_CSS = "body{background:linear-gradient(145deg,#eef5fb 0%,#f8f4ed 55%,#edf3f6 100%);color:#142439}"
ACTIVE_STORE_CSS = """
body{background:#fff;color:#142439;font:15px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main,header>div,footer{width:min(1440px,94%);margin:auto}header{border-bottom:1px solid #e1e6ec}
header>div{padding:14px 0;gap:14px}.logo{color:#142439;font-size:1.45rem;letter-spacing:-.07em;white-space:nowrap}
.logo span{background:#13253c;color:#fff;border-radius:12px;display:inline-block;padding:9px}.logo b{color:#ec602e}
.local-language{max-width:100%;border:1px solid #d4dce5;border-radius:9px;padding:8px 12px;background:#f8fafc}.local-language summary{cursor:pointer;font-weight:750}.local-language nav{margin:6px 0;display:flex;flex-wrap:wrap;gap:3px 8px}.local-language nav a{color:#164a70;text-decoration:underline}
.shophero{background:linear-gradient(122deg,#172d46 0%,#203f59 60%,#304e61 100%);color:white;border:0;display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1.15fr);gap:24px;align-items:center;min-height:350px;padding:clamp(24px,4vw,56px);border-radius:22px}
.shophero .kicker{color:#ffcc9c;letter-spacing:.14em}.shophero h1{font-size:clamp(2.25rem,4.8vw,4.8rem);line-height:1.05;letter-spacing:-.045em;margin:14px 0;color:white;max-width:24ch}
.shophero p{color:#dce7f0}.shophero .shopnotice{font-size:.85rem}.shop-primary{background:#f8f3e8;color:#142439;border-radius:8px}.shop-primary:hover,.shop-primary:focus-visible{background:#ffcc9c;color:#142439}
.shop-search label{color:#fff;min-width:0}.shop-search button{background:#ec602e;color:white}.shop-search button:hover{background:#ba451e}.shop-search input{background:#fff;color:#142439}
.shophero .hero-illustration{min-width:0;margin:0;border:1px solid #f8f3e824;background:#13253c;border-radius:16px;overflow:hidden;box-shadow:0 12px 28px #10223855}
.shophero .hero-illustration img{display:block;width:100%;height:auto;aspect-ratio:1672/941;object-fit:contain}
.local-offers{padding:0;border:0;box-shadow:none;margin:30px 0}.local-catalog-head{display:flex;justify-content:space-between;align-items:end;gap:10px;flex-wrap:wrap}.local-catalog-head h2{margin:0;font-size:clamp(1.5rem,3vw,2.4rem)}.local-count{border:1px solid #e1e6ec;border-radius:2rem;padding:7px 12px;font-size:.88rem;font-weight:750}
.local-categories{margin:20px 0}.local-categories h3,.local-samples h3{font-size:clamp(1.1rem,2.4vw,1.65rem);margin:12px 0 6px}.category-photo-notice{font-size:.78rem;color:#58687a;margin:0 0 9px}
.department-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px;max-width:1180px}.department-card{display:flex;flex-direction:column;align-items:center;justify-content:center;background:white;color:#142439;border:1px solid #dce5ec;border-radius:13px;text-align:center;text-decoration:none;padding:16px 10px;gap:8px;font-weight:700;min-width:0;min-height:125px;box-shadow:0 2px 12px #1730470c}
.department-card:has(.department-photo){padding:8px;gap:5px}.department-card:hover{background:#f8fafc;border-color:#9caebf}.department-name{overflow-wrap:anywhere;line-height:1.2}.department-card small{font-weight:400;color:#58687a}
.department-photo{display:block;width:min(100%,112px);aspect-ratio:85/96;flex:0 0 auto;border-radius:9px;background-image:url("/ratgeber/sport-category-illustrations.webp");background-size:400% 200%;background-repeat:no-repeat;background-color:#edf1f5}
.local-product-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(225px,1fr));gap:14px}
.local-product{display:flex;flex-direction:column;min-width:0;padding:12px;gap:7px;border:1px solid #e1e6ec;border-radius:13px;overflow-wrap:anywhere}
.local-product img{display:block;width:100%;aspect-ratio:1/1;object-fit:contain;border:1px solid #e1e6ec;border-radius:9px;background:white}.local-product .no-photo{display:grid;place-items:center;aspect-ratio:1/1;background:#f2f4f6;color:#58687a;border-radius:9px;text-align:center;font-size:.8rem}
.local-card-heading{display:flex;flex-direction:column;gap:4px;min-block-size:6.2rem;min-width:0}.local-product h4{margin:0;font-size:.95rem;line-height:1.3;overflow-wrap:anywhere}.local-card-heading .source-title-note{color:#58687a;font-size:.75rem}.local-product .product-category{align-self:flex-start;line-height:1.25;min-width:0;overflow-wrap:anywhere}.local-product small{font-size:.79rem;line-height:1.28}.local-product .catalog-shipping{font-size:.8rem}.local-product .product-price{color:#142439;font-size:1.3rem;font-weight:800}.local-product .product-details{margin-top:auto;background:#13253c;color:white;text-align:center;border-radius:8px;padding:9px;font-weight:700}
.local-product .product-details:hover{background:#304e61;color:white}.local-product[hidden]{display:none!important}.local-card-actions{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:7px;font-size:.8rem}.local-card-actions label{display:flex;align-items:center;gap:5px;color:#142439;font-size:.8rem}.local-card-actions input{width:auto;margin:0}.local-card-actions button,#saved-products{border:1px solid #b4c0ce;background:white;color:#142439;border-radius:8px;padding:8px;font:inherit;cursor:pointer}.local-card-actions button[aria-pressed=true],#saved-products[aria-pressed=true]{background:#dcefc6}.local-buy{display:block;text-align:center;color:white;background:#126044;padding:10px;border-radius:9px;font-weight:750}.local-buy:hover{background:#0c4934;color:white}.local-catalog-controls{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:12px;background:#f2f5f8;border:1px solid #e1e6ec;padding:14px;border-radius:14px;margin:12px 0}.local-catalog-controls label{min-width:0}.local-catalog-controls select{font-size:.87rem}.local-catalog-controls input{padding:10px}.local-product .product-category{font-size:.76rem;font-weight:700;color:#9e3e20}.local-header-search{flex:1 1 250px;display:flex;align-items:center;border:1px solid #b4c0ce;border-radius:10px;overflow:hidden;background:#f8fafc;min-width:0}.local-header-search input{width:100%;border:0;background:transparent;margin:0;min-width:0;padding:12px;font:inherit}.local-header-search button{background:#ec602e;color:#fff;padding:12px 18px;border:0;font:inherit;cursor:pointer;font-weight:750}.local-department-nav{width:min(1440px,94%);margin:auto;display:flex;flex-wrap:nowrap;overflow:auto;white-space:nowrap;border-top:1px solid #e1e6ec;gap:12px;padding:10px 0}.local-department-nav a{color:#142439;text-decoration:none;flex:0 0 auto;font-weight:650;font-size:.85rem;padding:4px}.local-department-nav a:first-child{color:#ba451e}.local-department-nav a:hover{color:#ba451e}.local-source-note{font-size:.86rem;color:#58687a;margin:4px 0 13px}
.local-resources{background:#f8fafc;border:1px solid #d4dce5;border-radius:12px;padding:10px 12px;margin:20px 0}.local-resources summary{font-weight:750;cursor:pointer;padding:7px 0}.local-resources summary:focus-visible,.local-language summary:focus-visible{outline:3px solid #ed8b49;outline-offset:3px}
.local-resources #tools{scroll-margin-top:1rem}.local-resources .hero{margin:14px 0;background:#f2f5f8;border:1px solid #d4dce5;color:#142439}.local-resources .hero p{color:#58687a}.local-resources .hero .kicker{color:#164a70}
[dir=rtl] .shophero h1,[lang=hi] .shophero h1{letter-spacing:normal}
@media(max-width:820px){.local-header-search{order:3;flex-basis:100%}.local-catalog-controls{grid-template-columns:repeat(2,minmax(0,1fr))}.local-catalog-controls label:first-child{grid-column:1/-1}.local-header-search button{padding-inline:12px}.shophero{grid-template-columns:1fr;gap:18px;padding:24px;min-height:auto}.shophero h1{font-size:clamp(2.25rem,7vw,3.4rem)}
.department-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.department-card{font-size:.86rem;padding:12px 8px;gap:6px;min-height:116px}
.local-product-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.local-product{padding:9px}.local-card-heading{min-block-size:6.7rem}.local-product h4{font-size:.84rem}.local-product .product-price{font-size:1.1rem}}
@media(max-width:355px){.local-product-grid{grid-template-columns:1fr}.shophero{padding:18px}}
"""

def localized_price(cents, lang):
    # Retain source currency; never convert or imply market-local pricing.
    decimal="." if lang in ("en","hi") else ("٫" if lang=="ar" else ",")
    return str(cents//100)+decimal+f"{cents%100:02d}"+" EUR"


# Compact, human-translated shopping-card labels. The quote mode, amounts and
# qualification are still supplied by server.shipping_quote, never inferred here.
SHIP_CARD_KEYS=("standard","feed","total","estimate","unclear","unknown","not_confirmed","not_calculable","country_open","confirm","variable","holiday","pickup","express","from","DE","AT","price","original")
SHIP_CARD_TEXT={
"de":("Versand (Standard, DE)","Versand laut Händlerdaten","Gesamtpreis (1 Stück)","Gesamtpreis geschätzt (1 Stück)","Unbestätigte Versandangabe","Versand","Nicht bestätigt – Lieferland fehlt","Nicht berechenbar – Versandkosten fehlen","Lieferland offen","Beim Händler bestätigen","Sonderversand, Sperrgut und Warenkorb können abweichen.","EU-Lager: Versand ab 28.12.","Abholstelle","Express","Ab","Deutschland","Österreich","Artikelpreis ohne Versand","Originaltitel"),
"en":("Standard delivery (Germany)","Retailer delivery","Total (1 item)","Estimated total (1 item)","Unconfirmed delivery","Delivery","Not confirmed – destination missing","Cannot calculate – delivery cost missing","Destination unknown","Confirm with retailer","Special/oversized delivery and basket charges may vary.","EU warehouse: ships from 28 Dec.","Pick-up point","Express","From","Germany","Austria","Item price excl. delivery","Original title"),
"fr":("Livraison standard (Allemagne)","Livraison du marchand","Total (1 article)","Total estimé (1 article)","Livraison non confirmée","Livraison","Non confirmé : destination inconnue","Non calculable : frais inconnus","Destination inconnue","Confirmer auprès du marchand","Livraison spéciale et panier : tarifs variables.","Entrepôt UE : expédition dès le 28 déc.","Point relais","Express","Dès","Allemagne","Autriche","Prix hors livraison","Titre d’origine"),
"es":("Envío estándar (Alemania)","Envío del comercio","Total (1 artículo)","Total estimado (1 artículo)","Envío no confirmado","Envío","Sin confirmar: falta destino","No calculable: faltan gastos","Destino desconocido","Confirma con el comercio","Envíos especiales y cesta pueden variar.","Almacén UE: envíos desde el 28 dic.","Punto de recogida","Exprés","Desde","Alemania","Austria","Precio sin envío","Título original"),
"it":("Spedizione standard (Germania)","Spedizione del negozio","Totale (1 articolo)","Totale stimato (1 articolo)","Spedizione non confermata","Spedizione","Non confermato: destinazione mancante","Non calcolabile: costi mancanti","Destinazione sconosciuta","Conferma presso il negozio","Spedizioni speciali e carrello possono variare.","Magazzino UE: spedizioni dal 28 dic.","Punto di ritiro","Express","Da","Germania","Austria","Prezzo senza spedizione","Titolo originale"),
"nl":("Standaardbezorging (Duitsland)","Verzending volgens winkel","Totaal (1 artikel)","Geschat totaal (1 artikel)","Verzending niet bevestigd","Verzending","Niet bevestigd: bestemming ontbreekt","Niet berekenbaar: verzendkosten ontbreken","Bestemming onbekend","Bevestig bij de winkel","Speciale verzending en winkelmand kunnen afwijken.","EU-magazijn: verzending vanaf 28 dec.","Afhaalpunt","Express","Vanaf","Duitsland","Oostenrijk","Prijs excl. verzending","Originele titel"),
"pl":("Dostawa standardowa (Niemcy)","Dostawa według sprzedawcy","Suma (1 szt.)","Szacowana suma (1 szt.)","Dostawa niepotwierdzona","Dostawa","Brak potwierdzenia kraju dostawy","Brak danych o kosztach dostawy","Nieznany kraj dostawy","Potwierdź u sprzedawcy","Przesyłki specjalne i koszyk mogą się różnić.","Magazyn UE: wysyłka od 28 gru.","Punkt odbioru","Ekspres","Od","Niemcy","Austria","Cena bez dostawy","Tytuł oryginalny"),
"pt":("Envio normal (Alemanha)","Portes do comerciante","Total (1 artigo)","Total estimado (1 artigo)","Envio não confirmado","Portes","Não confirmado: falta destino","Não calculável: faltam portes","Destino desconhecido","Confirme com o comerciante","Envios especiais e carrinho podem variar.","Armazém UE: envio a partir de 28 dez.","Ponto de recolha","Expresso","Desde","Alemanha","Áustria","Preço sem portes","Título original"),
"ar":("الشحن العادي (ألمانيا)","الشحن حسب المتجر","الإجمالي (قطعة واحدة)","الإجمالي التقديري (قطعة واحدة)","شحن غير مؤكد","الشحن","غير مؤكد: بلد التوصيل غير محدد","لا يمكن حسابه: تكلفة الشحن غير متوفرة","الوجهة غير معروفة","تأكد لدى المتجر","قد تختلف رسوم الشحن الخاص والسلة.","مخزن الاتحاد الأوروبي: الشحن ابتداء من 28 ديسمبر.","نقطة استلام","سريع","ابتداء من","ألمانيا","النمسا","السعر دون الشحن","العنوان الأصلي"),
"hi":("सामान्य डिलीवरी (जर्मनी)","विक्रेता की डिलीवरी","कुल (1 वस्तु)","अनुमानित कुल (1 वस्तु)","डिलीवरी अपुष्ट","डिलीवरी","पुष्टि नहीं: गंतव्य उपलब्ध नहीं","गणना संभव नहीं: डिलीवरी शुल्क उपलब्ध नहीं","गंतव्य अज्ञात","विक्रेता से पुष्टि करें","विशेष शिपिंग और कार्ट शुल्क बदल सकते हैं।","EU गोदाम: 28 दिसंबर से शिपिंग।","पिकअप बिंदु","एक्सप्रेस","से","जर्मनी","ऑस्ट्रिया","डिलीवरी के बिना कीमत","मूल शीर्षक"),
}
SHIP_CARD_I18N={lang:dict(zip(SHIP_CARD_KEYS,row,strict=True)) for lang,row in SHIP_CARD_TEXT.items()}

def compact_shipping_html(q,lang="de"):
    t=SHIP_CARD_I18N[lang]
    mode=q["mode"]
    def amount(value):
        # Only known static qualifiers from shipping_quote; preserve source currency.
        return (str(value).replace("Ab ",t["from"]+" ",1) if str(value).startswith("Ab ") else str(value)).replace("(Abholstelle)","("+t["pickup"]+")").replace("(Express)","("+t["express"]+")").replace("(Lieferland offen)","("+t["country_open"]+")")
    if mode=="standard":
        shipping_label=t["standard"];total_label=t["estimate"];ship=amount(q["shipping"]);total=amount(q["total"]);note=t["variable"]
    elif mode=="beshap_policy":
        shipping_label=t["unknown"]+" · "+t["DE"];total_label=t["estimate"];ship=amount(q["shipping"]);total=amount(q["total"]);note=t["variable"]
    elif mode=="feed":
        dest={"Deutschland":t["DE"],"Österreich":t["AT"]}.get(q["destination"],t["country_open"])
        shipping_label=t["feed"]+" · "+dest;total_label=t["total"];ship=amount(q["shipping"]);total=amount(q["total"]);note=t["confirm"]
    elif mode=="unscoped_feed":
        shipping_label=t["unclear"];total_label=t["total"];ship=amount(q["shipping"]);total=t["not_confirmed"];note=t["confirm"]
    else:
        shipping_label=t["unknown"];total_label=t["total"];ship=t["confirm"];total=t["not_calculable"];note=""
    safe=lambda v:escape(str(v),quote=True)
    markup='<div class="catalog-shipping" lang="'+safe(lang)+'" dir="'+("rtl" if lang=="ar" else "ltr")+'" data-quote-mode="'+safe(mode)+'" style="padding:8px 10px;border:1px solid #dce6de;border-radius:8px;background:#f8fbf9;color:#16382d;font-size:.83rem;line-height:1.32;overflow-wrap:anywhere">'
    markup+='<div>'+safe(shipping_label)+': <strong><bdi>'+safe(ship)+'</bdi></strong></div><div><strong>'+safe(total_label)+': <bdi>'+safe(total)+'</bdi></strong></div>'
    if note:markup+='<small style="display:block;font-size:.76rem;line-height:1.3;color:#465f77">'+safe(note)+'</small>'
    if q.get("holiday"):markup+='<small style="display:block;font-size:.76rem;line-height:1.3;color:#465f77">'+safe(t["holiday"])+'</small>'
    return markup+'</div>'

# Exact source-title matches only. Model, dimensions and colour remain intact.
# A different source title is NOT guessed or silently substituted.
TITLE_FAMILIES={
"mount":("ROCKBROS bicycle bag mount","Support de sacoche vélo ROCKBROS","Soporte ROCKBROS para bolsa de bicicleta","Supporto ROCKBROS per borsa da bici","ROCKBROS fietstashouder","Uchwyt torby rowerowej ROCKBROS","Suporte ROCKBROS para bolsa de bicicleta","حامل حقيبة دراجة ROCKBROS","ROCKBROS साइकिल बैग माउंट"),
"glasses":("ROCKBROS myopia lens frame – {v}","Monture ROCKBROS pour verres myopie – {v}","Montura ROCKBROS para lentes de miopía – {v}","Montatura ROCKBROS per lenti da miopia – {v}","ROCKBROS montuur voor bijziendheid – {v}","Oprawka ROCKBROS do soczewek krótkowzrocznych – {v}","Armação ROCKBROS para lentes de miopia – {v}","إطار عدسات قصر النظر ROCKBROS – {v}","ROCKBROS मायोपिया लेंस फ्रेम – {v}"),
"chain":("Universal chainstay frame protectors, set of 2","Protections universelles de base arrière, lot de 2","Protectores universales de vaina, juego de 2","Protezione universale fodero catena, set da 2","Universele liggende achtervorkbeschermers, set van 2","Uniwersalna osłona dolnych widełek, zestaw 2 szt.","Protetores universais de escora da corrente, conjunto de 2","واقي دعامة سلسلة الدراجة، طقم قطعتين","यूनिवर्सल चेनस्टे फ्रेम प्रोटेक्टर, 2 का सेट"),
"mask":("ROCKBROS warm cycling balaclava, unisex 54–62 cm – {v}","Cagoule chaude vélo ROCKBROS, unisexe 54–62 cm – {v}","Pasamontañas térmico ROCKBROS, unisex 54–62 cm – {v}","Passamontagna caldo da bici ROCKBROS, unisex 54–62 cm – {v}","ROCKBROS warme fietsbivakmuts, unisex 54–62 cm – {v}","Ciepła kominiarka rowerowa ROCKBROS, unisex 54–62 cm – {v}","Balaclava quente ROCKBROS para ciclismo, unissexo 54–62 cm – {v}","قناع دراجة دافئ ROCKBROS للجنسين 54–62 سم – {v}","ROCKBROS गर्म साइकिल बालाक्लावा, यूनिसेक्स 54–62 सेमी – {v}"),
"visor":("ROCKBROS replacement visor for kids’ BMX/MTB/downhill helmet","Visière de rechange ROCKBROS pour casque enfant BMX/VTT/descente","Visera de repuesto ROCKBROS para casco infantil BMX/MTB/descenso","Visiera di ricambio ROCKBROS per casco bambino BMX/MTB/downhill","ROCKBROS vervangend vizier kinderhelm BMX/MTB/downhill","Daszek zamienny ROCKBROS do kasku dziecięcego BMX/MTB/downhill","Viseira de substituição ROCKBROS para capacete infantil BMX/MTB/downhill","حاجب بديل لخوذة أطفال BMX/MTB/downhill من ROCKBROS","ROCKBROS बच्चों के BMX/MTB/डाउनहिल हेलमेट का रिप्लेसमेंट वाइज़र"),
"bell":("ROCKBROS electronic bicycle bell, IPX4 water resistance – {v}","Sonnette électronique vélo ROCKBROS, résistance à l’eau IPX4 – {v}","Timbre electrónico de bicicleta ROCKBROS, resistencia al agua IPX4 – {v}","Campanello elettronico bici ROCKBROS, resistenza all’acqua IPX4 – {v}","ROCKBROS elektronische fietsbel, IPX4 waterbestendig – {v}","Elektroniczny dzwonek rowerowy ROCKBROS, odporność IPX4 – {v}","Campainha eletrónica ROCKBROS, resistência à água IPX4 – {v}","جرس دراجة إلكتروني ROCKBROS مقاوم للماء IPX4 – {v}","ROCKBROS इलेक्ट्रॉनिक साइकिल घंटी, IPX4 जल प्रतिरोध – {v}"),
"summer":("ROCKBROS summer cycling cap with UV protection – {v}","Casquette vélo d’été ROCKBROS, protection UV – {v}","Gorra de ciclismo de verano ROCKBROS, protección UV – {v}","Cappellino estivo da bici ROCKBROS, protezione UV – {v}","ROCKBROS zomerfietspet met UV-bescherming – {v}","Letnia czapka rowerowa ROCKBROS z ochroną UV – {v}","Boné de ciclismo de verão ROCKBROS, proteção UV – {v}","قبعة دراجة صيفية ROCKBROS للحماية من الأشعة فوق البنفسجية – {v}","ROCKBROS गर्मियों की साइकिल कैप, UV सुरक्षा – {v}"),
"cap":("ROCKBROS UV cycling sports cap, unisex 54–61 cm – {v}","Casquette sport vélo ROCKBROS anti-UV, unisexe 54–61 cm – {v}","Gorra deportiva de ciclismo ROCKBROS UV, unisex 54–61 cm – {v}","Cappellino sportivo da bici ROCKBROS UV, unisex 54–61 cm – {v}","ROCKBROS UV-sportfietspet, unisex 54–61 cm – {v}","Sportowa czapka rowerowa ROCKBROS UV, unisex 54–61 cm – {v}","Boné desportivo de ciclismo ROCKBROS UV, unissexo 54–61 cm – {v}","قبعة رياضية للدراجات ROCKBROS بحماية UV للجنسين 54–61 سم – {v}","ROCKBROS UV स्पोर्ट्स साइकिल कैप, यूनिसेक्स 54–61 सेमी – {v}"),
}
TITLE_VARIANTS={
"Grau":("Grey","Gris","Gris","Grigio","Grijs","Szary","Cinzento","رمادي","धूसर"),
"Schwarz":("Black","Noir","Negro","Nero","Zwart","Czarny","Preto","أسود","काला"),
"Rot":("Red","Rouge","Rojo","Rosso","Rood","Czerwony","Vermelho","أحمر","लाल"),
"Regenbogen Schwarz":("Rainbow black","Arc-en-ciel noir","Arcoíris negro","Arcobaleno nero","Regenboog zwart","Tęczowy czarny","Arco-íris preto","أسود متعدد الألوان","रेनबो काला"),
"Blau Rosa":("Blue/pink","Bleu/rose","Azul/rosa","Blu/rosa","Blauw/roze","Niebieski/różowy","Azul/rosa","أزرق/وردي","नीला/गुलाबी"),
}
TITLE_MATCHES={
"ROCKBROS Fahrradtaschen-Halter":("mount",""),
"ROCKBROS kurzsichtige Fassungen - 0089JS-Modell":("glasses","0089JS"),
"ROCKBROS kurzsichtige Fassungen - SP65JJ-Modell":("glasses","SP65JJ"),
"Kettenstrebenschutz 2er Set, Universal Chain Guard Rahmen Schutzhülle":("chain",""),
"ROCKBROS Ersatzkrempe Krempe für Kinderhelm BMX MTB Downhill":("visor",""),
"ROCKBROS Fahrradklingel Elektronisch Glocke IPX4 Wasserdicht - Rot":("bell","Rot"),
}
for source,family,variants in [
    ("ROCKBROS Sturmhaube Warm Fahrrad Gesichtsmaske Balaclava 54-62CM Unisex - ","mask",("Grau","Schwarz")),
    ("ROCKBROS Sommer Fahrrad kappe UV-Schutz Fahrradmütze für Outdoor Sport - ","summer",("Regenbogen Schwarz","Schwarz")),
    ("ROCKBROS Fahrrad Kappe UV-Schutz Sport Hut für Damen Herren 54-61 cm - ","cap",("Blau Rosa","Schwarz")),
]:
    for variant in variants:TITLE_MATCHES[source+variant]=(family,variant)
# Human-reviewed exact title translations for live catalogue page and verified phone mounts.
TITLE_FAMILIES.update({
  "top09": [
    "0.9 L waterproof bicycle top-tube bag with twist closure – Black",
    "Sacoche de cadre supérieure étanche 0,9 L, fermeture rotative – Noir",
    "Bolsa de tubo superior para bicicleta impermeable, 0,9 L, cierre giratorio – Negro",
    "Borsa da tubo superiore impermeabile 0,9 L, chiusura girevole – Nero",
    "Waterdichte bovenbuistas 0,9 L, draaisluiting – Zwart",
    "Wodoodporna torba na górną rurę 0,9 l, zamknięcie obrotowe – Czarny",
    "Bolsa impermeável de tubo superior 0,9 L, fecho giratório – Preto",
    "حقيبة أنبوب علوي للدراجة مقاومة للماء 0.9 لتر بإغلاق دوار – أسود",
    "0.9 L वाटरप्रूफ साइकिल टॉप ट्यूब बैग, घुमावदार बंद – काला"
  ],
  "bar13": [
    "100% waterproof handlebar bag 1.3 L – AS-160",
    "Sacoche de guidon 100 % étanche 1,3 L – AS-160",
    "Bolsa de manillar 100 % impermeable 1,3 L – AS-160",
    "Borsa da manubrio 100% impermeabile 1,3 L – AS-160",
    "100% waterdichte stuurtas 1,3 L – AS-160",
    "W 100% wodoodporna torba na kierownicę 1,3 l – AS-160",
    "Bolsa de guiador 100% impermeável 1,3 L – AS-160",
    "حقيبة مقود مقاومة للماء 100% بسعة 1.3 لتر – AS-160",
    "100% वाटरप्रूफ हैंडलबार बैग 1.3 L – AS-160"
  ],
  "frame19": [
    "100% waterproof triangular bicycle frame bag 1.9 L AS-152 RideMate",
    "Sacoche de cadre triangulaire 100 % étanche 1,9 L AS-152 RideMate",
    "Bolsa triangular de cuadro para bicicleta 100 % impermeable 1,9 L AS-152 RideMate",
    "Borsa triangolare da telaio 100% impermeabile 1,9 L AS-152 RideMate",
    "100% waterdichte driehoekige frametas 1,9 L AS-152 RideMate",
    "W 100% wodoodporna trójkątna torba na ramę 1,9 l AS-152 RideMate",
    "Bolsa triangular de quadro 100% impermeável 1,9 L AS-152 RideMate",
    "حقيبة إطار دراجة مثلثة مقاومة للماء 100% بسعة 1.9 لتر AS-152 RideMate",
    "100% वाटरप्रूफ त्रिकोणीय साइकिल फ्रेम बैग 1.9 L AS-152 RideMate"
  ],
  "saddle13": [
    "100% waterproof bicycle saddle bag 13 L AS-157 RideMate",
    "Sacoche de selle vélo 100 % étanche 13 L AS-157 RideMate",
    "Bolsa de sillín de bicicleta 100 % impermeable 13 L AS-157 RideMate",
    "Borsa da sella bici 100% impermeabile 13 L AS-157 RideMate",
    "100% waterdichte fietszadeltas 13 L AS-157 RideMate",
    "W 100% wodoodporna torba podsiodłowa 13 l AS-157 RideMate",
    "Bolsa de selim de bicicleta 100% impermeável 13 L AS-157 RideMate",
    "حقيبة سرج للدراجة مقاومة للماء 100% بسعة 13 لتر AS-157 RideMate",
    "100% वाटरप्रूफ साइकिल सैडल बैग 13 L AS-157 RideMate"
  ],
  "bar8": [
    "100% waterproof bicycle handlebar bag 8 L AS-154 RideMate",
    "Sacoche de guidon vélo 100 % étanche 8 L AS-154 RideMate",
    "Bolsa de manillar de bicicleta 100 % impermeable 8 L AS-154 RideMate",
    "Borsa da manubrio bici 100% impermeabile 8 L AS-154 RideMate",
    "100% waterdichte fietsstuurtas 8 L AS-154 RideMate",
    "W 100% wodoodporna torba na kierownicę 8 l AS-154 RideMate",
    "Bolsa de guiador de bicicleta 100% impermeável 8 L AS-154 RideMate",
    "حقيبة مقود دراجة مقاومة للماء 100% بسعة 8 لتر AS-154 RideMate",
    "100% वाटरप्रूफ साइकिल हैंडलबार बैग 8 L AS-154 RideMate"
  ],
  "fork7": [
    "100% waterproof front-fork rack bag 7 L AS-156 RideMate – {v}",
    "Sacoche de porte-bagages de fourche avant 100 % étanche 7 L AS-156 RideMate – {v}",
    "Bolsa para portaequipajes de horquilla delantera 100 % impermeable 7 L AS-156 RideMate – {v}",
    "Borsa per portapacchi da forcella anteriore 100% impermeabile 7 L AS-156 RideMate – {v}",
    "100% waterdichte voorvorkdrager-tas 7 L AS-156 RideMate – {v}",
    "W 100% wodoodporna torba na przedni widelec/bagażnik 7 l AS-156 RideMate – {v}",
    "Bolsa para bagageiro de forqueta dianteira 100% impermeável 7 L AS-156 RideMate – {v}",
    "حقيبة حامل أمتعة للشوكة الأمامية مقاومة للماء 100% بسعة 7 لتر AS-156 RideMate – {v}",
    "100% वाटरप्रूफ फ्रंट फोर्क रैक बैग 7 L AS-156 RideMate – {v}"
  ],
  "top1": [
    "100% waterproof top-tube bag 1 L AS-151 RideMate",
    "Sacoche de tube supérieur 100 % étanche 1 L AS-151 RideMate",
    "Bolsa de tubo superior 100 % impermeable 1 L AS-151 RideMate",
    "Borsa da tubo superiore 100% impermeabile 1 L AS-151 RideMate",
    "100% waterdichte bovenbuistas 1 L AS-151 RideMate",
    "W 100% wodoodporna torba na górną rurę 1 l AS-151 RideMate",
    "Bolsa para tubo superior 100% impermeável 1 L AS-151 RideMate",
    "حقيبة أنبوب علوي مقاومة للماء 100% بسعة 1 لتر AS-151 RideMate",
    "100% वाटरप्रूफ टॉप ट्यूब बैग 1 L AS-151 RideMate"
  ],
  "rack1520": [
    "15–20 L 3-in-1 bicycle rack bag – {v}",
    "Sacoche porte-bagages vélo 3-en-1 15–20 L – {v}",
    "Bolsa 3 en 1 para portaequipajes de bicicleta 15–20 L – {v}",
    "Borsa da portapacchi bici 3 in 1 15–20 L – {v}",
    "3-in-1 fietsdragertas 15–20 L – {v}",
    "Torba rowerowa na bagażnik 3 w 1 15–20 l – {v}",
    "Bolsa de bagageiro para bicicleta 3 em 1 15–20 L – {v}",
    "حقيبة حامل أمتعة للدراجة 3 في 1 بسعة 15–20 لتر – {v}",
    "3-इन-1 साइकिल रैक बैग 15–20 L – {v}"
  ],
  "tool16": [
    "16-in-1 bicycle mini-tool set, tyre levers and ratchet wrench",
    "Kit mini-outils vélo 16-en-1, démonte-pneus avec clé à cliquet",
    "Kit de miniherramientas de bicicleta 16 en 1, desmontables y llave de carraca",
    "Set mini attrezzi bici 16 in 1, leve copertoni e chiave a cricchetto",
    "16-in-1 fietsgereedschapsset, bandenlichters met ratelsleutel",
    "Zestaw mini narzędzi rowerowych 16 w 1, łyżki do opon i klucz z grzechotką",
    "Kit de mini ferramentas de bicicleta 16 em 1, desmonta-pneus e chave de roquete",
    "طقم أدوات دراجة صغير 16 في 1، رافعات إطار ومفتاح سقاطة",
    "16-इन-1 साइकिल मिनी टूल सेट, टायर लीवर और रैचेट रिंच"
  ],
  "backpack17": [
    "17 L outdoor backpack with 2 L hydration bladder",
    "Sac à dos outdoor 17 L avec poche à eau 2 L",
    "Mochila de actividades al aire libre 17 L con bolsa de hidratación 2 L",
    "Zaino outdoor 17 L con sacca idrica 2 L",
    "17 L outdoor rugzak met waterreservoir 2 L",
    "Plecak outdoorowy 17 l z bukłakiem 2 l",
    "Mochila outdoor 17 L com bolsa de hidratação 2 L",
    "حقيبة ظهر خارجية 17 لتر مع كيس ماء 2 لتر",
    "17 L आउटडोर बैकपैक, 2 L हाइड्रेशन ब्लैडर के साथ"
  ],
  "feed1": [
    "Insulated bikepacking feed bag 1 L – bottle holder and snack bag with shoulder strap",
    "Sacoche ravitaillement isolée bikepacking 1 L – porte-bidon et provisions, bandoulière incluse",
    "Bolsa aislante de bikepacking 1 L – portabidón y provisiones con correa de hombro",
    "Borsa ristoro isolata bikepacking 1 L – portaborraccia e provviste con tracolla",
    "Geïsoleerde bikepacking-feedbag 1 L – bidon- en snacktas met schouderriem",
    "Izolowana torba bikepackingowa 1 l – uchwyt na bidon i prowiant z paskiem",
    "Bolsa térmica de bikepacking 1 L – porta-garrafa e provisões com alça",
    "حقيبة مؤونة معزولة لرحلات الدراجات 1 لتر – حاملة قارورة ومؤونة مع حزام كتف",
    "1 L इंसुलेटेड बाइकपैकिंग फीड बैग – बोतल और स्नैक्स होल्डर, कंधे का पट्टा"
  ],
  "glasses2": [
    "2-in-1 cycling glasses: polarized and photochromic",
    "Lunettes de cyclisme 2-en-1 : polarisées et photochromiques",
    "Gafas de ciclismo 2 en 1: polarizadas y fotocromáticas",
    "Occhiali da ciclismo 2 in 1: polarizzati e fotocromatici",
    "2-in-1 fietsbril: gepolariseerd en meekleurend",
    "Okulary rowerowe 2 w 1: polaryzacyjne i fotochromowe",
    "Óculos de ciclismo 2 em 1: polarizados e fotocromáticos",
    "نظارات دراجة 2 في 1: مستقطبة ومتغيرة اللون",
    "2-इन-1 साइकिल चश्मा: पोलराइज़्ड और फोटोक्रोमिक"
  ],
  "bag2": [
    "2-in-1 water-repellent bicycle bag set – {v}",
    "Ensemble sacoches vélo 2-en-1 déperlant – {v}",
    "Juego de bolsas de bicicleta 2 en 1 repelente al agua – {v}",
    "Set borse bici 2 in 1 idrorepellenti – {v}",
    "2-in-1 waterafstotende fietstassenset – {v}",
    "Zestaw toreb rowerowych 2 w 1, hydrofobowy – {v}",
    "Conjunto de bolsas de bicicleta 2 em 1 repelente à água – {v}",
    "طقم حقائب دراجة 2 في 1 طارد للماء – {v}",
    "2-इन-1 जल-विकर्षक साइकिल बैग सेट – {v}"
  ],
  "kids": [
    "2-in-1 children's scarf and hat, reversible warming multifunctional neck gaiter – {v}",
    "Écharpe et bonnet enfant 2-en-1, tour de cou chaud multifonction réversible – {v}",
    "Bufanda y gorro infantil 2 en 1, braga de cuello térmica multifunción reversible – {v}",
    "Scaldacollo e berretto bambini 2 in 1, reversibile caldo multifunzione – {v}",
    "2-in-1 kindersjaal en muts, omkeerbare warme multifunctionele nekwarmer – {v}",
    "Szalik i czapka dziecięca 2 w 1, dwustronny ciepły komin wielofunkcyjny – {v}",
    "Cachecol e gorro infantil 2 em 1, gola térmica multifuncional reversível – {v}",
    "وشاح وقبعة أطفال 2 في 1، دفاية عنق متعددة الوظائف قابلة للعكس – {v}",
    "2-इन-1 बच्चों का स्कार्फ और टोपी, रिवर्सिबल गर्म मल्टीफंक्शन नेक वार्मर – {v}"
  ],
  "bar15": [
    "2-in-1 water-repellent handlebar bag with shoulder strap {v}",
    "Sacoche de guidon 2-en-1 déperlante avec bandoulière {v}",
    "Bolsa de manillar 2 en 1 repelente al agua con correa de hombro {v}",
    "Borsa da manubrio 2 in 1 idrorepellente con tracolla {v}",
    "2-in-1 waterafstotende stuurtas met schouderriem {v}",
    "Torba na kierownicę 2 w 1, hydrofobowa, z paskiem {v}",
    "Bolsa de guiador 2 em 1 repelente à água com alça {v}",
    "حقيبة مقود 2 في 1 طاردة للماء مع حزام كتف {v}",
    "2-इन-1 जल-विकर्षक हैंडलबार बैग, कंधे के पट्टे सहित {v}"
  ],
  "top2": [
    "2-in-1 water-repellent top-tube bag with shoulder strap 0.9 L",
    "Sacoche de tube supérieur 2-en-1 déperlante avec bandoulière 0,9 L",
    "Bolsa de tubo superior 2 en 1 repelente al agua con correa 0,9 L",
    "Borsa da tubo superiore 2 in 1 idrorepellente con tracolla 0,9 L",
    "2-in-1 waterafstotende bovenbuistas met schouderriem 0,9 L",
    "Torba na górną rurę 2 w 1, hydrofobowa, z paskiem 0,9 l",
    "Bolsa de tubo superior 2 em 1 repelente à água com alça 0,9 L",
    "حقيبة أنبوب علوي 2 في 1 طاردة للماء مع حزام كتف 0.9 لتر",
    "2-इन-1 जल-विकर्षक टॉप ट्यूब बैग, कंधे का पट्टा 0.9 L"
  ],
  "frame2": [
    "2-in-1 water-repellent frame bag with shoulder strap 0.7 L",
    "Sacoche de cadre 2-en-1 déperlante avec bandoulière 0,7 L",
    "Bolsa de cuadro 2 en 1 repelente al agua con correa 0,7 L",
    "Borsa da telaio 2 in 1 idrorepellente con tracolla 0,7 L",
    "2-in-1 waterafstotende frametas met schouderriem 0,7 L",
    "Torba na ramę 2 w 1, hydrofobowa, z paskiem 0,7 l",
    "Bolsa de quadro 2 em 1 repelente à água com alça 0,7 L",
    "حقيبة إطار 2 في 1 طاردة للماء مع حزام كتف 0.7 لتر",
    "2-इन-1 जल-विकर्षक फ्रेम बैग, कंधे का पट्टा 0.7 L"
  ],
  "rack18": [
    "3-in-1 waterproof rack bag, backpack and shoulder bag 18 L",
    "Sacoche porte-bagages étanche 3-en-1, sac à dos et bandoulière 18 L",
    "Bolsa impermeable 3 en 1 para portaequipajes, mochila y bandolera 18 L",
    "Borsa impermeabile da portapacchi 3 in 1, zaino e tracolla 18 L",
    "3-in-1 waterdichte dragertas, rugzak en schoudertas 18 L",
    "Wodoodporna torba na bagażnik 3 w 1, plecak i torba na ramię 18 l",
    "Bolsa impermeável de bagageiro 3 em 1, mochila e bolsa de ombro 18 L",
    "حقيبة حامل أمتعة مقاومة للماء 3 في 1، حقيبة ظهر وكتف 18 لتر",
    "3-इन-1 वाटरप्रूफ रैक बैग, बैकपैक और शोल्डर बैग 18 L"
  ],
  "rack1116": [
    "3-in-1 bicycle rack bag 11–16 L – {v}",
    "Sacoche porte-bagages vélo 3-en-1 11–16 L – {v}",
    "Bolsa de bicicleta 3 en 1 para portaequipajes 11–16 L – {v}",
    "Borsa da portapacchi bici 3 in 1 11–16 L – {v}",
    "3-in-1 fietsdragertas 11–16 L – {v}",
    "Torba rowerowa na bagażnik 3 w 1 11–16 l – {v}",
    "Bolsa de bicicleta 3 em 1 para bagageiro 11–16 L – {v}",
    "حقيبة حامل أمتعة للدراجة 3 في 1 بسعة 11–16 لتر – {v}",
    "3-इन-1 साइकिल रैक बैग 11–16 L – {v}"
  ],
  "socks": [
    "7A antibacterial cycling socks, 2 pairs – {v}",
    "Chaussettes de cyclisme antibactériennes 7A, 2 paires – {v}",
    "Calcetines de ciclismo antibacterianos 7A, 2 pares – {v}",
    "Calze da ciclismo antibatteriche 7A, 2 paia – {v}",
    "7A antibacteriële fietssokken, 2 paar – {v}",
    "Antybakteryjne skarpetki rowerowe 7A, 2 pary – {v}",
    "Meias de ciclismo antibacterianas 7A, 2 pares – {v}",
    "جوارب دراجة مضادة للبكتيريا 7A، زوجان – {v}",
    "7A एंटीबैक्टीरियल साइकिलिंग मोज़े, 2 जोड़े – {v}"
  ],
  "tool8": [
    "8-in-1 mini bicycle ratchet multitool",
    "Mini outil multifonction vélo 8-en-1 à cliquet",
    "Multiherramienta de bicicleta 8 en 1 con minicarraca",
    "Mini cricchetto multitool bici 8 in 1",
    "8-in-1 mini-fietsratel multitool",
    "Mini narzędzie rowerowe z grzechotką 8 w 1",
    "Mini multiferramenta de bicicleta 8 em 1 com roquete",
    "أداة سقاطة صغيرة للدراجة 8 في 1",
    "8-इन-1 मिनी साइकिल रैचेट मल्टीटूल"
  ],
  "pumpA8": [
    "A8 electric bicycle air pump 150 PSI – Grey (A8)",
    "Pompe électrique vélo A8 150 PSI – Gris (A8)",
    "Bomba de aire eléctrica para bicicleta A8 150 PSI – Gris (A8)",
    "Pompa elettrica bici A8 150 PSI – Grigio (A8)",
    "A8 elektrische fietspomp 150 PSI – Grijs (A8)",
    "Elektryczna pompka rowerowa A8 150 PSI – Szary (A8)",
    "Bomba de ar elétrica para bicicleta A8 150 PSI – Cinzento (A8)",
    "مضخة هواء كهربائية للدراجة A8 بضغط 150 PSI – رمادي (A8)",
    "A8 इलेक्ट्रिक साइकिल एयर पंप 150 PSI – धूसर (A8)"
  ],
  "fold": [
    "ACS 16-inch folding bicycle – {v}",
    "Vélo pliant ACS 16 pouces – {v}",
    "Bicicleta plegable ACS de 16 pulgadas – {v}",
    "Bicicletta pieghevole ACS 16 pollici – {v}",
    "ACS 16-inch vouwfiets – {v}",
    "Rower składany ACS 16 cali – {v}",
    "Bicicleta dobrável ACS 16 polegadas – {v}",
    "دراجة ACS قابلة للطي 16 بوصة – {v}",
    "ACS 16 इंच फोल्डिंग साइकिल – {v}"
  ],
  "sports": [
    "Adaptive photochromic sports sunglasses (UV400) – {v}",
    "Lunettes de soleil sport photochromiques adaptatives (UV400) – {v}",
    "Gafas de sol deportivas fotocromáticas adaptativas (UV400) – {v}",
    "Occhiali da sole sportivi fotocromatici adattivi (UV400) – {v}",
    "Adaptieve meekleurende sportzonnebril (UV400) – {v}",
    "Adaptacyjne fotochromowe okulary sportowe (UV400) – {v}",
    "Óculos de sol desportivos fotocromáticos adaptativos (UV400) – {v}",
    "نظارات شمسية رياضية متكيفة ومتغيرة اللون (UV400) – {v}",
    "एडैप्टिव फोटोक्रोमिक स्पोर्ट्स सनग्लासेस (UV400) – {v}"
  ],
  "aerix": [
    "AERIX aluminium road bicycle – {v}",
    "Vélo de route AERIX en aluminium – {v}",
    "Bicicleta de carretera AERIX de aluminio – {v}",
    "Bici da strada AERIX in alluminio – {v}",
    "AERIX aluminium racefiets – {v}",
    "Rower szosowy AERIX aluminiowy – {v}",
    "Bicicleta de estrada AERIX em alumínio – {v}",
    "دراجة طريق AERIX من الألومنيوم – {v}",
    "AERIX एल्युमिनियम रोड साइकिल – {v}"
  ],
  "phone360": [
    "360° rotating bicycle phone mount for 4.5–7.2-inch phones – {v}",
    "Support de téléphone vélo rotatif à 360° pour 4,5–7,2 pouces – {v}",
    "Soporte de móvil para bicicleta giratorio 360° para 4,5–7,2 pulgadas – {v}",
    "Supporto smartphone bici girevole 360° per 4,5–7,2 pollici – {v}",
    "360° draaibare fietstelefoonhouder voor 4,5–7,2 inch – {v}",
    "Obrotowy uchwyt na telefon do roweru 360° dla 4,5–7,2 cala – {v}",
    "Suporte de telemóvel para bicicleta giratório 360° para 4,5–7,2 polegadas – {v}",
    "حامل هاتف للدراجة قابل للدوران 360° لهواتف 4.5–7.2 بوصة – {v}",
    "4.5–7.2 इंच फ़ोन के लिए 360° घूमने वाला साइकिल फ़ोन माउंट – {v}"
  ]
})
TITLE_VARIANTS.update({
  "Eine Tasche + Fahrrad-Gepäckträger": [
    "One bag + bicycle rack",
    "Une sacoche + porte-bagages vélo",
    "Una bolsa + portaequipajes de bicicleta",
    "Una borsa + portapacchi bici",
    "Eén tas + fietsdrager",
    "Jedna torba + bagażnik rowerowy",
    "Uma bolsa + bagageiro de bicicleta",
    "حقيبة واحدة + حامل أمتعة دراجة",
    "एक बैग + साइकिल रैक"
  ],
  "Nur Eine Tasche": [
    "One bag only",
    "Une sacoche seule",
    "Solo una bolsa",
    "Solo una borsa",
    "Alleen één tas",
    "Tylko jedna torba",
    "Apenas uma bolsa",
    "حقيبة واحدة فقط",
    "केवल एक बैग"
  ],
  "Zwei Taschen": [
    "Two bags",
    "Deux sacoches",
    "Dos bolsas",
    "Due borse",
    "Twee tassen",
    "Dwie torby",
    "Duas bolsas",
    "حقيبتان",
    "दो बैग"
  ],
  "Zwei Taschen + Zwei Fahrrad-Gepäckträger": [
    "Two bags + two bicycle racks",
    "Deux sacoches + deux porte-bagages vélo",
    "Dos bolsas + dos portaequipajes de bicicleta",
    "Due borse + due portapacchi bici",
    "Twee tassen + twee fietsdragers",
    "Dwie torby + dwa bagażniki rowerowe",
    "Duas bolsas + dois bagageiros de bicicleta",
    "حقيبتان + حاملان لأمتعة الدراجة",
    "दो बैग + दो साइकिल रैक"
  ],
  "Grün": [
    "Green",
    "Vert",
    "Verde",
    "Verde",
    "Groen",
    "Zielony",
    "Verde",
    "أخضر",
    "हरा"
  ],
  "Vollreflektierend": [
    "Fully reflective",
    "Entièrement réfléchissant",
    "Totalmente reflectante",
    "Completamente riflettente",
    "Volledig reflecterend",
    "W pełni odblaskowy",
    "Totalmente refletor",
    "عاكس بالكامل",
    "पूरी तरह परावर्तक"
  ],
  "Blau": [
    "Blue",
    "Bleu",
    "Azul",
    "Blu",
    "Blauw",
    "Niebieski",
    "Azul",
    "أزرق",
    "नीला"
  ],
  "Khaki": [
    "Khaki",
    "Kaki",
    "Caqui",
    "Cachi",
    "Kaki",
    "Khaki",
    "Caqui",
    "كاكي",
    "खाकी"
  ],
  "Olivgrün": [
    "Olive green",
    "Vert olive",
    "Verde oliva",
    "Verde oliva",
    "Olijfgroen",
    "Oliwkowy",
    "Verde-azeitona",
    "أخضر زيتوني",
    "जैतूनी हरा"
  ],
  "Weiß": [
    "White",
    "Blanc",
    "Blanco",
    "Bianco",
    "Wit",
    "Biały",
    "Branco",
    "أبيض",
    "सफ़ेद"
  ],
  "Braun": [
    "Brown",
    "Marron",
    "Marrón",
    "Marrone",
    "Bruin",
    "Brązowy",
    "Castanho",
    "بني",
    "भूरा"
  ],
  "Gelb": [
    "Yellow",
    "Jaune",
    "Amarillo",
    "Giallo",
    "Geel",
    "Żółty",
    "Amarelo",
    "أصفر",
    "पीला"
  ],
  "Rosa": [
    "Pink",
    "Rose",
    "Rosa",
    "Rosa",
    "Roze",
    "Różowy",
    "Rosa",
    "وردي",
    "गुलाबी"
  ],
  "Orange": [
    "Orange",
    "Orange",
    "Naranja",
    "Arancione",
    "Oranje",
    "Pomarańczowy",
    "Laranja",
    "برتقالي",
    "नारंगी"
  ],
  "Durchsichtig": [
    "Clear",
    "Transparent",
    "Transparente",
    "Trasparente",
    "Transparant",
    "Przezroczysty",
    "Transparente",
    "شفاف",
    "पारदर्शी"
  ],
  "1,5L": [
    "1.5 L",
    "1,5 L",
    "1,5 L",
    "1,5 L",
    "1,5 L",
    "1,5 l",
    "1,5 L",
    "1.5 لتر",
    "1.5 L"
  ],
  "1.5L": [
    "1.5 L",
    "1,5 L",
    "1,5 L",
    "1,5 L",
    "1,5 L",
    "1,5 l",
    "1,5 L",
    "1.5 لتر",
    "1.5 L"
  ],
  "Schwarz / S(35-38)": [
    "Black / S (35–38)",
    "Noir / S (35–38)",
    "Negro / S (35–38)",
    "Nero / S (35–38)",
    "Zwart / S (35–38)",
    "Czarny / S (35–38)",
    "Preto / S (35–38)",
    "أسود / S (35–38)",
    "काला / S (35–38)"
  ],
  "Weiß / M(39-42)": [
    "White / M (39–42)",
    "Blanc / M (39–42)",
    "Blanco / M (39–42)",
    "Bianco / M (39–42)",
    "Wit / M (39–42)",
    "Biały / M (39–42)",
    "Branco / M (39–42)",
    "أبيض / M (39–42)",
    "सफ़ेद / M (39–42)"
  ],
  "Grün / L (Körpergröße 170–175 cm)": [
    "Green / L (height 170–175 cm)",
    "Vert / L (taille 170–175 cm)",
    "Verde / L (estatura 170–175 cm)",
    "Verde / L (altezza 170–175 cm)",
    "Groen / L (lichaamslengte 170–175 cm)",
    "Zielony / L (wzrost 170–175 cm)",
    "Verde / L (altura 170–175 cm)",
    "أخضر / L (الطول 170–175 سم)",
    "हरा / L (कद 170–175 सेमी)"
  ],
  "Grün / M (Körpergröße 165–170 cm)": [
    "Green / M (height 165–170 cm)",
    "Vert / M (taille 165–170 cm)",
    "Verde / M (estatura 165–170 cm)",
    "Verde / M (altezza 165–170 cm)",
    "Groen / M (lichaamslengte 165–170 cm)",
    "Zielony / M (wzrost 165–170 cm)",
    "Verde / M (altura 165–170 cm)",
    "أخضر / M (الطول 165–170 سم)",
    "हरा / M (कद 165–170 सेमी)"
  ],
  "Grün / S (Körpergröße 160–165 cm)": [
    "Green / S (height 160–165 cm)",
    "Vert / S (taille 160–165 cm)",
    "Verde / S (estatura 160–165 cm)",
    "Verde / S (altezza 160–165 cm)",
    "Groen / S (lichaamslengte 160–165 cm)",
    "Zielony / S (wzrost 160–165 cm)",
    "Verde / S (altura 160–165 cm)",
    "أخضر / S (الطول 160–165 سم)",
    "हरा / S (कद 160–165 सेमी)"
  ],
  "Grün / XL (Körpergröße ab 175 cm)": [
    "Green / XL (from 175 cm)",
    "Vert / XL (à partir de 175 cm)",
    "Verde / XL (a partir de 175 cm)",
    "Verde / XL (da 175 cm)",
    "Groen / XL (vanaf 175 cm)",
    "Zielony / XL (od 175 cm)",
    "Verde / XL (a partir de 175 cm)",
    "أخضر / XL (من 175 سم)",
    "हरा / XL (175 सेमी से)"
  ],
  "Schwarz / L (Körpergröße 170–175 cm)": [
    "Black / L (height 170–175 cm)",
    "Noir / L (taille 170–175 cm)",
    "Negro / L (estatura 170–175 cm)",
    "Nero / L (altezza 170–175 cm)",
    "Zwart / L (lichaamslengte 170–175 cm)",
    "Czarny / L (wzrost 170–175 cm)",
    "Preto / L (altura 170–175 cm)",
    "أسود / L (الطول 170–175 سم)",
    "काला / L (कद 170–175 सेमी)"
  ]
})
TITLE_MATCHES.update({
  "0,9L Fahrrad Oberrohrtasche Wasserdicht Drehverschluss - Schwarz": [
    "top09",
    ""
  ],
  "100% wasserdichte Lenkertasche 1,3L - AS-160": [
    "bar13",
    ""
  ],
  "100% Wasserdichtes Fahrrad Rahmentasche Dreiecktasche 1.9L AS-152 RideMate": [
    "frame19",
    ""
  ],
  "100% Wasserdichtes Fahrrad Satteltasche 13L AS-157 RideMate": [
    "saddle13",
    ""
  ],
  "100% Wasserdichtes Fahrradtasche Lenkertasche 8L AS-154 RideMate": [
    "bar8",
    ""
  ],
  "100% Wasserdichtes Gepäckträgertasche Gepäckträger für Vordergabel 7L AS-156 RideMate - Eine Tasche + Fahrrad-Gepäckträger": [
    "fork7",
    "Eine Tasche + Fahrrad-Gepäckträger"
  ],
  "100% Wasserdichtes Gepäckträgertasche Gepäckträger für Vordergabel 7L AS-156 RideMate - Nur Eine Tasche": [
    "fork7",
    "Nur Eine Tasche"
  ],
  "100% Wasserdichtes Gepäckträgertasche Gepäckträger für Vordergabel 7L AS-156 RideMate - Zwei Taschen": [
    "fork7",
    "Zwei Taschen"
  ],
  "100% Wasserdichtes Gepäckträgertasche Gepäckträger für Vordergabel 7L AS-156 RideMate - Zwei Taschen + Zwei Fahrrad-Gepäckträger": [
    "fork7",
    "Zwei Taschen + Zwei Fahrrad-Gepäckträger"
  ],
  "100% Wasserdichtes Oberrohrtasche 1L AS-151 RideMate": [
    "top1",
    ""
  ],
  "15L-20L Fahrrad Gepäckträgertasche 3-in-1 - Grün": [
    "rack1520",
    "Grün"
  ],
  "15L-20L Fahrrad Gepäckträgertasche 3-in-1 - Schwarz": [
    "rack1520",
    "Schwarz"
  ],
  "15L-20L Fahrrad Gepäckträgertasche 3-in-1 - Vollreflektierend": [
    "rack1520",
    "Vollreflektierend"
  ],
  "16 in 1 Fahrradwerkzeug Mini Tool Set Reifenheber mit Ratschenschlüssel": [
    "tool16",
    ""
  ],
  "17L Outdoor Rucksack mit 2L Hydration Bladder": [
    "backpack17",
    ""
  ],
  "1L Isolier-Feedbag fürs Bikepacking – Trinkflaschenhalter & Provianttasche inkl. Schultergurt": [
    "feed1",
    ""
  ],
  "2-in-1 Fahrradbrille: Polarisiert und Selbsttönend": [
    "glasses2",
    ""
  ],
  "2-in-1 Fahrradtasche Set Wasserabweisend - Blau": [
    "bag2",
    "Blau"
  ],
  "2-in-1 Fahrradtasche Set Wasserabweisend - Khaki": [
    "bag2",
    "Khaki"
  ],
  "2-in-1 Fahrradtasche Set Wasserabweisend - Olivgrün": [
    "bag2",
    "Olivgrün"
  ],
  "2-in-1 Fahrradtasche Set Wasserabweisend - Schwarz": [
    "bag2",
    "Schwarz"
  ],
  "2-in-1 Fahrradtasche Set Wasserabweisend - Weiß": [
    "bag2",
    "Weiß"
  ],
  "2-in-1 Kinder Halstuch & Mütze Doppelseitig Schlauchschal Wärmende Halswärmer Multifunktionstuch - Blau": [
    "kids",
    "Blau"
  ],
  "2-in-1 Kinder Halstuch & Mütze Doppelseitig Schlauchschal Wärmende Halswärmer Multifunktionstuch - Braun": [
    "kids",
    "Braun"
  ],
  "2-in-1 Kinder Halstuch & Mütze Doppelseitig Schlauchschal Wärmende Halswärmer Multifunktionstuch - Gelb": [
    "kids",
    "Gelb"
  ],
  "2-in-1 Kinder Halstuch & Mütze Doppelseitig Schlauchschal Wärmende Halswärmer Multifunktionstuch - Rosa": [
    "kids",
    "Rosa"
  ],
  "2-in-1 Lenkertasche Wasserabweisend mit Schultergurt 1,5L": [
    "bar15",
    "1,5L"
  ],
  "2-in-1 Lenkertasche Wasserabweisend mit Schultergurt 1.5L": [
    "bar15",
    "1.5L"
  ],
  "2-in-1 Oberrohrtasche Wasserabweisend mit Schultergurt 0,9L": [
    "top2",
    ""
  ],
  "2-in-1 Rahmentasche Wasserabweisend mit Schultergurt 0.7L": [
    "frame2",
    ""
  ],
  "3 in 1 Wasserdicht Gepäckträgertasche Rucksack Umhängetasche 18L": [
    "rack18",
    ""
  ],
  "3in1 Fahrradtasche für Gepäckträger 11-16L Volumen - Grün": [
    "rack1116",
    "Grün"
  ],
  "3in1 Fahrradtasche für Gepäckträger 11-16L Volumen - Schwarz": [
    "rack1116",
    "Schwarz"
  ],
  "7A Antibakterielle Fahrradsocken 2 Paar - Schwarz / S(35-38)": [
    "socks",
    "Schwarz / S(35-38)"
  ],
  "7A Antibakterielle Fahrradsocken 2 Paar - Weiß / M(39-42)": [
    "socks",
    "Weiß / M(39-42)"
  ],
  "8-in-1 Mini-Fahrrad-Ratsche Multitool": [
    "tool8",
    ""
  ],
  "A8 Fahrradpumpe Elektrisch Luftpumpe 150PSI - Grau(A8)": [
    "pumpA8",
    ""
  ],
  "ACS - 16 Zoll - Faltrad - Grün": [
    "fold",
    "Grün"
  ],
  "ACS - 16 Zoll - Faltrad - Orange": [
    "fold",
    "Orange"
  ],
  "ACS - 16 Zoll - Faltrad - Rosa": [
    "fold",
    "Rosa"
  ],
  "Adaptive Selbsttönende Sportsonnenbrille (UV400) - Blau": [
    "sports",
    "Blau"
  ],
  "Adaptive Selbsttönende Sportsonnenbrille (UV400) - Durchsichtig": [
    "sports",
    "Durchsichtig"
  ],
  "Adaptive Selbsttönende Sportsonnenbrille (UV400) - Rosa": [
    "sports",
    "Rosa"
  ],
  "AERIX Aluminium-Rennrad - Grün / L (Körpergröße 170–175 cm)": [
    "aerix",
    "Grün / L (Körpergröße 170–175 cm)"
  ],
  "AERIX Aluminium-Rennrad - Grün / M (Körpergröße 165–170 cm)": [
    "aerix",
    "Grün / M (Körpergröße 165–170 cm)"
  ],
  "AERIX Aluminium-Rennrad - Grün / S (Körpergröße 160–165 cm)": [
    "aerix",
    "Grün / S (Körpergröße 160–165 cm)"
  ],
  "AERIX Aluminium-Rennrad - Grün / XL (Körpergröße ab 175 cm)": [
    "aerix",
    "Grün / XL (Körpergröße ab 175 cm)"
  ],
  "AERIX Aluminium-Rennrad - Schwarz / L (Körpergröße 170–175 cm)": [
    "aerix",
    "Schwarz / L (Körpergröße 170–175 cm)"
  ],
  "Fahrrad Handyhalterung 360° Drehbar für 4,5-7,2 Zoll - Schwarz": [
    "phone360",
    "Schwarz"
  ],
  "Fahrrad Handyhalterung 360° Drehbar für 4,5-7,2 Zoll - Grau": [
    "phone360",
    "Grau"
  ],
  "Fahrrad Handyhalterung 360° Drehbar für 4,5-7,2 Zoll - Orange": [
    "phone360",
    "Orange"
  ]
})
TITLE_LANGS=("en","fr","es","it","nl","pl","pt","ar","hi")

DETAIL_KEYS=["catalog","breadcrumb","zoom","photo","close","missing","brand","market","stamp","shipping","destination","method","time","availability","stock","unknown","warehouse","terms","partner","selected","affiliate","offer","preview","related","compare","no_second","compare_note","same_gtin","supplier_desc","source_note","original_guide","all_offers","delivery_note","original_maker","estimated"]
DETAIL_TEXT={
  "en": [
    "Product catalogue",
    "Breadcrumb navigation",
    "Enlarge product image",
    "Select product image",
    "Close",
    "Product image unavailable",
    "Brand",
    "Market",
    "Price checked",
    "Price and delivery",
    "Delivery destination",
    "Delivery method",
    "Delivery time",
    "Availability",
    "In stock (retailer data)",
    "Not confirmed",
    "Dispatch country / warehouse",
    "Retailer delivery and return terms",
    "Partner offer",
    "Your selected offer",
    "Order from {shop}. Purchase, payment, delivery and returns are handled directly by the retailer. We may earn a commission on qualifying purchases.",
    "View offer",
    "This is a product preview. A partner purchase link is not currently available.",
    "Other offers in this category and market",
    "Price comparison",
    "No second retailer price with an exact matching product identifier is available in this market; the lowest market price cannot be confirmed.",
    "Compare exact matching product identifiers only. Total prices are comparable only for the same verified destination. Other offers may exist.",
    "Other retailers for the same GTIN and market",
    "Retailer product description",
    "Source: retailer data. Confirm details before buying.",
    "Original buying guide (German)",
    "Browse all retailer offers",
    "Actual delivery costs, delivery time and availability depend on the item and destination. The retailer’s checkout is authoritative.",
    "Original retailer information",
    "Estimated delivery only; confirm availability, shipping and returns with the retailer."
  ],
  "fr": [
    "Catalogue de produits",
    "Fil d’Ariane",
    "Agrandir l’image du produit",
    "Choisir l’image du produit",
    "Fermer",
    "Image du produit indisponible",
    "Marque",
    "Marché",
    "Prix vérifié",
    "Prix et livraison",
    "Destination de livraison",
    "Mode de livraison",
    "Délai de livraison",
    "Disponibilité",
    "En stock (données du marchand)",
    "Non confirmé",
    "Pays d’expédition / entrepôt",
    "Conditions de livraison et de retour du marchand",
    "Offre partenaire",
    "Votre offre sélectionnée",
    "Commandez chez {shop}. L’achat, le paiement, la livraison et les retours sont gérés directement par le marchand. Nous pouvons recevoir une commission sur les achats éligibles.",
    "Voir l’offre",
    "Aperçu du produit. Le lien d’achat partenaire n’est pas actuellement disponible.",
    "Autres offres de cette catégorie sur le même marché",
    "Comparaison des prix",
    "Aucun deuxième prix d’un marchand avec une référence exactement correspondante n’est disponible sur ce marché ; le prix le plus bas ne peut pas être confirmé.",
    "Comparez uniquement des références produit identiques. Les prix totaux ne sont comparables que pour la même destination confirmée. D’autres offres peuvent exister.",
    "Autres marchands pour le même GTIN et marché",
    "Description du produit par le marchand",
    "Source : données du marchand. Vérifiez les informations avant l’achat.",
    "Guide d’achat original (allemand)",
    "Parcourir toutes les offres",
    "Les frais, délais et disponibilités réels dépendent du produit et de la destination. Les conditions de commande du marchand font foi.",
    "Informations originales du marchand",
    "Livraison estimée uniquement ; confirmez la disponibilité, l’envoi et les retours auprès du marchand."
  ],
  "es": [
    "Catálogo de productos",
    "Ruta de navegación",
    "Ampliar imagen del producto",
    "Seleccionar imagen del producto",
    "Cerrar",
    "Imagen del producto no disponible",
    "Marca",
    "Mercado",
    "Precio comprobado",
    "Precio y envío",
    "Destino de entrega",
    "Método de envío",
    "Plazo de entrega",
    "Disponibilidad",
    "En stock (datos del comercio)",
    "Sin confirmar",
    "País de expedición / almacén",
    "Condiciones de envío y devolución del comercio",
    "Oferta de socio",
    "Tu oferta seleccionada",
    "Compra en {shop}. La compra, el pago, el envío y las devoluciones se gestionan directamente con el comercio. Podemos recibir una comisión por compras que cumplan los requisitos.",
    "Ir a la oferta",
    "Vista previa del producto. De momento no hay un enlace de compra de socio disponible.",
    "Más ofertas de esta categoría en el mismo mercado",
    "Comparación de precios",
    "No hay un segundo precio de comercio con un identificador de producto exactamente coincidente en este mercado; no se puede confirmar el precio más bajo.",
    "Compara solo identificadores de producto idénticos. Los totales solo son comparables para el mismo destino confirmado. Pueden existir otras ofertas.",
    "Otros comercios para el mismo GTIN y mercado",
    "Descripción del producto según el comercio",
    "Fuente: datos del comercio. Confirma la información antes de comprar.",
    "Guía de compra original (alemán)",
    "Ver todas las ofertas",
    "Los costes de envío, plazos y disponibilidad reales dependen del artículo y del destino. Las condiciones del comercio al finalizar el pedido prevalecen.",
    "Información original del comercio",
    "Envío estimado; confirma disponibilidad, entrega y devoluciones con el comercio."
  ],
  "it": [
    "Catalogo prodotti",
    "Percorso di navigazione",
    "Ingrandisci immagine del prodotto",
    "Seleziona immagine del prodotto",
    "Chiudi",
    "Immagine del prodotto non disponibile",
    "Marca",
    "Mercato",
    "Prezzo verificato",
    "Prezzo e spedizione",
    "Destinazione di consegna",
    "Metodo di spedizione",
    "Tempi di consegna",
    "Disponibilità",
    "Disponibile (dati del negozio)",
    "Non confermato",
    "Paese di spedizione / magazzino",
    "Condizioni di spedizione e reso del negozio",
    "Offerta partner",
    "La tua offerta selezionata",
    "Acquista presso {shop}. Acquisto, pagamento, spedizione e resi sono gestiti direttamente dal negozio. Possiamo ricevere una commissione sugli acquisti idonei.",
    "Vai all’offerta",
    "Anteprima del prodotto. Il link d’acquisto partner non è attualmente disponibile.",
    "Altre offerte della stessa categoria e mercato",
    "Confronto prezzi",
    "Non è disponibile un secondo prezzo con identificativo prodotto esattamente corrispondente in questo mercato; il prezzo più basso non può essere confermato.",
    "Confronta solo identificativi prodotto identici. I totali sono comparabili solo per la stessa destinazione verificata. Possono esistere altre offerte.",
    "Altri negozi per lo stesso GTIN e mercato",
    "Descrizione del prodotto del negozio",
    "Fonte: dati del negozio. Verifica le informazioni prima dell’acquisto.",
    "Guida all’acquisto originale (tedesco)",
    "Sfoglia tutte le offerte",
    "Costi, tempi di spedizione e disponibilità effettivi dipendono dall’articolo e dalla destinazione. Fanno fede le condizioni di acquisto del negozio.",
    "Informazioni originali del negozio",
    "Spedizione stimata; conferma disponibilità, consegna e resi con il negozio."
  ],
  "nl": [
    "Productcatalogus",
    "Broodkruimelnavigatie",
    "Productafbeelding vergroten",
    "Productafbeelding kiezen",
    "Sluiten",
    "Productafbeelding niet beschikbaar",
    "Merk",
    "Markt",
    "Prijs gecontroleerd",
    "Prijs en verzending",
    "Bezorgbestemming",
    "Verzendmethode",
    "Levertijd",
    "Beschikbaarheid",
    "Op voorraad (winkelgegevens)",
    "Niet bevestigd",
    "Verzendland / magazijn",
    "Verzend- en retourvoorwaarden van de winkel",
    "Partneraanbieding",
    "Je geselecteerde aanbieding",
    "Bestel bij {shop}. Aankoop, betaling, verzending en retouren verlopen rechtstreeks via de winkel. We kunnen commissie ontvangen op in aanmerking komende aankopen.",
    "Naar aanbieding",
    "Productvoorbeeld. Er is momenteel geen partnerkooplink beschikbaar.",
    "Andere aanbiedingen in dezelfde categorie en markt",
    "Prijsvergelijking",
    "Geen tweede winkelprijs met exact overeenkomende productidentificatie beschikbaar in deze markt; de laagste marktprijs kan niet worden bevestigd.",
    "Vergelijk alleen identieke productidentificaties. Totaalprijzen zijn alleen vergelijkbaar bij dezelfde bevestigde bestemming. Andere aanbiedingen kunnen bestaan.",
    "Andere winkels voor dezelfde GTIN en markt",
    "Productbeschrijving van de winkel",
    "Bron: winkelgegevens. Controleer de informatie vóór aankoop.",
    "Originele koopgids (Duits)",
    "Alle winkelaanbiedingen bekijken",
    "Werkelijke verzendkosten, levertijd en beschikbaarheid hangen af van artikel en bestemming. De bestelvoorwaarden van de winkel zijn bepalend.",
    "Originele winkelinformatie",
    "Geschatte verzending; bevestig beschikbaarheid, bezorging en retouren bij de winkel."
  ],
  "pl": [
    "Katalog produktów",
    "Ścieżka nawigacji",
    "Powiększ zdjęcie produktu",
    "Wybierz zdjęcie produktu",
    "Zamknij",
    "Zdjęcie produktu niedostępne",
    "Marka",
    "Rynek",
    "Cena sprawdzona",
    "Cena i dostawa",
    "Kraj dostawy",
    "Metoda dostawy",
    "Czas dostawy",
    "Dostępność",
    "W magazynie (dane sprzedawcy)",
    "Niepotwierdzone",
    "Kraj wysyłki / magazyn",
    "Warunki dostawy i zwrotów sprzedawcy",
    "Oferta partnerska",
    "Wybrana oferta",
    "Zamów w {shop}. Zakup, płatność, wysyłkę i zwroty obsługuje bezpośrednio sprzedawca. Możemy otrzymać prowizję za kwalifikujące się zakupy.",
    "Przejdź do oferty",
    "Podgląd produktu. Link partnerski do zakupu jest obecnie niedostępny.",
    "Inne oferty tej kategorii na tym samym rynku",
    "Porównanie cen",
    "Na tym rynku nie ma drugiej ceny sprzedawcy z dokładnie zgodnym identyfikatorem produktu; najniższej ceny nie można potwierdzić.",
    "Porównuj tylko identyczne identyfikatory. Suma kosztów jest porównywalna tylko dla tego samego potwierdzonego miejsca dostawy. Mogą istnieć inne oferty.",
    "Inni sprzedawcy tego samego GTIN i rynku",
    "Opis produktu sprzedawcy",
    "Źródło: dane sprzedawcy. Sprawdź informacje przed zakupem.",
    "Oryginalny poradnik zakupowy (niemiecki)",
    "Przeglądaj wszystkie oferty",
    "Rzeczywiste koszty, terminy i dostępność zależą od produktu i miejsca dostawy. Decydują warunki zamówienia u sprzedawcy.",
    "Oryginalne informacje sprzedawcy",
    "Szacowana dostawa; potwierdź dostępność, wysyłkę i zwroty u sprzedawcy."
  ],
  "pt": [
    "Catálogo de produtos",
    "Navegação por etapas",
    "Ampliar imagem do produto",
    "Selecionar imagem do produto",
    "Fechar",
    "Imagem do produto indisponível",
    "Marca",
    "Mercado",
    "Preço verificado",
    "Preço e envio",
    "Destino de entrega",
    "Método de envio",
    "Prazo de entrega",
    "Disponibilidade",
    "Em stock (dados do comerciante)",
    "Não confirmado",
    "País de expedição / armazém",
    "Condições de envio e devolução do comerciante",
    "Oferta de parceiro",
    "A sua oferta selecionada",
    "Compre em {shop}. A compra, o pagamento, o envio e as devoluções são tratados diretamente pelo comerciante. Podemos receber uma comissão em compras elegíveis.",
    "Ver oferta",
    "Pré-visualização do produto. O link de compra do parceiro não está disponível neste momento.",
    "Outras ofertas desta categoria no mesmo mercado",
    "Comparação de preços",
    "Não há um segundo preço de comerciante com identificador de produto exatamente coincidente neste mercado; não é possível confirmar o preço mais baixo.",
    "Compare apenas identificadores idênticos. Os totais só são comparáveis para o mesmo destino confirmado. Podem existir outras ofertas.",
    "Outros comerciantes para o mesmo GTIN e mercado",
    "Descrição do produto do comerciante",
    "Fonte: dados do comerciante. Confirme a informação antes da compra.",
    "Guia de compra original (alemão)",
    "Ver todas as ofertas",
    "Os custos e prazos de envio e a disponibilidade efetivos dependem do artigo e do destino. As condições da encomenda no comerciante prevalecem.",
    "Informações originais do comerciante",
    "Envio estimado; confirme disponibilidade, entrega e devoluções junto do comerciante."
  ],
  "ar": [
    "كتالوج المنتجات",
    "مسار التنقل",
    "تكبير صورة المنتج",
    "اختيار صورة المنتج",
    "إغلاق",
    "صورة المنتج غير متاحة",
    "العلامة التجارية",
    "السوق",
    "تاريخ التحقق من السعر",
    "السعر والشحن",
    "وجهة التوصيل",
    "طريقة الشحن",
    "مدة التوصيل",
    "التوفر",
    "متوفر (حسب بيانات المتجر)",
    "غير مؤكد",
    "بلد الشحن / المخزن",
    "شروط الشحن والإرجاع لدى المتجر",
    "عرض شريك",
    "عرضك المختار",
    "اطلب من {shop}. يتولى المتجر مباشرة الشراء والدفع والشحن والإرجاع. قد نحصل على عمولة عند عمليات الشراء المؤهلة.",
    "انتقل إلى العرض",
    "معاينة المنتج. رابط الشراء لدى الشريك غير متاح حالياً.",
    "عروض أخرى في هذه الفئة والسوق",
    "مقارنة الأسعار",
    "لا يوجد سعر ثانٍ من متجر بمعرّف مطابق تماماً في هذا السوق؛ لا يمكن تأكيد أقل سعر.",
    "قارن معرّفات المنتجات المتطابقة فقط. يمكن مقارنة الإجماليات عند تطابق وجهة التوصيل المؤكدة. قد توجد عروض أخرى.",
    "متاجر أخرى لنفس GTIN والسوق",
    "وصف المنتج حسب المتجر",
    "المصدر: بيانات المتجر. تحقق من المعلومات قبل الشراء.",
    "دليل الشراء الأصلي (بالألمانية)",
    "تصفح جميع عروض المتاجر",
    "تعتمد تكاليف الشحن والمدة والتوفر الفعلية على المنتج والوجهة. شروط الطلب لدى المتجر هي المرجع.",
    "معلومات المتجر الأصلية",
    "الشحن تقديري فقط؛ تحقق مع المتجر من التوفر والتوصيل والإرجاع."
  ],
  "hi": [
    "उत्पाद कैटलॉग",
    "नेविगेशन पथ",
    "उत्पाद की तस्वीर बड़ी करें",
    "उत्पाद की तस्वीर चुनें",
    "बंद करें",
    "उत्पाद की तस्वीर उपलब्ध नहीं",
    "ब्रांड",
    "बाज़ार",
    "कीमत जाँच की तारीख",
    "कीमत और डिलीवरी",
    "डिलीवरी गंतव्य",
    "डिलीवरी का तरीका",
    "डिलीवरी का समय",
    "उपलब्धता",
    "स्टॉक में (विक्रेता डेटा)",
    "अपुष्ट",
    "प्रेषण देश / गोदाम",
    "विक्रेता की डिलीवरी और वापसी शर्तें",
    "पार्टनर ऑफ़र",
    "आपका चुना हुआ ऑफ़र",
    "{shop} से खरीदें। खरीद, भुगतान, डिलीवरी और वापसी सीधे विक्रेता संभालता है। योग्य खरीद पर हमें कमीशन मिल सकता है।",
    "ऑफ़र देखें",
    "उत्पाद पूर्वावलोकन। पार्टनर खरीद लिंक अभी उपलब्ध नहीं है।",
    "इसी श्रेणी और बाज़ार के अन्य ऑफ़र",
    "कीमत तुलना",
    "इस बाज़ार में समान उत्पाद पहचान वाले दूसरे विक्रेता की कीमत उपलब्ध नहीं है; न्यूनतम कीमत की पुष्टि नहीं की जा सकती।",
    "केवल समान उत्पाद पहचान की तुलना करें। कुल कीमत की तुलना केवल उसी पुष्टि किए गए गंतव्य के लिए करें। अन्य ऑफ़र हो सकते हैं।",
    "समान GTIN और बाज़ार वाले अन्य विक्रेता",
    "विक्रेता का उत्पाद विवरण",
    "स्रोत: विक्रेता डेटा। खरीद से पहले जानकारी जाँचें।",
    "मूल खरीद गाइड (जर्मन)",
    "सभी विक्रेता ऑफ़र देखें",
    "वास्तविक डिलीवरी लागत, समय और उपलब्धता वस्तु और गंतव्य पर निर्भर हैं। विक्रेता की चेकआउट शर्तें निर्णायक हैं।",
    "विक्रेता की मूल जानकारी",
    "अनुमानित डिलीवरी; विक्रेता से उपलब्धता, शिपिंग और वापसी की पुष्टि करें।"
  ]
}
DETAIL_I18N={k:dict(zip(DETAIL_KEYS,v,strict=True)) for k,v in DETAIL_TEXT.items()}
DETAIL_AS160_GUIDE={
  "en": [
    "AS-160 handlebar bag: does the mounting fit your bicycle?",
    "At 1.3 litres, it offers more room than a small top-tube bag without the volume of a large touring bag. Its handlebar opening is practical for small everyday items and snacks; a frame bag is a better option if cockpit space is limited.",
    "The manufacturer specifies 159 g, a magnetic lid, a shoulder strap and 14 attachment points. Check that brake levers, cables, lights and steering motion remain unobstructed. Water protection has not been independently tested."
  ],
  "fr": [
    "Sacoche de guidon AS-160 : la fixation convient-elle à votre vélo ?",
    "Avec 1,3 litre, elle offre plus de place qu’une petite sacoche de tube supérieur, sans le volume d’une grande sacoche de randonnée. Son ouverture au guidon est pratique pour les petits objets du quotidien et les en-cas ; si le poste de pilotage manque de place, une sacoche de cadre est préférable.",
    "Le fabricant indique 159 g, un couvercle magnétique, une bandoulière et 14 points de fixation. Vérifiez que les leviers de frein, câbles, éclairages et mouvements du guidon restent libres. L’étanchéité n’a pas été testée indépendamment."
  ],
  "es": [
    "Bolsa de manillar AS-160: ¿se adapta la fijación a tu bicicleta?",
    "Con 1,3 litros, ofrece más espacio que una bolsa pequeña de tubo superior sin el volumen de una bolsa grande de cicloturismo. Su abertura en el manillar es práctica para objetos cotidianos pequeños y tentempiés; si tienes poco espacio en el puesto de conducción, una bolsa de cuadro puede ser mejor.",
    "El fabricante indica 159 g, una tapa magnética, una correa de hombro y 14 puntos de fijación. Comprueba que las manetas de freno, los cables, las luces y el giro del manillar queden libres. La resistencia al agua no se ha comprobado de forma independiente."
  ],
  "it": [
    "Borsa da manubrio AS-160: il fissaggio è adatto alla tua bici?",
    "Con 1,3 litri offre più spazio di una piccola borsa da tubo superiore, senza il volume di una grande borsa da viaggio. L’apertura sul manubrio è comoda per piccoli oggetti e snack; se lo spazio sul cockpit è limitato, una borsa da telaio è più adatta.",
    "Il produttore indica 159 g, coperchio magnetico, tracolla e 14 punti di fissaggio. Verifica che leve dei freni, cavi, luci e movimento dello sterzo rimangano liberi. La protezione dall’acqua non è stata verificata in modo indipendente."
  ],
  "nl": [
    "AS-160 stuurtas: past de bevestiging op je fiets?",
    "Met 1,3 liter biedt de tas meer ruimte dan een kleine bovenbuistas, zonder het volume van een grote tourtas. De opening aan het stuur is handig voor kleine dagelijkse spullen en snacks; bij weinig cockpitruimte is een frametas geschikter.",
    "De fabrikant vermeldt 159 g, een magnetisch deksel, schouderriem en 14 bevestigingspunten. Controleer dat remhendels, kabels, lampen en stuurbeweging vrij blijven. Waterbescherming is niet onafhankelijk getest."
  ],
  "pl": [
    "Torba na kierownicę AS-160: czy mocowanie pasuje do roweru?",
    "Pojemność 1,3 l zapewnia więcej miejsca niż mała torba na górną rurę, bez objętości dużej torby turystycznej. Otwór przy kierownicy ułatwia dostęp do drobnych przedmiotów i przekąsek; przy małej przestrzeni na kokpicie lepsza może być torba na ramę.",
    "Producent podaje 159 g, magnetyczną klapę, pasek na ramię i 14 punktów mocowania. Sprawdź, czy klamki hamulcowe, przewody, oświetlenie i ruch kierownicy pozostają swobodne. Ochrony przed wodą nie zbadano niezależnie."
  ],
  "pt": [
    "Bolsa de guiador AS-160: a fixação é adequada à bicicleta?",
    "Com 1,3 litros, tem mais espaço do que uma pequena bolsa de tubo superior, sem o volume de uma grande bolsa de viagem. A abertura no guiador é prática para pequenos objetos e snacks; com pouco espaço no guiador, uma bolsa de quadro pode ser mais adequada.",
    "O fabricante indica 159 g, tampa magnética, uma alça e 14 pontos de fixação. Confirme que manetes de travão, cabos, luzes e movimento do guiador ficam livres. A proteção contra água não foi testada de forma independente."
  ],
  "ar": [
    "حقيبة المقود AS-160: هل يناسب تثبيتها دراجتك؟",
    "تتيح سعة 1.3 لتر مساحة أكبر من حقيبة الأنبوب العلوي الصغيرة، دون حجم حقيبة التجوال الكبيرة. فتحة المقود ملائمة للأغراض اليومية الصغيرة والوجبات الخفيفة؛ وإذا كانت مساحة المقود ضيقة فقد تكون حقيبة الإطار أنسب.",
    "يذكر المصنع وزن 159 غراماً وغطاءً مغناطيسياً وحزام كتف و14 نقطة تثبيت. تحقق من حرية حركة المكابح والأسلاك والإضاءة والمقود. لم تُختبر مقاومة الماء بصورة مستقلة."
  ],
  "hi": [
    "AS-160 हैंडलबार बैग: क्या इसका माउंट आपकी साइकिल पर फिट होगा?",
    "1.3 लीटर में छोटे टॉप ट्यूब बैग से अधिक जगह है, बिना बड़े टूरिंग बैग के आकार के। हैंडलबार पर खुलने वाला बैग छोटी रोज़मर्रा की वस्तुओं और स्नैक्स के लिए सुविधाजनक है; कॉकपिट में कम जगह हो तो फ्रेम बैग बेहतर हो सकता है।",
    "निर्माता 159 ग्राम वजन, चुंबकीय ढक्कन, कंधे का पट्टा और 14 अटैचमेंट पॉइंट बताता है। जाँचें कि ब्रेक लीवर, केबल, लाइट और हैंडलबार की गति बाधित न हो। पानी से सुरक्षा का स्वतंत्र परीक्षण नहीं किया गया है।"
  ]
}

# Exact ROCKBROS black variant 25210030001; manufacturer product data verified 2026-12-25.
DETAIL_PHONE_GUIDE={
  "de": {
    "heading": "Passt die ROCKBROS Handyhalterung zu deinem Fahrrad?",
    "intro": "Diese schwarze Lenkerhalterung (Art.-Nr. 25210030001) richtet sich an Radfahrer, die ihr Smartphone für die Orientierung am Rad befestigen möchten.",
    "points": [
      "Miss dein Smartphone samt Hülle: Der Händler nennt 4,5–7,2 Zoll Bildschirmdiagonale und maximal 19 × 9 cm Außenmaß. Prüfe zusätzlich die Dicke der Hülle und freien Zugang zu den Tasten.",
      "Der Hersteller beschreibt vier gepolsterte Eckhalter, Kunststoff aus ABS und PC sowie einen drehbaren Kugelkopf mit 360° Drehung und Neigung bis ±30°. Das hilft bei der Wahl von Hoch- oder Querformat.",
      "Miss vor dem Kauf den Montagebereich am Lenker. Der genaue Klemmdurchmesser dieses Modells ist nicht eindeutig belegt. Prüfe die Montageanleitung und den festen Sitz im Stand; bediene das Telefon nicht während der Fahrt.",
      "Vergleiche für deine Lieferadresse den Gesamtpreis einschließlich Versand, die richtige schwarze Variante und die Rückgabebedingungen. Maßgeblich sind die aktuellen Angaben des Händlers."
    ],
    "note": "Herstellerangaben: ROCKBROS, Stand 25.12.2026. Eigene redaktionelle Kaufhilfe, kein Produkttest."
  },
  "en": {
    "heading": "Will this ROCKBROS phone mount fit your bike?",
    "intro": "The black handlebar mount, reference 25210030001, is intended for riders who want to mount a phone for route guidance.",
    "points": [
      "Measure your phone with its case. The retailer lists 4.5–7.2-inch screens and a maximum outer size of 19 × 9 cm. Check case thickness and button clearance separately.",
      "The maker describes four padded corner grips, ABS/PC plastic and a ball head that rotates 360° and tilts up to ±30°. This lets you choose portrait or landscape orientation.",
      "Measure the mounting area on your handlebar before buying. The exact clamp diameter of this model has not been established. Follow the installation instructions, test the fit while stationary and avoid operating the phone while riding.",
      "Compare the complete delivered price for your address, confirm the black variant and read the returns terms. The retailer’s current conditions apply."
    ],
    "note": "Manufacturer information: ROCKBROS, checked 25 Dec 2026. Original editorial buying advice, not a product test."
  },
  "fr": {
    "heading": "Ce support ROCKBROS convient-il à votre vélo ?",
    "intro": "Le support de guidon noir, référence 25210030001, est destiné aux cyclistes souhaitant fixer leur téléphone pour suivre un itinéraire.",
    "points": [
      "Mesurez votre téléphone avec sa coque. Le vendeur indique un écran de 4,5 à 7,2 pouces et des dimensions extérieures maximales de 19 × 9 cm. Vérifiez aussi l’épaisseur et l’accès aux boutons.",
      "Le fabricant décrit quatre coins rembourrés, un corps en plastique ABS/PC et une rotule pivotant à 360° avec une inclinaison jusqu’à ±30°. Vous pouvez choisir le format portrait ou paysage.",
      "Mesurez la zone de montage sur le guidon. Le diamètre précis du collier de ce modèle n’est pas établi. Suivez la notice, vérifiez la fixation à l’arrêt et ne manipulez pas le téléphone en roulant.",
      "Comparez le prix livré à votre adresse, vérifiez la variante noire et lisez les conditions de retour. Les conditions actuelles du vendeur s’appliquent."
    ],
    "note": "Informations du fabricant : ROCKBROS, vérifiées le 25/12/2026. Conseils rédactionnels originaux, sans essai du produit."
  },
  "es": {
    "heading": "¿Es compatible este soporte ROCKBROS con tu bicicleta?",
    "intro": "El soporte negro para manillar, referencia 25210030001, está pensado para ciclistas que quieren colocar el móvil para consultar una ruta.",
    "points": [
      "Mide el teléfono con la funda. El vendedor indica pantallas de 4,5 a 7,2 pulgadas y dimensiones exteriores máximas de 19 × 9 cm. Comprueba por separado el grosor y el acceso a los botones.",
      "El fabricante describe cuatro apoyos acolchados en las esquinas, plástico ABS/PC y una rótula con giro de 360° e inclinación de hasta ±30°. Puedes elegir orientación vertical u horizontal.",
      "Mide la zona de montaje del manillar. No se ha establecido el diámetro exacto de la abrazadera de este modelo. Sigue las instrucciones, comprueba la sujeción con la bicicleta parada y no manipules el teléfono mientras circulas.",
      "Compara el precio total con envío a tu dirección, confirma la variante negra y revisa las condiciones de devolución. Se aplican las condiciones actuales del vendedor."
    ],
    "note": "Información del fabricante: ROCKBROS, verificada el 25/12/2026. Orientación editorial propia, no una prueba del producto."
  },
  "it": {
    "heading": "Questo supporto ROCKBROS è adatto alla tua bicicletta?",
    "intro": "Il supporto nero da manubrio, codice 25210030001, è pensato per chi vuole fissare lo smartphone alla bici per seguire il percorso.",
    "points": [
      "Misura il telefono con la custodia: il venditore indica schermi da 4,5 a 7,2 pollici e dimensioni esterne massime di 19 × 9 cm. Controlla anche lo spessore e l’accesso ai pulsanti.",
      "Il produttore descrive quattro angoli imbottiti, plastica ABS/PC e uno snodo sferico con rotazione di 360° e inclinazione fino a ±30°. Puoi scegliere l’orientamento verticale o orizzontale.",
      "Misura la zona di montaggio del manubrio. Il diametro esatto del morsetto di questo modello non è stato accertato. Segui le istruzioni, verifica il fissaggio da fermo e non utilizzare il telefono durante la marcia.",
      "Confronta il prezzo totale per il tuo indirizzo, verifica la variante nera e le condizioni di reso. Fanno fede le condizioni attuali del venditore."
    ],
    "note": "Informazioni del produttore: ROCKBROS, verificate il 25/12/2026. Guida editoriale originale, non una prova del prodotto."
  },
  "nl": {
    "heading": "Past deze ROCKBROS-telefoonhouder op je fiets?",
    "intro": "De zwarte stuurhouder met artikelnummer 25210030001 is bedoeld voor fietsers die hun telefoon willen monteren voor routebegeleiding.",
    "points": [
      "Meet je telefoon inclusief hoesje. De verkoper noemt een schermdiagonaal van 4,5–7,2 inch en een maximale buitenmaat van 19 × 9 cm. Controleer ook de dikte en de bereikbaarheid van de knoppen.",
      "De fabrikant beschrijft vier gevoerde hoekgrepen, ABS/PC-kunststof en een kogelgewricht met 360° draaiing en een kanteling tot ±30°. Zo kun je staande of liggende weergave kiezen.",
      "Meet vooraf de montageplek op het stuur. De exacte klemdiameter van dit model is niet vastgesteld. Volg de montagehandleiding, controleer de bevestiging stilstaand en bedien je telefoon niet tijdens het fietsen.",
      "Vergelijk de totaalprijs inclusief verzending naar je adres, controleer de zwarte variant en lees de retourvoorwaarden. De actuele voorwaarden van de verkoper gelden."
    ],
    "note": "Fabrikantinformatie: ROCKBROS, gecontroleerd op 25-12-2026. Eigen redactioneel koopadvies, geen producttest."
  },
  "pl": {
    "heading": "Czy uchwyt ROCKBROS pasuje do Twojego roweru?",
    "intro": "Czarny uchwyt na kierownicę o numerze 25210030001 jest przeznaczony dla rowerzystów, którzy chcą zamocować telefon do nawigacji.",
    "points": [
      "Zmierz telefon z etui. Sprzedawca podaje ekran 4,5–7,2 cala i maksymalne wymiary zewnętrzne 19 × 9 cm. Sprawdź też grubość etui oraz dostęp do przycisków.",
      "Producent opisuje cztery wyściełane uchwyty narożne, tworzywo ABS/PC i przegub kulowy z obrotem 360° oraz nachyleniem do ±30°. Pozwala to wybrać ustawienie pionowe lub poziome.",
      "Zmierz miejsce montażu na kierownicy. Dokładna średnica obejmy tego modelu nie została potwierdzona. Postępuj zgodnie z instrukcją montażu, sprawdź mocowanie na postoju i nie obsługuj telefonu podczas jazdy.",
      "Porównaj pełną cenę z dostawą na swój adres, potwierdź czarny wariant i zapoznaj się z zasadami zwrotu. Obowiązują aktualne warunki sprzedawcy."
    ],
    "note": "Dane producenta: ROCKBROS, sprawdzone 25.12.2026. Własna porada redakcyjna, nie test produktu."
  },
  "pt": {
    "heading": "Este suporte ROCKBROS é adequado à tua bicicleta?",
    "intro": "O suporte preto para guiador, referência 25210030001, destina-se a ciclistas que querem fixar o telemóvel para seguir o percurso.",
    "points": [
      "Mede o telemóvel com a capa. O vendedor indica ecrãs de 4,5 a 7,2 polegadas e dimensões exteriores máximas de 19 × 9 cm. Verifica também a espessura e o acesso aos botões.",
      "O fabricante descreve quatro apoios acolchoados nos cantos, plástico ABS/PC e uma articulação esférica com rotação de 360° e inclinação até ±30°. Podes escolher a orientação vertical ou horizontal.",
      "Mede a zona de montagem no guiador. O diâmetro exato da abraçadeira deste modelo não foi confirmado. Segue as instruções, verifica a fixação com a bicicleta parada e não manipules o telemóvel em andamento.",
      "Compara o preço total com entrega na tua morada, confirma a variante preta e consulta as condições de devolução. Aplicam-se as condições atuais do vendedor."
    ],
    "note": "Informação do fabricante: ROCKBROS, verificada em 25/12/2026. Orientação editorial própria, não é um teste do produto."
  },
  "ar": {
    "heading": "هل يناسب حامل الهاتف ROCKBROS دراجتك؟",
    "intro": "الحامل الأسود للمقود، مرجع 25210030001، مخصص لمن يرغب في تثبيت الهاتف على الدراجة للاستعانة بالملاحة.",
    "points": [
      "قِس الهاتف مع غلافه. يذكر التاجر أن الحامل يناسب شاشات من 4.5 إلى 7.2 بوصة، بأبعاد خارجية لا تتجاوز 19 × 9 سم. تحقق أيضاً من سماكة الغلاف وسهولة الوصول إلى الأزرار.",
      "تصف الشركة المصنّعة أربع نقاط تثبيت مبطنة عند الزوايا، ومادة بلاستيكية ABS/PC، ومفصلاً كروياً يدور 360 درجة ويميل حتى ±30 درجة. يمكنك اختيار الوضع العمودي أو الأفقي.",
      "قِس موضع التركيب على المقود قبل الشراء. لم يتأكد القطر الدقيق لمشبك هذا الطراز. اتبع تعليمات التركيب وتحقق من ثباته والدراجة متوقفة، ولا تستخدم الهاتف أثناء القيادة.",
      "قارن السعر الإجمالي مع الشحن إلى عنوانك، وتأكد من اختيار اللون الأسود وشروط الإرجاع. تُطبق الشروط الحالية للتاجر."
    ],
    "note": "معلومات الشركة المصنّعة ROCKBROS، تحقّقنا منها في 25/12/2026. إرشادات تحريرية أصلية وليست اختباراً للمنتج."
  },
  "hi": {
    "heading": "क्या यह ROCKBROS फ़ोन होल्डर आपकी साइकिल के लिए उपयुक्त है?",
    "intro": "काला हैंडलबार होल्डर, संदर्भ 25210030001, उन साइकिल चालकों के लिए है जो मार्ग देखने के लिए फ़ोन लगाना चाहते हैं।",
    "points": [
      "कवर सहित फ़ोन को मापें। विक्रेता के अनुसार स्क्रीन 4.5–7.2 इंच और अधिकतम बाहरी आकार 19 × 9 सेमी है। कवर की मोटाई और बटनों तक पहुँच भी अलग से जाँचें।",
      "निर्माता चार गद्देदार कोने, ABS/PC प्लास्टिक और 360° घूमने व ±30° तक झुकने वाले बॉल हेड का वर्णन करता है। इससे फ़ोन को खड़ा या आड़ा रखा जा सकता है।",
      "खरीदने से पहले हैंडलबार पर लगाने की जगह मापें। इस मॉडल के क्लैंप का सटीक व्यास पुष्टि नहीं हुआ है। निर्देशों का पालन करें, रुकी हुई साइकिल पर पकड़ जाँचें और चलते समय फ़ोन न चलाएँ।",
      "अपने पते तक डिलीवरी सहित कुल कीमत की तुलना करें, काला विकल्प और वापसी की शर्तें जाँचें। विक्रेता की वर्तमान शर्तें लागू होंगी।"
    ],
    "note": "निर्माता ROCKBROS की जानकारी, 25/12/2026 को जाँची गई। मूल संपादकीय खरीद मार्गदर्शन; उत्पाद का परीक्षण नहीं।"
  }
}

# Independently worded factual display labels for exact observed source titles.
# The original merchant title remains unchanged in data, product detail and provenance.
# Do not match variants by substrings; new/unreviewed titles use the existing fallback.
CARD_LABEL_LANGS=("de","en","fr","es","it","nl","pl","pt","ar","hi")
CARD_LABEL_FAMILIES={
"stationery":("ROCKBROS Haftnotizblock","ROCKBROS sticky-note pad","Bloc de notes adhésives ROCKBROS","Bloc de notas adhesivas ROCKBROS","Blocchetto di note adesive ROCKBROS","ROCKBROS plaknotitieblok","Bloczek karteczek samoprzylepnych ROCKBROS","Bloco de notas autocolantes ROCKBROS","دفتر ملاحظات لاصقة ROCKBROS","ROCKBROS चिपकने वाले नोट्स का पैड"),
"cycling-optical":("ROCKBROS Korrekturlinsen-Einsatz für Fahrradbrillen – {v}","ROCKBROS corrective-lens insert for cycling glasses – {v}","Insert ROCKBROS pour verres correcteurs de lunettes de cyclisme – {v}","Inserto ROCKBROS para lentes correctoras de gafas de ciclismo – {v}","Inserto ROCKBROS per lenti correttive di occhiali da ciclismo – {v}","ROCKBROS inzetmontuur voor correctieglazen in fietsbrillen – {v}","Wkładka ROCKBROS na szkła korekcyjne do okularów rowerowych – {v}","Encaixe ROCKBROS para lentes corretivas de óculos de ciclismo – {v}","إطار داخلي ROCKBROS للعدسات التصحيحية في نظارات الدراجات – {v}","ROCKBROS साइकिलिंग चश्मे में सुधारात्मक लेंस का इंसर्ट – {v}"),
"ski-socks":("Qunature Kinder-Thermoskisocken, 1 Paar, 33–36 – {v}","Qunature children’s thermal ski socks, 1 pair, 33–36 – {v}","Chaussettes de ski thermiques enfant Qunature, 1 paire, 33–36 – {v}","Calcetines térmicos de esquí infantiles Qunature, 1 par, 33–36 – {v}","Calze termiche da sci per bambini Qunature, 1 paio, 33–36 – {v}","Qunature thermische kinderskisokken, 1 paar, 33–36 – {v}","Dziecięce skarpety termiczne narciarskie Qunature, 1 para, 33–36 – {v}","Meias térmicas de esqui infantis Qunature, 1 par, 33–36 – {v}","جوارب تزلج حرارية للأطفال Qunature، زوج واحد، 33–36 – {v}","Qunature बच्चों के थर्मल स्की मोज़े, 1 जोड़ी, 33–36 – {v}"),
"helmet-liner":("Silikon-Helmpolster – {v}","Silicone helmet liner – {v}","Doublure de casque en silicone – {v}","Forro de silicona para casco – {v}","Imbottitura in silicone per casco – {v}","Siliconen helmpad – {v}","Wkładka silikonowa do kasku – {v}","Forro de silicone para capacete – {v}","بطانة خوذة من السيليكون – {v}","सिलिकॉन हेलमेट लाइनर – {v}"),
"half-mask":("ROCKBROS atmungsaktive Halbsturmhaube für Ski & Rad, unisex – Grau","ROCKBROS breathable half balaclava for skiing & cycling, unisex – Grey","Demi-cagoule respirante ROCKBROS pour ski et vélo, unisexe – Gris","Pasamontañas medio transpirable ROCKBROS para esquí y ciclismo, unisex – Gris","Mezzo passamontagna traspirante ROCKBROS per sci e bici, unisex – Grigio","ROCKBROS ademende halve bivakmuts voor skiën en fietsen, uniseks – Grijs","Oddychająca półkominiarka ROCKBROS na narty i rower, unisex – Szary","Balaclava meia respirável ROCKBROS para esqui e ciclismo, unissexo – Cinzento","قناع نصف رأس ROCKBROS قابل للتهوية للتزلج وركوب الدراجات، للجنسين – رمادي","ROCKBROS स्कीइंग और साइकिलिंग के लिए सांस लेने योग्य आधा बालाक्लावा, यूनिसेक्स – धूसर"),
"mtb-grips":("MTB-Silikonlenkergriffe mit Barends – Blau","MTB silicone handlebar grips with bar ends – Blue","Poignées de guidon VTT en silicone avec embouts – Bleu","Puños de manillar MTB de silicona con extensiones – Azul","Manopole MTB in silicone con appendici – Blu","MTB siliconen handvatten met bar-ends – Blauw","Silikonowe chwyty kierownicy MTB z rogami – Niebieski","Punhos MTB de silicone com extensões – Azul","مقابض مقود MTB من السيليكون مع أطراف إضافية – أزرق","MTB सिलिकॉन हैंडलबार ग्रिप, बार एंड सहित – नीला"),
"brass-bell":("ROCKBROS Classic Brass Mini-Fahrradklingel, ein Ton – Silber","ROCKBROS Classic Brass mini bicycle bell, single tone – Silver","Mini-sonnette vélo ROCKBROS Classic Brass, un son – Argent","Mini timbre de bicicleta ROCKBROS Classic Brass, un tono – Plata","Mini campanello bici ROCKBROS Classic Brass, un tono – Argento","ROCKBROS Classic Brass mini-fietsbel, één toon – Zilver","Mini dzwonek rowerowy ROCKBROS Classic Brass, jeden ton – Srebrny","Mini campainha de bicicleta ROCKBROS Classic Brass, um tom – Prateado","جرس دراجة صغير ROCKBROS Classic Brass، نغمة واحدة – فضي","ROCKBROS Classic Brass मिनी साइकिल घंटी, एक टोन – सिल्वर"),
'batch-action-camera':('Action-Kamera-Autohalterung mit Saugnapfpumpe und Magic Arm', 'Action camera car suction mount with pump and Magic Arm', 'Support voiture à ventouse pour caméra d’action, pompe et Magic Arm', 'Soporte de ventosa para cámara de acción en coche, bomba y Magic Arm', 'Supporto auto a ventosa per action cam con pompa e Magic Arm', 'Autozuignaphouder voor actiecamera met pomp en Magic Arm', 'Uchwyt samochodowy do kamery sportowej z przyssawką, pompką i Magic Arm', 'Suporte de sucção para câmara de ação no carro, bomba e Magic Arm', 'حامل سيارة لكاميرا الحركة بكوب شفط ومضخة وذراع Magic Arm', 'एक्शन कैमरा कार सक्शन माउंट, पंप और Magic Arm सहित'),
'batch-aero-computer':('Aero-Fahrradcomputerhalter, Schnellverschluss – {v}', 'Aero bike computer mount, quick release – {v}', 'Support Aero pour compteur vélo, fixation rapide – {v}', 'Soporte Aero para ciclocomputador, cierre rápido – {v}', 'Supporto Aero per ciclocomputer, sgancio rapido – {v}', 'Aero fietscomputerhouder, snelkoppeling – {v}', 'Uchwyt Aero do licznika rowerowego, szybkozłączka – {v}', 'Suporte Aero para ciclocomputador, encaixe rápido – {v}', 'حامل عداد دراجة Aero سريع الفك – {v}', 'Aero बाइक कंप्यूटर माउंट, क्विक रिलीज़ – {v}'),
'batch-aero-glasses':('Aerodynamische Sportbrille – {v}', 'Aerodynamic sports glasses – {v}', 'Lunettes de sport aérodynamiques – {v}', 'Gafas deportivas aerodinámicas – {v}', 'Occhiali sportivi aerodinamici – {v}', 'Aerodynamische sportbril – {v}', 'Aerodynamiczne okulary sportowe – {v}', 'Óculos desportivos aerodinâmicos – {v}', 'نظارات رياضية انسيابية – {v}', 'एयरोडायनामिक स्पोर्ट्स चश्मा – {v}'),
'batch-anti-fog':('Selbsttönende UV400-Sonnenbrille, Antibeschlag – {v}', 'Photochromic UV400 sunglasses, anti-fog – {v}', 'Lunettes de soleil photochromiques UV400, antibuée – {v}', 'Gafas de sol fotocromáticas UV400, antivaho – {v}', 'Occhiali da sole fotocromatici UV400, antiappannamento – {v}', 'Meekleurende UV400-zonnebril, anticondens – {v}', 'Fotochromowe okulary przeciwsłoneczne UV400, przeciwmgielne – {v}', 'Óculos de sol fotocromáticos UV400, antiembaciamento – {v}', 'نظارات شمسية متغيرة التعتيم UV400 ومقاومة للضباب – {v}', 'फोटोक्रोमिक UV400 एंटी-फॉग धूप का चश्मा – {v}'),
'batch-showdow':('SHOWDOW selbsttönende Sonnenbrille – {v}', 'SHOWDOW photochromic sunglasses – {v}', 'Lunettes de soleil photochromiques SHOWDOW – {v}', 'Gafas de sol fotocromáticas SHOWDOW – {v}', 'Occhiali da sole fotocromatici SHOWDOW – {v}', 'SHOWDOW meekleurende zonnebril – {v}', 'Fotochromowe okulary przeciwsłoneczne SHOWDOW – {v}', 'Óculos de sol fotocromáticos SHOWDOW – {v}', 'نظارات شمسية SHOWDOW متغيرة التعتيم – {v}', 'SHOWDOW फोटोक्रोमिक धूप का चश्मा – {v}'),
'batch-visor':('Ersatzvisier für ROCKBROS TT-16 Fahrradhelm', 'Replacement visor for ROCKBROS TT-16 cycling helmet', 'Visière de rechange pour casque vélo ROCKBROS TT-16', 'Visera de repuesto para casco de ciclismo ROCKBROS TT-16', 'Visiera di ricambio per casco bici ROCKBROS TT-16', 'Vervangvizier voor ROCKBROS TT-16 fietshelm', 'Wymienny daszek do kasku rowerowego ROCKBROS TT-16', 'Viseira de substituição para capacete de ciclismo ROCKBROS TT-16', 'واقٍ بديل لخوذة الدراجات ROCKBROS TT-16', 'ROCKBROS TT-16 साइकिल हेलमेट का रिप्लेसमेंट वाइज़र'),
'batch-knee':('Fleece-Kniewärmer, 1 Paar – {v}', 'Fleece knee warmers, 1 pair – {v}', 'Genouillères chauffantes en polaire, 1 paire – {v}', 'Calentadores de rodilla de forro polar, 1 par – {v}', 'Scaldaginocchia in pile, 1 paio – {v}', 'Fleece kniewarmers, 1 paar – {v}', 'Polarowe ocieplacze kolan, 1 para – {v}', 'Aquecedores de joelho em polar, 1 par – {v}', 'دفّايات ركبة من الفليس، زوج واحد – {v}', 'फ्लीस नी वॉर्मर, 1 जोड़ी – {v}'),
'batch-thighbag':('Motorrad-Oberschenkeltasche', 'Motorcycle thigh bag', 'Sacoche de cuisse pour moto', 'Bolsa de muslo para moto', 'Borsa da coscia per moto', 'Motordijtas', 'Torba udowa motocyklowa', 'Bolsa de coxa para motociclo', 'حقيبة فخذ للدراجة النارية', 'मोटरसाइकिल थाई बैग'),
'batch-saddle-spring':('Fahrradsattel mit Doppelfederung', 'Bicycle saddle with dual springs', 'Selle de vélo à double ressort', 'Sillín de bicicleta con doble muelle', 'Sella bici con doppia molla', 'Fietszadel met dubbele veer', 'Siodełko rowerowe z podwójnym resorowaniem', 'Selim de bicicleta com mola dupla', 'مقعد دراجة بنابضين', 'दोहरी स्प्रिंग वाला साइकिल सैडल'),
'batch-feedbag':('Bikepacking-Lenkertasche 0,7 L – Schwarz-Grün', 'Bikepacking handlebar feed bag 0.7 L – Black-Green', 'Sacoche de guidon bikepacking 0,7 L – Noir-Vert', 'Bolsa de manillar bikepacking 0,7 L – Negro-Verde', 'Borsa da manubrio bikepacking 0,7 L – Nero-Verde', 'Bikepacking stuurtasje 0,7 L – Zwart-Groen', 'Torba na kierownicę bikepacking 0,7 L – Czarny-zielony', 'Bolsa de guiador bikepacking 0,7 L – Preto-Verde', 'حقيبة مقود لرحلات الدراجات 0.7 L – أسود وأخضر', 'बाइकपैकिंग हैंडलबार फीड बैग 0.7 L – काला-हरा'),
'batch-wagon':('Compact Faltwagen – {v}', 'Compact folding wagon – {v}', 'Chariot pliant Compact – {v}', 'Carro plegable Compact – {v}', 'Carrello pieghevole Compact – {v}', 'Compact opvouwbare bolderkar – {v}', 'Składany wózek Compact – {v}', 'Carrinho dobrável Compact – {v}', 'عربة Compact قابلة للطي – {v}', 'Compact फोल्डिंग वैगन – {v}'),
'batch-ulock':('Fahrrad-Bügelschloss', 'Bicycle U-lock', 'Antivol vélo en U', 'Candado en U para bicicleta', 'Lucchetto a U per bici', 'Fietsbeugelslot', 'Zapięcie rowerowe typu U', 'Cadeado em U para bicicleta', 'قفل دراجة على شكل U', 'साइकिल U-लॉक'),
'batch-co2':('CO2-Minipumpe für Presta- und Schrader-Ventile – {v}', 'CO2 mini bicycle pump for Presta and Schrader valves – {v}', 'Mini-pompe CO2 pour valves Presta et Schrader – {v}', 'Minibomba CO2 para válvulas Presta y Schrader – {v}', 'Minipompa CO2 per valvole Presta e Schrader – {v}', 'CO2-minipomp voor Presta- en Schrader-ventielen – {v}', 'Minipompka CO2 do zaworów Presta i Schrader – {v}', 'Minibomba CO2 para válvulas Presta e Schrader – {v}', 'مضخة دراجة صغيرة CO2 لصمامات Presta وSchrader – {v}', 'CO2 मिनी बाइक पंप, Presta व Schrader वाल्व – {v}'),
'batch-kid-hat':('Wendbare Kindermütze 48–54 cm – {v}', "Reversible children's cap 48–54 cm – {v}", 'Bonnet enfant réversible 48–54 cm – {v}', 'Gorro infantil reversible 48–54 cm – {v}', 'Berretto reversibile per bambini 48–54 cm – {v}', 'Omkeerbare kindermuts 48–54 cm – {v}', 'Dwustronna czapka dziecięca 48–54 cm – {v}', 'Gorro infantil reversível 48–54 cm – {v}', 'قبعة أطفال قابلة للعكس 48–54 cm – {v}', 'बच्चों की रिवर्सिबल टोपी 48–54 cm – {v}'),
'batch-dynamic-glasses':('Fahrradbrille UV400 – {v}', 'Cycling glasses UV400 – {v}', 'Lunettes de cyclisme UV400 – {v}', 'Gafas de ciclismo UV400 – {v}', 'Occhiali da ciclismo UV400 – {v}', 'Fietsbril UV400 – {v}', 'Okulary rowerowe UV400 – {v}', 'Óculos de ciclismo UV400 – {v}', 'نظارات دراجات UV400 – {v}', 'साइकिलिंग चश्मा UV400 – {v}'),
'batch-scooter-lock':('Kettenschloss 59,5 cm für E-Scooter und Fahrrad', '59.5 cm chain lock for e-scooter and bicycle', 'Antivol à chaîne 59,5 cm pour trottinette électrique et vélo', 'Candado de cadena 59,5 cm para patinete eléctrico y bicicleta', 'Lucchetto a catena 59,5 cm per monopattino elettrico e bici', 'Kettingslot 59,5 cm voor e-step en fiets', 'Zapięcie łańcuchowe 59,5 cm do hulajnogi elektrycznej i roweru', 'Cadeado de corrente 59,5 cm para trotinete elétrica e bicicleta', 'قفل سلسلة بطول 59.5 cm للسكوتر الكهربائي والدراجة', 'ई-स्कूटर और साइकिल का 59.5 cm चेन लॉक'),
'batch-fingerless':('Elastic Interface® Kurzfinger-Radhandschuhe – {v}', 'Elastic Interface® fingerless cycling gloves – {v}', 'Gants de cyclisme courts Elastic Interface® – {v}', 'Guantes de ciclismo sin dedos Elastic Interface® – {v}', 'Guanti da ciclismo a dita corte Elastic Interface® – {v}', 'Elastic Interface® fietshandschoenen met korte vingers – {v}', 'Rękawiczki rowerowe bez palców Elastic Interface® – {v}', 'Luvas de ciclismo sem dedos Elastic Interface® – {v}', 'قفازات دراجات قصيرة الأصابع Elastic Interface® – {v}', 'Elastic Interface® फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'batch-ergosaddle':('Ergonomischer Fahrradsattel', 'Ergonomic bicycle saddle', 'Selle de vélo ergonomique', 'Sillín ergonómico para bicicleta', 'Sella bici ergonomica', 'Ergonomisch fietszadel', 'Ergonomiczne siodełko rowerowe', 'Selim ergonómico para bicicleta', 'مقعد دراجة مريح بتصميم هندسي', 'एर्गोनॉमिक साइकिल सैडल'),
'batch-inflated-cover':('Aufblasbarer Fahrradsattelbezug – {v}', 'Inflatable bicycle saddle cover – {v}', 'Housse de selle vélo gonflable – {v}', 'Funda de sillín hinchable para bicicleta – {v}', 'Coprisedile bici gonfiabile – {v}', 'Opblaasbare fietszadelhoes – {v}', 'Nadmuchiwana osłona siodełka rowerowego – {v}', 'Capa insuflável de selim de bicicleta – {v}', 'غطاء مقعد دراجة قابل للنفخ – {v}', 'इन्फ्लेटेबल साइकिल सैडल कवर – {v}'),
'batch-torque':('Fahrrad-Drehmomentschlüsselsatz 2–24 Nm', 'Bicycle torque wrench set 2–24 Nm', 'Jeu de clés dynamométriques vélo 2–24 Nm', 'Juego de llave dinamométrica de bicicleta 2–24 Nm', 'Set chiave dinamometrica bici 2–24 Nm', 'Fiets momentsleutelset 2–24 Nm', 'Zestaw klucza dynamometrycznego rowerowego 2–24 Nm', 'Conjunto de chave dinamométrica para bicicleta 2–24 Nm', 'طقم مفتاح عزم للدراجات 2–24 Nm', 'साइकिल टॉर्क रिंच सेट 2–24 Nm'),
'batch-finger-lock':('Fahrrad-Faltschloss mit Fingerabdruck, USB-Aufladung', 'Bicycle folding lock with fingerprint, USB charging', 'Antivol vélo pliant à empreinte digitale, recharge USB', 'Candado plegable de bicicleta con huella dactilar, carga USB', 'Lucchetto pieghevole bici con impronta digitale, ricarica USB', 'Fietsvouwslot met vingerafdruk, USB-opladen', 'Składane zapięcie rowerowe na odcisk palca, ładowanie USB', 'Cadeado dobrável para bicicleta com impressão digital, carregamento USB', 'قفل دراجة قابل للطي بالبصمة وشحن USB', 'फिंगरप्रिंट साइकिल फोल्डिंग लॉक, USB चार्जिंग'),
'batch-bottle-aluminum':('Aluminium-Flaschenhalter 27 g, Flaschen bis 75 mm – {v}', 'Aluminium bottle cage 27 g, bottles up to 75 mm – {v}', 'Porte-bidon aluminium 27 g, bidons jusqu’à 75 mm – {v}', 'Portabidón aluminio 27 g, botellas de hasta 75 mm – {v}', 'Portaborraccia alluminio 27 g, borracce fino a 75 mm – {v}', 'Aluminium bidonhouder 27 g, bidons tot 75 mm – {v}', 'Aluminiowy koszyk na bidon 27 g, bidony do 75 mm – {v}', 'Porta-bidão alumínio 27 g, garrafas até 75 mm – {v}', 'حامل زجاجة ألمنيوم 27 g لزجاجات حتى 75 mm – {v}', 'एल्यूमिनियम बॉटल केज 27 g, 75 mm तक बोतल – {v}'),
'batch-bottle-pc':('Fahrrad-Flaschenhalter PC+ABS', 'Bicycle bottle cage PC+ABS', 'Porte-bidon vélo PC+ABS', 'Portabidón de bicicleta PC+ABS', 'Portaborraccia bici PC+ABS', 'Fiets bidonhouder PC+ABS', 'Koszyk rowerowy na bidon PC+ABS', 'Porta-bidão para bicicleta PC+ABS', 'حامل زجاجة دراجة PC+ABS', 'साइकिल बॉटल केज PC+ABS'),
'batch-bottle-adjust':('Verstellbarer Fahrrad-Flaschenhalter', 'Adjustable bicycle bottle cage', 'Porte-bidon vélo réglable', 'Portabidón de bicicleta ajustable', 'Portaborraccia bici regolabile', 'Verstelbare fiets bidonhouder', 'Regulowany koszyk rowerowy na bidon', 'Porta-bidão ajustável para bicicleta', 'حامل زجاجة دراجة قابل للضبط', 'एडजस्टेबल साइकिल बॉटल केज'),
'batch-second-magnet-phone':('Magnetischer Fahrrad-Handyhalter 4,7–6,9 Zoll, Lenker 22,2–31,8 mm – {v}', 'Magnetic bicycle phone mount, 4.7–6.9 in, handlebar 22.2–31.8 mm – {v}', 'Support magnétique vélo pour téléphone 4,7–6,9 po, guidon 22,2–31,8 mm – {v}', 'Soporte magnético móvil de bicicleta 4,7–6,9 pulg., manillar 22,2–31,8 mm – {v}', 'Supporto magnetico smartphone bici 4,7–6,9 pollici, manubrio 22,2–31,8 mm – {v}', 'Magnetische fietstelefoonhouder 4,7–6,9 inch, stuur 22,2–31,8 mm – {v}', 'Magnetyczny uchwyt rowerowy na telefon 4,7–6,9 cala, kierownica 22,2–31,8 mm – {v}', 'Suporte magnético para telemóvel 4,7–6,9 pol., guiador 22,2–31,8 mm – {v}', 'حامل هاتف مغناطيسي للدراجة 4.7–6.9 بوصة، مقود 22.2–31.8 mm – {v}', 'मैग्नेटिक बाइक फोन माउंट 4.7–6.9 इंच, हैंडलबार 22.2–31.8 mm – {v}'),
'batch-second-summer-cap':('Sommer-Radmütze – {v}', 'Summer cycling cap – {v}', 'Casquette de cyclisme d’été – {v}', 'Gorra de ciclismo de verano – {v}', 'Cappellino estivo da ciclismo – {v}', 'Zomerfietspetje – {v}', 'Letnia czapka kolarska – {v}', 'Boné de ciclismo de verão – {v}', 'قبعة دراجات صيفية – {v}', 'समर साइकिलिंग कैप – {v}'),
'batch-second-lock-grips':('Doppelt klemmende Lenkergriffe 22,2 mm – {v}', 'Double-lock handlebar grips 22.2 mm – {v}', 'Poignées de guidon à double verrouillage 22,2 mm – {v}', 'Puños de manillar con doble cierre 22,2 mm – {v}', 'Manopole da manubrio a doppio blocco 22,2 mm – {v}', 'Stuurhandvatten met dubbele vergrendeling 22,2 mm – {v}', 'Chwyty kierownicy z podwójną blokadą 22,2 mm – {v}', 'Punhos de guiador com bloqueio duplo 22,2 mm – {v}', 'مقابض مقود بقفل مزدوج 22.2 mm – {v}', 'डबल-लॉक हैंडलबार ग्रिप 22.2 mm – {v}'),
'batch-second-bottle-bag12':('Lenkertasche 1,2 L für Flaschen Ø10 cm – {v}', 'Handlebar bag 1.2 L for bottles Ø10 cm – {v}', 'Sacoche de guidon 1,2 L pour bidons Ø10 cm – {v}', 'Bolsa de manillar 1,2 L para botellas Ø10 cm – {v}', 'Borsa da manubrio 1,2 L per borracce Ø10 cm – {v}', 'Stuurtas 1,2 L voor bidons Ø10 cm – {v}', 'Torba na kierownicę 1,2 L na bidony Ø10 cm – {v}', 'Bolsa de guiador 1,2 L para garrafas Ø10 cm – {v}', 'حقيبة مقود 1.2 L لزجاجات قطر 10 cm – {v}', 'हैंडलबार बैग 1.2 L, Ø10 cm बोतल के लिए – {v}'),
'batch-second-bottle-bag10':('Mini-Lenkertasche 1 L für Flaschen Ø9 cm – {v}', 'Mini handlebar bag 1 L for bottles Ø9 cm – {v}', 'Mini sacoche de guidon 1 L pour bidons Ø9 cm – {v}', 'Minibolsa de manillar 1 L para botellas Ø9 cm – {v}', 'Mini borsa da manubrio 1 L per borracce Ø9 cm – {v}', 'Mini stuurtas 1 L voor bidons Ø9 cm – {v}', 'Mini torba na kierownicę 1 L na bidony Ø9 cm – {v}', 'Minibolsa de guiador 1 L para garrafas Ø9 cm – {v}', 'حقيبة مقود صغيرة 1 L لزجاجات قطر 9 cm – {v}', 'मिनी हैंडलबार बैग 1 L, Ø9 cm बोतल के लिए – {v}'),
'batch-second-mini-pump':('Alu-Fahrrad-Minipumpe 100 PSI', 'Aluminium bicycle mini pump 100 PSI', 'Mini-pompe vélo aluminium 100 PSI', 'Minibomba de bicicleta aluminio 100 PSI', 'Minipompa bici alluminio 100 PSI', 'Aluminium fietsminipomp 100 PSI', 'Aluminiowa minipompka rowerowa 100 PSI', 'Minibomba de bicicleta em alumínio 100 PSI', 'مضخة دراجة صغيرة ألمنيوم 100 PSI', 'एल्यूमिनियम साइकिल मिनी पंप 100 PSI'),
'batch-second-repair-stand':('Fahrrad-Montageständer 24–29 Zoll', 'Bicycle repair stand 24–29 in', 'Support d’atelier vélo 24–29 po', 'Soporte de reparación de bicicleta 24–29 pulg.', 'Cavalletto da manutenzione bici 24–29 pollici', 'Fietsreparatiestandaard 24–29 inch', 'Stojak serwisowy do rowerów 24–29 cali', 'Suporte de reparação de bicicleta 24–29 pol.', 'حامل صيانة الدراجة 24–29 بوصة', 'साइकिल रिपेयर स्टैंड 24–29 इंच'),
'batch-second-multitool20':('Edelstahl-Fahrrad-Multitool 20-in-1', 'Stainless steel bicycle multitool 20-in-1', 'Outil multifonction vélo inox 20-en-1', 'Multiherramienta bicicleta acero inoxidable 20-en-1', 'Multitool bici acciaio inox 20-in-1', 'Roestvrijstalen fietsmultitool 20-in-1', 'Rowerowy multitool ze stali nierdzewnej 20-w-1', 'Multiferramenta bicicleta aço inoxidável 20-em-1', 'أداة دراجة متعددة الوظائف من الفولاذ 20 في 1', 'स्टेनलेस स्टील साइकिल मल्टीटूल 20-in-1'),
'batch-second-multitool8':('Fahrrad-Multitool 8-in-1', 'Bicycle multitool 8-in-1', 'Outil multifonction vélo 8-en-1', 'Multiherramienta bicicleta 8-en-1', 'Multitool bici 8-in-1', 'Fietsmultitool 8-in-1', 'Multitool rowerowy 8-w-1', 'Multiferramenta bicicleta 8-em-1', 'أداة دراجة متعددة الوظائف 8 في 1', 'साइकिल मल्टीटूल 8-in-1'),
'batch-second-pedals':('Fahrradpedale 9/16, 4 gedichtete Lager, MTB/BMX/Rennrad – {v}', 'Bicycle pedals 9/16, 4 sealed bearings, MTB/BMX/road – {v}', 'Pédales vélo 9/16, 4 roulements étanches, VTT/BMX/route – {v}', 'Pedales bicicleta 9/16, 4 rodamientos sellados, MTB/BMX/carretera – {v}', 'Pedali bici 9/16, 4 cuscinetti sigillati, MTB/BMX/strada – {v}', 'Fietspedalen 9/16, 4 afgedichte lagers, MTB/BMX/race – {v}', 'Pedały rowerowe 9/16, 4 uszczelnione łożyska, MTB/BMX/szosa – {v}', 'Pedais bicicleta 9/16, 4 rolamentos selados, MTB/BMX/estrada – {v}', 'دواسات دراجة 9/16، 4 محامل محكمة، MTB/BMX/طريق – {v}', 'साइकिल पैडल 9/16, 4 सील्ड बेयरिंग, MTB/BMX/रोड – {v}'),
'batch-second-saddle-small':('Fahrrad-Satteltasche 0,8 L – {v}', 'Bicycle saddle bag 0.8 L – {v}', 'Sacoche de selle vélo 0,8 L – {v}', 'Bolsa de sillín 0,8 L – {v}', 'Borsa sottosella bici 0,8 L – {v}', 'Fietszadeltas 0,8 L – {v}', 'Torba podsiodłowa 0,8 L – {v}', 'Bolsa de selim 0,8 L – {v}', 'حقيبة مقعد دراجة 0.8 L – {v}', 'साइकिल सैडल बैग 0.8 L – {v}'),
'batch-second-hard-shell':('Hartschalen-Satteltasche 0,4 L mit Halterung – {v}', 'Hard-shell saddle bag 0.4 L with mount – {v}', 'Sacoche de selle rigide 0,4 L avec fixation – {v}', 'Bolsa rígida de sillín 0,4 L con soporte – {v}', 'Borsa sottosella rigida 0,4 L con attacco – {v}', 'Harde zadeltas 0,4 L met houder – {v}', 'Sztywna torba podsiodłowa 0,4 L z uchwytem – {v}', 'Bolsa rígida de selim 0,4 L com suporte – {v}', 'حقيبة مقعد صلبة 0.4 L مع حامل – {v}', 'हार्ड-शेल सैडल बैग 0.4 L माउंट सहित – {v}'),
'batch-second-twist-saddle':('Fahrrad-Satteltasche mit Drehverschluss – {v}', 'Bicycle saddle bag with twist-lock system – {v}', 'Sacoche de selle à verrouillage rotatif – {v}', 'Bolsa de sillín con cierre giratorio – {v}', 'Borsa sottosella con chiusura rotante – {v}', 'Fietszadeltas met draaisluiting – {v}', 'Torba podsiodłowa z obrotowym mocowaniem – {v}', 'Bolsa de selim com fecho rotativo – {v}', 'حقيبة مقعد دراجة بنظام قفل دوار – {v}', 'ट्विस्ट-लॉक वाली साइकिल सैडल बैग – {v}'),
'batch-second-bottle670':('Drückbare Fahrrad-Trinkflasche 670 ml – {v}', 'Squeezable cycling bottle 670 ml – {v}', 'Bidon de vélo souple 670 ml – {v}', 'Botella de ciclismo flexible 670 ml – {v}', 'Borraccia da ciclismo comprimibile 670 ml – {v}', 'Knijpbare fiets bidon 670 ml – {v}', 'Ściskany bidon rowerowy 670 ml – {v}', 'Bidão de ciclismo flexível 670 ml – {v}', 'زجاجة دراجات قابلة للعصر 670 ml – {v}', 'स्क्वीज़ेबल साइकिल बोतल 670 ml – {v}'),
'batch-second-toolbag':('EVA-Fahrrad-Werkzeugtasche 0,73 L', 'EVA bicycle tool bag 0.73 L', 'Sacoche à outils vélo EVA 0,73 L', 'Bolsa de herramientas bicicleta EVA 0,73 L', 'Borsa attrezzi bici EVA 0,73 L', 'EVA fietsgereedschapstas 0,73 L', 'Torba rowerowa na narzędzia EVA 0,73 L', 'Bolsa de ferramentas bicicleta EVA 0,73 L', 'حقيبة أدوات دراجة EVA 0.73 L', 'EVA साइकिल टूल बैग 0.73 L'),
'batch-second-code-lock':('Fahrrad-Kabelschloss mit 5-stelligem Zahlencode', 'Bicycle cable lock with 5-digit code', 'Antivol câble vélo à code 5 chiffres', 'Candado de cable bicicleta con código de 5 dígitos', 'Lucchetto a cavo bici con codice a 5 cifre', 'Fietskabelslot met 5-cijferige code', 'Linka rowerowa z kodem 5-cyfrowym', 'Cadeado de cabo bicicleta com código de 5 dígitos', 'قفل سلك للدراجة برمز من 5 أرقام', '5-अंकों वाले कोड वाला साइकिल केबल लॉक'),
'batch-second-brompton-strap':('Stabilisator-/Hosenband für Brompton – {v}', 'Stabilizer/trouser strap for Brompton bicycle – {v}', 'Sangle de stabilisation/pantalon pour vélo Brompton – {v}', 'Correa estabilizadora/de pantalón para bicicleta Brompton – {v}', 'Cinghia stabilizzatrice/fermapantaloni per bici Brompton – {v}', 'Stabilisatie-/broekband voor Brompton fiets – {v}', 'Pasek stabilizujący/do nogawki dla roweru Brompton – {v}', 'Correia estabilizadora/de calças para bicicleta Brompton – {v}', 'حزام تثبيت/بنطال لدراجة Brompton – {v}', 'Brompton साइकिल स्टेबलाइज़र/ट्राउज़र स्ट्रैप – {v}'),
'batch-second-alloy-cage':('Fahrrad-Flaschenhalter aus Aluminiumlegierung – {v}', 'Bicycle bottle cage, aluminium alloy – {v}', 'Porte-bidon vélo en alliage d’aluminium – {v}', 'Portabidón de bicicleta de aleación de aluminio – {v}', 'Portaborraccia bici in lega di alluminio – {v}', 'Fiets bidonhouder van aluminiumlegering – {v}', 'Koszyk na bidon ze stopu aluminium – {v}', 'Porta-bidão bicicleta em liga de alumínio – {v}', 'حامل زجاجة دراجة من سبيكة ألمنيوم – {v}', 'एल्यूमिनियम अलॉय साइकिल बॉटल केज – {v}'),
'batch-second-polar-sp204':('Polarisierte Fahrradbrille UV400 SP204 – {v}', 'Polarised cycling sunglasses UV400 SP204 – {v}', 'Lunettes de cyclisme polarisées UV400 SP204 – {v}', 'Gafas de ciclismo polarizadas UV400 SP204 – {v}', 'Occhiali da ciclismo polarizzati UV400 SP204 – {v}', 'Gepolariseerde fietsbril UV400 SP204 – {v}', 'Polaryzacyjne okulary rowerowe UV400 SP204 – {v}', 'Óculos de ciclismo polarizados UV400 SP204 – {v}', 'نظارات دراجات مستقطبة UV400 SP204 – {v}', 'पोलराइज़्ड साइकिलिंग चश्मा UV400 SP204 – {v}'),
'batch-second-polar-sport':('Polarisierte Fahrrad-Sportbrille UV400 – {v}', 'Polarised cycling sport glasses UV400 – {v}', 'Lunettes de sport cyclisme polarisées UV400 – {v}', 'Gafas deportivas de ciclismo polarizadas UV400 – {v}', 'Occhiali sportivi da ciclismo polarizzati UV400 – {v}', 'Gepolariseerde fiets-sportbril UV400 – {v}', 'Polaryzacyjne sportowe okulary rowerowe UV400 – {v}', 'Óculos desportivos de ciclismo polarizados UV400 – {v}', 'نظارات دراجات رياضية مستقطبة UV400 – {v}', 'पोलराइज़्ड साइकिलिंग स्पोर्ट्स चश्मा UV400 – {v}'),
'batch-second-grips-eva':('EVA-Fahrradgriffe mit Aluminium 22 mm – {v}', 'EVA bicycle grips with aluminium 22 mm – {v}', 'Poignées vélo EVA avec aluminium 22 mm – {v}', 'Puños bicicleta EVA con aluminio 22 mm – {v}', 'Manopole bici EVA con alluminio 22 mm – {v}', 'EVA fietshandvatten met aluminium 22 mm – {v}', 'Chwyty rowerowe EVA z aluminium 22 mm – {v}', 'Punhos bicicleta EVA com alumínio 22 mm – {v}', 'مقابض دراجة EVA مع ألمنيوم 22 mm – {v}', 'EVA साइकिल ग्रिप, एल्यूमिनियम 22 mm – {v}'),
'batch-second-winter-gloves':('Herbst-/Winter-Radhandschuhe mit langen Fingern – {v}', 'Autumn/winter full-finger cycling gloves – {v}', 'Gants de cyclisme longs automne/hiver – {v}', 'Guantes de ciclismo largos otoño/invierno – {v}', 'Guanti da ciclismo a dita lunghe autunno/inverno – {v}', 'Herfst-/winterfietshandschoenen met lange vingers – {v}', 'Rękawiczki rowerowe z pełnymi palcami, jesień/zima – {v}', 'Luvas ciclismo dedos longos outono/inverno – {v}', 'قفازات دراجات كاملة الأصابع للخريف والشتاء – {v}', 'शरद/सर्दियों के फुल-फिंगर साइकिलिंग दस्ताने – {v}'),
'batch-second-mens-summer':('Herren-Kurzfinger-Radhandschuhe Sommer – {v}', 'Men’s summer fingerless cycling gloves – {v}', 'Gants courts de cyclisme homme, été – {v}', 'Guantes de ciclismo sin dedos hombre, verano – {v}', 'Guanti da ciclismo uomo a dita corte, estate – {v}', 'Heren zomerfietshandschoenen met korte vingers – {v}', 'Męskie letnie rękawiczki rowerowe bez palców – {v}', 'Luvas de ciclismo de verão sem dedos para homem – {v}', 'قفازات دراجات رجالية قصيرة الأصابع للصيف – {v}', 'पुरुषों के समर फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'batch-second-summer-fingerless':('Sommer-Radhandschuhe ohne Finger – {v}', 'Summer fingerless cycling gloves – {v}', 'Gants de cyclisme courts d’été – {v}', 'Guantes de ciclismo sin dedos de verano – {v}', 'Guanti da ciclismo estivi a dita corte – {v}', 'Zomerfietshandschoenen met korte vingers – {v}', 'Letnie rękawiczki rowerowe bez palców – {v}', 'Luvas de ciclismo sem dedos de verão – {v}', 'قفازات دراجات صيفية قصيرة الأصابع – {v}', 'समर फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'batch-second-summer-gloves':('Sommer-Radhandschuhe – {v}', 'Summer cycling gloves – {v}', 'Gants de cyclisme d’été – {v}', 'Guantes de ciclismo de verano – {v}', 'Guanti da ciclismo estivi – {v}', 'Zomerfietshandschoenen – {v}', 'Letnie rękawiczki rowerowe – {v}', 'Luvas de ciclismo de verão – {v}', 'قفازات دراجات صيفية – {v}', 'समर साइकिलिंग दस्ताने – {v}'),
'batch-second-touch-gloves':('Warme Radhandschuhe mit Touchscreen-Funktion – {v}', 'Warm cycling gloves with touchscreen function – {v}', 'Gants de cyclisme chauds tactiles – {v}', 'Guantes de ciclismo cálidos táctiles – {v}', 'Guanti da ciclismo caldi touchscreen – {v}', 'Warme fietshandschoenen met touchscreenfunctie – {v}', 'Ciepłe rękawiczki rowerowe z funkcją dotykową – {v}', 'Luvas de ciclismo quentes táteis – {v}', 'قفازات دراجات دافئة تدعم شاشة اللمس – {v}', 'टचस्क्रीन सुविधा वाले गर्म साइकिलिंग दस्ताने – {v}'),
'batch-third-touch-warm-cont':('Warme Radhandschuhe mit Touchscreen-Funktion – {v}', 'Warm cycling gloves with touchscreen function – {v}', 'Gants de cyclisme chauds tactiles – {v}', 'Guantes de ciclismo cálidos táctiles – {v}', 'Guanti da ciclismo caldi touchscreen – {v}', 'Warme fietshandschoenen met touchscreenfunctie – {v}', 'Ciepłe rękawiczki rowerowe z funkcją dotykową – {v}', 'Luvas de ciclismo quentes táteis – {v}', 'قفازات دراجات دافئة تدعم شاشة اللمس – {v}', 'टचस्क्रीन सुविधा वाले गर्म साइकिलिंग दस्ताने – {v}'),
'batch-third-thinsulate':('Thinsulate Winter-Radhandschuhe mit Touchscreen-Funktion – {v}', 'Thinsulate winter cycling gloves with touchscreen function – {v}', 'Gants de cyclisme d’hiver Thinsulate tactiles – {v}', 'Guantes de ciclismo de invierno Thinsulate táctiles – {v}', 'Guanti da ciclismo invernali Thinsulate touchscreen – {v}', 'Thinsulate winterfietshandschoenen met touchscreenfunctie – {v}', 'Zimowe rękawiczki rowerowe Thinsulate z funkcją dotykową – {v}', 'Luvas de ciclismo de inverno Thinsulate táteis – {v}', 'قفازات دراجات شتوية Thinsulate تدعم شاشة اللمس – {v}', 'Thinsulate विंटर साइकिलिंग दस्ताने, टचस्क्रीन सुविधा – {v}'),
'batch-third-touch-padded':('Radhandschuhe mit Stoßdämpfung und Touchscreen-Funktion – {v}', 'Cycling gloves with shock absorption and touchscreen function – {v}', 'Gants de cyclisme avec amortissement et fonction tactile – {v}', 'Guantes de ciclismo con amortiguación y función táctil – {v}', 'Guanti da ciclismo ammortizzanti touchscreen – {v}', 'Fietshandschoenen met schokdemping en touchscreenfunctie – {v}', 'Rękawiczki rowerowe z amortyzacją i funkcją dotykową – {v}', 'Luvas de ciclismo com amortecimento e função tátil – {v}', 'قفازات دراجات تمتص الصدمات وتدعم شاشة اللمس – {v}', 'शॉक एब्जॉर्प्शन और टचस्क्रीन सुविधा वाले साइकिलिंग दस्ताने – {v}'),
'batch-third-touch-all':('Radhandschuhe mit Touchscreen-Funktion an allen Fingern – {v}', 'Cycling gloves with touchscreen function on every finger – {v}', 'Gants de cyclisme tactiles à tous les doigts – {v}', 'Guantes de ciclismo táctiles en todos los dedos – {v}', 'Guanti da ciclismo touchscreen su tutte le dita – {v}', 'Fietshandschoenen met touchscreenfunctie op alle vingers – {v}', 'Rękawiczki rowerowe dotykowe na wszystkich palcach – {v}', 'Luvas de ciclismo táteis em todos os dedos – {v}', 'قفازات دراجات تدعم شاشة اللمس بجميع الأصابع – {v}', 'सभी उंगलियों पर टचस्क्रीन सुविधा वाले साइकिलिंग दस्ताने – {v}'),
'batch-third-women-bib':('Damen-Radträgerhose kurz – {v}', 'Women’s cycling bib shorts – {v}', 'Cuissard court à bretelles femme – {v}', 'Culote corto de ciclismo con tirantes para mujer – {v}', 'Salopette corta da ciclismo donna – {v}', 'Dames korte fietsbroek met bretels – {v}', 'Damskie krótkie spodenki rowerowe na szelkach – {v}', 'Calções de ciclismo femininos com alças – {v}', 'سروال دراجات قصير نسائي بحمالات – {v}', 'महिलाओं के साइकिलिंग बिब शॉर्ट्स – {v}'),
'batch-third-men-short':('Herren-Radhose kurz mit Polster – {v}', 'Men’s padded cycling shorts – {v}', 'Cuissard court de cyclisme homme rembourré – {v}', 'Culote corto de ciclismo acolchado para hombre – {v}', 'Pantaloncini da ciclismo imbottiti uomo – {v}', 'Heren korte fietsbroek met zeem – {v}', 'Męskie krótkie spodenki rowerowe z wkładką – {v}', 'Calções de ciclismo masculinos acolchoados – {v}', 'سروال دراجات قصير مبطن للرجال – {v}', 'पुरुषों के पैडेड साइकिलिंग शॉर्ट्स – {v}'),
'batch-third-men-short3d':('Herren-Radhose kurz, gepolstert, 3D-Schnitt – {v}', 'Men’s padded cycling shorts, 3D cut – {v}', 'Cuissard court homme rembourré, coupe 3D – {v}', 'Culote corto hombre acolchado, corte 3D – {v}', 'Pantaloncini ciclismo uomo imbottiti, taglio 3D – {v}', 'Heren korte fietsbroek met zeem, 3D-pasvorm – {v}', 'Męskie krótkie spodenki rowerowe z wkładką, krój 3D – {v}', 'Calções ciclismo homem acolchoados, corte 3D – {v}', 'سروال دراجات قصير مبطن للرجال بقصة 3D – {v}', 'पुरुषों के पैडेड साइकिलिंग शॉर्ट्स, 3D कट – {v}'),
'batch-third-men-long':('Herren-Radhose lang, gepolstert, nahtlos – {v}', 'Men’s long padded cycling trousers, seamless – {v}', 'Pantalon de cyclisme long homme rembourré, sans coutures – {v}', 'Pantalón largo de ciclismo hombre acolchado, sin costuras – {v}', 'Pantaloni lunghi ciclismo uomo imbottiti, senza cuciture – {v}', 'Heren lange fietsbroek met zeem, naadloos – {v}', 'Męskie długie spodnie rowerowe z wkładką, bezszwowe – {v}', 'Calças longas ciclismo homem acolchoadas, sem costuras – {v}', 'سروال دراجات طويل مبطن للرجال بدون درزات – {v}', 'पुरुषों की लंबी पैडेड साइकिलिंग पैंट, सीमलेस – {v}'),
'batch-third-women-long':('Damen-Radhose lang mit Polster – {v}', 'Women’s long padded cycling trousers – {v}', 'Pantalon long de cyclisme femme rembourré – {v}', 'Pantalón largo de ciclismo acolchado para mujer – {v}', 'Pantaloni lunghi da ciclismo imbottiti donna – {v}', 'Dames lange fietsbroek met zeem – {v}', 'Damskie długie spodnie rowerowe z wkładką – {v}', 'Calças longas de ciclismo femininas acolchoadas – {v}', 'سروال دراجات طويل مبطن للنساء – {v}', 'महिलाओं की लंबी पैडेड साइकिलिंग पैंट – {v}'),
'batch-third-pants-3d':('Radhose mit 3D-Polster – {v}', 'Cycling trousers with 3D padding – {v}', 'Pantalon de cyclisme avec rembourrage 3D – {v}', 'Pantalón de ciclismo con acolchado 3D – {v}', 'Pantaloni da ciclismo con imbottitura 3D – {v}', 'Fietsbroek met 3D-zeem – {v}', 'Spodnie rowerowe z wkładką 3D – {v}', 'Calças de ciclismo com acolchoamento 3D – {v}', 'سروال دراجات ببطانة 3D – {v}', '3D पैडिंग वाली साइकिलिंग पैंट – {v}'),
'batch-third-men-seat':('Herren-Radhose mit Sitzpolster – {v}', 'Men’s cycling trousers with seat padding – {v}', 'Pantalon de cyclisme homme avec rembourrage d’assise – {v}', 'Pantalón de ciclismo hombre con almohadilla de asiento – {v}', 'Pantaloni da ciclismo uomo con fondello – {v}', 'Heren fietsbroek met zeem – {v}', 'Męskie spodnie rowerowe z wkładką – {v}', 'Calças de ciclismo masculinas com acolchoamento de assento – {v}', 'سروال دراجات للرجال ببطانة للمقعد – {v}', 'सीट पैड वाली पुरुषों की साइकिलिंग पैंट – {v}'),
'batch-third-fleece-jacket':('Herren-Radjacke mit Fleece – {v}', 'Men’s cycling jacket with fleece – {v}', 'Veste de cyclisme homme avec polaire – {v}', 'Chaqueta de ciclismo hombre con forro polar – {v}', 'Giacca da ciclismo uomo con pile – {v}', 'Heren fietsjack met fleece – {v}', 'Męska kurtka rowerowa z polarem – {v}', 'Casaco ciclismo homem com polar – {v}', 'سترة دراجات للرجال مع فليس – {v}', 'पुरुषों की फ्लीस वाली साइकिलिंग जैकेट – {v}'),
'batch-third-reflect-jacket':('Herren-Radjacke mit Reflexelementen – {v}', 'Men’s cycling jacket with reflective elements – {v}', 'Veste de cyclisme homme avec éléments réfléchissants – {v}', 'Chaqueta de ciclismo hombre con elementos reflectantes – {v}', 'Giacca da ciclismo uomo con elementi riflettenti – {v}', 'Heren fietsjack met reflecterende elementen – {v}', 'Męska kurtka rowerowa z elementami odblaskowymi – {v}', 'Casaco de ciclismo homem com elementos refletores – {v}', 'سترة دراجات للرجال بعناصر عاكسة – {v}', 'रिफ्लेक्टिव एलिमेंट वाली पुरुषों की साइकिलिंग जैकेट – {v}'),
'batch-third-rain-jacket':('Herren-Radjacke für Regen – {v}', 'Men’s cycling rain jacket – {v}', 'Veste de pluie de cyclisme homme – {v}', 'Chaqueta de lluvia de ciclismo hombre – {v}', 'Giacca antipioggia da ciclismo uomo – {v}', 'Heren fietsregenjas – {v}', 'Męska kurtka przeciwdeszczowa rowerowa – {v}', 'Casaco de chuva de ciclismo homem – {v}', 'سترة دراجات رجالية للمطر – {v}', 'पुरुषों की साइकिलिंग रेन जैकेट – {v}'),
'batch-third-dry-cap':('Outdoor-Radkappe – {v}', 'Outdoor cycling cap – {v}', 'Casquette de cyclisme outdoor – {v}', 'Gorra de ciclismo para exteriores – {v}', 'Cappellino da ciclismo outdoor – {v}', 'Outdoor fietspetje – {v}', 'Czapka rowerowa outdoor – {v}', 'Boné ciclismo para exterior – {v}', 'قبعة دراجات للهواء الطلق – {v}', 'आउटडोर साइकिलिंग कैप – {v}'),
'batch-third-winter-cap':('Winter-Radmütze', 'Winter cycling cap', 'Bonnet de cyclisme d’hiver', 'Gorro de ciclismo de invierno', 'Berretto invernale da ciclismo', 'Winterfietsmuts', 'Zimowa czapka rowerowa', 'Gorro de ciclismo de inverno', 'قبعة دراجات شتوية', 'विंटर साइकिलिंग कैप'),
'batch-third-bell360':('Fahrradklingel 360°, Lenker 22–34 mm – {v}', 'Bicycle bell 360°, handlebar 22–34 mm – {v}', 'Sonnette vélo 360°, guidon 22–34 mm – {v}', 'Timbre bicicleta 360°, manillar 22–34 mm – {v}', 'Campanello bici 360°, manubrio 22–34 mm – {v}', 'Fietsbel 360°, stuur 22–34 mm – {v}', 'Dzwonek rowerowy 360°, kierownica 22–34 mm – {v}', 'Campainha bicicleta 360°, guiador 22–34 mm – {v}', 'جرس دراجة 360° لمقود 22–34 mm – {v}', 'साइकिल घंटी 360°, हैंडलबार 22–34 mm – {v}'),
'batch-third-bell-mini':('Mini-Fahrradklingel 90 dB aus Kupferlegierung – {v}', 'Mini bicycle bell 90 dB, copper alloy – {v}', 'Mini sonnette vélo 90 dB, alliage de cuivre – {v}', 'Mini timbre bicicleta 90 dB, aleación de cobre – {v}', 'Mini campanello bici 90 dB, lega di rame – {v}', 'Mini fietsbel 90 dB, koperlegering – {v}', 'Mini dzwonek rowerowy 90 dB, stop miedzi – {v}', 'Mini campainha bicicleta 90 dB, liga de cobre – {v}', 'جرس دراجة صغير 90 dB من سبيكة نحاس – {v}', 'मिनी साइकिल घंटी 90 dB, कॉपर अलॉय – {v}'),
'batch-third-rear-basket':('Hinterer Gepäckträgerkorb mit ausziehbarem Deckel', 'Rear bicycle rack basket with extendable lid', 'Panier arrière de porte-bagages avec couvercle extensible', 'Cesta trasera para portaequipajes de bicicleta con tapa extensible', 'Cestino posteriore portapacchi bici con coperchio estensibile', 'Achtermand voor bagagedrager met uitschuifbaar deksel', 'Tylny kosz na bagażnik rowerowy z wysuwaną pokrywą', 'Cesto traseiro para porta-bagagens de bicicleta com tampa extensível', 'سلة خلفية لحامل أمتعة الدراجة بغطاء قابل للتمديد', 'एक्सटेंडेबल ढक्कन वाली रियर साइकिल रैक बास्केट'),
'batch-third-brompton-light':('Fahrradlichthalter für Vordergabel von Falträdern, Brompton', 'Front-fork bicycle light mount for folding bikes, Brompton', 'Support d’éclairage de fourche avant pour vélos pliants, Brompton', 'Soporte de luz en horquilla delantera para bicicletas plegables, Brompton', 'Supporto luce forcella anteriore per bici pieghevoli, Brompton', 'Fietslichthouder op voorvork voor vouwfietsen, Brompton', 'Uchwyt lampki na przedni widelec rowerów składanych, Brompton', 'Suporte de luz para forqueta dianteira de bicicletas dobráveis, Brompton', 'حامل مصباح على الشوكة الأمامية للدراجات القابلة للطي، Brompton', 'फोल्डिंग बाइक, Brompton के फ्रंट फोर्क पर लाइट माउंट'),
'batch-third-fold-pedal':('Faltbare Fahrradpedale 9/16 Zoll', 'Folding bicycle pedals 9/16 in', 'Pédales de vélo pliantes 9/16 po', 'Pedales de bicicleta plegables 9/16 pulg.', 'Pedali bici pieghevoli 9/16 pollici', 'Opvouwbare fietspedalen 9/16 inch', 'Składane pedały rowerowe 9/16 cala', 'Pedais bicicleta dobráveis 9/16 pol.', 'دواسات دراجة قابلة للطي 9/16 بوصة', 'फोल्डिंग साइकिल पैडल 9/16 इंच'),
'batch-third-nylon-pedal':('Nylon-MTB-Pedale 9/16 Zoll – {v}', 'Nylon MTB pedals 9/16 in – {v}', 'Pédales nylon VTT 9/16 po – {v}', 'Pedales MTB nailon 9/16 pulg. – {v}', 'Pedali MTB nylon 9/16 pollici – {v}', 'Nylon MTB-pedalen 9/16 inch – {v}', 'Nylonowe pedały MTB 9/16 cala – {v}', 'Pedais MTB nylon 9/16 pol. – {v}', 'دواسات MTB نايلون 9/16 بوصة – {v}', 'नायलॉन MTB पैडल 9/16 इंच – {v}'),
'batch-third-aluminum-pedal':('Aluminium-Plattformpedale 9/16 Zoll mit Reflektoren – {v}', 'Aluminium platform pedals 9/16 in with reflectors – {v}', 'Pédales plateforme aluminium 9/16 po avec réflecteurs – {v}', 'Pedales plataforma aluminio 9/16 pulg. con reflectores – {v}', 'Pedali piattaforma alluminio 9/16 pollici con catarifrangenti – {v}', 'Aluminium platformpedalen 9/16 inch met reflectoren – {v}', 'Aluminiowe pedały platformowe 9/16 cala z odblaskami – {v}', 'Pedais plataforma alumínio 9/16 pol. com refletores – {v}', 'دواسات مسطحة ألمنيوم 9/16 بوصة مع عواكس – {v}', 'एल्युमिनियम प्लेटफॉर्म पैडल 9/16 इंच, रिफ्लेक्टर सहित – {v}'),
'batch-fourth-nr3-shoes':('NR3-Radschuhe, SPD-SL & Look KEO kompatibel – {v}', 'NR3 cycling shoes, SPD-SL & Look KEO compatible – {v}', 'Chaussures de cyclisme NR3, compatibles SPD-SL et Look KEO – {v}', 'Zapatillas de ciclismo NR3, compatibles SPD-SL y Look KEO – {v}', 'Scarpe da ciclismo NR3, compatibili SPD-SL e Look KEO – {v}', 'NR3 fietsschoenen, compatibel met SPD-SL en Look KEO – {v}', 'Buty rowerowe NR3, zgodne z SPD-SL i Look KEO – {v}', 'Sapatos de ciclismo NR3, compatíveis SPD-SL e Look KEO – {v}', 'أحذية دراجات NR3 متوافقة مع SPD-SL وLook KEO – {v}', 'NR3 साइकिलिंग जूते, SPD-SL और Look KEO संगत – {v}'),
'batch-fourth-compression-socks':('Kompressions-Radsocken – {v}', 'Compression cycling socks – {v}', 'Chaussettes de compression cyclisme – {v}', 'Calcetines de compresión para ciclismo – {v}', 'Calze a compressione da ciclismo – {v}', 'Compressie-fietssokken – {v}', 'Kompresyjne skarpety rowerowe – {v}', 'Meias de compressão para ciclismo – {v}', 'جوارب ضغط لركوب الدراجات – {v}', 'कम्प्रेशन साइकिलिंग मोज़े – {v}'),
'batch-fourth-two-socks':('Radsocken mit reflektierendem Logo, 2 Paar – {v}', 'Cycling socks with reflective logo, 2 pairs – {v}', 'Chaussettes de cyclisme à logo réfléchissant, 2 paires – {v}', 'Calcetines de ciclismo con logotipo reflectante, 2 pares – {v}', 'Calze da ciclismo con logo riflettente, 2 paia – {v}', 'Fietssokken met reflecterend logo, 2 paar – {v}', 'Skarpety rowerowe z odblaskowym logo, 2 pary – {v}', 'Meias de ciclismo com logótipo refletor, 2 pares – {v}', 'جوارب دراجات بشعار عاكس، زوجان – {v}', 'रिफ्लेक्टिव लोगो वाले साइकिलिंग मोज़े, 2 जोड़ी – {v}'),
'batch-fourth-mirror-hd':('HD-Fahrrad-Lenkerspiegel – {v}', 'HD handlebar bicycle mirror – {v}', 'Rétroviseur de guidon vélo HD – {v}', 'Espejo de manillar de bicicleta HD – {v}', 'Specchietto da manubrio bici HD – {v}', 'HD fiets-stuurspiegel – {v}', 'Lusterko kierownicy rowerowej HD – {v}', 'Espelho de guiador bicicleta HD – {v}', 'مرآة مقود دراجة HD – {v}', 'HD हैंडलबार साइकिल मिरर – {v}'),
'batch-fourth-mirror-21':('360°-Fahrradspiegel für Lenker 21–26 mm – {v}', '360° bicycle mirror for handlebar 21–26 mm – {v}', 'Rétroviseur vélo 360° pour guidon 21–26 mm – {v}', 'Espejo bicicleta 360° para manillar 21–26 mm – {v}', 'Specchietto bici 360° per manubrio 21–26 mm – {v}', 'Fietsspiegel 360° voor stuur 21–26 mm – {v}', 'Lusterko rowerowe 360° do kierownicy 21–26 mm – {v}', 'Espelho bicicleta 360° para guiador 21–26 mm – {v}', 'مرآة دراجة 360° لمقود 21–26 mm – {v}', '360° साइकिल मिरर, हैंडलबार 21–26 mm – {v}'),
'batch-fourth-mirror-20':('Klappbarer Fahrradspiegel 360°, Lenker 20–23 mm – {v}', 'Folding bicycle mirror 360°, handlebar 20–23 mm – {v}', 'Rétroviseur vélo pliant 360°, guidon 20–23 mm – {v}', 'Espejo bicicleta plegable 360°, manillar 20–23 mm – {v}', 'Specchietto bici pieghevole 360°, manubrio 20–23 mm – {v}', 'Inklapbare fietsspiegel 360°, stuur 20–23 mm – {v}', 'Składane lusterko rowerowe 360°, kierownica 20–23 mm – {v}', 'Espelho bicicleta dobrável 360°, guiador 20–23 mm – {v}', 'مرآة دراجة قابلة للطي 360°، مقود 20–23 mm – {v}', 'फोल्डिंग साइकिल मिरर 360°, हैंडलबार 20–23 mm – {v}'),
'batch-fourth-brompton-stand':('Seitenständer für Brompton-Faltrad 16 Zoll – {v}', 'Side kickstand for Brompton folding bike 16 in – {v}', 'Béquille latérale pour vélo pliant Brompton 16 po – {v}', 'Pata lateral para bicicleta plegable Brompton 16 pulg. – {v}', 'Cavalletto laterale per bici pieghevole Brompton 16 pollici – {v}', 'Zijstandaard voor Brompton vouwfiets 16 inch – {v}', 'Podpórka boczna do roweru składanego Brompton 16 cali – {v}', 'Descanso lateral para bicicleta dobrável Brompton 16 pol. – {v}', 'مسند جانبي لدراجة Brompton قابلة للطي 16 بوصة – {v}', 'Brompton फोल्डिंग बाइक 16 इंच के लिए साइड स्टैंड – {v}'),
'batch-fourth-men-jersey-short':('Herren-Radtrikot kurzarm – {v}', 'Men’s short-sleeve cycling jersey – {v}', 'Maillot de cyclisme homme manches courtes – {v}', 'Maillot de ciclismo hombre manga corta – {v}', 'Maglia da ciclismo uomo maniche corte – {v}', 'Heren fietsshirt met korte mouwen – {v}', 'Męska koszulka rowerowa z krótkim rękawem – {v}', 'Camisola de ciclismo masculina de manga curta – {v}', 'قميص دراجات رجالي قصير الأكمام – {v}', 'पुरुषों की शॉर्ट-स्लीव साइकिलिंग जर्सी – {v}'),
'batch-fourth-winter-jersey':('Herren-Winterradtrikot langarm mit Fleece – {v}', 'Men’s long-sleeve winter cycling jersey with fleece – {v}', 'Maillot de cyclisme d’hiver homme manches longues avec polaire – {v}', 'Maillot de ciclismo de invierno hombre manga larga con forro polar – {v}', 'Maglia invernale da ciclismo uomo maniche lunghe con pile – {v}', 'Heren winterfietsshirt met lange mouwen en fleece – {v}', 'Męska zimowa koszulka rowerowa z długim rękawem i polarem – {v}', 'Camisola de ciclismo de inverno homem manga longa com polar – {v}', 'قميص دراجات رجالي شتوي طويل الأكمام مع فليس – {v}', 'पुरुषों की फ्लीस वाली लॉन्ग-स्लीव विंटर साइकिलिंग जर्सी – {v}'),
'batch-fourth-men-jersey-long':('Herren-Radtrikot langarm – {v}', 'Men’s long-sleeve cycling jersey – {v}', 'Maillot de cyclisme homme manches longues – {v}', 'Maillot de ciclismo hombre manga larga – {v}', 'Maglia da ciclismo uomo maniche lunghe – {v}', 'Heren fietsshirt met lange mouwen – {v}', 'Męska koszulka rowerowa z długim rękawem – {v}', 'Camisola de ciclismo masculina de manga longa – {v}', 'قميص دراجات رجالي طويل الأكمام – {v}', 'पुरुषों की लॉन्ग-स्लीव साइकिलिंग जर्सी – {v}'),
'batch-fourth-vest':('Faltbare Fahrradweste – {v}', 'Packable cycling vest – {v}', 'Gilet de cyclisme pliable – {v}', 'Chaleco de ciclismo plegable – {v}', 'Gilet da ciclismo ripiegabile – {v}', 'Opvouwbaar fietsvest – {v}', 'Składana kamizelka rowerowa – {v}', 'Colete de ciclismo dobrável – {v}', 'سترة دراجات قابلة للطي بدون أكمام – {v}', 'फोल्डेबल साइकिलिंग वेस्ट – {v}'),
'batch-fourth-overshoes':('Fahrradüberschuhe mit Klettverschluss – {v}', 'Cycling overshoes with hook-and-loop fastening – {v}', 'Couvre-chaussures de cyclisme à fermeture autoagrippante – {v}', 'Cubrezapatillas de ciclismo con cierre de contacto – {v}', 'Copriscarpe da ciclismo con chiusura a strappo – {v}', 'Fietsoverschoenen met klittenbandsluiting – {v}', 'Ochraniacze na buty rowerowe z zapięciem na rzep – {v}', 'Cobre-sapatos ciclismo com fecho aderente – {v}', 'أغطية أحذية دراجات بإغلاق لاصق – {v}', 'हुक-एंड-लूप बंद वाले साइकिलिंग ओवरशूज़ – {v}'),
'batch-fourth-camp-box':('Faltbare Campingbox – {v}', 'Folding camping storage box – {v}', 'Boîte de camping pliante – {v}', 'Caja plegable de camping – {v}', 'Contenitore da campeggio pieghevole – {v}', 'Opvouwbare campingbox – {v}', 'Składany pojemnik campingowy – {v}', 'Caixa de campismo dobrável – {v}', 'صندوق تخييم قابل للطي – {v}', 'फोल्डिंग कैंपिंग स्टोरेज बॉक्स – {v}'),
'batch-fourth-fold-bottle':('Faltbare Fahrrad-Trinkflasche – {v}', 'Foldable cycling water bottle – {v}', 'Bidon de cyclisme pliable – {v}', 'Botella de ciclismo plegable – {v}', 'Borraccia da ciclismo pieghevole – {v}', 'Opvouwbare fietsdrinkfles – {v}', 'Składany bidon rowerowy – {v}', 'Garrafa de ciclismo dobrável – {v}', 'زجاجة دراجات قابلة للطي – {v}', 'फोल्डेबल साइकिलिंग पानी की बोतल – {v}'),
'batch-fourth-fold-lock':('Fahrrad-Faltschloss 65 cm mit Halterung', 'Bicycle folding lock 65 cm with mount', 'Antivol vélo pliant 65 cm avec support', 'Candado plegable bicicleta 65 cm con soporte', 'Lucchetto pieghevole bici 65 cm con supporto', 'Fietsvouwslot 65 cm met houder', 'Składane zapięcie rowerowe 65 cm z uchwytem', 'Cadeado dobrável bicicleta 65 cm com suporte', 'قفل دراجة قابل للطي 65 cm مع حامل', 'साइकिल फोल्डिंग लॉक 65 cm माउंट सहित'),
'batch-fourth-polar-light':('Leichte polarisierte Fahrradbrille UV400 – {v}', 'Lightweight polarised cycling glasses UV400 – {v}', 'Lunettes de cyclisme légères polarisées UV400 – {v}', 'Gafas de ciclismo ligeras polarizadas UV400 – {v}', 'Occhiali da ciclismo leggeri polarizzati UV400 – {v}', 'Lichte gepolariseerde fietsbril UV400 – {v}', 'Lekkie polaryzacyjne okulary rowerowe UV400 – {v}', 'Óculos de ciclismo leves polarizados UV400 – {v}', 'نظارات دراجات خفيفة مستقطبة UV400 – {v}', 'हल्का पोलराइज़्ड साइकिलिंग चश्मा UV400 – {v}'),
'review13-14-graphene':('Graphene-Winter-Radhandschuhe, 5–15°C – {v}', 'Graphene winter cycling gloves, 5–15°C – {v}', 'Gants de cyclisme d’hiver Graphene, 5–15°C – {v}', 'Guantes de ciclismo de invierno Graphene, 5–15°C – {v}', 'Guanti da ciclismo invernali Graphene, 5–15°C – {v}', 'Graphene winterfietshandschoenen, 5–15°C – {v}', 'Zimowe rękawiczki rowerowe Graphene, 5–15°C – {v}', 'Luvas de ciclismo de inverno Graphene, 5–15°C – {v}', 'قفازات دراجات شتوية Graphene، 5–15°C – {v}', 'Graphene विंटर साइकिलिंग दस्ताने, 5–15°C – {v}'),
'review13-14-s372':('S372 Sommer-Radhandschuhe kurzfinger – {v}', 'S372 summer fingerless cycling gloves – {v}', 'Gants de cyclisme courts d’été S372 – {v}', 'Guantes de ciclismo sin dedos de verano S372 – {v}', 'Guanti da ciclismo estivi a dita corte S372 – {v}', 'S372 zomerfietshandschoenen met korte vingers – {v}', 'Letnie rękawiczki rowerowe bez palców S372 – {v}', 'Luvas de ciclismo sem dedos de verão S372 – {v}', 'قفازات دراجات صيفية قصيرة الأصابع S372 – {v}', 'S372 समर फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'review13-14-poron':('Kurzfinger-Radhandschuhe mit PORON XRD-Polster – {v}', 'Fingerless cycling gloves with PORON XRD padding – {v}', 'Gants de cyclisme courts avec rembourrage PORON XRD – {v}', 'Guantes de ciclismo sin dedos con acolchado PORON XRD – {v}', 'Guanti da ciclismo a dita corte con imbottitura PORON XRD – {v}', 'Fietshandschoenen met korte vingers en PORON XRD-padding – {v}', 'Rękawiczki rowerowe bez palców z wyściółką PORON XRD – {v}', 'Luvas de ciclismo sem dedos com acolchoamento PORON XRD – {v}', 'قفازات دراجات قصيرة الأصابع بحشوة PORON XRD – {v}', 'PORON XRD पैडिंग वाले फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'review13-14-short-finger':('Atmungsaktive Sommer-Radhandschuhe kurzfinger – {v}', 'Breathable summer fingerless cycling gloves – {v}', 'Gants de cyclisme courts d’été respirants – {v}', 'Guantes de ciclismo sin dedos de verano transpirables – {v}', 'Guanti da ciclismo estivi a dita corte traspiranti – {v}', 'Ademende zomerfietshandschoenen met korte vingers – {v}', 'Oddychające letnie rękawiczki rowerowe bez palców – {v}', 'Luvas de ciclismo sem dedos de verão respiráveis – {v}', 'قفازات دراجات صيفية قصيرة الأصابع قابلة للتهوية – {v}', 'सांस लेने योग्य समर फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'review13-14-short-padded':('Gepolsterte Sommer-Radhandschuhe kurzfinger – {v}', 'Padded summer fingerless cycling gloves – {v}', 'Gants de cyclisme courts d’été rembourrés – {v}', 'Guantes de ciclismo sin dedos acolchados de verano – {v}', 'Guanti da ciclismo estivi a dita corte imbottiti – {v}', 'Zomerfietshandschoenen met korte vingers en padding – {v}', 'Letnie rękawiczki rowerowe bez palców z wyściółką – {v}', 'Luvas de ciclismo sem dedos de verão acolchoadas – {v}', 'قفازات دراجات صيفية قصيرة الأصابع مبطنة – {v}', 'पैडेड समर फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'review13-14-summer-gloves2':('Fahrradhandschuhe Sommer – {v}', 'Summer bicycle gloves – {v}', 'Gants de vélo d’été – {v}', 'Guantes de bicicleta de verano – {v}', 'Guanti da bici estivi – {v}', 'Zomer fietshandschoenen – {v}', 'Letnie rękawiczki na rower – {v}', 'Luvas de bicicleta de verão – {v}', 'قفازات دراجة صيفية – {v}', 'समर बाइक दस्ताने – {v}'),
'review13-14-touch-shock2':('Radhandschuhe mit Touchscreen-Funktion und Stoßdämpfung – {v}', 'Bicycle gloves with touchscreen function and shock absorption – {v}', 'Gants de vélo tactiles avec amortissement – {v}', 'Guantes de bicicleta táctiles con amortiguación – {v}', 'Guanti da bici touchscreen ammortizzanti – {v}', 'Fietshandschoenen met touchscreenfunctie en schokdemping – {v}', 'Rękawiczki na rower z funkcją dotykową i amortyzacją – {v}', 'Luvas de bicicleta táteis com amortecimento – {v}', 'قفازات دراجة تدعم شاشة اللمس وتمتص الصدمات – {v}', 'टचस्क्रीन और शॉक एब्जॉर्प्शन वाले बाइक दस्ताने – {v}'),
'review13-14-autumn-touch':('Herbst-Radhandschuhe mit Touchscreen-Funktion – {v}', 'Autumn cycling gloves with touchscreen function – {v}', 'Gants de cyclisme d’automne tactiles – {v}', 'Guantes de ciclismo de otoño táctiles – {v}', 'Guanti da ciclismo autunnali touchscreen – {v}', 'Herfstfietshandschoenen met touchscreenfunctie – {v}', 'Jesienne rękawiczki rowerowe z funkcją dotykową – {v}', 'Luvas de ciclismo de outono táteis – {v}', 'قفازات دراجات خريفية تدعم شاشة اللمس – {v}', 'ऑटम साइकिलिंग दस्ताने, टचस्क्रीन सुविधा – {v}'),
'review15-16-reflect-menjersey':('Herren-Kurzarmradtrikot mit Reflexelementen – {v}', 'Men’s short-sleeve cycling jersey with reflective elements – {v}', 'Maillot de cyclisme homme manches courtes avec éléments réfléchissants – {v}', 'Maillot de ciclismo hombre manga corta con elementos reflectantes – {v}', 'Maglia da ciclismo uomo maniche corte con elementi riflettenti – {v}', 'Heren fietsshirt korte mouwen met reflecterende elementen – {v}', 'Męska koszulka rowerowa z krótkim rękawem i odblaskami – {v}', 'Camisola ciclismo homem manga curta com elementos refletores – {v}', 'قميص دراجات رجالي قصير الأكمام بعناصر عاكسة – {v}', 'रिफ्लेक्टिव एलिमेंट वाली पुरुषों की शॉर्ट-स्लीव साइकिलिंग जर्सी – {v}'),
'review15-16-quickdry-men':('Herren-Sommertrikot kurzarm, schnelltrocknend – {v}', 'Men’s quick-drying summer cycling jersey, short sleeves – {v}', 'Maillot de cyclisme été homme manches courtes, séchage rapide – {v}', 'Maillot de ciclismo verano hombre manga corta, secado rápido – {v}', 'Maglia ciclismo estiva uomo maniche corte, asciugatura rapida – {v}', 'Heren zomers fietsshirt korte mouwen, sneldrogend – {v}', 'Męska letnia koszulka rowerowa krótkie rękawy, szybkoschnąca – {v}', 'Camisola ciclismo verão homem manga curta, secagem rápida – {v}', 'قميص دراجات صيفي رجالي قصير الأكمام سريع الجفاف – {v}', 'पुरुषों की जल्दी सूखने वाली समर शॉर्ट-स्लीव साइकिलिंग जर्सी – {v}'),
'review15-16-road-mtb-men':('Herren-Radtrikot kurzarm für MTB & Rennrad – {v}', 'Men’s short-sleeve cycling jersey for MTB & road cycling – {v}', 'Maillot homme manches courtes pour VTT et route – {v}', 'Maillot hombre manga corta para MTB y carretera – {v}', 'Maglia uomo maniche corte per MTB e strada – {v}', 'Heren fietsshirt korte mouwen voor MTB en racefiets – {v}', 'Męska koszulka z krótkim rękawem MTB i szosa – {v}', 'Camisola homem manga curta para MTB e estrada – {v}', 'قميص دراجات رجالي قصير الأكمام لـ MTB ودراجات الطريق – {v}', 'पुरुषों की MTB और रोड साइकिलिंग शॉर्ट-स्लीव जर्सी – {v}'),
'review15-16-cut3d-men':('Herren-Langarmradtrikot, 3D-Schnitt – {v}', 'Men’s long-sleeve cycling jersey, 3D cut – {v}', 'Maillot cyclisme homme manches longues, coupe 3D – {v}', 'Maillot ciclismo hombre manga larga, corte 3D – {v}', 'Maglia ciclismo uomo maniche lunghe, taglio 3D – {v}', 'Heren fietsshirt lange mouwen, 3D-pasvorm – {v}', 'Męska koszulka rowerowa długie rękawy, krój 3D – {v}', 'Camisola ciclismo homem manga longa, corte 3D – {v}', 'قميص دراجات رجالي طويل الأكمام بقصة 3D – {v}', 'पुरुषों की लॉन्ग-स्लीव साइकिलिंग जर्सी, 3D कट – {v}'),
'review15-16-light-spring':('Herren-Frühlingsradjacke, leicht – {v}', 'Men’s lightweight spring cycling jacket – {v}', 'Veste de cyclisme légère de printemps homme – {v}', 'Chaqueta de ciclismo ligera de primavera hombre – {v}', 'Giacca leggera da ciclismo primaverile uomo – {v}', 'Heren licht voorjaarsfietsjack – {v}', 'Lekka wiosenna kurtka rowerowa męska – {v}', 'Casaco leve de ciclismo de primavera homem – {v}', 'سترة دراجات رجالية خفيفة للربيع – {v}', 'पुरुषों की हल्की स्प्रिंग साइकिलिंग जैकेट – {v}'),
'review15-16-mens-bib2':('Herren-Radträgerhose kurz mit Polster – {v}', 'Men’s padded cycling bib shorts – {v}', 'Cuissard court à bretelles homme rembourré – {v}', 'Culote corto con tirantes hombre acolchado – {v}', 'Salopette corta ciclismo uomo imbottita – {v}', 'Heren korte fietsbroek met bretels en zeem – {v}', 'Męskie krótkie spodenki rowerowe na szelkach z wkładką – {v}', 'Calções de ciclismo masculinos com alças e acolchoamento – {v}', 'سروال دراجات رجالي قصير مبطن بحمالات – {v}', 'पुरुषों के पैडेड साइकिलिंग बिब शॉर्ट्स – {v}'),
'review15-16-road-quickdry':('Herren-Rennradtrikot kurzarm, schnelltrocknend – {v}', 'Men’s quick-drying road cycling jersey, short sleeves – {v}', 'Maillot route homme manches courtes, séchage rapide – {v}', 'Maillot carretera hombre manga corta, secado rápido – {v}', 'Maglia ciclismo su strada uomo maniche corte, asciugatura rapida – {v}', 'Heren racefietsshirt korte mouwen, sneldrogend – {v}', 'Męska koszulka szosowa krótkie rękawy, szybkoschnąca – {v}', 'Camisola ciclismo estrada homem manga curta, secagem rápida – {v}', 'قميص دراجات الطريق الرجالي قصير الأكمام سريع الجفاف – {v}', 'पुरुषों की जल्दी सूखने वाली रोड साइकिलिंग शॉर्ट-स्लीव जर्सी – {v}'),
'review15-16-colorblock':('Herren-Radtrikot kurzarm, Colorblock-Design – {v}', 'Men’s short-sleeve cycling jersey, colour-block design – {v}', 'Maillot cyclisme homme manches courtes, blocs de couleurs – {v}', 'Maillot ciclismo hombre manga corta, diseño de bloques de color – {v}', 'Maglia ciclismo uomo maniche corte, design a blocchi di colore – {v}', 'Heren fietsshirt korte mouwen, kleurblokontwerp – {v}', 'Męska koszulka rowerowa krótkie rękawy, bloki kolorów – {v}', 'Camisola ciclismo homem manga curta, blocos de cor – {v}', 'قميص دراجات رجالي قصير الأكمام بتصميم كتل لونية – {v}', 'पुरुषों की शॉर्ट-स्लीव साइकिलिंग जर्सी, कलर-ब्लॉक डिज़ाइन – {v}'),
'review15-16-shorts-magnet':('Herren-Radshorts, magnetischer Taillengurt, 4 Taschen – {v}', 'Men’s cycling shorts, magnetic waist strap, 4 pockets – {v}', 'Short cyclisme homme, ceinture magnétique, 4 poches – {v}', 'Pantalón corto ciclismo hombre, cinturón magnético, 4 bolsillos – {v}', 'Pantaloncini ciclismo uomo, cintura magnetica, 4 tasche – {v}', 'Heren fietsshort, magnetische tailleband, 4 zakken – {v}', 'Męskie spodenki rowerowe, magnetyczny pas, 4 kieszenie – {v}', 'Calções ciclismo homem, cinto magnético, 4 bolsos – {v}', 'سروال دراجات رجالي قصير، حزام مغناطيسي، 4 جيوب – {v}', 'पुरुषों के साइकिलिंग शॉर्ट्स, मैग्नेटिक कमर बेल्ट, 4 जेब – {v}'),
'review15-16-cable-lock120':('Kabel-Zahlenschloss 120 cm für Helme – {v}', '120 cm combination cable lock for helmets – {v}', 'Antivol câble à code 120 cm pour casques – {v}', 'Candado cable con código 120 cm para cascos – {v}', 'Lucchetto a cavo con codice 120 cm per caschi – {v}', 'Kabelcijferslot 120 cm voor helmen – {v}', 'Linka z szyfrem 120 cm do kasków – {v}', 'Cadeado de cabo com código 120 cm para capacetes – {v}', 'قفل كبل للخوذ برمز 120 cm – {v}', 'हेलमेट के लिए 120 cm कॉम्बिनेशन केबल लॉक – {v}'),
'review17-18-kids-gloves':('Kinder-Radhandschuhe kurzfinger – {v}', 'Children’s fingerless cycling gloves – {v}', 'Gants de cyclisme courts enfant – {v}', 'Guantes de ciclismo sin dedos para niños – {v}', 'Guanti da ciclismo a dita corte bambini – {v}', 'Kinderfietshandschoenen met korte vingers – {v}', 'Dziecięce rękawiczki rowerowe bez palców – {v}', 'Luvas de ciclismo sem dedos para crianças – {v}', 'قفازات دراجات للأطفال قصيرة الأصابع – {v}', 'बच्चों के फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'review17-18-shorts-men':('Herren-Radhose kurz, mit Stoßdämpfung – {v}', 'Men’s cycling shorts with shock absorption – {v}', 'Short cyclisme homme avec amortissement – {v}', 'Pantalón corto ciclismo hombre con amortiguación – {v}', 'Pantaloncini ciclismo uomo ammortizzanti – {v}', 'Heren fietsbroek kort met schokdemping – {v}', 'Męskie krótkie spodenki rowerowe z amortyzacją – {v}', 'Calções ciclismo homem com amortecimento – {v}', 'سروال دراجات رجالي قصير يمتص الصدمات – {v}', 'पुरुषों के शॉक एब्जॉर्प्शन वाले साइकिलिंग शॉर्ट्स – {v}'),
'review17-18-thermo-long':('Herren-Thermoradhose lang mit 3D-Polster – {v}', 'Men’s long thermal cycling trousers with 3D padding – {v}', 'Pantalon de cyclisme thermique long homme, rembourrage 3D – {v}', 'Pantalón largo térmico ciclismo hombre, acolchado 3D – {v}', 'Pantaloni lunghi termici ciclismo uomo, imbottitura 3D – {v}', 'Heren lange thermofietsbroek met 3D-zeem – {v}', 'Męskie długie termiczne spodnie rowerowe z wkładką 3D – {v}', 'Calças longas térmicas ciclismo homem, acolchoamento 3D – {v}', 'سروال دراجات حراري طويل للرجال ببطانة 3D – {v}', 'पुरुषों की लंबी थर्मल साइकिलिंग पैंट, 3D पैडिंग – {v}'),
'review17-18-barbag21':('Lenkertasche 2,1 L mit Schultergurt – {v}', 'Handlebar bag 2.1 L with shoulder strap – {v}', 'Sacoche de guidon 2,1 L avec bandoulière – {v}', 'Bolsa de manillar 2,1 L con correa de hombro – {v}', 'Borsa da manubrio 2,1 L con tracolla – {v}', 'Stuurtas 2,1 L met schouderriem – {v}', 'Torba na kierownicę 2,1 L z paskiem na ramię – {v}', 'Bolsa de guiador 2,1 L com alça de ombro – {v}', 'حقيبة مقود 2.1 L مع حزام كتف – {v}', 'हैंडलबार बैग 2.1 L, शोल्डर स्ट्रैप सहित – {v}'),
'review17-18-bottlebag':('Lenker-Flaschentasche – {v}', 'Handlebar bottle bag – {v}', 'Sacoche de guidon porte-bidon – {v}', 'Bolsa de manillar portabotellas – {v}', 'Borsa portaborraccia da manubrio – {v}', 'Stuur-bidontas – {v}', 'Torba na bidon na kierownicę – {v}', 'Bolsa de guiador porta-bidão – {v}', 'حقيبة زجاجة للمقود – {v}', 'हैंडलबार बोतल बैग – {v}'),
'review17-18-bromptonbag18':('Lenkertasche für Faltrad/Brompton 1,8 L – {v}', 'Handlebar bag for folding bike/Brompton 1.8 L – {v}', 'Sacoche guidon vélo pliant/Brompton 1,8 L – {v}', 'Bolsa manillar bicicleta plegable/Brompton 1,8 L – {v}', 'Borsa manubrio bici pieghevole/Brompton 1,8 L – {v}', 'Stuurtas vouwfiets/Brompton 1,8 L – {v}', 'Torba na kierownicę roweru składanego/Brompton 1,8 L – {v}', 'Bolsa guiador bicicleta dobrável/Brompton 1,8 L – {v}', 'حقيبة مقود لدراجة قابلة للطي/Brompton 1.8 L – {v}', 'फोल्डिंग बाइक/Brompton के लिए हैंडलबार बैग 1.8 L – {v}'),
'review17-18-petbag21':('Haustier-Lenkertasche für Brompton/Faltrad 21 L – {v}', 'Handlebar pet bag for Brompton/folding bike 21 L – {v}', 'Sacoche guidon pour animal, Brompton/vélo pliant 21 L – {v}', 'Bolsa manillar para mascota, Brompton/bicicleta plegable 21 L – {v}', 'Borsa manubrio per animali, Brompton/bici pieghevole 21 L – {v}', 'Stuurtas huisdier voor Brompton/vouwfiets 21 L – {v}', 'Torba na kierownicę dla zwierzęcia, Brompton/składany rower 21 L – {v}', 'Bolsa guiador para animal, Brompton/bicicleta dobrável 21 L – {v}', 'حقيبة مقود للحيوانات الأليفة لدراجة Brompton/قابلة للطي 21 L – {v}', 'Brompton/फोल्डिंग बाइक का पालतू जानवर हैंडलबार बैग 21 L – {v}'),
'review19-20-f1':('Lenkertasche Klein mit Schultergurt 2L/3,6L - SketchRide Series – {v}', 'SketchRide mini handlebar bag with shoulder strap – {v}', 'Mini sacoche de guidon SketchRide avec bandoulière – {v}', 'Minibolsa de manillar SketchRide con correa de hombro – {v}', 'Mini borsa da manubrio SketchRide con tracolla – {v}', 'SketchRide mini-stuurtas met schouderriem – {v}', 'Mini torba na kierownicę SketchRide z paskiem na ramię – {v}', 'Minibolsa de guiador SketchRide com alça de ombro – {v}', 'حقيبة مقود صغيرة SketchRide مع حزام كتف – {v}', 'SketchRide मिनी हैंडलबार बैग, शोल्डर स्ट्रैप सहित – {v}'),
'review19-20-f2':('Lenkertasche Leicht Kompakt 0,7L - SketchRide Series – {v}', 'SketchRide compact handlebar bag 0.7 L, lightweight – {v}', 'Sacoche de guidon compacte SketchRide 0,7 L, légère – {v}', 'Bolsa de manillar compacta SketchRide 0,7 L, ligera – {v}', 'Borsa da manubrio compatta SketchRide 0,7 L, leggera – {v}', 'SketchRide compacte stuurtas 0,7 L, licht – {v}', 'Kompaktowa torba na kierownicę SketchRide 0,7 L, lekka – {v}', 'Bolsa de guiador compacta SketchRide 0,7 L, leve – {v}', 'حقيبة مقود مدمجة SketchRide بسعة 0.7 L, خفيفة – {v}', 'SketchRide कॉम्पैक्ट हैंडलबार बैग 0.7 L, हल्का – {v}'),
'review19-20-f3':('Lenkertasche Wasserflaschentasche 1.5L für Trinkflaschen Ø7 cm – {v}', 'Handlebar bottle bag 1.5 L for bottles Ø7 cm – {v}', 'Sacoche porte-bidon de guidon 1,5 L pour bidons Ø7 cm – {v}', 'Bolsa portabotellas de manillar 1,5 L para botellas Ø7 cm – {v}', 'Borsa portaborraccia da manubrio 1,5 L per borracce Ø7 cm – {v}', 'Stuur-bidontas 1,5 L voor bidons Ø7 cm – {v}', 'Torba na bidon na kierownicę 1,5 L na bidony Ø7 cm – {v}', 'Bolsa porta-bidão de guiador 1,5 L para garrafas Ø7 cm – {v}', 'حقيبة زجاجة للمقود 1.5 L لزجاجات قطرها 7 cm – {v}', 'हैंडलबार बोतल बैग 1.5 L, Ø7 cm बोतलों के लिए – {v}'),
'review19-20-f4':('Magnetische Oberrohrtasche 100% Wasserdicht – {v}', 'Magnetic top-tube bag, 100% waterproof (retailer specification) – {v}', 'Sacoche magnétique de tube supérieur, 100 % étanche (selon le marchand) – {v}', 'Bolsa magnética de tubo superior, 100 % impermeable (según el vendedor) – {v}', 'Borsa magnetica da tubo superiore, 100% impermeabile (secondo il venditore) – {v}', 'Magnetische bovenbuistas, 100% waterdicht (volgens verkoper) – {v}', 'Magnetyczna torba na górną rurę ramy, 100% wodoodporna (wg sprzedawcy) – {v}', 'Bolsa magnética de tubo superior, 100% impermeável (segundo o vendedor) – {v}', 'حقيبة مغناطيسية للأنبوب العلوي للدراجة, مقاومة للماء 100% حسب التاجر – {v}', 'मैग्नेटिक टॉप-ट्यूब बैग, 100% वाटरप्रूफ (विक्रेता के अनुसार) – {v}'),
'review19-20-f5':('Motorrad Reisetasche 100 % wasserdicht 20L / 40L / 55L – {v}', 'Motorcycle travel bag, 100% waterproof (retailer specification) – {v}', 'Sac de voyage pour moto, 100 % étanche (selon le marchand) – {v}', 'Bolsa de viaje para moto, 100 % impermeable (según el vendedor) – {v}', 'Borsa da viaggio per moto, 100% impermeabile (secondo il venditore) – {v}', 'Motorreistas, 100% waterdicht (volgens verkoper) – {v}', 'Torba podróżna motocyklowa, 100% wodoodporna (wg sprzedawcy) – {v}', 'Bolsa de viagem para motociclo, 100% impermeável (segundo o vendedor) – {v}', 'حقيبة سفر للدراجة النارية, مقاومة للماء 100% حسب التاجر – {v}', 'मोटरसाइकिल ट्रैवल बैग, 100% वाटरप्रूफ (विक्रेता के अनुसार) – {v}'),
'review19-20-f6':('Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche – {v}', 'Men’s short-sleeve MTB jersey with magnetic chest pocket – {v}', 'Maillot VTT homme manches courtes, poche poitrine magnétique – {v}', 'Maillot MTB hombre manga corta con bolsillo magnético en el pecho – {v}', 'Maglia MTB uomo maniche corte con tasca pettorale magnetica – {v}', 'Heren MTB-shirt korte mouwen met magnetische borstzak – {v}', 'Męska koszulka MTB z krótkim rękawem i magnetyczną kieszenią piersiową – {v}', 'Camisola MTB homem manga curta com bolso magnético no peito – {v}', 'قميص دراجات جبلية MTB رجالي قصير الأكمام بجيب صدر مغناطيسي – {v}', 'पुरुषों की शॉर्ट-स्लीव MTB जर्सी, मैग्नेटिक चेस्ट पॉकेट सहित – {v}'),
'review19-20-f7':('MT200 27.5E MTB – {v}', 'MT200 27.5E mountain bike – {v}', 'VTT MT200 27.5E – {v}', 'Bicicleta de montaña MT200 27.5E – {v}', 'Mountain bike MT200 27.5E – {v}', 'MT200 27.5E mountainbike – {v}', 'Rower górski MT200 27.5E – {v}', 'Bicicleta de montanha MT200 27.5E – {v}', 'دراجة جبلية MT200 27.5E – {v}', 'MT200 27.5E माउंटेन बाइक – {v}'),
'review19-20-f8':('MT400 29 Zoll MTB – {v}', 'MT400 mountain bike 29 in – {v}', 'VTT MT400 29 po – {v}', 'Bicicleta de montaña MT400 29 pulg. – {v}', 'Mountain bike MT400 29 pollici – {v}', 'MT400 mountainbike 29 inch – {v}', 'Rower górski MT400 29 cali – {v}', 'Bicicleta de montanha MT400 29 pol. – {v}', 'دراجة جبلية MT400 مقاس 29 بوصة – {v}', 'MT400 माउंटेन बाइक 29 इंच – {v}'),
'review19-20-f9':('Neon Gelb Jacke Regenjacke Leicht Wasserdicht 0-15° Herren/Damen – {v}', 'Neon-yellow unisex rain jacket 0–15°, lightweight, waterproof – {v}', 'Veste de pluie unisexe jaune fluo 0–15°, légère, étanche – {v}', 'Chaqueta de lluvia unisex amarillo neón 0–15°, ligera, impermeable – {v}', 'Giacca antipioggia unisex giallo neon 0–15°, leggera, impermeabile – {v}', 'Neongeel uniseks regenjack 0–15°, licht, waterdicht – {v}', 'Neonowożółta kurtka przeciwdeszczowa unisex 0–15°, lekka, wodoodporna – {v}', 'Casaco de chuva unissexo amarelo néon 0–15°, leve, impermeável – {v}', 'سترة مطر للجنسين أصفر نيون 0–15°, خفيفة ومقاومة للماء – {v}', 'निऑन पीली यूनिसेक्स रेन जैकेट 0–15°, हल्की, वाटरप्रूफ – {v}'),
'review19-20-f10':('Oberrohrtasche 0,8L Leicht für Klapprad Falträder – {v}', 'Top-tube bag 0.8 L for folding bicycles, lightweight – {v}', 'Sacoche de tube supérieur 0,8 L pour vélos pliants, légère – {v}', 'Bolsa de tubo superior, 0,8 L para bicicletas plegables, ligera – {v}', 'Borsa da tubo superiore 0,8 L per bici pieghevoli, leggera – {v}', 'Bovenbuistas 0,8 L voor vouwfietsen, licht – {v}', 'Torba na górną rurę ramy 0,8 L do rowerów składanych, lekka – {v}', 'Bolsa de tubo superior 0,8 L para bicicletas dobráveis, leve – {v}', 'حقيبة للأنبوب العلوي للدراجات القابلة للطي 0.8 L, خفيفة – {v}', 'फोल्डिंग साइकिल की टॉप-ट्यूब बैग 0.8 L, हल्का – {v}'),
'review21-22-f1':('Oberrohrtasche Rahmentasche 0,8L - SketchRide Series – {v}', 'SketchRide top-tube frame bag 0.8 L – {v}', 'Sacoche de cadre supérieure SketchRide 0,8 L – {v}', 'Bolsa de tubo superior SketchRide 0,8 L – {v}', 'Borsa da tubo superiore SketchRide 0,8 L – {v}', 'SketchRide bovenbuistas 0,8 L – {v}', 'Torba na górną rurę ramy SketchRide 0,8 L – {v}', 'Bolsa de quadro superior SketchRide 0,8 L – {v}', 'حقيبة للأنبوب العلوي للدراجة SketchRide سعة 0.8 L – {v}', 'SketchRide टॉप-ट्यूब फ्रेम बैग 0.8 L – {v}'),
'review21-22-f2':('Oberrohrtasche Rahmentasche mit Schultergurt – {v}', 'Top-tube frame bag with shoulder strap – {v}', 'Sacoche de cadre supérieure avec bandoulière – {v}', 'Bolsa de tubo superior con correa de hombro – {v}', 'Borsa da tubo superiore con tracolla – {v}', 'Bovenbuistas met schouderriem – {v}', 'Torba na górną rurę ramy z paskiem na ramię – {v}', 'Bolsa de quadro superior com alça de ombro – {v}', 'حقيبة للأنبوب العلوي للدراجة مع حزام كتف – {v}', 'टॉप-ट्यूब फ्रेम बैग, शोल्डर स्ट्रैप सहित – {v}'),
'review21-22-f3':('Pferdeschwanz Kappe UV-Schutz Sommer Unisex – {v}', 'Unisex summer cap with ponytail opening, UV protection (retailer specification) – {v}', 'Casquette d’été unisexe avec ouverture pour queue-de-cheval, protection UV (selon le marchand) – {v}', 'Gorra de verano unisex con abertura para coleta, protección UV (según el vendedor) – {v}', 'Cappellino estivo unisex con apertura per coda di cavallo, protezione UV (secondo il venditore) – {v}', 'Uniseks zomerpet met opening voor paardenstaart, UV-bescherming (volgens verkoper) – {v}', 'Letnia czapka unisex z otworem na kucyk, ochrona UV (wg sprzedawcy) – {v}', 'Boné de verão unissexo com abertura para rabo de cavalo, proteção UV (segundo o vendedor) – {v}', 'قبعة صيفية للجنسين بفتحة لذيل الحصان, حماية UV حسب التاجر – {v}', 'पोनीटेल ओपनिंग वाली यूनिसेक्स समर कैप, UV सुरक्षा (विक्रेता के अनुसार) – {v}'),
'review21-22-f4':('PGZ-RH 1.0 Rennrad – {v}', 'PGZ-RH 1.0 road bike – {v}', 'Vélo de route PGZ-RH 1.0 – {v}', 'Bicicleta de carretera PGZ-RH 1.0 – {v}', 'Bici da corsa PGZ-RH 1.0 – {v}', 'PGZ-RH 1.0 racefiets – {v}', 'Rower szosowy PGZ-RH 1.0 – {v}', 'Bicicleta de estrada PGZ-RH 1.0 – {v}', 'دراجة طريق PGZ-RH 1.0 – {v}', 'PGZ-RH 1.0 रोड बाइक – {v}'),
'review21-22-f5':('PGZ-RH 1.5 Rennrad – {v}', 'PGZ-RH 1.5 road bike – {v}', 'Vélo de route PGZ-RH 1.5 – {v}', 'Bicicleta de carretera PGZ-RH 1.5 – {v}', 'Bici da corsa PGZ-RH 1.5 – {v}', 'PGZ-RH 1.5 racefiets – {v}', 'Rower szosowy PGZ-RH 1.5 – {v}', 'Bicicleta de estrada PGZ-RH 1.5 – {v}', 'دراجة طريق PGZ-RH 1.5 – {v}', 'PGZ-RH 1.5 रोड बाइक – {v}'),
'review21-22-f6':('PGZ-RH 2.0 Rennrad – {v}', 'PGZ-RH 2.0 road bike – {v}', 'Vélo de route PGZ-RH 2.0 – {v}', 'Bicicleta de carretera PGZ-RH 2.0 – {v}', 'Bici da corsa PGZ-RH 2.0 – {v}', 'PGZ-RH 2.0 racefiets – {v}', 'Rower szosowy PGZ-RH 2.0 – {v}', 'Bicicleta de estrada PGZ-RH 2.0 – {v}', 'دراجة طريق PGZ-RH 2.0 – {v}', 'PGZ-RH 2.0 रोड बाइक – {v}'),
'review21-22-f7':('Polarisierte Fahrradbrille der Shadow Serie (UV400) – {v}', 'Shadow series polarised cycling glasses, UV400 – {v}', 'Lunettes de cyclisme polarisées Shadow, UV400 – {v}', 'Gafas de ciclismo polarizadas Shadow, UV400 – {v}', 'Occhiali da ciclismo polarizzati Shadow, UV400 – {v}', 'Shadow gepolariseerde fietsbril, UV400 – {v}', 'Okulary rowerowe polaryzacyjne Shadow, UV400 – {v}', 'Óculos de ciclismo polarizados Shadow, UV400 – {v}', 'نظارات دراجات Shadow مستقطبة UV400 – {v}', 'Shadow पोलराइज़्ड साइकिलिंग चश्मा UV400 – {v}'),
'review21-22-f8':('Polarisierte Fahrradbrille mit 4 Wechselgläsern – {v}', 'Polarised cycling glasses with 4 interchangeable lenses – {v}', 'Lunettes de cyclisme polarisées avec 4 verres interchangeables – {v}', 'Gafas de ciclismo polarizadas con 4 lentes intercambiables – {v}', 'Occhiali da ciclismo polarizzati con 4 lenti intercambiabili – {v}', 'Gepolariseerde fietsbril met 4 verwisselbare lenzen – {v}', 'Polaryzacyjne okulary rowerowe z 4 wymiennymi soczewkami – {v}', 'Óculos de ciclismo polarizados com 4 lentes intercambiáveis – {v}', 'نظارات دراجات مستقطبة مع 4 عدسات قابلة للتبديل – {v}', '4 बदलने योग्य लेंस वाला पोलराइज़्ड साइकिलिंग चश्मा – {v}'),
'review21-22-f9':('Polarisierte Fahrradbrille mit Verstellbaren Bügeln – {v}', 'Polarised cycling glasses with adjustable temples – {v}', 'Lunettes de cyclisme polarisées à branches réglables – {v}', 'Gafas de ciclismo polarizadas con patillas ajustables – {v}', 'Occhiali da ciclismo polarizzati con aste regolabili – {v}', 'Gepolariseerde fietsbril met verstelbare pootjes – {v}', 'Polaryzacyjne okulary rowerowe z regulowanymi zausznikami – {v}', 'Óculos de ciclismo polarizados com hastes ajustáveis – {v}', 'نظارات دراجات مستقطبة بأذرع قابلة للضبط – {v}', 'एडजस्टेबल टेंपल वाला पोलराइज़्ड साइकिलिंग चश्मा – {v}'),
'review21-22-f10':('Polarisierte Sport- und Fahrradbrille für Kinder – {v}', 'Children’s polarised sport and cycling glasses – {v}', 'Lunettes de sport et cyclisme polarisées enfant – {v}', 'Gafas deportivas y de ciclismo polarizadas para niños – {v}', 'Occhiali sportivi e da ciclismo polarizzati per bambini – {v}', 'Gepolariseerde kinder-sport- en fietsbril – {v}', 'Dziecięce polaryzacyjne okulary sportowe i rowerowe – {v}', 'Óculos infantis desportivos e de ciclismo polarizados – {v}', 'نظارات رياضية ودراجات مستقطبة للأطفال – {v}', 'बच्चों का पोलराइज़्ड स्पोर्ट्स और साइकिलिंग चश्मा – {v}'),
'review21-22-f11':('Polarisierte Sport-Sonnenbrille für den Outdoorsport – {v}', 'Outdoor sports sunglasses – {v}', 'Lunettes de soleil de sport outdoor – {v}', 'Gafas de sol deportivas para exteriores – {v}', 'Occhiali da sole sportivi outdoor – {v}', 'Outdoor sportzonnebril – {v}', 'Sportowe okulary przeciwsłoneczne outdoor – {v}', 'Óculos de sol desportivos para exterior – {v}', 'نظارات شمسية رياضية للهواء الطلق – {v}', 'आउटडोर स्पोर्ट्स धूप का चश्मा – {v}'),
'review21-22-f12':('Polarisierte Sportsonnenbrille SP394 Ultralight & UV400 – {v}', 'SP394 lightweight polarised sport sunglasses, UV400 – {v}', 'Lunettes sportives polarisées légères SP394, UV400 – {v}', 'Gafas deportivas polarizadas ligeras SP394, UV400 – {v}', 'Occhiali sportivi polarizzati leggeri SP394, UV400 – {v}', 'SP394 lichte gepolariseerde sportzonnebril, UV400 – {v}', 'Lekkie polaryzacyjne okulary sportowe SP394, UV400 – {v}', 'Óculos desportivos polarizados leves SP394, UV400 – {v}', 'نظارات شمسية رياضية خفيفة مستقطبة SP394 UV400 – {v}', 'SP394 हल्का पोलराइज़्ड स्पोर्ट्स धूप का चश्मा UV400 – {v}'),
'review21-22-f13':('Polarisierte Ultraleichte Fahrradbrille in 4 Farben – {v}', 'Ultralight polarised cycling glasses – {v}', 'Lunettes de cyclisme ultralégères polarisées – {v}', 'Gafas de ciclismo ultraligeras polarizadas – {v}', 'Occhiali da ciclismo ultraleggeri polarizzati – {v}', 'Ultralichte gepolariseerde fietsbril – {v}', 'Ultralekkie polaryzacyjne okulary rowerowe – {v}', 'Óculos de ciclismo ultraleves polarizados – {v}', 'نظارات دراجات خفيفة جداً مستقطبة – {v}', 'अल्ट्रालाइट पोलराइज़्ड साइकिलिंग चश्मा – {v}'),
'review21-22-f14':('Polarisierte Unisex Fahrradbrille mit Wechsel-Nasenpads – {v}', 'Unisex polarised cycling glasses with interchangeable nose pads – {v}', 'Lunettes de cyclisme polarisées unisexes à plaquettes nasales interchangeables – {v}', 'Gafas de ciclismo polarizadas unisex con almohadillas nasales intercambiables – {v}', 'Occhiali da ciclismo polarizzati unisex con naselli intercambiabili – {v}', 'Uniseks gepolariseerde fietsbril met verwisselbare neuspads – {v}', 'Polaryzacyjne okulary rowerowe unisex z wymiennymi noskami – {v}', 'Óculos de ciclismo polarizados unissexo com apoios nasais intercambiáveis – {v}', 'نظارات دراجات مستقطبة للجنسين مع وسادات أنف قابلة للتبديل – {v}', 'बदलने योग्य नोज़ पैड वाला यूनिसेक्स पोलराइज़्ड साइकिलिंग चश्मा – {v}'),
'review21-22-f15':('Qunature 25L Wanderrucksack atmungsaktiv - mit abnehmbarer Tasche & Seitenzugang – {v}', 'Qunature hiking backpack 25 L with detachable pouch and side access, breathable – {v}', 'Sac à dos de randonnée Qunature 25 L avec pochette amovible et accès latéral, respirant – {v}', 'Mochila senderismo Qunature 25 L con bolsa extraíble y acceso lateral, transpirable – {v}', 'Zaino da trekking Qunature 25 L con borsa rimovibile e accesso laterale, traspirante – {v}', 'Qunature wandelrugzak 25 L met afneembaar tasje en zijtoegang, ademend – {v}', 'Plecak turystyczny Qunature 25 L z odpinaną saszetką i dostępem bocznym, oddychający – {v}', 'Mochila de caminhada Qunature 25 L com bolsa removível e acesso lateral, respirável – {v}', 'حقيبة ظهر للمشي Qunature 25 L بجيب قابل للفصل ومدخل جانبي, قابلة للتهوية – {v}', 'Qunature हाइकिंग बैकपैक 25 L, अलग होने वाला पाउच और साइड एक्सेस, ब्रेथेबल – {v}'),
'review21-22-f16':('Qunature 3D Hüftpolster Crash-Pad Gepolsterte Shorts – {v}', 'Qunature padded shorts with 3D hip pads – {v}', 'Short rembourré Qunature avec coussinets de hanche 3D – {v}', 'Pantalón corto acolchado Qunature con almohadillas de cadera 3D – {v}', 'Pantaloncini imbottiti Qunature con protezioni fianco 3D – {v}', 'Qunature gevoerde shorts met 3D-heuppads – {v}', 'Spodenki z wyściółką Qunature i poduszkami biodrowymi 3D – {v}', 'Calções acolchoados Qunature com almofadas de anca 3D – {v}', 'سروال قصير مبطن Qunature بوسادات ورك 3D – {v}', 'Qunature 3D हिप पैड वाले पैडेड शॉर्ट्स – {v}'),
'review21-22-f17':('Qunature 3D Hüftpolster Protektorenhose mit EVA Crash Pad – {v}', 'Qunature 3D hip-padded trousers with EVA pads – {v}', 'Pantalon Qunature à rembourrage de hanche 3D avec coussinets EVA – {v}', 'Pantalón Qunature con almohadillas de cadera 3D de EVA – {v}', 'Pantaloni Qunature con imbottitura fianchi 3D e inserti EVA – {v}', 'Qunature broek met 3D-heuppads en EVA-pads – {v}', 'Spodnie Qunature z wkładkami biodrowymi 3D i wkładkami EVA – {v}', 'Calças Qunature com almofadas de anca 3D e inserções EVA – {v}', 'سروال Qunature بوسادات ورك 3D ووسادات EVA – {v}', 'Qunature 3D हिप-पैड वाली पैंट, EVA पैड सहित – {v}'),
'review23-24-f2':('Qunature Camping Box Faltbar Organizer – {v}', 'Qunature Folding camping storage box – {v}', 'Qunature Boîte de rangement de camping pliante – {v}', 'Qunature Caja organizadora plegable de camping – {v}', 'Qunature Contenitore da campeggio pieghevole – {v}', 'Qunature Opvouwbare campingopbergbox – {v}', 'Qunature Składany organizer campingowy – {v}', 'Qunature Caixa organizadora de campismo dobrável – {v}', 'Qunature صندوق تنظيم للتخييم قابل للطي – {v}', 'Qunature फोल्डिंग कैंपिंग स्टोरेज बॉक्स – {v}'),
'review23-24-f3':('Qunature Fahrrad Lenkerhalter – {v}', 'Qunature Bicycle handlebar mount – {v}', 'Qunature Support de guidon vélo – {v}', 'Qunature Soporte de manillar de bicicleta – {v}', 'Qunature Supporto da manubrio bici – {v}', 'Qunature Fietsstuurhouder – {v}', 'Qunature Uchwyt na kierownicę rowerową – {v}', 'Qunature Suporte de guiador de bicicleta – {v}', 'Qunature حامل مقود دراجة – {v}', 'Qunature साइकिल हैंडलबार माउंट – {v}'),
'review23-24-f4':('Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung – {v}', 'Qunature Waterproof frame bag with outer pocket and hydration-system port – {v}', 'Qunature Sacoche de cadre étanche avec poche extérieure et ouverture pour système d’hydratation – {v}', 'Qunature Bolsa de cuadro impermeable con bolsillo exterior y abertura para sistema de hidratación – {v}', 'Qunature Borsa da telaio impermeabile con tasca esterna e passaggio per sistema di idratazione – {v}', 'Qunature Waterdichte frametas met buitenvak en opening voor drinksysteem – {v}', 'Qunature Wodoodporna torba na ramę z kieszenią zewnętrzną i otworem na system nawadniania – {v}', 'Qunature Bolsa de quadro impermeável com bolso exterior e abertura para sistema de hidratação – {v}', 'Qunature حقيبة إطار مقاومة للماء بجيب خارجي وفتحة لنظام الشرب – {v}', 'Qunature बाहरी जेब और हाइड्रेशन सिस्टम पोर्ट वाला वाटरप्रूफ फ्रेम बैग – {v}'),
'review23-24-f5':('Qunature Faltbare Isoliertasche – {v}', 'Qunature Foldable insulated bag – {v}', 'Qunature Sac isotherme pliable – {v}', 'Qunature Bolsa isotérmica plegable – {v}', 'Qunature Borsa termica pieghevole – {v}', 'Qunature Opvouwbare isolatietas – {v}', 'Qunature Składana torba termiczna – {v}', 'Qunature Bolsa térmica dobrável – {v}', 'Qunature حقيبة عازلة قابلة للطي – {v}', 'Qunature फोल्डेबल इंसुलेटेड बैग – {v}'),
'review23-24-f6':('Qunature Faltbare Trinkflasche aus Silikon – {v}', 'Qunature Foldable silicone drinking bottle – {v}', 'Qunature Gourde pliable en silicone – {v}', 'Qunature Botella plegable de silicona – {v}', 'Qunature Borraccia pieghevole in silicone – {v}', 'Qunature Opvouwbare siliconen drinkfles – {v}', 'Qunature Składana silikonowa butelka na napoje – {v}', 'Qunature Garrafa de silicone dobrável – {v}', 'Qunature زجاجة شرب سيليكون قابلة للطي – {v}', 'Qunature फोल्डेबल सिलिकॉन ड्रिंकिंग बोतल – {v}'),
'review23-24-f7':('Qunature Faltbarer Campingstuhl – {v}', 'Qunature Folding camping chair – {v}', 'Qunature Chaise de camping pliante – {v}', 'Qunature Silla plegable de camping – {v}', 'Qunature Sedia da campeggio pieghevole – {v}', 'Qunature Opvouwbare campingstoel – {v}', 'Qunature Składane krzesło campingowe – {v}', 'Qunature Cadeira de campismo dobrável – {v}', 'Qunature كرسي تخييم قابل للطي – {v}', 'Qunature फोल्डिंग कैंपिंग कुर्सी – {v}'),
'review23-24-f8':('Qunature Faltbarer Sonnenhut – {v}', 'Qunature Foldable sun hat – {v}', 'Qunature Chapeau de soleil pliable – {v}', 'Qunature Sombrero de sol plegable – {v}', 'Qunature Cappello da sole pieghevole – {v}', 'Qunature Opvouwbare zonnehoed – {v}', 'Qunature Składany kapelusz przeciwsłoneczny – {v}', 'Qunature Chapéu de sol dobrável – {v}', 'Qunature قبعة شمس قابلة للطي – {v}', 'Qunature फोल्डेबल सन हैट – {v}'),
'review23-24-f9':('Qunature Jungen Skisocken Kinder Thermosocken – {v}', 'Qunature Boys’ thermal ski socks – {v}', 'Qunature Chaussettes de ski thermiques garçon – {v}', 'Qunature Calcetines térmicos de esquí para niños – {v}', 'Qunature Calze termiche da sci per bambini – {v}', 'Qunature Thermische jongensskisokken – {v}', 'Qunature Chłopięce termiczne skarpety narciarskie – {v}', 'Qunature Meias térmicas de esqui para rapazes – {v}', 'Qunature جوارب تزلج حرارية للأولاد – {v}', 'Qunature लड़कों के थर्मल स्की मोज़े – {v}'),
'review23-24-f10':('Qunature Kinderrucksack 8L mit Hirsch-Design Wasserdicht 6-10 Jahre – {v}', 'Qunature Children’s waterproof backpack 8 L, deer design, ages 6–10 – {v}', 'Qunature Sac à dos enfant étanche 8 L, motif cerf, 6–10 ans – {v}', 'Qunature Mochila infantil impermeable 8 L, diseño de ciervo, 6–10 años – {v}', 'Qunature Zaino impermeabile bambini 8 L, motivo cervo, 6–10 anni – {v}', 'Qunature Waterdichte kinderrugzak 8 L, hertenmotief, 6–10 jaar – {v}', 'Qunature Wodoodporny plecak dziecięcy 8 L, motyw jelenia, 6–10 lat – {v}', 'Qunature Mochila infantil impermeável 8 L, motivo veado, 6–10 anos – {v}', 'Qunature حقيبة ظهر أطفال مقاومة للماء 8 L بتصميم غزال، عمر 6–10 سنوات – {v}', 'Qunature हिरण डिज़ाइन वाला वाटरप्रूफ बच्चों का बैकपैक 8 L, उम्र 6–10 वर्ष – {v}'),
'review23-24-f11':('Qunature Leichter Outdoor Rucksack – {v}', 'Qunature Lightweight outdoor backpack – {v}', 'Qunature Sac à dos outdoor léger – {v}', 'Qunature Mochila ligera para exteriores – {v}', 'Qunature Zaino outdoor leggero – {v}', 'Qunature Lichte outdoorrugzak – {v}', 'Qunature Lekki plecak outdoorowy – {v}', 'Qunature Mochila leve para exterior – {v}', 'Qunature حقيبة ظهر خفيفة للأنشطة الخارجية – {v}', 'Qunature हल्का आउटडोर बैकपैक – {v}'),
'review23-24-f12':('Qunature Lenkertasche 6L/12L Wasserdicht & Leicht – {v}', 'Qunature Lightweight waterproof handlebar bag – {v}', 'Qunature Sacoche de guidon légère et étanche – {v}', 'Qunature Bolsa de manillar ligera e impermeable – {v}', 'Qunature Borsa da manubrio leggera e impermeabile – {v}', 'Qunature Lichte waterdichte stuurtas – {v}', 'Qunature Lekka wodoodporna torba na kierownicę – {v}', 'Qunature Bolsa de guiador leve e impermeável – {v}', 'Qunature حقيبة مقود خفيفة مقاومة للماء – {v}', 'Qunature हल्का वाटरप्रूफ हैंडलबार बैग – {v}'),
'review23-24-f13':('Qunature Mini Elektrische Luftpumpe, Tragbare Ultraleichte 45g Pump mit USB Schnellladung 5 Luftdüse – {v}', 'Qunature Mini electric air pump 45 g, USB charging, 5 nozzles, portable, ultralight, fast USB charging (retailer specification) – {v}', 'Qunature Mini pompe électrique 45 g, recharge USB, 5 embouts, portable, ultralégère, recharge USB rapide (selon le marchand) – {v}', 'Qunature Minibomba eléctrica 45 g, carga USB, 5 boquillas, portátil, ultraligera, carga USB rápida (según el vendedor) – {v}', 'Qunature Minipompa elettrica 45 g, ricarica USB, 5 ugelli, portatile, ultraleggera, ricarica USB rapida (secondo il venditore) – {v}', 'Qunature Elektrische minipomp 45 g, USB-opladen, 5 mondstukken, draagbaar, ultralicht, snel USB-laden (volgens verkoper) – {v}', 'Qunature Mini pompka elektryczna 45 g, ładowanie USB, 5 końcówek, przenośna, ultralekka, szybkie ładowanie USB (wg sprzedawcy) – {v}', 'Qunature Minibomba elétrica 45 g, carregamento USB, 5 bocais, portátil, ultraleve, carregamento USB rápido (segundo o vendedor) – {v}', 'Qunature مضخة هواء كهربائية صغيرة 45 g، شحن USB، 5 فوهات, محمولة وخفيفة جداً وشحن USB سريع حسب التاجر – {v}', 'Qunature मिनी इलेक्ट्रिक एयर पंप 45 g, USB चार्जिंग, 5 नोज़ल, पोर्टेबल, अल्ट्रालाइट, तेज USB चार्जिंग (विक्रेता के अनुसार) – {v}'),
'review23-24-f14':('Qunature Mini Luftpumpe Elektrisch – {v}', 'Qunature Mini electric air pump – {v}', 'Qunature Mini pompe à air électrique – {v}', 'Qunature Minibomba de aire eléctrica – {v}', 'Qunature Minipompa elettrica – {v}', 'Qunature Elektrische miniluchtpomp – {v}', 'Qunature Elektryczna minipompka – {v}', 'Qunature Minibomba de ar elétrica – {v}', 'Qunature مضخة هواء كهربائية صغيرة – {v}', 'Qunature मिनी इलेक्ट्रिक एयर पंप – {v}'),
'review23-24-f15':('Qunature Skihandschuhe wasserdicht – {v}', 'Qunature Waterproof ski gloves – {v}', 'Qunature Gants de ski étanches – {v}', 'Qunature Guantes de esquí impermeables – {v}', 'Qunature Guanti da sci impermeabili – {v}', 'Qunature Waterdichte skihandschoenen – {v}', 'Qunature Wodoodporne rękawice narciarskie – {v}', 'Qunature Luvas de esqui impermeáveis – {v}', 'Qunature قفازات تزلج مقاومة للماء – {v}', 'Qunature वाटरप्रूफ स्की दस्ताने – {v}'),
'review23-24-f16':('Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle – {v}', 'Qunature Children’s merino-wool thermal ski socks, 1 pair – {v}', 'Qunature Chaussettes de ski thermiques enfant en laine mérinos, 1 paire – {v}', 'Qunature Calcetines térmicos de esquí infantiles de lana merina, 1 par – {v}', 'Qunature Calze termiche da sci bambini in lana merino, 1 paio – {v}', 'Qunature Thermische kinderskisokken van merinowol, 1 paar – {v}', 'Qunature Dziecięce termiczne skarpety narciarskie z wełny merino, 1 para – {v}', 'Qunature Meias térmicas de esqui para crianças em lã merino, 1 par – {v}', 'Qunature جوارب تزلج حرارية للأطفال من صوف الميرينو، زوج واحد – {v}', 'Qunature बच्चों के मेरिनो ऊन के थर्मल स्की मोज़े, 1 जोड़ी – {v}'),
'review23-24-f17':('Qunature Sturmhaube Herbst Winter Balaclava für Outdoorsports Unisex – {v}', 'Qunature Unisex autumn/winter outdoor balaclava – {v}', 'Qunature Cagoule unisexe de plein air automne/hiver – {v}', 'Qunature Pasamontañas unisex de exterior otoño/invierno – {v}', 'Qunature Passamontagna outdoor unisex autunno/inverno – {v}', 'Qunature Uniseks outdoorbivakmuts herfst/winter – {v}', 'Qunature Kominiarka unisex outdoor jesień/zima – {v}', 'Qunature Balaclava unissexo exterior outono/inverno – {v}', 'Qunature قناع رأس للجنسين للأنشطة الخارجية في الخريف والشتاء – {v}', 'Qunature यूनिसेक्स ऑटम/विंटर आउटडोर बालाक्लावा – {v}'),
'review23-24-f18':('Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske – {v}', 'Qunature Windproof thermal winter balaclava – {v}', 'Qunature Cagoule thermique coupe-vent d’hiver – {v}', 'Qunature Pasamontañas térmico cortavientos de invierno – {v}', 'Qunature Passamontagna termico antivento invernale – {v}', 'Qunature Winddichte thermische winterbivakmuts – {v}', 'Qunature Termiczna wiatroszczelna kominiarka zimowa – {v}', 'Qunature Balaclava térmica corta-vento de inverno – {v}', 'Qunature قناع رأس حراري شتوي مقاوم للرياح – {v}', 'Qunature विंडप्रूफ थर्मल विंटर बालाक्लावा – {v}'),
'review25-26-f2':('Qunature Thermotasche für Trinkflaschen – {v}', 'Qunature Insulated bottle bag – {v}', 'Qunature Sac isotherme pour gourde – {v}', 'Qunature Bolsa isotérmica para botella – {v}', 'Qunature Borsa termica per borraccia – {v}', 'Qunature Isolatietas voor drinkfles – {v}', 'Qunature Torba termiczna na bidon – {v}', 'Qunature Bolsa térmica para garrafa – {v}', 'Qunature حقيبة عازلة لزجاجة الشرب – {v}', 'Qunature इंसुलेटेड बोतल बैग – {v}'),
'review25-26-f3':('Qunature Top Tube Bag – {v}', 'Qunature Top-tube bag – {v}', 'Qunature Sacoche de cadre supérieure – {v}', 'Qunature Bolsa de tubo superior – {v}', 'Qunature Borsa da tubo superiore – {v}', 'Qunature Bovenbuistas – {v}', 'Qunature Torba na górną rurę ramy – {v}', 'Qunature Bolsa de quadro superior – {v}', 'Qunature حقيبة للأنبوب العلوي للدراجة – {v}', 'Qunature टॉप-ट्यूब बैग – {v}'),
'review25-26-f4':('Qunature Trekkingrucksack 35L Wasserdicht Outdoor Rucksack – {v}', 'Qunature Waterproof trekking backpack 35 L – {v}', 'Qunature Sac à dos de trekking étanche 35 L – {v}', 'Qunature Mochila de trekking impermeable 35 L – {v}', 'Qunature Zaino da trekking impermeabile 35 L – {v}', 'Qunature Waterdichte trekkingrugzak 35 L – {v}', 'Qunature Wodoodporny plecak trekkingowy 35 L – {v}', 'Qunature Mochila de trekking impermeável 35 L – {v}', 'Qunature حقيبة ظهر للرحلات مقاومة للماء 35 L – {v}', 'Qunature वाटरप्रूफ ट्रेकिंग बैकपैक 35 L – {v}'),
'review25-26-f5':('Qunature Trekkingstöcke Aluminium EVA Griff – {v}', 'Qunature Aluminium trekking poles with EVA grips – {v}', 'Qunature Bâtons de randonnée en aluminium avec poignées EVA – {v}', 'Qunature Bastones de trekking de aluminio con empuñaduras EVA – {v}', 'Qunature Bastoncini da trekking in alluminio con impugnature EVA – {v}', 'Qunature Aluminium trekkingstokken met EVA-grepen – {v}', 'Qunature Aluminiowe kije trekkingowe z uchwytami EVA – {v}', 'Qunature Bastões de caminhada em alumínio com punhos EVA – {v}', 'Qunature عصي مشي ألمنيوم بمقابض EVA – {v}', 'Qunature EVA ग्रिप वाले एल्यूमिनियम ट्रेकिंग पोल – {v}'),
'review25-26-f6':('Qunature Trekkingstöcke Faltbar EVA Anti-Rutsch-Griff – {v}', 'Qunature Folding trekking poles with EVA non-slip grips – {v}', 'Qunature Bâtons de randonnée pliables avec poignées EVA antidérapantes – {v}', 'Qunature Bastones de trekking plegables con empuñaduras EVA antideslizantes – {v}', 'Qunature Bastoncini trekking pieghevoli con impugnature EVA antiscivolo – {v}', 'Qunature Opvouwbare trekkingstokken met EVA-antislipgrepen – {v}', 'Qunature Składane kije trekkingowe z antypoślizgowymi uchwytami EVA – {v}', 'Qunature Bastões de caminhada dobráveis com punhos EVA antiderrapantes – {v}', 'Qunature عصي مشي قابلة للطي بمقابض EVA مانعة للانزلاق – {v}', 'Qunature EVA एंटी-स्लिप ग्रिप वाले फोल्डिंग ट्रेकिंग पोल – {v}'),
'review25-26-f7':('Qunature Universelle Outdoor-Spanngurte - Verlängerbar & Extrem Belastbar – {v}', 'Qunature Adjustable outdoor fastening straps, extendable, heavy-duty (retailer description) – {v}', 'Qunature Sangles de fixation outdoor réglables, extensibles, haute résistance (selon le marchand) – {v}', 'Qunature Correas de sujeción ajustables para exteriores, extensibles, alta resistencia (según el vendedor) – {v}', 'Qunature Cinghie di fissaggio outdoor regolabili, estensibili, alta resistenza (secondo il venditore) – {v}', 'Qunature Verstelbare outdoor-spanbanden, verlengbaar, zwaar belastbaar (volgens verkoper) – {v}', 'Qunature Regulowane paski mocujące outdoor, przedłużane, o dużej wytrzymałości (wg sprzedawcy) – {v}', 'Qunature Correias de fixação ajustáveis para exterior, extensíveis, alta resistência (segundo o vendedor) – {v}', 'Qunature أحزمة تثبيت قابلة للتعديل للأنشطة الخارجية, قابلة للتمديد وعالية التحمل حسب التاجر – {v}', 'Qunature एडजस्टेबल आउटडोर फास्टनिंग स्ट्रैप, बढ़ सकने वाले, भारी भार के लिए (विक्रेता के अनुसार) – {v}'),
'review25-26-f8':('Qunature Wasserdichte Bikepacking Kompressionstasche – {v}', 'Qunature Waterproof bikepacking compression bag – {v}', 'Qunature Sac de compression bikepacking étanche – {v}', 'Qunature Bolsa de compresión impermeable para bikepacking – {v}', 'Qunature Sacca di compressione impermeabile per bikepacking – {v}', 'Qunature Waterdichte bikepacking-compressietas – {v}', 'Qunature Wodoodporny worek kompresyjny bikepacking – {v}', 'Qunature Saco de compressão impermeável para bikepacking – {v}', 'Qunature حقيبة ضغط مقاومة للماء لرحلات الدراجات – {v}', 'Qunature वाटरप्रूफ बाइकपैकिंग कम्प्रेशन बैग – {v}'),
'review25-26-f9':('Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex – {v}', 'Qunature Unisex waterproof breathable cycling socks – {v}', 'Qunature Chaussettes de cyclisme unisexes étanches et respirantes – {v}', 'Qunature Calcetines de ciclismo unisex impermeables y transpirables – {v}', 'Qunature Calze da ciclismo unisex impermeabili e traspiranti – {v}', 'Qunature Uniseks waterdichte ademende fietssokken – {v}', 'Qunature Wodoodporne oddychające skarpety rowerowe unisex – {v}', 'Qunature Meias de ciclismo unissexo impermeáveis e respiráveis – {v}', 'Qunature جوارب دراجات للجنسين مقاومة للماء وقابلة للتهوية – {v}', 'Qunature यूनिसेक्स वाटरप्रूफ सांस लेने योग्य साइकिलिंग मोज़े – {v}'),
'review25-26-f10':('Qunature Wasserdichte Skihandschuhe XS-XL – {v}', 'Qunature Waterproof ski gloves – {v}', 'Qunature Gants de ski étanches – {v}', 'Qunature Guantes de esquí impermeables – {v}', 'Qunature Guanti da sci impermeabili – {v}', 'Qunature Waterdichte skihandschoenen – {v}', 'Qunature Wodoodporne rękawice narciarskie – {v}', 'Qunature Luvas de esqui impermeáveis – {v}', 'Qunature قفازات تزلج مقاومة للماء – {v}', 'Qunature वाटरप्रूफ स्की दस्ताने – {v}'),
'review25-26-f11':('Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm – {v}', 'Qunature Windproof fleece balaclava, warm ski mask – {v}', 'Qunature Cagoule polaire coupe-vent, masque de ski chaud – {v}', 'Qunature Pasamontañas de forro polar cortavientos, máscara de esquí cálida – {v}', 'Qunature Passamontagna in pile antivento, maschera da sci calda – {v}', 'Qunature Winddichte fleece bivakmuts, warme skimuts – {v}', 'Qunature Polarowa wiatroszczelna kominiarka, ciepła maska narciarska – {v}', 'Qunature Balaclava de polar corta-vento, máscara de esqui quente – {v}', 'Qunature قناع رأس من الفليس مقاوم للرياح, قناع تزلج دافئ – {v}', 'Qunature विंडप्रूफ फ्लीस बालाक्लावा, गर्म स्की मास्क – {v}'),
'review25-26-f12':('Qunature Winddichte Winterhandschuhe Ski/Fahrrad – {v}', 'Qunature Windproof winter gloves for skiing/cycling – {v}', 'Qunature Gants d’hiver coupe-vent ski/cyclisme – {v}', 'Qunature Guantes de invierno cortavientos esquí/ciclismo – {v}', 'Qunature Guanti invernali antivento sci/ciclismo – {v}', 'Qunature Winddichte winterhandschoenen ski/fiets – {v}', 'Qunature Wiatroszczelne rękawice zimowe narty/rower – {v}', 'Qunature Luvas de inverno corta-vento esqui/ciclismo – {v}', 'Qunature قفازات شتوية مقاومة للرياح للتزلج وركوب الدراجات – {v}', 'Qunature स्कीइंग/साइकिलिंग के लिए विंडप्रूफ विंटर दस्ताने – {v}'),
'review25-26-f13':('Qunature Winter Skihandschuhe für Herren & Damen – {v}', 'Qunature Unisex winter ski gloves – {v}', 'Qunature Gants de ski d’hiver unisexes – {v}', 'Qunature Guantes de esquí de invierno unisex – {v}', 'Qunature Guanti da sci invernali unisex – {v}', 'Qunature Uniseks winterskihandschoenen – {v}', 'Qunature Zimowe rękawice narciarskie unisex – {v}', 'Qunature Luvas de esqui de inverno unissexo – {v}', 'Qunature قفازات تزلج شتوية للجنسين – {v}', 'Qunature यूनिसेक्स विंटर स्की दस्ताने – {v}'),
'review27-28-f2':('Qunature Winter Sturmhaube & Halswärmer – {v}', 'Qunature winter balaclava and neck warmer – {v}', 'Cagoule d’hiver et tour de cou Qunature – {v}', 'Pasamontañas de invierno y calentador de cuello Qunature – {v}', 'Passamontagna invernale e scaldacollo Qunature – {v}', 'Qunature winterbivakmuts en nekwarmer – {v}', 'Zimowa kominiarka i ocieplacz szyi Qunature – {v}', 'Balaclava de inverno e aquecedor de pescoço Qunature – {v}', 'قناع رأس شتوي ودفّاية عنق Qunature – {v}', 'Qunature विंटर बालाक्लावा और नेक वॉर्मर – {v}'),
'review27-28-f3':('Radhose Herren Kurz Gepolstert mit TräGer, Fahrradhose Kurz Mit Reflektoren Sommer – {v}', 'Men’s padded summer cycling bib shorts with reflectors – {v}', 'Cuissard court à bretelles homme d’été rembourré avec éléments réfléchissants – {v}', 'Culote corto de verano hombre acolchado con tirantes y reflectantes – {v}', 'Salopette corta da ciclismo estiva uomo imbottita con elementi riflettenti – {v}', 'Heren korte zomerfietsbroek met bretels, zeem en reflectoren – {v}', 'Męskie letnie krótkie spodenki rowerowe na szelkach z wkładką i odblaskami – {v}', 'Calções de ciclismo verão homem com alças, acolchoamento e refletores – {v}', 'سروال دراجات رجالي صيفي قصير مبطن بحمالات وعواكس – {v}', 'पुरुषों के पैडेड समर साइकिलिंग बिब शॉर्ट्स, रिफ्लेक्टर सहित – {v}'),
'review27-28-f4':('Radlerhose Herren Gepolstert, Fahrradhose Kurz, Bib Shorts mit Träger, Radsport Trägerhosen – {v}', 'Men’s padded cycling bib shorts – {v}', 'Cuissard court à bretelles homme rembourré – {v}', 'Culote corto hombre acolchado con tirantes – {v}', 'Salopette corta da ciclismo uomo imbottita – {v}', 'Heren korte fietsbroek met bretels en zeem – {v}', 'Męskie krótkie spodenki rowerowe na szelkach z wkładką – {v}', 'Calções de ciclismo masculinos com alças e acolchoamento – {v}', 'سروال دراجات رجالي قصير مبطن بحمالات – {v}', 'पुरुषों के पैडेड साइकिलिंग बिब शॉर्ट्स – {v}'),
'review27-28-f5':('Radlerhose Herren Gepolsterte Fahrradhose mit Sitzpolster 4D – {v}', 'Men’s cycling shorts with 4D seat padding – {v}', 'Cuissard de cyclisme homme avec rembourrage d’assise 4D – {v}', 'Culote de ciclismo hombre con almohadilla de asiento 4D – {v}', 'Pantaloncini ciclismo uomo con fondello 4D – {v}', 'Heren fietsbroek met 4D-zeem – {v}', 'Męskie spodenki rowerowe z wkładką 4D – {v}', 'Calções ciclismo homem com acolchoamento de assento 4D – {v}', 'سروال دراجات رجالي قصير ببطانة مقعد 4D – {v}', 'पुरुषों के 4D सीट पैड वाले साइकिलिंग शॉर्ट्स – {v}'),
'review27-28-f6':('Radtrikot Fahrradtrikot Langarm Herren – {v}', 'Men’s long-sleeve cycling jersey – {v}', 'Maillot de cyclisme homme manches longues – {v}', 'Maillot ciclismo hombre manga larga – {v}', 'Maglia da ciclismo uomo maniche lunghe – {v}', 'Heren fietsshirt met lange mouwen – {v}', 'Męska koszulka rowerowa z długim rękawem – {v}', 'Camisola de ciclismo homem manga longa – {v}', 'قميص دراجات رجالي طويل الأكمام – {v}', 'पुरुषों की लॉन्ग-स्लीव साइकिलिंग जर्सी – {v}'),
'review27-28-f7':('Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot – {v}', 'Men’s quick-drying breathable road cycling jersey, short sleeves – {v}', 'Maillot route homme manches courtes respirant, séchage rapide – {v}', 'Maillot carretera hombre manga corta transpirable, secado rápido – {v}', 'Maglia ciclismo su strada uomo maniche corte traspirante, asciugatura rapida – {v}', 'Heren ademend racefietsshirt korte mouwen, sneldrogend – {v}', 'Męska oddychająca koszulka szosowa krótkie rękawy, szybkoschnąca – {v}', 'Camisola ciclismo estrada homem manga curta respirável, secagem rápida – {v}', 'قميص دراجات الطريق الرجالي قصير الأكمام قابل للتهوية وسريع الجفاف – {v}', 'पुरुषों की सांस लेने योग्य जल्दी सूखने वाली रोड साइकिलिंग शॉर्ट-स्लीव जर्सी – {v}'),
'review27-28-f8':('Rahmentasche Fahrrad Dreieckstasche 0.8L–1.4L – {v}', 'Triangular bicycle frame bag – {v}', 'Sacoche triangulaire de cadre vélo – {v}', 'Bolsa triangular de cuadro de bicicleta – {v}', 'Borsa triangolare da telaio bici – {v}', 'Driehoekige fietsframetas – {v}', 'Trójkątna torba na ramę roweru – {v}', 'Bolsa triangular de quadro de bicicleta – {v}', 'حقيبة مثلثة لإطار الدراجة – {v}', 'त्रिकोणीय साइकिल फ्रेम बैग – {v}'),
'review27-28-f9':('Rahmentasche mit Klettbandverschluss 1,9L - SketchRide Series – {v}', 'SketchRide frame bag 1.9 L with hook-and-loop fastening – {v}', 'Sacoche de cadre SketchRide 1,9 L avec fermeture autoagrippante – {v}', 'Bolsa cuadro SketchRide 1,9 L con cierre de contacto – {v}', 'Borsa telaio SketchRide 1,9 L con chiusura a strappo – {v}', 'SketchRide frametas 1,9 L met klittenbandsluiting – {v}', 'Torba na ramę SketchRide 1,9 L z zapięciem na rzep – {v}', 'Bolsa de quadro SketchRide 1,9 L com fecho aderente – {v}', 'حقيبة إطار SketchRide سعة 1.9 L بإغلاق لاصق – {v}', 'SketchRide फ्रेम बैग 1.9 L हुक-एंड-लूप बंद सहित – {v}'),
'review27-28-f10':('Rennrad Fahrradklingel 100dB für gebogene Lenker 22,2mm – {v}', 'Road bike bell 100 dB for curved handlebars 22.2 mm – {v}', 'Sonnette vélo de route 100 dB pour guidon courbé 22,2 mm – {v}', 'Timbre bicicleta carretera 100 dB para manillar curvo 22,2 mm – {v}', 'Campanello bici da corsa 100 dB per manubrio curvo 22,2 mm – {v}', 'Racefietsbel 100 dB voor gebogen stuur 22,2 mm – {v}', 'Dzwonek szosowy 100 dB do giętej kierownicy 22,2 mm – {v}', 'Campainha bicicleta estrada 100 dB para guiador curvo 22,2 mm – {v}', 'جرس دراجة طريق 100 dB لمقود منحني 22.2 mm – {v}', 'रोड बाइक घंटी 100 dB, घुमावदार हैंडलबार 22.2 mm – {v}'),
'review27-28-f11':('Rennrad Fahrradklingel für gebogene Lenker 27-30 mm – {v}', 'Road bike bell for curved handlebars 27–30 mm – {v}', 'Sonnette vélo de route pour guidon courbé 27–30 mm – {v}', 'Timbre bicicleta carretera para manillar curvo 27–30 mm – {v}', 'Campanello bici da corsa per manubrio curvo 27–30 mm – {v}', 'Racefietsbel voor gebogen stuur 27–30 mm – {v}', 'Dzwonek szosowy do giętej kierownicy 27–30 mm – {v}', 'Campainha bicicleta estrada para guiador curvo 27–30 mm – {v}', 'جرس دراجة طريق لمقود منحني 27–30 mm – {v}', 'घुमावदार हैंडलबार 27–30 mm के लिए रोड बाइक घंटी – {v}'),
'review27-28-f12':('Rennrad Fahrradschuhe – Carbonsohle T500 Kompatibel mit SPD-SL/Look KEO – {v}', 'T500 carbon-sole road cycling shoes, SPD-SL/Look KEO compatible – {v}', 'Chaussures route T500 à semelle carbone, compatibles SPD-SL/Look KEO – {v}', 'Zapatillas carretera T500 con suela de carbono, compatibles SPD-SL/Look KEO – {v}', 'Scarpe ciclismo strada T500 con suola in carbonio, compatibili SPD-SL/Look KEO – {v}', 'T500 racefietsschoenen met carbonzool, compatibel met SPD-SL/Look KEO – {v}', 'Buty szosowe T500 z podeszwą karbonową, zgodne z SPD-SL/Look KEO – {v}', 'Sapatos ciclismo estrada T500 com sola de carbono, compatíveis SPD-SL/Look KEO – {v}', 'أحذية دراجات طريق T500 بنعل كربون، متوافقة مع SPD-SL/Look KEO – {v}', 'T500 कार्बन-सोल रोड साइकिलिंग जूते, SPD-SL/Look KEO संगत – {v}'),
'review27-28-f13':('Rennrad Socken, Atmungsaktive Fahrrad Socken mit Verstärkter Ferse & Rutschfestem Schaft 2 Paar – {v}', 'Breathable road cycling socks with reinforced heels and non-slip cuffs, 2 pairs – {v}', 'Chaussettes route respirantes avec talons renforcés et bord antidérapant, 2 paires – {v}', 'Calcetines de ciclismo carretera transpirables con talón reforzado y caña antideslizante, 2 pares – {v}', 'Calze da ciclismo strada traspiranti con tallone rinforzato e bordo antiscivolo, 2 paia – {v}', 'Ademende racefietssokken met versterkte hiel en antislipboord, 2 paar – {v}', 'Oddychające skarpety szosowe ze wzmocnioną piętą i antypoślizgowym ściągaczem, 2 pary – {v}', 'Meias de ciclismo estrada respiráveis com calcanhar reforçado e cano antiderrapante, 2 pares – {v}', 'جوارب دراجات طريق قابلة للتهوية بكعب معزز وحافة مانعة للانزلاق، زوجان – {v}', 'मजबूत एड़ी और एंटी-स्लिप कफ वाले सांस लेने योग्य रोड साइकिलिंग मोज़े, 2 जोड़ी – {v}'),
'review27-28-f14':('RND - SHIMANO TIAGRA R4700 Rennrad – {v}', 'RND road bike, SHIMANO TIAGRA R4700 – {v}', 'Vélo de route RND, SHIMANO TIAGRA R4700 – {v}', 'Bicicleta carretera RND, SHIMANO TIAGRA R4700 – {v}', 'Bici da corsa RND, SHIMANO TIAGRA R4700 – {v}', 'RND racefiets, SHIMANO TIAGRA R4700 – {v}', 'Rower szosowy RND, SHIMANO TIAGRA R4700 – {v}', 'Bicicleta estrada RND, SHIMANO TIAGRA R4700 – {v}', 'دراجة طريق RND، SHIMANO TIAGRA R4700 – {v}', 'RND रोड बाइक, SHIMANO TIAGRA R4700 – {v}'),
'review27-28-f15':('ROAD TO SKY 100 % Wasserdicht Oberrohrtasche 1 L – {v}', 'ROAD TO SKY top-tube bag 1 L, described as 100% waterproof – {v}', 'Sacoche de tube supérieur ROAD TO SKY 1 L, annoncée 100 % étanche – {v}', 'Bolsa de tubo superior ROAD TO SKY 1 L, descrita como 100 % impermeable – {v}', 'Borsa da tubo superiore ROAD TO SKY 1 L, dichiarata impermeabile al 100% – {v}', 'ROAD TO SKY bovenbuistas 1 L, opgegeven als 100% waterdicht – {v}', 'Torba na górną rurę ROAD TO SKY 1 L, deklarowana jako 100% wodoodporna – {v}', 'Bolsa de tubo superior ROAD TO SKY 1 L, declarada 100% impermeável – {v}', 'حقيبة أنبوب علوي ROAD TO SKY سعة 1 L، موصوفة بأنها مقاومة للماء 100% – {v}', 'ROAD TO SKY टॉप-ट्यूब बैग 1 L, 100% वाटरप्रूफ बताया गया – {v}'),
'review27-28-f16':('ROAD TO SKY 100 % Wasserdicht Rahmentasche 1,7 L – {v}', 'ROAD TO SKY frame bag 1.7 L, described as 100% waterproof – {v}', 'Sacoche de cadre ROAD TO SKY 1,7 L, annoncée 100 % étanche – {v}', 'Bolsa de cuadro ROAD TO SKY 1,7 L, descrita como 100 % impermeable – {v}', 'Borsa da telaio ROAD TO SKY 1,7 L, dichiarata impermeabile al 100% – {v}', 'ROAD TO SKY frametas 1,7 L, opgegeven als 100% waterdicht – {v}', 'Torba na ramę ROAD TO SKY 1,7 L, deklarowana jako 100% wodoodporna – {v}', 'Bolsa de quadro ROAD TO SKY 1,7 L, declarada 100% impermeável – {v}', 'حقيبة إطار ROAD TO SKY سعة 1.7 L، موصوفة بأنها مقاومة للماء 100% – {v}', 'ROAD TO SKY फ्रेम बैग 1.7 L, 100% वाटरप्रूफ बताया गया – {v}'),
'review29-30-f1':('ROAD TO SKY Damen Fahrradhose schnell trocknend Radlerhose 4D Sitzpolster – {v}', 'ROAD TO SKY Women’s quick-drying cycling trousers with 4D seat padding – {v}', 'ROAD TO SKY Pantalon cyclisme femme à séchage rapide avec rembourrage d’assise 4D – {v}', 'ROAD TO SKY Pantalón ciclismo mujer de secado rápido con almohadilla de asiento 4D – {v}', 'ROAD TO SKY Pantaloni ciclismo donna ad asciugatura rapida con fondello 4D – {v}', 'ROAD TO SKY Dames sneldrogende fietsbroek met 4D-zeem – {v}', 'ROAD TO SKY Damskie szybkoschnące spodnie rowerowe z wkładką 4D – {v}', 'ROAD TO SKY Calças ciclismo mulher de secagem rápida com acolchoamento de assento 4D – {v}', 'ROAD TO SKY سروال دراجات نسائي سريع الجفاف ببطانة مقعد 4D – {v}', 'ROAD TO SKY महिलाओं की जल्दी सूखने वाली साइकिलिंग पैंट, 4D सीट पैड सहित – {v}'),
'review29-30-f2':('ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad – {v}', 'ROAD TO SKY Women’s short-sleeve cycling jersey for MTB and road – {v}', 'ROAD TO SKY Maillot femme manches courtes pour VTT et route – {v}', 'ROAD TO SKY Maillot mujer manga corta para MTB y carretera – {v}', 'ROAD TO SKY Maglia ciclismo donna maniche corte per MTB e strada – {v}', 'ROAD TO SKY Dames fietsshirt korte mouwen voor MTB en racefiets – {v}', 'ROAD TO SKY Damska koszulka rowerowa krótkie rękawy MTB i szosa – {v}', 'ROAD TO SKY Camisola ciclismo mulher manga curta para MTB e estrada – {v}', 'ROAD TO SKY قميص دراجات نسائي قصير الأكمام للدراجات الجبلية MTB والطريق – {v}', 'ROAD TO SKY महिलाओं की शॉर्ट-स्लीव MTB और रोड साइकिलिंग जर्सी – {v}'),
'review29-30-f3':('ROAD TO SKY Damen Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad – {v}', 'ROAD TO SKY Women’s short-sleeve cycling jersey for MTB and road – {v}', 'ROAD TO SKY Maillot femme manches courtes pour VTT et route – {v}', 'ROAD TO SKY Maillot mujer manga corta para MTB y carretera – {v}', 'ROAD TO SKY Maglia ciclismo donna maniche corte per MTB e strada – {v}', 'ROAD TO SKY Dames fietsshirt korte mouwen voor MTB en racefiets – {v}', 'ROAD TO SKY Damska koszulka rowerowa krótkie rękawy MTB i szosa – {v}', 'ROAD TO SKY Camisola ciclismo mulher manga curta para MTB e estrada – {v}', 'ROAD TO SKY قميص دراجات نسائي قصير الأكمام للدراجات الجبلية MTB والطريق – {v}', 'ROAD TO SKY महिलाओं की शॉर्ट-स्लीव MTB और रोड साइकिलिंग जर्सी – {v}'),
'review29-30-f4':('ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad – {v}', 'ROAD TO SKY Women’s long-sleeve cycling jersey for MTB and road – {v}', 'ROAD TO SKY Maillot femme manches longues pour VTT et route – {v}', 'ROAD TO SKY Maillot mujer manga larga para MTB y carretera – {v}', 'ROAD TO SKY Maglia ciclismo donna maniche lunghe per MTB e strada – {v}', 'ROAD TO SKY Dames fietsshirt lange mouwen voor MTB en racefiets – {v}', 'ROAD TO SKY Damska koszulka rowerowa długie rękawy MTB i szosa – {v}', 'ROAD TO SKY Camisola ciclismo mulher manga longa para MTB e estrada – {v}', 'ROAD TO SKY قميص دراجات نسائي طويل الأكمام للدراجات الجبلية MTB والطريق – {v}', 'ROAD TO SKY महिलाओं की लॉन्ग-स्लीव MTB और रोड साइकिलिंग जर्सी – {v}'),
'review29-30-f5':('Road to Sky Damen Ultra-Leichtweste | ROCKBROS – {v}', 'ROAD TO SKY ROCKBROS women’s ultralight vest – {v}', 'ROAD TO SKY Gilet femme ultraléger ROCKBROS – {v}', 'ROAD TO SKY Chaleco ultraligero mujer ROCKBROS – {v}', 'ROAD TO SKY Gilet ultraleggero donna ROCKBROS – {v}', 'ROAD TO SKY ROCKBROS ultralicht damesvest – {v}', 'ROAD TO SKY Ultralekka damska kamizelka ROCKBROS – {v}', 'ROAD TO SKY Colete ultraleve mulher ROCKBROS – {v}', 'ROAD TO SKY سترة نسائية فائقة الخفة ROCKBROS – {v}', 'ROAD TO SKY ROCKBROS महिलाओं की अल्ट्रालाइट वेस्ट – {v}'),
'review29-30-f6':('Road To Sky Fahrrad Handschuhe Frühling Sommer – {v}', 'ROAD TO SKY Spring/summer cycling gloves – {v}', 'ROAD TO SKY Gants de cyclisme printemps/été – {v}', 'ROAD TO SKY Guantes de ciclismo primavera/verano – {v}', 'ROAD TO SKY Guanti ciclismo primavera/estate – {v}', 'ROAD TO SKY Lente-/zomerfietshandschoenen – {v}', 'ROAD TO SKY Rękawiczki rowerowe wiosna/lato – {v}', 'ROAD TO SKY Luvas ciclismo primavera/verão – {v}', 'ROAD TO SKY قفازات دراجات للربيع والصيف – {v}', 'ROAD TO SKY स्प्रिंग/समर साइकिलिंग दस्ताने – {v}'),
'review29-30-f7':('ROAD TO SKY Fahrradhandschuhe Atmungsaktiv mit Touchscreen Sommer/Frühling – {v}', 'ROAD TO SKY Breathable spring/summer cycling gloves with touchscreen function – {v}', 'ROAD TO SKY Gants de cyclisme printemps/été respirants avec fonction tactile – {v}', 'ROAD TO SKY Guantes de ciclismo primavera/verano transpirables con función táctil – {v}', 'ROAD TO SKY Guanti ciclismo primavera/estate traspiranti touchscreen – {v}', 'ROAD TO SKY Ademende lente-/zomerfietshandschoenen met touchscreenfunctie – {v}', 'ROAD TO SKY Oddychające rękawiczki rowerowe wiosna/lato z funkcją dotykową – {v}', 'ROAD TO SKY Luvas ciclismo primavera/verão respiráveis táteis – {v}', 'ROAD TO SKY قفازات دراجات للربيع والصيف قابلة للتهوية وتدعم شاشة اللمس – {v}', 'ROAD TO SKY सांस लेने योग्य स्प्रिंग/समर साइकिलिंग दस्ताने, टचस्क्रीन सुविधा सहित – {v}'),
'review29-30-f8':('ROAD TO SKY Fahrradhandschuhe Halbfinger - TLS005 – {v}', 'ROAD TO SKY TLS005 fingerless cycling gloves – {v}', 'ROAD TO SKY Gants de cyclisme courts TLS005 – {v}', 'ROAD TO SKY Guantes de ciclismo sin dedos TLS005 – {v}', 'ROAD TO SKY Guanti da ciclismo a dita corte TLS005 – {v}', 'ROAD TO SKY TLS005 fietshandschoenen met korte vingers – {v}', 'ROAD TO SKY Rękawiczki rowerowe bez palców TLS005 – {v}', 'ROAD TO SKY Luvas ciclismo sem dedos TLS005 – {v}', 'ROAD TO SKY قفازات دراجات قصيرة الأصابع TLS005 – {v}', 'ROAD TO SKY TLS005 फिंगरलेस साइकिलिंग दस्ताने – {v}'),
'review29-30-f9':('ROAD TO SKY Fahrradhandschuhe Halbfinger SBR Polsterung atmungsaktiv rutschfest – {v}', 'ROAD TO SKY Fingerless cycling gloves with SBR padding, breathable, non-slip (retailer description) – {v}', 'ROAD TO SKY Gants de cyclisme courts avec rembourrage SBR, respirants, antidérapants (selon le marchand) – {v}', 'ROAD TO SKY Guantes de ciclismo sin dedos con acolchado SBR, transpirables, antideslizantes (según el vendedor) – {v}', 'ROAD TO SKY Guanti da ciclismo a dita corte con imbottitura SBR, traspiranti, antiscivolo (secondo il venditore) – {v}', 'ROAD TO SKY Fietshandschoenen met korte vingers en SBR-padding, ademend, antislip (volgens verkoper) – {v}', 'ROAD TO SKY Rękawiczki rowerowe bez palców z wyściółką SBR, oddychające, antypoślizgowe (wg sprzedawcy) – {v}', 'ROAD TO SKY Luvas ciclismo sem dedos com acolchoamento SBR, respiráveis, antiderrapantes (segundo o vendedor) – {v}', 'ROAD TO SKY قفازات دراجات قصيرة الأصابع بحشوة SBR, قابلة للتهوية ومانعة للانزلاق حسب التاجر – {v}', 'ROAD TO SKY SBR पैडिंग वाले फिंगरलेस साइकिलिंग दस्ताने, सांस लेने योग्य, एंटी-स्लिप (विक्रेता के अनुसार) – {v}'),
'review29-30-f10':('ROAD TO SKY Fahrradhandschuhe mit Touchscreen Atmungsaktiv Herren/Damen – {v}', 'ROAD TO SKY Unisex breathable cycling gloves with touchscreen function – {v}', 'ROAD TO SKY Gants de cyclisme unisexes respirants tactiles – {v}', 'ROAD TO SKY Guantes de ciclismo unisex transpirables táctiles – {v}', 'ROAD TO SKY Guanti ciclismo unisex traspiranti touchscreen – {v}', 'ROAD TO SKY Uniseks ademende fietshandschoenen met touchscreenfunctie – {v}', 'ROAD TO SKY Oddychające rękawiczki rowerowe unisex z funkcją dotykową – {v}', 'ROAD TO SKY Luvas ciclismo unissexo respiráveis táteis – {v}', 'ROAD TO SKY قفازات دراجات للجنسين قابلة للتهوية وتدعم شاشة اللمس – {v}', 'ROAD TO SKY यूनिसेक्स सांस लेने योग्य साइकिलिंग दस्ताने, टचस्क्रीन सुविधा सहित – {v}'),
'review29-30-f11':('ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad – {v}', 'ROAD TO SKY Windproof breathable cycling jacket for MTB and road – {v}', 'ROAD TO SKY Veste de cyclisme coupe-vent respirante pour VTT et route – {v}', 'ROAD TO SKY Chaqueta de ciclismo cortavientos transpirable para MTB y carretera – {v}', 'ROAD TO SKY Giacca ciclismo antivento traspirante per MTB e strada – {v}', 'ROAD TO SKY Winddicht ademend fietsjack voor MTB en racefiets – {v}', 'ROAD TO SKY Wiatroszczelna oddychająca kurtka rowerowa MTB i szosa – {v}', 'ROAD TO SKY Casaco ciclismo corta-vento respirável para MTB e estrada – {v}', 'ROAD TO SKY سترة دراجات مقاومة للرياح وقابلة للتهوية للدراجات الجبلية MTB والطريق – {v}', 'ROAD TO SKY MTB और रोड के लिए विंडप्रूफ सांस लेने योग्य साइकिलिंग जैकेट – {v}'),
'review31-f1':('ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad – {v}', 'ROAD TO SKY Windproof breathable cycling jacket for MTB and road – {v}', 'ROAD TO SKY Veste de cyclisme coupe-vent respirante pour VTT et route – {v}', 'ROAD TO SKY Chaqueta de ciclismo cortavientos transpirable para MTB y carretera – {v}', 'ROAD TO SKY Giacca ciclismo antivento traspirante per MTB e strada – {v}', 'ROAD TO SKY Winddicht ademend fietsjack voor MTB en racefiets – {v}', 'ROAD TO SKY Wiatroszczelna oddychająca kurtka rowerowa MTB i szosa – {v}', 'ROAD TO SKY Casaco ciclismo corta-vento respirável para MTB e estrada – {v}', 'ROAD TO SKY سترة دراجات مقاومة للرياح وقابلة للتهوية للدراجات الجبلية MTB والطريق – {v}', 'ROAD TO SKY MTB और रोड के लिए विंडप्रूफ सांस लेने योग्य साइकिलिंग जैकेट – {v}'),
'review31-f2':('Road to Sky Fahrradsocken Schnelltrocknende Atmungsaktive – {v}', 'Road to Sky Quick-drying breathable cycling socks – {v}', 'Road to Sky Chaussettes cyclistes respirantes à séchage rapide – {v}', 'Road to Sky Calcetines de ciclismo transpirables de secado rápido – {v}', 'Road to Sky Calze da ciclismo traspiranti ad asciugatura rapida – {v}', 'Road to Sky Sneldrogende ademende fietssokken – {v}', 'Road to Sky Szybkoschnące oddychające skarpety rowerowe – {v}', 'Road to Sky Meias de ciclismo respiráveis de secagem rápida – {v}', 'Road to Sky جوارب دراجات سريعة الجفاف وقابلة للتهوية – {v}', 'Road to Sky जल्दी सूखने वाले सांस लेने योग्य साइकिलिंग मोज़े – {v}'),
'review31-f3':('ROAD TO SKY Gepäckträgertasche Komprimierbar – {v}', 'ROAD TO SKY Compressible bicycle rack bag – {v}', 'ROAD TO SKY Sacoche de porte-bagages compressible – {v}', 'ROAD TO SKY Bolsa compresible para portaequipajes de bicicleta – {v}', 'ROAD TO SKY Borsa comprimibile da portapacchi bici – {v}', 'ROAD TO SKY Comprimeerbare bagagedragertas – {v}', 'ROAD TO SKY Kompresowalna torba na bagażnik rowerowy – {v}', 'ROAD TO SKY Bolsa compressível para bagageira de bicicleta – {v}', 'ROAD TO SKY حقيبة قابلة للضغط لحامل أمتعة الدراجة – {v}', 'ROAD TO SKY साइकिल रैक का संपीड्य बैग – {v}'),
'review31-f4':('ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke – {v}', 'ROAD TO SKY Men’s windproof sleeveless cycling vest – {v}', 'ROAD TO SKY Gilet cycliste homme sans manches coupe-vent – {v}', 'ROAD TO SKY Chaleco de ciclismo cortavientos sin mangas para hombre – {v}', 'ROAD TO SKY Gilet da ciclismo uomo antivento senza maniche – {v}', 'ROAD TO SKY Winddicht mouwloos herenfietsvest – {v}', 'ROAD TO SKY Męski wiatroszczelny bezrękawnik rowerowy – {v}', 'ROAD TO SKY Colete de ciclismo masculino corta-vento sem mangas – {v}', 'ROAD TO SKY سترة دراجات رجالية بلا أكمام مقاومة للرياح – {v}', 'ROAD TO SKY पुरुषों का विंडप्रूफ स्लीवलेस साइकिलिंग वेस्ट – {v}'),
'review31-f5':('ROAD TO SKY Herren Fahrradhose atmungsaktive Radlerhose mit 4D Sitzpolster – {v}', 'ROAD TO SKY Men’s breathable cycling shorts with 4D pad – {v}', 'ROAD TO SKY Cuissard cycliste homme respirant avec peau 4D – {v}', 'ROAD TO SKY Culote de ciclismo transpirable para hombre con badana 4D – {v}', 'ROAD TO SKY Pantaloncini ciclismo uomo traspiranti con fondello 4D – {v}', 'ROAD TO SKY Ademende herenfietsbroek met 4D-zeem – {v}', 'ROAD TO SKY Oddychające męskie spodenki rowerowe z wkładką 4D – {v}', 'ROAD TO SKY Calções de ciclismo masculinos respiráveis com acolchoamento 4D – {v}', 'ROAD TO SKY سروال دراجات رجالي قصير قابل للتهوية ببطانة 4D – {v}', 'ROAD TO SKY पुरुषों के सांस लेने योग्य 4D पैड वाले साइकिलिंग शॉर्ट्स – {v}'),
'review31-f6':('ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv – {v}', 'ROAD TO SKY Men’s breathable sleeveless cycling/running vest – {v}', 'ROAD TO SKY Gilet homme respirant sans manches vélo/course – {v}', 'ROAD TO SKY Chaleco transpirable sin mangas de ciclismo/carrera para hombre – {v}', 'ROAD TO SKY Gilet uomo traspirante senza maniche ciclismo/corsa – {v}', 'ROAD TO SKY Ademend mouwloos herenfiets-/hardloopvest – {v}', 'ROAD TO SKY Męski oddychający bezrękawnik rowerowy/do biegania – {v}', 'ROAD TO SKY Colete masculino respirável sem mangas ciclismo/corrida – {v}', 'ROAD TO SKY سترة رجالية بلا أكمام قابلة للتهوية للدراجات والجري – {v}', 'ROAD TO SKY पुरुषों का सांस लेने योग्य स्लीवलेस साइकिलिंग/रनिंग वेस्ट – {v}'),
'review31-f7':('ROAD TO SKY Herren Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad – {v}', 'ROAD TO SKY Men’s short-sleeve cycling jersey for MTB & road cycling – {v}', 'ROAD TO SKY Maillot cycliste homme manches courtes VTT/route – {v}', 'ROAD TO SKY Maillot de ciclismo masculino manga corta MTB/carretera – {v}', 'ROAD TO SKY Maglia ciclismo uomo maniche corte MTB/strada – {v}', 'ROAD TO SKY Herenfietsshirt korte mouwen MTB/racefiets – {v}', 'ROAD TO SKY Męska koszulka rowerowa z krótkim rękawem MTB/szosa – {v}', 'ROAD TO SKY Jersey de ciclismo masculino manga curta MTB/estrada – {v}', 'ROAD TO SKY قميص دراجات رجالي قصير الأكمام للجبل والطريق – {v}', 'ROAD TO SKY पुरुषों की शॉर्ट-स्लीव MTB/रोड साइकिलिंग जर्सी – {v}'),
'review31-f8':('ROAD TO SKY Herren Kurzarm-Radtrikot Jersey für MTB & Rennrad – {v}', 'ROAD TO SKY Men’s short-sleeve cycling jersey for MTB & road cycling – {v}', 'ROAD TO SKY Maillot cycliste homme manches courtes VTT/route – {v}', 'ROAD TO SKY Maillot de ciclismo masculino manga corta MTB/carretera – {v}', 'ROAD TO SKY Maglia ciclismo uomo maniche corte MTB/strada – {v}', 'ROAD TO SKY Herenfietsshirt korte mouwen MTB/racefiets – {v}', 'ROAD TO SKY Męska koszulka rowerowa z krótkim rękawem MTB/szosa – {v}', 'ROAD TO SKY Jersey de ciclismo masculino manga curta MTB/estrada – {v}', 'ROAD TO SKY قميص دراجات رجالي قصير الأكمام للجبل والطريق – {v}', 'ROAD TO SKY पुरुषों की शॉर्ट-स्लीव MTB/रोड साइकिलिंग जर्सी – {v}'),
'review31-f9':('ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad – {v}', 'ROAD TO SKY Men’s long-sleeve cycling jersey for MTB & road cycling – {v}', 'ROAD TO SKY Maillot cycliste homme manches longues VTT/route – {v}', 'ROAD TO SKY Maillot de ciclismo masculino manga larga MTB/carretera – {v}', 'ROAD TO SKY Maglia ciclismo uomo maniche lunghe MTB/strada – {v}', 'ROAD TO SKY Herenfietsshirt lange mouwen MTB/racefiets – {v}', 'ROAD TO SKY Męska koszulka rowerowa z długim rękawem MTB/szosa – {v}', 'ROAD TO SKY Jersey de ciclismo masculino manga comprida MTB/estrada – {v}', 'ROAD TO SKY قميص دراجات رجالي طويل الأكمام للجبل والطريق – {v}', 'ROAD TO SKY पुरुषों की लॉन्ग-स्लीव MTB/रोड साइकिलिंग जर्सी – {v}'),
'review31-f10':('ROAD TO SKY Herren Langarm-Radtrikot Jersey für MTB & Rennrad – {v}', 'ROAD TO SKY Men’s long-sleeve cycling jersey for MTB & road cycling – {v}', 'ROAD TO SKY Maillot cycliste homme manches longues VTT/route – {v}', 'ROAD TO SKY Maillot de ciclismo masculino manga larga MTB/carretera – {v}', 'ROAD TO SKY Maglia ciclismo uomo maniche lunghe MTB/strada – {v}', 'ROAD TO SKY Herenfietsshirt lange mouwen MTB/racefiets – {v}', 'ROAD TO SKY Męska koszulka rowerowa z długim rękawem MTB/szosa – {v}', 'ROAD TO SKY Jersey de ciclismo masculino manga comprida MTB/estrada – {v}', 'ROAD TO SKY قميص دراجات رجالي طويل الأكمام للجبل والطريق – {v}', 'ROAD TO SKY पुरुषों की लॉन्ग-स्लीव MTB/रोड साइकिलिंग जर्सी – {v}'),
'review31-f11':('ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen – {v}', 'ROAD TO SKY Men’s short-sleeve cycling jersey with pockets – {v}', 'ROAD TO SKY Maillot cycliste homme manches courtes avec poches – {v}', 'ROAD TO SKY Maillot de ciclismo masculino manga corta con bolsillos – {v}', 'ROAD TO SKY Maglia ciclismo uomo maniche corte con tasche – {v}', 'ROAD TO SKY Herenfietsshirt korte mouwen met zakken – {v}', 'ROAD TO SKY Męska koszulka rowerowa z krótkim rękawem i kieszeniami – {v}', 'ROAD TO SKY Jersey de ciclismo masculino manga curta com bolsos – {v}', 'ROAD TO SKY قميص دراجات رجالي قصير الأكمام بجيوب – {v}', 'ROAD TO SKY पुरुषों की जेब वाली शॉर्ट-स्लीव साइकिलिंग जर्सी – {v}'),
'review31-f12':('ROAD TO SKY Herren Träger-Radhose gepolstert, Fahrradhose Kurz mit Reflektoren im Sommer – {v}', 'ROAD TO SKY Men’s padded summer bib shorts with reflectors – {v}', 'ROAD TO SKY Cuissard été homme à bretelles rembourré avec réflecteurs – {v}', 'ROAD TO SKY Culote corto de verano para hombre con tirantes, acolchado y reflectantes – {v}', 'ROAD TO SKY Pantaloncini estivi uomo con bretelle, imbottitura e riflettori – {v}', 'ROAD TO SKY Gewatteerde heren-zomerfietsbroek met bretels en reflectoren – {v}', 'ROAD TO SKY Męskie letnie spodenki rowerowe na szelkach z wkładką i odblaskami – {v}', 'ROAD TO SKY Calções de ciclismo masculinos de verão com alças, acolchoamento e refletores – {v}', 'ROAD TO SKY سروال دراجات رجالي صيفي قصير مبطن بحمالات وعواكس – {v}', 'ROAD TO SKY पुरुषों के पैडेड समर बिब शॉर्ट्स रिफ्लेक्टर के साथ – {v}'),
'review31-f13':('Road to Sky Herren Ultra-Leichtweste | ROCKBROS – {v}', 'Road to Sky Men’s ultralight vest ROCKBROS – {v}', 'Road to Sky Gilet homme ultraléger ROCKBROS – {v}', 'Road to Sky Chaleco ultraligero para hombre ROCKBROS – {v}', 'Road to Sky Gilet uomo ultraleggero ROCKBROS – {v}', 'Road to Sky Ultralicht herenvest ROCKBROS – {v}', 'Road to Sky Męski ultralekki bezrękawnik ROCKBROS – {v}', 'Road to Sky Colete masculino ultraleve ROCKBROS – {v}', 'Road to Sky سترة رجالية فائقة الخفة ROCKBROS – {v}', 'Road to Sky पुरुषों का अल्ट्रालाइट वेस्ट ROCKBROS – {v}'),
'review31-f14':('ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun – {v}', 'ROAD TO SKY Men’s long-sleeve cycling jersey, earth grey/brown – {v}', 'ROAD TO SKY Maillot cycliste homme manches longues, gris terre/marron – {v}', 'ROAD TO SKY Maillot de ciclismo masculino manga larga, gris tierra/marrón – {v}', 'ROAD TO SKY Maglia ciclismo uomo maniche lunghe, grigio terra/marrone – {v}', 'ROAD TO SKY Herenfietsshirt lange mouwen, aardgrijs/bruin – {v}', 'ROAD TO SKY Męska koszulka rowerowa z długim rękawem, ziemisty szary/brązowy – {v}', 'ROAD TO SKY Jersey de ciclismo masculino manga comprida, cinzento terra/castanho – {v}', 'ROAD TO SKY قميص دراجات رجالي طويل الأكمام، رمادي ترابي/بني – {v}', 'ROAD TO SKY पुरुषों की लॉन्ग-स्लीव साइकिलिंग जर्सी, अर्थ ग्रे/भूरा – {v}'),
'review33-f1':('ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun – {v}', 'ROAD TO SKY Men’s long-sleeve cycling jersey, earth grey/brown – {v}', 'ROAD TO SKY Maillot cycliste homme manches longues, gris terre/marron – {v}', 'ROAD TO SKY Maillot de ciclismo masculino manga larga, gris tierra/marrón – {v}', 'ROAD TO SKY Maglia ciclismo uomo maniche lunghe, grigio terra/marrone – {v}', 'ROAD TO SKY Herenfietsshirt lange mouwen, aardgrijs/bruin – {v}', 'ROAD TO SKY Męska koszulka rowerowa z długim rękawem, ziemisty szary/brązowy – {v}', 'ROAD TO SKY Jersey de ciclismo masculino manga comprida, cinzento terra/castanho – {v}', 'ROAD TO SKY قميص دراجات رجالي طويل الأكمام، رمادي ترابي/بني – {v}', 'ROAD TO SKY पुरुषों की लॉन्ग-स्लीव साइकिलिंग जर्सी, अर्थ ग्रे/भूरा – {v}'),
'review33-f2':('ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau – {v}', 'ROAD TO SKY Men’s long-sleeve cycling jersey, yellow/blue – {v}', 'ROAD TO SKY Maillot cycliste homme manches longues, jaune/bleu – {v}', 'ROAD TO SKY Maillot de ciclismo masculino manga larga, amarillo/azul – {v}', 'ROAD TO SKY Maglia ciclismo uomo maniche lunghe, giallo/blu – {v}', 'ROAD TO SKY Herenfietsshirt lange mouwen, geel/blauw – {v}', 'ROAD TO SKY Męska koszulka rowerowa z długim rękawem, żółty/niebieski – {v}', 'ROAD TO SKY Jersey de ciclismo masculino manga comprida, amarelo/azul – {v}', 'ROAD TO SKY قميص دراجات رجالي طويل الأكمام، أصفر/أزرق – {v}', 'ROAD TO SKY पुरुषों की लॉन्ग-स्लीव साइकिलिंग जर्सी, पीला/नीला – {v}'),
'review33-f3':('ROAD TO SKY Magnetische Oberrohrtasche 100 % Wasserdicht – {v}', 'ROAD TO SKY Magnetic top-tube bag, 100% waterproof (merchant description) – {v}', 'ROAD TO SKY Sacoche magnétique de tube supérieur, 100 % étanche (selon le marchand) – {v}', 'ROAD TO SKY Bolsa magnética de tubo superior, 100 % impermeable (según vendedor) – {v}', 'ROAD TO SKY Borsa magnetica da tubo superiore, impermeabile al 100% (secondo venditore) – {v}', 'ROAD TO SKY Magnetische bovenbuistas, 100% waterdicht (volgens verkoper) – {v}', 'ROAD TO SKY Magnetyczna torba na górną rurę, 100% wodoodporna (wg sprzedawcy) – {v}', 'ROAD TO SKY Bolsa magnética de tubo superior, 100% impermeável (segundo vendedor) – {v}', 'ROAD TO SKY حقيبة مغناطيسية للأنبوب العلوي، مقاومة للماء 100% (وصف التاجر) – {v}', 'ROAD TO SKY मैग्नेटिक टॉप-ट्यूब बैग, 100% वाटरप्रूफ (विक्रेता विवरण) – {v}'),
'review33-f4':('ROAD TO SKY Photochrome Fahrradbrille UV400 Schutz Verstellbare Nasenpads – {v}', 'ROAD TO SKY Photochromic cycling glasses UV400 protection and adjustable nose pads – {v}', 'ROAD TO SKY Lunettes cyclistes photochromiques protection UV400 et plaquettes nasales réglables – {v}', 'ROAD TO SKY Gafas de ciclismo fotocromáticas protección UV400 y almohadillas nasales ajustables – {v}', 'ROAD TO SKY Occhiali ciclismo fotocromatici protezione UV400 e naselli regolabili – {v}', 'ROAD TO SKY Fotochromatische fietsbril UV400-bescherming en verstelbare neuspads – {v}', 'ROAD TO SKY Fotochromowe okulary rowerowe ochrona UV400 i regulowane noski – {v}', 'ROAD TO SKY Óculos de ciclismo fotocromáticos proteção UV400 e apoios nasais ajustáveis – {v}', 'ROAD TO SKY نظارات دراجات متغيرة اللون بحماية UV400 ووسادات أنف قابلة للتعديل – {v}', 'ROAD TO SKY UV400 सुरक्षा और समायोज्य नोज पैड वाले फोटोक्रोमिक साइकिलिंग चश्मे – {v}'),
'review33-f5':('ROAD TO SKY Reflektierende 30120043 Fahrrad 2L Dreieckstasche – {v}', 'ROAD TO SKY Reflective bicycle triangle bag 30120043 2 L – {v}', 'ROAD TO SKY Sacoche triangulaire vélo réfléchissante 30120043 2 L – {v}', 'ROAD TO SKY Bolsa triangular reflectante de bicicleta 30120043 2 L – {v}', 'ROAD TO SKY Borsa triangolare bici riflettente 30120043 2 L – {v}', 'ROAD TO SKY Reflecterende driehoekige fietstas 30120043 2 L – {v}', 'ROAD TO SKY Odblaskowa trójkątna torba rowerowa 30120043 2 L – {v}', 'ROAD TO SKY Bolsa triangular refletora de bicicleta 30120043 2 L – {v}', 'ROAD TO SKY حقيبة دراجة مثلثة عاكسة 30120043 2 L – {v}', 'ROAD TO SKY रिफ्लेक्टिव साइकिल ट्रायंगल बैग 30120043 2 L – {v}'),
'review33-f6':('ROAD TO SKY Reflektierende Wasserabweisende Fahrrad Oberrohrtasche – {v}', 'ROAD TO SKY Reflective water-repellent bicycle top-tube bag – {v}', 'ROAD TO SKY Sacoche vélo de tube supérieur réfléchissante et déperlante – {v}', 'ROAD TO SKY Bolsa de tubo superior de bicicleta reflectante y repelente al agua – {v}', 'ROAD TO SKY Borsa bici da tubo superiore riflettente e idrorepellente – {v}', 'ROAD TO SKY Reflecterende waterafstotende bovenbuistas – {v}', 'ROAD TO SKY Odblaskowa hydrofobowa torba rowerowa na górną rurę – {v}', 'ROAD TO SKY Bolsa de tubo superior de bicicleta refletora e repelente à água – {v}', 'ROAD TO SKY حقيبة دراجة للأنبوب العلوي عاكسة وطاردة للماء – {v}', 'ROAD TO SKY रिफ्लेक्टिव पानी दूर रखने वाला साइकिल टॉप-ट्यूब बैग – {v}'),
'review33-f7':('ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad – {v}', 'ROAD TO SKY Breathable cotton sports/running socks for MTB & road cycling – {v}', 'ROAD TO SKY Chaussettes de sport/course en coton respirant VTT/route – {v}', 'ROAD TO SKY Calcetines deportivos/de carrera de algodón transpirable MTB/carretera – {v}', 'ROAD TO SKY Calze sportive/da corsa in cotone traspirante MTB/strada – {v}', 'ROAD TO SKY Ademende katoenen sport-/hardloopsokken MTB/racefiets – {v}', 'ROAD TO SKY Oddychające bawełniane skarpety sportowe/biegowe MTB/szosa – {v}', 'ROAD TO SKY Meias desportivas/de corrida de algodão respirável MTB/estrada – {v}', 'ROAD TO SKY جوارب رياضية وللجري من القطن القابل للتهوية للجبل والطريق – {v}', 'ROAD TO SKY MTB/रोड साइकिलिंग के सांस लेने योग्य कॉटन स्पोर्ट्स/रनिंग मोज़े – {v}'),
'review33-f8':('ROAD TO SKY wasserabweisend reflektierende Fahrradlenkertasche – {v}', 'ROAD TO SKY Water-repellent reflective bicycle handlebar bag – {v}', 'ROAD TO SKY Sacoche de guidon vélo déperlante et réfléchissante – {v}', 'ROAD TO SKY Bolsa de manillar de bicicleta repelente al agua y reflectante – {v}', 'ROAD TO SKY Borsa manubrio bici idrorepellente e riflettente – {v}', 'ROAD TO SKY Waterafstotende reflecterende fietsstuurtas – {v}', 'ROAD TO SKY Hydrofobowa odblaskowa torba rowerowa na kierownicę – {v}', 'ROAD TO SKY Bolsa de guiador de bicicleta repelente à água e refletora – {v}', 'ROAD TO SKY حقيبة مقود دراجة طاردة للماء وعاكسة – {v}', 'ROAD TO SKY पानी दूर रखने वाला रिफ्लेक्टिव साइकिल हैंडलबार बैग – {v}'),
'review33-f9':('ROAD TO SKY wasserabweisend Reflektierende Zylindrische Lenkertasche – {v}', 'ROAD TO SKY Water-repellent reflective cylindrical handlebar bag – {v}', 'ROAD TO SKY Sacoche cylindrique de guidon déperlante et réfléchissante – {v}', 'ROAD TO SKY Bolsa cilíndrica de manillar repelente al agua y reflectante – {v}', 'ROAD TO SKY Borsa cilindrica da manubrio idrorepellente e riflettente – {v}', 'ROAD TO SKY Waterafstotende reflecterende cilindrische stuurtas – {v}', 'ROAD TO SKY Hydrofobowa odblaskowa cylindryczna torba na kierownicę – {v}', 'ROAD TO SKY Bolsa cilíndrica de guiador repelente à água e refletora – {v}', 'ROAD TO SKY حقيبة مقود أسطوانية طاردة للماء وعاكسة – {v}', 'ROAD TO SKY पानी दूर रखने वाला रिफ्लेक्टिव बेलनाकार हैंडलबार बैग – {v}'),
'review33-f10':('ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle – {v}', 'ROAD TO SKY Sleeveless warming merino wool cycling base layer – {v}', 'ROAD TO SKY Sous-vêtement cycliste mérinos chaud sans manches – {v}', 'ROAD TO SKY Camiseta interior de ciclismo térmica de lana merina sin mangas – {v}', 'ROAD TO SKY Strato base ciclismo caldo in lana merino senza maniche – {v}', 'ROAD TO SKY Mouwloze warme merinowollen fietsonderlaag – {v}', 'ROAD TO SKY Ocieplająca rowerowa warstwa bazowa bez rękawów z wełny merino – {v}', 'ROAD TO SKY Camisola interior de ciclismo quente sem mangas em lã merino – {v}', 'ROAD TO SKY طبقة دراجات داخلية دافئة بلا أكمام من صوف الميرينو – {v}', 'ROAD TO SKY गर्म स्लीवलेस मेरिनो ऊन साइकिलिंग बेस लेयर – {v}'),
'review33-f11':('Road-to-Sky Herren-Radlerhose mit Trägern – {v}', 'Road-to-Sky Men’s cycling bib shorts – {v}', 'Road-to-Sky Cuissard cycliste homme à bretelles – {v}', 'Road-to-Sky Culote de ciclismo para hombre con tirantes – {v}', 'Road-to-Sky Pantaloncini ciclismo uomo con bretelle – {v}', 'Road-to-Sky Herenfietsbroek met bretels – {v}', 'Road-to-Sky Męskie spodenki rowerowe na szelkach – {v}', 'Road-to-Sky Calções de ciclismo masculinos com alças – {v}', 'Road-to-Sky سروال دراجات رجالي قصير بحمالات – {v}', 'Road-to-Sky पुरुषों के साइकिलिंग बिब शॉर्ट्स – {v}'),
'review33-f12':('Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt – {v}', 'Road-to-Sky Breathable short-sleeve cycling base layer – {v}', 'Road-to-Sky Sous-vêtement cycliste respirant manches courtes – {v}', 'Road-to-Sky Camiseta interior de ciclismo transpirable manga corta – {v}', 'Road-to-Sky Strato base ciclismo traspirante maniche corte – {v}', 'Road-to-Sky Ademende fietsonderlaag korte mouwen – {v}', 'Road-to-Sky Oddychająca rowerowa warstwa bazowa z krótkim rękawem – {v}', 'Road-to-Sky Camisola interior de ciclismo respirável manga curta – {v}', 'Road-to-Sky طبقة دراجات داخلية قابلة للتهوية قصيرة الأكمام – {v}', 'Road-to-Sky सांस लेने योग्य शॉर्ट-स्लीव साइकिलिंग बेस लेयर – {v}'),
'review33-f13':('ROCKBROS 100 % wasserdichte Transporttaschen mit Netztasche 27L – {v}', 'ROCKBROS 27 L transport bags with mesh pocket, 100% waterproof (merchant description) – {v}', 'ROCKBROS Sacoches de transport 27 L avec poche filet, 100 % étanches (selon le marchand) – {v}', 'ROCKBROS Bolsas de transporte 27 L con bolsillo de malla, 100 % impermeables (según vendedor) – {v}', 'ROCKBROS Borse da trasporto 27 L con tasca a rete, impermeabili al 100% (secondo venditore) – {v}', 'ROCKBROS Transporttassen 27 L met gaasvak, 100% waterdicht (volgens verkoper) – {v}', 'ROCKBROS Torby transportowe 27 L z kieszenią siatkową, 100% wodoodporne (wg sprzedawcy) – {v}', 'ROCKBROS Bolsas de transporte 27 L com bolso de rede, 100% impermeáveis (segundo vendedor) – {v}', 'ROCKBROS حقائب نقل 27 L بجيب شبكي، مقاومة للماء 100% (وصف التاجر) – {v}', 'ROCKBROS जालीदार जेब वाले 27 L ट्रांसपोर्ट बैग, 100% वाटरप्रूफ (विक्रेता विवरण) – {v}'),
'review33-f14':('ROCKBROS 100dB Versteckte Fahrradklingel Regenfest und Rostfrei – {v}', 'ROCKBROS Concealed bicycle bell 100 dB, rain- and rust-resistant (merchant description) – {v}', 'ROCKBROS Sonnette vélo dissimulée 100 dB, résistante à la pluie et à la rouille (selon le marchand) – {v}', 'ROCKBROS Timbre oculto de bicicleta 100 dB, resistente a lluvia y óxido (según vendedor) – {v}', 'ROCKBROS Campanello bici nascosto 100 dB, resistente a pioggia e ruggine (secondo venditore) – {v}', 'ROCKBROS Verborgen fietsbel 100 dB, regen- en roestbestendig (volgens verkoper) – {v}', 'ROCKBROS Ukryty dzwonek rowerowy 100 dB odporny na deszcz i rdzę (wg sprzedawcy) – {v}', 'ROCKBROS Campainha de bicicleta oculta 100 dB, resistente à chuva e ferrugem (segundo vendedor) – {v}', 'ROCKBROS جرس دراجة مخفي 100 dB مقاوم للمطر والصدأ (وصف التاجر) – {v}', 'ROCKBROS छिपी हुई 100 dB साइकिल बेल, बारिश और जंग प्रतिरोधी (विक्रेता विवरण) – {v}'),
'review33-f15':('ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter – {v}', 'ROCKBROS Lightweight PC bicycle bottle cage 35 g – {v}', 'ROCKBROS Porte-bidon vélo léger PC 35 g – {v}', 'ROCKBROS Portabidón ligero bicicleta PC 35 g – {v}', 'ROCKBROS Portaborraccia bici leggero PC 35 g – {v}', 'ROCKBROS Lichte fiets bidonhouder PC 35 g – {v}', 'ROCKBROS Lekki koszyk rowerowy na bidon PC 35 g – {v}', 'ROCKBROS Porta-bidão leve bicicleta PC 35 g – {v}', 'ROCKBROS حامل زجاجة دراجة خفيف PC 35 g – {v}', 'ROCKBROS हल्का PC साइकिल बॉटल केज 35 g – {v}'),
'review35-f1':('ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter – {v}', 'ROCKBROS Lightweight PC bicycle bottle cage 35 g – {v}', 'ROCKBROS Porte-bidon vélo léger PC 35 g – {v}', 'ROCKBROS Portabidón ligero bicicleta PC 35 g – {v}', 'ROCKBROS Portaborraccia bici leggero PC 35 g – {v}', 'ROCKBROS Lichte fiets bidonhouder PC 35 g – {v}', 'ROCKBROS Lekki koszyk rowerowy na bidon PC 35 g – {v}', 'ROCKBROS Porta-bidão leve bicicleta PC 35 g – {v}', 'ROCKBROS حامل زجاجة دراجة خفيف PC 35 g – {v}', 'ROCKBROS हल्का PC साइकिल बॉटल केज 35 g – {v}'),
'review35-f2':('ROCKBROS Alu Universal Flaschenhalter Adapter für Fahrrad und Motorrad – {v}', 'ROCKBROS Universal aluminium bottle cage adapter for bicycle/motorcycle – {v}', 'ROCKBROS Adaptateur universel en aluminium pour porte-bidon vélo/moto – {v}', 'ROCKBROS Adaptador universal de aluminio para portabidón de bicicleta/moto – {v}', 'ROCKBROS Adattatore universale in alluminio per portaborraccia bici/moto – {v}', 'ROCKBROS Universele aluminium bidonhouderadapter voor fiets/motor – {v}', 'ROCKBROS Uniwersalny aluminiowy adapter koszyka na bidon do roweru/motocykla – {v}', 'ROCKBROS Adaptador universal de alumínio para porta-bidão de bicicleta/moto – {v}', 'ROCKBROS محوّل ألمنيوم عالمي لحامل زجاجة الدراجة والدراجة النارية – {v}', 'ROCKBROS साइकिल/मोटरसाइकिल के बॉटल केज का यूनिवर्सल एल्युमिनियम एडाप्टर – {v}'),
'review35-f3':('ROCKBROS Aluminium Platform Pedale 9/16 Zoll für MTB E-Bike Stadtrad – {v}', 'ROCKBROS Aluminium platform pedals 9/16 in for MTB/e-bike/city bike – {v}', 'ROCKBROS Pédales plates aluminium 9/16 po VTT/vélo électrique/ville – {v}', 'ROCKBROS Pedales de plataforma de aluminio 9/16 pulgadas MTB/bici eléctrica/urbana – {v}', 'ROCKBROS Pedali a piattaforma in alluminio 9/16 pollici MTB/e-bike/city bike – {v}', 'ROCKBROS Aluminium platformpedalen 9/16 inch MTB/e-bike/stadsfiets – {v}', 'ROCKBROS Aluminiowe pedały platformowe 9/16 cala MTB/e-bike/rower miejski – {v}', 'ROCKBROS Pedais de plataforma em alumínio 9/16 pol. MTB/bicicleta elétrica/urbana – {v}', 'ROCKBROS دواسات منصة ألمنيوم 9/16 بوصة للدراجة الجبلية والكهربائية ودراجة المدينة – {v}', 'ROCKBROS MTB/ई-बाइक/सिटी बाइक के 9/16 इंच एल्युमिनियम फ्लैट पैडल – {v}'),
'review35-f4':('ROCKBROS Armlinge Arm Sleeve Sonnenschutz Kühles Gefühl Schnell Trocknend – {v}', 'ROCKBROS Quick-drying cooling sun-protection arm sleeves – {v}', 'ROCKBROS Manchettes rafraîchissantes solaires à séchage rapide – {v}', 'ROCKBROS Manguitos refrescantes de protección solar y secado rápido – {v}', 'ROCKBROS Manicotti rinfrescanti a protezione solare ad asciugatura rapida – {v}', 'ROCKBROS Sneldrogende verkoelende zonwerende armstukken – {v}', 'ROCKBROS Szybkoschnące chłodzące rękawki chroniące przed słońcem – {v}', 'ROCKBROS Manguitos refrescantes de proteção solar e secagem rápida – {v}', 'ROCKBROS أكمام ذراع مبردة سريعة الجفاف للحماية من الشمس – {v}', 'ROCKBROS जल्दी सूखने वाली ठंडक और धूप से सुरक्षा देने वाली आर्म स्लीव्स – {v}'),
'review35-f5':('ROCKBROS Armlinge Winter Armwärmer für Radsport Wandern Laufen Outdoor – {v}', 'ROCKBROS Winter arm warmers for cycling, hiking and running – {v}', 'ROCKBROS Manchettes d’hiver pour cyclisme, randonnée et course – {v}', 'ROCKBROS Manguitos de invierno para ciclismo, senderismo y carrera – {v}', 'ROCKBROS Manicotti invernali per ciclismo, escursioni e corsa – {v}', 'ROCKBROS Winterarmwarmers voor fietsen, wandelen en hardlopen – {v}', 'ROCKBROS Zimowe ocieplacze ramion do jazdy na rowerze, wędrówek i biegania – {v}', 'ROCKBROS Manguitos de inverno para ciclismo, caminhadas e corrida – {v}', 'ROCKBROS أكمام تدفئة شتوية للدراجات والمشي والجري – {v}', 'ROCKBROS साइकिलिंग, पैदल यात्रा और दौड़ के विंटर आर्म वॉर्मर – {v}'),
'review35-f6':('ROCKBROS Balaclava Winter Skimaske Warm Sturmmaske Unisex Einheitsgröße – {v}', 'ROCKBROS Warm unisex winter balaclava, one size – {v}', 'ROCKBROS Cagoule chaude d’hiver unisexe, taille unique – {v}', 'ROCKBROS Pasamontañas de invierno cálido unisex, talla única – {v}', 'ROCKBROS Passamontagna invernale caldo unisex, taglia unica – {v}', 'ROCKBROS Warme uniseks winterbivakmuts, één maat – {v}', 'ROCKBROS Ciepła zimowa kominiarka unisex, rozmiar uniwersalny – {v}', 'ROCKBROS Balaclava quente de inverno unissexo, tamanho único – {v}', 'ROCKBROS غطاء رأس شتوي دافئ للجنسين، مقاس واحد – {v}', 'ROCKBROS गर्म यूनिसेक्स विंटर बालाक्लावा, एक साइज़ – {v}'),
'review35-f7':('ROCKBROS Balaclava Winter Thermal Fahrrad Vollgesichtsmaske Sturmmaske – {v}', 'ROCKBROS Thermal winter full-face cycling mask – {v}', 'ROCKBROS Masque intégral thermique d’hiver pour vélo – {v}', 'ROCKBROS Máscara térmica integral de invierno para ciclismo – {v}', 'ROCKBROS Maschera integrale termica invernale da ciclismo – {v}', 'ROCKBROS Thermisch wintergezichtsmasker voor fietsen – {v}', 'ROCKBROS Zimowa termiczna maska rowerowa na całą twarz – {v}', 'ROCKBROS Máscara térmica integral de inverno para ciclismo – {v}', 'ROCKBROS قناع دراجة حراري شتوي للوجه بالكامل – {v}', 'ROCKBROS साइकिलिंग के लिए थर्मल विंटर फुल-फेस मास्क – {v}'),
'review35-f8':('ROCKBROS Beheizbare Fahrradjacke mit Typ-C-Anschluss – {v}', 'ROCKBROS Heated cycling jacket with Type-C port – {v}', 'ROCKBROS Veste chauffante de cyclisme avec port Type-C – {v}', 'ROCKBROS Chaqueta calefactable de ciclismo con puerto Type-C – {v}', 'ROCKBROS Giacca riscaldata da ciclismo con porta Type-C – {v}', 'ROCKBROS Verwarmde fietsjas met Type-C-poort – {v}', 'ROCKBROS Podgrzewana kurtka rowerowa z portem Type-C – {v}', 'ROCKBROS Casaco aquecido de ciclismo com porta Type-C – {v}', 'ROCKBROS سترة دراجات مدفأة بمنفذ Type-C – {v}', 'ROCKBROS Type-C पोर्ट वाली हीटेड साइकिलिंग जैकेट – {v}'),
'review35-f9':('ROCKBROS Classic Brass Fahrradklingel Mini Fahrradglocken 1-2 Ringtone – {v}', 'ROCKBROS Classic Brass mini bicycle bell – {v}', 'ROCKBROS Mini sonnette vélo Classic Brass – {v}', 'ROCKBROS Minitimbre de bicicleta Classic Brass – {v}', 'ROCKBROS Mini campanello bici Classic Brass – {v}', 'ROCKBROS Classic Brass mini fietsbel – {v}', 'ROCKBROS Mini dzwonek rowerowy Classic Brass – {v}', 'ROCKBROS Mini campainha de bicicleta Classic Brass – {v}', 'ROCKBROS جرس دراجة صغير Classic Brass – {v}', 'ROCKBROS Classic Brass मिनी साइकिल बेल – {v}'),
'review35-f10':('ROCKBROS Dachträger Adapter – {v}', 'ROCKBROS Roof rack adapter – {v}', 'ROCKBROS Adaptateur de porte-vélo de toit – {v}', 'ROCKBROS Adaptador de portabicicletas de techo – {v}', 'ROCKBROS Adattatore per portabici da tetto – {v}', 'ROCKBROS Dakfietsdrageradapter – {v}', 'ROCKBROS Adapter bagażnika rowerowego dachowego – {v}', 'ROCKBROS Adaptador de suporte de bicicleta de tejadilho – {v}', 'ROCKBROS محوّل حامل دراجات السقف – {v}', 'ROCKBROS रूफ बाइक रैक एडाप्टर – {v}'),
'review35-f11':('ROCKBROS Damen Radunterhose Atmungsaktive 4D Gepolsterte Radlerhose Elastisch – {v}', 'ROCKBROS Women’s breathable elastic 4D padded cycling underwear – {v}', 'ROCKBROS Sous-vêtement cycliste femme respirant et extensible rembourré 4D – {v}', 'ROCKBROS Ropa interior de ciclismo transpirable y elástica para mujer con acolchado 4D – {v}', 'ROCKBROS Intimo da ciclismo donna traspirante elastico con imbottitura 4D – {v}', 'ROCKBROS Ademende elastische damesfietsonderkleding met 4D-padding – {v}', 'ROCKBROS Oddychająca elastyczna damska bielizna rowerowa z wkładką 4D – {v}', 'ROCKBROS Roupa interior de ciclismo feminina respirável e elástica com acolchoamento 4D – {v}', 'ROCKBROS ملابس داخلية نسائية للدراجات مرنة وقابلة للتهوية ببطانة 4D – {v}', 'ROCKBROS महिलाओं का सांस लेने योग्य लचीला 4D पैडेड साइकिलिंग अंडरवियर – {v}'),
'review35-f12':('ROCKBROS Damen Radunterhose mit 3D Gepolsterte Radlerhose Atmungsaktiv – {v}', 'ROCKBROS Women’s breathable 3D padded cycling underwear – {v}', 'ROCKBROS Sous-vêtement cycliste femme respirant rembourré 3D – {v}', 'ROCKBROS Ropa interior de ciclismo transpirable para mujer con acolchado 3D – {v}', 'ROCKBROS Intimo da ciclismo donna traspirante con imbottitura 3D – {v}', 'ROCKBROS Ademende damesfietsonderkleding met 3D-padding – {v}', 'ROCKBROS Oddychająca damska bielizna rowerowa z wkładką 3D – {v}', 'ROCKBROS Roupa interior de ciclismo feminina respirável com acolchoamento 3D – {v}', 'ROCKBROS ملابس داخلية نسائية للدراجات قابلة للتهوية ببطانة 3D – {v}', 'ROCKBROS महिलाओं का सांस लेने योग्य 3D पैडेड साइकिलिंग अंडरवियर – {v}'),
'review35-f13':('ROCKBROS Elektrische Beheizte Weste mit 3 Temperaturstufen für Herren/Damen – {v}', 'ROCKBROS Unisex electrically heated vest with 3 temperature settings – {v}', 'ROCKBROS Gilet chauffant électrique unisexe à 3 réglages de température – {v}', 'ROCKBROS Chaleco calefactable eléctrico unisex con 3 ajustes de temperatura – {v}', 'ROCKBROS Gilet riscaldato elettrico unisex con 3 livelli di temperatura – {v}', 'ROCKBROS Elektrisch verwarmd uniseks vest met 3 temperatuurstanden – {v}', 'ROCKBROS Elektrycznie podgrzewany bezrękawnik unisex z 3 ustawieniami temperatury – {v}', 'ROCKBROS Colete elétrico aquecido unissexo com 3 níveis de temperatura – {v}', 'ROCKBROS سترة تدفئة كهربائية للجنسين بثلاثة إعدادات حرارة – {v}', 'ROCKBROS 3 तापमान सेटिंग वाला यूनिसेक्स इलेक्ट्रिक हीटेड वेस्ट – {v}'),
'review35-f14':('ROCKBROS Erwachsene Profi-Sporthandschuhe Atmungsaktiv Elastisch – {v}', 'ROCKBROS Breathable elastic adult sports gloves – {v}', 'ROCKBROS Gants de sport adultes respirants et extensibles – {v}', 'ROCKBROS Guantes deportivos para adultos transpirables y elásticos – {v}', 'ROCKBROS Guanti sportivi adulti traspiranti ed elasticizzati – {v}', 'ROCKBROS Ademende elastische sporthandschoenen voor volwassenen – {v}', 'ROCKBROS Oddychające elastyczne rękawiczki sportowe dla dorosłych – {v}', 'ROCKBROS Luvas desportivas de adulto respiráveis e elásticas – {v}', 'ROCKBROS قفازات رياضية مرنة قابلة للتهوية للبالغين – {v}', 'ROCKBROS वयस्कों के सांस लेने योग्य लचीले स्पोर्ट्स ग्लव्स – {v}'),
'review35-f15':('ROCKBROS Fahrrad Beinlinge Warm Rutschfeste Winter Knieschützer Herren Damen – {v}', 'ROCKBROS Unisex non-slip winter cycling leg/knee warmers – {v}', 'ROCKBROS Jambières/genouillères d’hiver antidérapantes unisexes pour vélo – {v}', 'ROCKBROS Perneras/rodilleras de ciclismo de invierno antideslizantes unisex – {v}', 'ROCKBROS Gambali/ginocchiere invernali antiscivolo unisex da ciclismo – {v}', 'ROCKBROS Uniseks antislip winterbeen-/kniewarmers voor fietsen – {v}', 'ROCKBROS Zimowe antypoślizgowe ocieplacze nóg/kolan unisex do jazdy na rowerze – {v}', 'ROCKBROS Perneiras/joelheiras de ciclismo de inverno antiderrapantes unissexo – {v}', 'ROCKBROS مدفئات شتوية للساق والركبة للدراجات للجنسين مانعة للانزلاق – {v}', 'ROCKBROS यूनिसेक्स एंटी-स्लिप विंटर साइकिलिंग लेग/नी वॉर्मर – {v}'),
'review35-f16':('ROCKBROS Fahrrad Bügelschloss für Fahrräder & Motorräder aus legiertem – {v}', 'ROCKBROS U-lock for bicycles and motorcycles – {v}', 'ROCKBROS Antivol en U pour vélos et motos – {v}', 'ROCKBROS Candado en U para bicicletas y motos – {v}', 'ROCKBROS Lucchetto a U per bici e moto – {v}', 'ROCKBROS Beugelslot voor fietsen en motoren – {v}', 'ROCKBROS Zapięcie typu U do rowerów i motocykli – {v}', 'ROCKBROS Cadeado em U para bicicletas e motos – {v}', 'ROCKBROS قفل حرف U للدراجات والدراجات النارية – {v}', 'ROCKBROS साइकिल और मोटरसाइकिल का U-लॉक – {v}'),
'review35-f17':('ROCKBROS Fahrrad Flaschenhalter Getränkehalter Robust aus Alu Leicht 8 Farbe – {v}', 'ROCKBROS Lightweight aluminium bottle cage – {v}', 'ROCKBROS Porte-bidon léger en aluminium – {v}', 'ROCKBROS Portabidón ligero de aluminio – {v}', 'ROCKBROS Portaborraccia leggero in alluminio – {v}', 'ROCKBROS Lichte aluminium bidonhouder – {v}', 'ROCKBROS Lekki aluminiowy koszyk na bidon – {v}', 'ROCKBROS Porta-bidão leve em alumínio – {v}', 'ROCKBROS حامل زجاجة خفيف من الألمنيوم – {v}', 'ROCKBROS हल्का एल्युमिनियम बॉटल केज – {v}'),
}
CARD_LABEL_VARIANTS={
"Schwarz":("Schwarz","Black","Noir","Negro","Nero","Zwart","Czarny","Preto","أسود","काला"),
"Weiß":("Weiß","White","Blanc","Blanco","Bianco","Wit","Biały","Branco","أبيض","सफेद"),
"Orange":("Orange","Orange","Orange","Naranja","Arancione","Oranje","Pomarańczowy","Laranja","برتقالي","नारंगी"),
"Blau":("Blau","Blue","Bleu","Azul","Blu","Blauw","Niebieski","Azul","أزرق","नीला"),
'Rosa':('Rosa', 'Pink', 'Rose', 'Rosa', 'Rosa', 'Roze', 'Różowy', 'Rosa', 'وردي', 'गुलाबी'),
'Braun':('Braun', 'Brown', 'Marron', 'Marrón', 'Marrone', 'Bruin', 'Brązowy', 'Castanho', 'بني', 'भूरा'),
'Gelb':('Gelb', 'Yellow', 'Jaune', 'Amarillo', 'Giallo', 'Geel', 'Żółty', 'Amarelo', 'أصفر', 'पीला'),
'Grün':('Grün', 'Green', 'Vert', 'Verde', 'Verde', 'Groen', 'Zielony', 'Verde', 'أخضر', 'हरा'),
'Grau':('Grau', 'Grey', 'Gris', 'Gris', 'Grigio', 'Grijs', 'Szary', 'Cinzento', 'رمادي', 'धूसर'),
'Gold':('Gold', 'Gold', 'Or', 'Dorado', 'Oro', 'Goud', 'Złoty', 'Dourado', 'ذهبي', 'सुनहरा'),
'Goldbraun':('Goldbraun', 'Golden brown', 'Brun doré', 'Marrón dorado', 'Marrone dorato', 'Goudbruin', 'Złotobrązowy', 'Castanho dourado', 'بني ذهبي', 'सुनहरा भूरा'),
'Violett':('Violett', 'Violet', 'Violet', 'Violeta', 'Viola', 'Violet', 'Fioletowy', 'Violeta', 'بنفسجي', 'बैंगनी'),
'Blau-Grau':('Blau-Grau', 'Blue-Grey', 'Bleu-gris', 'Azul-gris', 'Blu-grigio', 'Blauw-grijs', 'Niebieski-szary', 'Azul-cinzento', 'أزرق ورمادي', 'नीला-धूसर'),
'Blau-Weiß':('Blau-Weiß', 'Blue-White', 'Bleu-blanc', 'Azul-blanco', 'Blu-bianco', 'Blauw-wit', 'Niebieski-biały', 'Azul-branco', 'أزرق وأبيض', 'नीला-सफेद'),
'Gelb-Weiß':('Gelb-Weiß', 'Yellow-White', 'Jaune-blanc', 'Amarillo-blanco', 'Giallo-bianco', 'Geel-wit', 'Żółty-biały', 'Amarelo-branco', 'أصفر وأبيض', 'पीला-सफेद'),
'Grau-Selbsttönend':('Grau-Selbsttönend', 'Grey-Photochromic', 'Gris-photochromique', 'Gris-fotocromático', 'Grigio-fotocromatico', 'Grijs-meekleurend', 'Szary-fotochromowy', 'Cinzento-fotocromático', 'رمادي متغيّر التعتيم', 'धूसर-फोटोक्रोमिक'),
'Hell Transparent-Selbsttönend':('Hell Transparent-Selbsttönend', 'Light clear-Photochromic', 'Clair transparent-photochromique', 'Claro transparente-fotocromático', 'Chiaro trasparente-fotocromatico', 'Licht transparant-meekleurend', 'Jasny przezroczysty-fotochromowy', 'Claro transparente-fotocromático', 'شفاف فاتح متغيّر التعتيم', 'हल्का पारदर्शी-फोटोक्रोमिक'),
'Rot-Selbsttönend':('Rot-Selbsttönend', 'Red-Photochromic', 'Rouge-photochromique', 'Rojo-fotocromático', 'Rosso-fotocromatico', 'Rood-meekleurend', 'Czerwony-fotochromowy', 'Vermelho-fotocromático', 'أحمر متغيّر التعتيم', 'लाल-फोटोक्रोमिक'),
'Schwarz (Antibeschlag-Glas)':('Schwarz (Antibeschlag-Glas)', 'Black (anti-fog lens)', 'Noir (verre antibuée)', 'Negro (lente antivaho)', 'Nero (lente antiappannamento)', 'Zwart (anticondenslens)', 'Czarny (soczewka przeciwmgielna)', 'Preto (lente antiembaciamento)', 'أسود (عدسة مقاومة للضباب)', 'काला (एंटी-फॉग लेंस)'),
'Weiß (Antibeschlag-Glas)':('Weiß (Antibeschlag-Glas)', 'White (anti-fog lens)', 'Blanc (verre antibuée)', 'Blanco (lente antivaho)', 'Bianco (lente antiappannamento)', 'Wit (anticondenslens)', 'Biały (soczewka przeciwmgielna)', 'Branco (lente antiembaciamento)', 'أبيض (عدسة مقاومة للضباب)', 'सफेद (एंटी-फॉग लेंस)'),
'mit Polsterung':('mit Polsterung', 'With padding', 'Avec rembourrage', 'Con acolchado', 'Con imbottitura', 'Met padding', 'Z wyściółką', 'Com acolchoamento', 'مع حشوة', 'पैडिंग सहित'),
'ohne Polsterung':('ohne Polsterung', 'Without padding', 'Sans rembourrage', 'Sin acolchado', 'Senza imbottitura', 'Zonder padding', 'Bez wyściółki', 'Sem acolchoamento', 'بدون حشوة', 'बिना पैडिंग'),
'mit Barometer':('mit Barometer', 'With pressure gauge', 'Avec manomètre', 'Con manómetro', 'Con manometro', 'Met drukmeter', 'Z manometrem', 'Com manómetro', 'مع مقياس ضغط', 'प्रेशर गेज सहित'),
'ohne Barometer':('ohne Barometer', 'Without pressure gauge', 'Sans manomètre', 'Sin manómetro', 'Senza manometro', 'Zonder drukmeter', 'Bez manometru', 'Sem manómetro', 'بدون مقياس ضغط', 'बिना प्रेशर गेज'),
'Grün / L':('Grün / L', 'Green / L', 'Vert / L', 'Verde / L', 'Verde / L', 'Groen / L', 'Zielony / L', 'Verde / L', 'أخضر / L', 'हरा / L'),
'Grün / M':('Grün / M', 'Green / M', 'Vert / M', 'Verde / M', 'Verde / M', 'Groen / M', 'Zielony / M', 'Verde / M', 'أخضر / M', 'हरा / M'),
'Grün / S':('Grün / S', 'Green / S', 'Vert / S', 'Verde / S', 'Verde / S', 'Groen / S', 'Zielony / S', 'Verde / S', 'أخضر / S', 'हरा / S'),
'Schwarz / M':('Schwarz / M', 'Black / M', 'Noir / M', 'Negro / M', 'Nero / M', 'Zwart / M', 'Czarny / M', 'Preto / M', 'أسود / M', 'काला / M'),
'Schwarz / S':('Schwarz / S', 'Black / S', 'Noir / S', 'Negro / S', 'Nero / S', 'Zwart / S', 'Czarny / S', 'Preto / S', 'أسود / S', 'काला / S'),
'Weiß / S':('Weiß / S', 'White / S', 'Blanc / S', 'Blanco / S', 'Bianco / S', 'Wit / S', 'Biały / S', 'Branco / S', 'أبيض / S', 'सफेद / S'),
'Grau / L':('Grau / L', 'Grey / L', 'Gris / L', 'Gris / L', 'Grigio / L', 'Grijs / L', 'Szary / L', 'Cinzento / L', 'رمادي / L', 'धूसर / L'),
'Grau / S':('Grau / S', 'Grey / S', 'Gris / S', 'Gris / S', 'Grigio / S', 'Grijs / S', 'Szary / S', 'Cinzento / S', 'رمادي / S', 'धूसर / S'),
'Schwarz / L':('Schwarz / L', 'Black / L', 'Noir / L', 'Negro / L', 'Nero / L', 'Zwart / L', 'Czarny / L', 'Preto / L', 'أسود / L', 'काला / L'),
'Rot':('Rot', 'Red', 'Rouge', 'Rojo', 'Rosso', 'Rood', 'Czerwony', 'Vermelho', 'أحمر', 'लाल'),
'Lila':('Lila', 'Purple', 'Violet', 'Morado', 'Viola', 'Paars', 'Fioletowy', 'Roxo', 'بنفسجي', 'बैंगनी'),
'Hellgrau':('Hellgrau', 'Light grey', 'Gris clair', 'Gris claro', 'Grigio chiaro', 'Lichtgrijs', 'Jasnoszary', 'Cinzento claro', 'رمادي فاتح', 'हल्का धूसर'),
'Beige':('Beige', 'Beige', 'Beige', 'Beige', 'Beige', 'Beige', 'Beżowy', 'Bege', 'بيج', 'बेज'),
'Weiße Graffiti':('Weiße Graffiti', 'White graffiti', 'Graffiti blanc', 'Grafiti blanco', 'Graffiti bianco', 'Witte graffiti', 'Białe graffiti', 'Graffiti branco', 'غرافيتي أبيض', 'सफेद ग्रैफिटी'),
'Schwarze Karomuster':('Schwarze Karomuster', 'Black check pattern', 'Motif à carreaux noirs', 'Cuadros negros', 'Motivo a quadri neri', 'Zwart ruitpatroon', 'Czarna kratka', 'Padrão xadrez preto', 'نقشة مربعات سوداء', 'काला चेक पैटर्न'),
'Schwarz-Orange':('Schwarz-Orange', 'Black-Orange', 'Noir-orange', 'Negro-naranja', 'Nero-arancione', 'Zwart-oranje', 'Czarny-pomarańczowy', 'Preto-laranja', 'أسود وبرتقالي', 'काला-नारंगी'),
'Orange-Schwarz':('Orange-Schwarz', 'Orange-Black', 'Orange-noir', 'Naranja-negro', 'Arancione-nero', 'Oranje-zwart', 'Pomarańczowy-czarny', 'Laranja-preto', 'برتقالي وأسود', 'नारंगी-काला'),
'Orange-Weiß':('Orange-Weiß', 'Orange-White', 'Orange-blanc', 'Naranja-blanco', 'Arancione-bianco', 'Oranje-wit', 'Pomarańczowy-biały', 'Laranja-branco', 'برتقالي وأبيض', 'नारंगी-सफेद'),
'Schwarz-Weiß':('Schwarz-Weiß', 'Black-White', 'Noir-blanc', 'Negro-blanco', 'Nero-bianco', 'Zwart-wit', 'Czarny-biały', 'Preto-branco', 'أسود وأبيض', 'काला-सफेद'),
'Blau*2':('Blau ×2', 'Blue ×2', 'Bleu ×2', 'Azul ×2', 'Blu ×2', 'Blauw ×2', 'Niebieski ×2', 'Azul ×2', 'أزرق ×2', 'नीला ×2'),
'Schwarz*2':('Schwarz ×2', 'Black ×2', 'Noir ×2', 'Negro ×2', 'Nero ×2', 'Zwart ×2', 'Czarny ×2', 'Preto ×2', 'أسود ×2', 'काला ×2'),
'2XL':('2XL', '2XL', '2XL', '2XL', '2XL', '2XL', '2XL', '2XL', '2XL', '2XL'),
'L':('L', 'L', 'L', 'L', 'L', 'L', 'L', 'L', 'L', 'L'),
'M':('M', 'M', 'M', 'M', 'M', 'M', 'M', 'M', 'M', 'M'),
'XL':('XL', 'XL', 'XL', 'XL', 'XL', 'XL', 'XL', 'XL', 'XL', 'XL'),
'M/L':('M/L', 'M/L', 'M/L', 'M/L', 'M/L', 'M/L', 'M/L', 'M/L', 'M/L', 'M/L'),
'XL/XXL':('XL/XXL', 'XL/XXL', 'XL/XXL', 'XL/XXL', 'XL/XXL', 'XL/XXL', 'XL/XXL', 'XL/XXL', 'XL/XXL', 'XL/XXL'),
'Blau / 2XL':('Blau / 2XL', 'Blue / 2XL', 'Bleu / 2XL', 'Azul / 2XL', 'Blu / 2XL', 'Blauw / 2XL', 'Niebieski / 2XL', 'Azul / 2XL', 'أزرق / 2XL', 'नीला / 2XL'),
'Schwarz / XL':('Schwarz / XL', 'Black / XL', 'Noir / XL', 'Negro / XL', 'Nero / XL', 'Zwart / XL', 'Czarny / XL', 'Preto / XL', 'أسود / XL', 'काला / XL'),
'Grau / 2XL':('Grau / 2XL', 'Grey / 2XL', 'Gris / 2XL', 'Gris / 2XL', 'Grigio / 2XL', 'Grijs / 2XL', 'Szary / 2XL', 'Cinzento / 2XL', 'رمادي / 2XL', 'धूसर / 2XL'),
'Grau / M':('Grau / M', 'Grey / M', 'Gris / M', 'Gris / M', 'Grigio / M', 'Grijs / M', 'Szary / M', 'Cinzento / M', 'رمادي / M', 'धूसर / M'),
'Grau / XL':('Grau / XL', 'Grey / XL', 'Gris / XL', 'Gris / XL', 'Grigio / XL', 'Grijs / XL', 'Szary / XL', 'Cinzento / XL', 'رمادي / XL', 'धूसर / XL'),
'Grün / 2XL':('Grün / 2XL', 'Green / 2XL', 'Vert / 2XL', 'Verde / 2XL', 'Verde / 2XL', 'Groen / 2XL', 'Zielony / 2XL', 'Verde / 2XL', 'أخضر / 2XL', 'हरा / 2XL'),
'Grün / XL':('Grün / XL', 'Green / XL', 'Vert / XL', 'Verde / XL', 'Verde / XL', 'Groen / XL', 'Zielony / XL', 'Verde / XL', 'أخضر / XL', 'हरा / XL'),
'Beige / 2XL':('Beige / 2XL', 'Beige / 2XL', 'Beige / 2XL', 'Beige / 2XL', 'Beige / 2XL', 'Beige / 2XL', 'Beżowy / 2XL', 'Bege / 2XL', 'بيج / 2XL', 'बेज / 2XL'),
'Beige / L':('Beige / L', 'Beige / L', 'Beige / L', 'Beige / L', 'Beige / L', 'Beige / L', 'Beżowy / L', 'Bege / L', 'بيج / L', 'बेज / L'),
'Beige / M':('Beige / M', 'Beige / M', 'Beige / M', 'Beige / M', 'Beige / M', 'Beige / M', 'Beżowy / M', 'Bege / M', 'بيج / M', 'बेज / M'),
'Beige / S':('Beige / S', 'Beige / S', 'Beige / S', 'Beige / S', 'Beige / S', 'Beige / S', 'Beżowy / S', 'Bege / S', 'بيج / S', 'बेज / S'),
'Beige / XL':('Beige / XL', 'Beige / XL', 'Beige / XL', 'Beige / XL', 'Beige / XL', 'Beige / XL', 'Beżowy / XL', 'Bege / XL', 'بيج / XL', 'बेज / XL'),
'Olivgrün':('Olivgrün', 'Olive green', 'Vert olive', 'Verde oliva', 'Verde oliva', 'Olijfgroen', 'Oliwkowy', 'Verde-azeitona', 'أخضر زيتوني', 'ऑलिव ग्रीन'),
'Silber':('Silber', 'Silver', 'Argent', 'Plata', 'Argento', 'Zilver', 'Srebrny', 'Prateado', 'فضي', 'सिल्वर'),
'Titan':('Titan', 'Titanium colour', 'Couleur titane', 'Color titanio', 'Colore titanio', 'Titaniumkleur', 'Kolor tytanowy', 'Cor titânio', 'لون تيتانيوم', 'टाइटेनियम रंग'),
'black':('black', 'Black', 'Noir', 'Negro', 'Nero', 'Zwart', 'Czarny', 'Preto', 'أسود', 'काला'),
'blue':('blue', 'Blue', 'Bleu', 'Azul', 'Blu', 'Blauw', 'Niebieski', 'Azul', 'أزرق', 'नीला'),
'yellow':('yellow', 'Yellow', 'Jaune', 'Amarillo', 'Giallo', 'Geel', 'Żółty', 'Amarelo', 'أصفر', 'पीला'),
'S':('S', 'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S'),
'XXL':('XXL', 'XXL', 'XXL', 'XXL', 'XXL', 'XXL', 'XXL', 'XXL', 'XXL', 'XXL'),
'Blau / L':('Blau / L', 'Blue / L', 'Bleu / L', 'Azul / L', 'Blu / L', 'Blauw / L', 'Niebieski / L', 'Azul / L', 'أزرق / L', 'नीला / L'),
'Blau / M':('Blau / M', 'Blue / M', 'Bleu / M', 'Azul / M', 'Blu / M', 'Blauw / M', 'Niebieski / M', 'Azul / M', 'أزرق / M', 'नीला / M'),
'Blau / XL':('Blau / XL', 'Blue / XL', 'Bleu / XL', 'Azul / XL', 'Blu / XL', 'Blauw / XL', 'Niebieski / XL', 'Azul / XL', 'أزرق / XL', 'नीला / XL'),
'Schwarz / 2XL':('Schwarz / 2XL', 'Black / 2XL', 'Noir / 2XL', 'Negro / 2XL', 'Nero / 2XL', 'Zwart / 2XL', 'Czarny / 2XL', 'Preto / 2XL', 'أسود / 2XL', 'काला / 2XL'),
'Weiß / 2XL':('Weiß / 2XL', 'White / 2XL', 'Blanc / 2XL', 'Blanco / 2XL', 'Bianco / 2XL', 'Wit / 2XL', 'Biały / 2XL', 'Branco / 2XL', 'أبيض / 2XL', 'सफेद / 2XL'),
'Weiß / L':('Weiß / L', 'White / L', 'Blanc / L', 'Blanco / L', 'Bianco / L', 'Wit / L', 'Biały / L', 'Branco / L', 'أبيض / L', 'सफेद / L'),
'Weiß / M':('Weiß / M', 'White / M', 'Blanc / M', 'Blanco / M', 'Bianco / M', 'Wit / M', 'Biały / M', 'Branco / M', 'أبيض / M', 'सफेद / M'),
'Weiß / XL':('Weiß / XL', 'White / XL', 'Blanc / XL', 'Blanco / XL', 'Bianco / XL', 'Wit / XL', 'Biały / XL', 'Branco / XL', 'أبيض / XL', 'सफेद / XL'),
'Braun / L':('Braun / L', 'Brown / L', 'Marron / L', 'Marrón / L', 'Marrone / L', 'Bruin / L', 'Brązowy / L', 'Castanho / L', 'بني / L', 'भूरा / L'),
'Braun / M':('Braun / M', 'Brown / M', 'Marron / M', 'Marrón / M', 'Marrone / M', 'Bruin / M', 'Brązowy / M', 'Castanho / M', 'بني / M', 'भूरा / M'),
'Braun / S':('Braun / S', 'Brown / S', 'Marron / S', 'Marrón / S', 'Marrone / S', 'Bruin / S', 'Brązowy / S', 'Castanho / S', 'بني / S', 'भूरा / S'),
'Braun / XL':('Braun / XL', 'Brown / XL', 'Marron / XL', 'Marrón / XL', 'Marrone / XL', 'Bruin / XL', 'Brązowy / XL', 'Castanho / XL', 'بني / XL', 'भूरा / XL'),
'4XL':('4XL', '4XL', '4XL', '4XL', '4XL', '4XL', '4XL', '4XL', '4XL', '4XL'),
'Blau / 3XL':('Blau / 3XL', 'Blue / 3XL', 'Bleu / 3XL', 'Azul / 3XL', 'Blu / 3XL', 'Blauw / 3XL', 'Niebieski / 3XL', 'Azul / 3XL', 'أزرق / 3XL', 'नीला / 3XL'),
'Blau / S':('Blau / S', 'Blue / S', 'Bleu / S', 'Azul / S', 'Blu / S', 'Blauw / S', 'Niebieski / S', 'Azul / S', 'أزرق / S', 'नीला / S'),
'Blau / XS':('Blau / XS', 'Blue / XS', 'Bleu / XS', 'Azul / XS', 'Blu / XS', 'Blauw / XS', 'Niebieski / XS', 'Azul / XS', 'أزرق / XS', 'नीला / XS'),
'Grau / 3XL':('Grau / 3XL', 'Grey / 3XL', 'Gris / 3XL', 'Gris / 3XL', 'Grigio / 3XL', 'Grijs / 3XL', 'Szary / 3XL', 'Cinzento / 3XL', 'رمادي / 3XL', 'धूसर / 3XL'),
'Grau / XS':('Grau / XS', 'Grey / XS', 'Gris / XS', 'Gris / XS', 'Grigio / XS', 'Grijs / XS', 'Szary / XS', 'Cinzento / XS', 'رمادي / XS', 'धूसर / XS'),
'Olivgrün / 2XL':('Olivgrün / 2XL', 'Olive green / 2XL', 'Vert olive / 2XL', 'Verde oliva / 2XL', 'Verde oliva / 2XL', 'Olijfgroen / 2XL', 'Oliwkowy / 2XL', 'Verde-azeitona / 2XL', 'أخضر زيتوني / 2XL', 'ऑलिव ग्रीन / 2XL'),
'Olivgrün / 3XL':('Olivgrün / 3XL', 'Olive green / 3XL', 'Vert olive / 3XL', 'Verde oliva / 3XL', 'Verde oliva / 3XL', 'Olijfgroen / 3XL', 'Oliwkowy / 3XL', 'Verde-azeitona / 3XL', 'أخضر زيتوني / 3XL', 'ऑलिव ग्रीन / 3XL'),
'Olivgrün / M':('Olivgrün / M', 'Olive green / M', 'Vert olive / M', 'Verde oliva / M', 'Verde oliva / M', 'Olijfgroen / M', 'Oliwkowy / M', 'Verde-azeitona / M', 'أخضر زيتوني / M', 'ऑलिव ग्रीन / M'),
'Olivgrün / XL':('Olivgrün / XL', 'Olive green / XL', 'Vert olive / XL', 'Verde oliva / XL', 'Verde oliva / XL', 'Olijfgroen / XL', 'Oliwkowy / XL', 'Verde-azeitona / XL', 'أخضر زيتوني / XL', 'ऑलिव ग्रीन / XL'),
'Olivgrün / XS':('Olivgrün / XS', 'Olive green / XS', 'Vert olive / XS', 'Verde oliva / XS', 'Verde oliva / XS', 'Olijfgroen / XS', 'Oliwkowy / XS', 'Verde-azeitona / XS', 'أخضر زيتوني / XS', 'ऑलिव ग्रीन / XS'),
'Schwarz / 3XL':('Schwarz / 3XL', 'Black / 3XL', 'Noir / 3XL', 'Negro / 3XL', 'Nero / 3XL', 'Zwart / 3XL', 'Czarny / 3XL', 'Preto / 3XL', 'أسود / 3XL', 'काला / 3XL'),
'3XL':('3XL', '3XL', '3XL', '3XL', '3XL', '3XL', '3XL', '3XL', '3XL', '3XL'),
'Schwarz-Gold':('Schwarz-Gold', 'Black-gold', 'Noir-or', 'Negro-dorado', 'Nero-oro', 'Zwart-goud', 'Czarny-złoty', 'Preto-dourado', 'أسود وذهبي', 'काला-सुनहरा'),
'Schwarz-Silber':('Schwarz-Silber', 'Black-silver', 'Noir-argent', 'Negro-plata', 'Nero-argento', 'Zwart-zilver', 'Czarny-srebrny', 'Preto-prateado', 'أسود وفضي', 'काला-सिल्वर'),
'Weiß-Gold':('Weiß-Gold', 'White-gold', 'Blanc-or', 'Blanco-dorado', 'Bianco-oro', 'Wit-goud', 'Biały-złoty', 'Branco-dourado', 'أبيض وذهبي', 'सफेद-सुनहरा'),
'Weiß-Gold Gitter':('Weiß-Gold Gitter', 'White-gold grid', 'Blanc-or quadrillé', 'Blanco-dorado cuadriculado', 'Bianco-oro a griglia', 'Wit-goud raster', 'Biały-złoty kratka', 'Branco-dourado em grelha', 'أبيض وذهبي بنمط شبكي', 'सफेद-सुनहरा ग्रिड'),
'Weiß-Silber':('Weiß-Silber', 'White-silver', 'Blanc-argent', 'Blanco-plata', 'Bianco-argento', 'Wit-zilver', 'Biały-srebrny', 'Branco-prateado', 'أبيض وفضي', 'सफेद-सिल्वर'),
'Links':('Links', 'Left', 'Gauche', 'Izquierda', 'Sinistra', 'Links', 'Lewy', 'Esquerda', 'يسار', 'बायाँ'),
'Link':('Link', 'Left', 'Gauche', 'Izquierda', 'Sinistra', 'Links', 'Lewy', 'Esquerda', 'يسار', 'बायाँ'),
'Rechts':('Rechts', 'Right', 'Droite', 'Derecha', 'Destra', 'Rechts', 'Prawy', 'Direita', 'يمين', 'दायाँ'),
'Recht':('Recht', 'Right', 'Droite', 'Derecha', 'Destra', 'Rechts', 'Prawy', 'Direita', 'يمين', 'दायाँ'),
'Link+Recht':('Link+Recht', 'Left+Right', 'Gauche+Droite', 'Izquierda+Derecha', 'Sinistra+Destra', 'Links+Rechts', 'Lewy+prawy', 'Esquerda+Direita', 'يسار+يمين', 'बायाँ+दायाँ'),
'Links+Rechts':('Links+Rechts', 'Left+Right', 'Gauche+Droite', 'Izquierda+Derecha', 'Sinistra+Destra', 'Links+Rechts', 'Lewy+prawy', 'Esquerda+Direita', 'يسار+يمين', 'बायाँ+दायाँ'),
'26L mit Deckel':('26L mit Deckel', '26 L with lid', '26 L avec couvercle', '26 L con tapa', '26 L con coperchio', '26 L met deksel', '26 L z pokrywą', '26 L com tampa', '26 L مع غطاء', '26 L ढक्कन सहित'),
'60L mit Deckel':('60L mit Deckel', '60 L with lid', '60 L avec couvercle', '60 L con tapa', '60 L con coperchio', '60 L met deksel', '60 L z pokrywą', '60 L com tampa', '60 L مع غطاء', '60 L ढक्कन सहित'),
'60L ohne Deckel':('60L ohne Deckel', '60 L without lid', '60 L sans couvercle', '60 L sin tapa', '60 L senza coperchio', '60 L zonder deksel', '60 L bez pokrywy', '60 L sem tampa', '60 L بدون غطاء', '60 L बिना ढक्कन'),
'Blau-Rot':('Blau-Rot', 'Blue-red', 'Bleu-rouge', 'Azul-rojo', 'Blu-rosso', 'Blauw-rood', 'Niebieski-czerwony', 'Azul-vermelho', 'أزرق وأحمر', 'नीला-लाल'),
'Gelb-Schwarz':('Gelb-Schwarz', 'Yellow-black', 'Jaune-noir', 'Amarillo-negro', 'Giallo-nero', 'Geel-zwart', 'Żółty-czarny', 'Amarelo-preto', 'أصفر وأسود', 'पीला-काला'),
'Rot-Schwarz':('Rot-Schwarz', 'Red-black', 'Rouge-noir', 'Rojo-negro', 'Rosso-nero', 'Rood-zwart', 'Czerwony-czarny', 'Vermelho-preto', 'أحمر وأسود', 'लाल-काला'),
'Schwarz / 39':('Schwarz / 39', 'Black / 39', 'Noir / 39', 'Negro / 39', 'Nero / 39', 'Zwart / 39', 'Czarny / 39', 'Preto / 39', 'أسود / 39', 'काला / 39'),
'Schwarz / 40':('Schwarz / 40', 'Black / 40', 'Noir / 40', 'Negro / 40', 'Nero / 40', 'Zwart / 40', 'Czarny / 40', 'Preto / 40', 'أسود / 40', 'काला / 40'),
'Schwarz / 41':('Schwarz / 41', 'Black / 41', 'Noir / 41', 'Negro / 41', 'Nero / 41', 'Zwart / 41', 'Czarny / 41', 'Preto / 41', 'أسود / 41', 'काला / 41'),
'Schwarz / 42':('Schwarz / 42', 'Black / 42', 'Noir / 42', 'Negro / 42', 'Nero / 42', 'Zwart / 42', 'Czarny / 42', 'Preto / 42', 'أسود / 42', 'काला / 42'),
'Schwarz / 43':('Schwarz / 43', 'Black / 43', 'Noir / 43', 'Negro / 43', 'Nero / 43', 'Zwart / 43', 'Czarny / 43', 'Preto / 43', 'أسود / 43', 'काला / 43'),
'Schwarz / 44':('Schwarz / 44', 'Black / 44', 'Noir / 44', 'Negro / 44', 'Nero / 44', 'Zwart / 44', 'Czarny / 44', 'Preto / 44', 'أسود / 44', 'काला / 44'),
'Schwarz / 45':('Schwarz / 45', 'Black / 45', 'Noir / 45', 'Negro / 45', 'Nero / 45', 'Zwart / 45', 'Czarny / 45', 'Preto / 45', 'أسود / 45', 'काला / 45'),
'Weiß / 41':('Weiß / 41', 'White / 41', 'Blanc / 41', 'Blanco / 41', 'Bianco / 41', 'Wit / 41', 'Biały / 41', 'Branco / 41', 'أبيض / 41', 'सफेद / 41'),
'Weiß / 42':('Weiß / 42', 'White / 42', 'Blanc / 42', 'Blanco / 42', 'Bianco / 42', 'Wit / 42', 'Biały / 42', 'Branco / 42', 'أبيض / 42', 'सफेद / 42'),
'Weiß / 43':('Weiß / 43', 'White / 43', 'Blanc / 43', 'Blanco / 43', 'Bianco / 43', 'Wit / 43', 'Biały / 43', 'Branco / 43', 'أبيض / 43', 'सफेद / 43'),
'Weiß / 44':('Weiß / 44', 'White / 44', 'Blanc / 44', 'Blanco / 44', 'Bianco / 44', 'Wit / 44', 'Biały / 44', 'Branco / 44', 'أبيض / 44', 'सफेद / 44'),
'Weiß / 45':('Weiß / 45', 'White / 45', 'Blanc / 45', 'Blanco / 45', 'Bianco / 45', 'Wit / 45', 'Biały / 45', 'Branco / 45', 'أبيض / 45', 'सफेद / 45'),
'Weiß / 46':('Weiß / 46', 'White / 46', 'Blanc / 46', 'Blanco / 46', 'Bianco / 46', 'Wit / 46', 'Biały / 46', 'Branco / 46', 'أبيض / 46', 'सफेद / 46'),
'Schwarz-Gold / L (43-46)':('Schwarz-Gold / L (43-46)', 'Black-gold / L (43-46)', 'Noir-or / L (43-46)', 'Negro-dorado / L (43-46)', 'Nero-oro / L (43-46)', 'Zwart-goud / L (43-46)', 'Czarny-złoty / L (43-46)', 'Preto-dourado / L (43-46)', 'أسود وذهبي / L (43-46)', 'काला-सुनहरा / L (43-46)'),
'Schwarz-Gold / M (39-42)':('Schwarz-Gold / M (39-42)', 'Black-gold / M (39-42)', 'Noir-or / M (39-42)', 'Negro-dorado / M (39-42)', 'Nero-oro / M (39-42)', 'Zwart-goud / M (39-42)', 'Czarny-złoty / M (39-42)', 'Preto-dourado / M (39-42)', 'أسود وذهبي / M (39-42)', 'काला-सुनहरा / M (39-42)'),
'Schwarz-Gold / S (36-38)':('Schwarz-Gold / S (36-38)', 'Black-gold / S (36-38)', 'Noir-or / S (36-38)', 'Negro-dorado / S (36-38)', 'Nero-oro / S (36-38)', 'Zwart-goud / S (36-38)', 'Czarny-złoty / S (36-38)', 'Preto-dourado / S (36-38)', 'أسود وذهبي / S (36-38)', 'काला-सुनहरा / S (36-38)'),
'Schwarz-Silber / L (43-46)':('Schwarz-Silber / L (43-46)', 'Black-silver / L (43-46)', 'Noir-argent / L (43-46)', 'Negro-plata / L (43-46)', 'Nero-argento / L (43-46)', 'Zwart-zilver / L (43-46)', 'Czarny-srebrny / L (43-46)', 'Preto-prateado / L (43-46)', 'أسود وفضي / L (43-46)', 'काला-सिल्वर / L (43-46)'),
'Schwarz-Silber / M (39-42)':('Schwarz-Silber / M (39-42)', 'Black-silver / M (39-42)', 'Noir-argent / M (39-42)', 'Negro-plata / M (39-42)', 'Nero-argento / M (39-42)', 'Zwart-zilver / M (39-42)', 'Czarny-srebrny / M (39-42)', 'Preto-prateado / M (39-42)', 'أسود وفضي / M (39-42)', 'काला-सिल्वर / M (39-42)'),
'Schwarz-Silber / S (36-38)':('Schwarz-Silber / S (36-38)', 'Black-silver / S (36-38)', 'Noir-argent / S (36-38)', 'Negro-plata / S (36-38)', 'Nero-argento / S (36-38)', 'Zwart-zilver / S (36-38)', 'Czarny-srebrny / S (36-38)', 'Preto-prateado / S (36-38)', 'أسود وفضي / S (36-38)', 'काला-सिल्वर / S (36-38)'),
'Weiß-Gold / M (39-42)':('Weiß-Gold / M (39-42)', 'White-gold / M (39-42)', 'Blanc-or / M (39-42)', 'Blanco-dorado / M (39-42)', 'Bianco-oro / M (39-42)', 'Wit-goud / M (39-42)', 'Biały-złoty / M (39-42)', 'Branco-dourado / M (39-42)', 'أبيض وذهبي / M (39-42)', 'सफेद-सुनहरा / M (39-42)'),
'Weiß-Gold / S (36-38)':('Weiß-Gold / S (36-38)', 'White-gold / S (36-38)', 'Blanc-or / S (36-38)', 'Blanco-dorado / S (36-38)', 'Bianco-oro / S (36-38)', 'Wit-goud / S (36-38)', 'Biały-złoty / S (36-38)', 'Branco-dourado / S (36-38)', 'أبيض وذهبي / S (36-38)', 'सफेद-सुनहरा / S (36-38)'),
'Weiß-Gold Gitter / L (43-46)':('Weiß-Gold Gitter / L (43-46)', 'White-gold grid / L (43-46)', 'Blanc-or quadrillé / L (43-46)', 'Blanco-dorado cuadriculado / L (43-46)', 'Bianco-oro a griglia / L (43-46)', 'Wit-goud raster / L (43-46)', 'Biały-złoty kratka / L (43-46)', 'Branco-dourado em grelha / L (43-46)', 'أبيض وذهبي بنمط شبكي / L (43-46)', 'सफेद-सुनहरा ग्रिड / L (43-46)'),
'Weiß-Gold Gitter / M (39-42)':('Weiß-Gold Gitter / M (39-42)', 'White-gold grid / M (39-42)', 'Blanc-or quadrillé / M (39-42)', 'Blanco-dorado cuadriculado / M (39-42)', 'Bianco-oro a griglia / M (39-42)', 'Wit-goud raster / M (39-42)', 'Biały-złoty kratka / M (39-42)', 'Branco-dourado em grelha / M (39-42)', 'أبيض وذهبي بنمط شبكي / M (39-42)', 'सफेद-सुनहरा ग्रिड / M (39-42)'),
'Weiß-Gold Gitter / S (36-38)':('Weiß-Gold Gitter / S (36-38)', 'White-gold grid / S (36-38)', 'Blanc-or quadrillé / S (36-38)', 'Blanco-dorado cuadriculado / S (36-38)', 'Bianco-oro a griglia / S (36-38)', 'Wit-goud raster / S (36-38)', 'Biały-złoty kratka / S (36-38)', 'Branco-dourado em grelha / S (36-38)', 'أبيض وذهبي بنمط شبكي / S (36-38)', 'सफेद-सुनहरा ग्रिड / S (36-38)'),
'Weiß-Silber / L (43-46)':('Weiß-Silber / L (43-46)', 'White-silver / L (43-46)', 'Blanc-argent / L (43-46)', 'Blanco-plata / L (43-46)', 'Bianco-argento / L (43-46)', 'Wit-zilver / L (43-46)', 'Biały-srebrny / L (43-46)', 'Branco-prateado / L (43-46)', 'أبيض وفضي / L (43-46)', 'सफेद-सिल्वर / L (43-46)'),
'Weiß-Silber / M (39-42)':('Weiß-Silber / M (39-42)', 'White-silver / M (39-42)', 'Blanc-argent / M (39-42)', 'Blanco-plata / M (39-42)', 'Bianco-argento / M (39-42)', 'Wit-zilver / M (39-42)', 'Biały-srebrny / M (39-42)', 'Branco-prateado / M (39-42)', 'أبيض وفضي / M (39-42)', 'सफेद-सिल्वर / M (39-42)'),
'Olivgrün / L':('Olivgrün / L', 'Olive green / L', 'Vert olive / L', 'Verde oliva / L', 'Verde oliva / L', 'Olijfgroen / L', 'Oliwkowy / L', 'Verde-azeitona / L', 'أخضر زيتوني / L', 'ऑलिव ग्रीन / L'),
'Olivgrün / S':('Olivgrün / S', 'Olive green / S', 'Vert olive / S', 'Verde oliva / S', 'Verde oliva / S', 'Olijfgroen / S', 'Oliwkowy / S', 'Verde-azeitona / S', 'أخضر زيتوني / S', 'ऑलिव ग्रीन / S'),
'Rot / L':('Rot / L', 'Red / L', 'Rouge / L', 'Rojo / L', 'Rosso / L', 'Rood / L', 'Czerwony / L', 'Vermelho / L', 'أحمر / L', 'लाल / L'),
'Rot / M':('Rot / M', 'Red / M', 'Rouge / M', 'Rojo / M', 'Rosso / M', 'Rood / M', 'Czerwony / M', 'Vermelho / M', 'أحمر / M', 'लाल / M'),
'Rot / S':('Rot / S', 'Red / S', 'Rouge / S', 'Rojo / S', 'Rosso / S', 'Rood / S', 'Czerwony / S', 'Vermelho / S', 'أحمر / S', 'लाल / S'),
'Grün / S (36-39)':('Grün / S (36-39)', 'Green / S (36-39)', 'Vert / S (36-39)', 'Verde / S (36-39)', 'Verde / S (36-39)', 'Groen / S (36-39)', 'Zielony / S (36-39)', 'Verde / S (36-39)', 'أخضر / S (36-39)', 'हरा / S (36-39)'),
'Schwarz / L (44-46)':('Schwarz / L (44-46)', 'Black / L (44-46)', 'Noir / L (44-46)', 'Negro / L (44-46)', 'Nero / L (44-46)', 'Zwart / L (44-46)', 'Czarny / L (44-46)', 'Preto / L (44-46)', 'أسود / L (44-46)', 'काला / L (44-46)'),
'Schwarz / S (36-39)':('Schwarz / S (36-39)', 'Black / S (36-39)', 'Noir / S (36-39)', 'Negro / S (36-39)', 'Nero / S (36-39)', 'Zwart / S (36-39)', 'Czarny / S (36-39)', 'Preto / S (36-39)', 'أسود / S (36-39)', 'काला / S (36-39)'),
'Beige / XS':('Beige / XS', 'Beige / XS', 'Beige / XS', 'Beige / XS', 'Beige / XS', 'Beige / XS', 'Beżowy / XS', 'Bege / XS', 'بيج / XS', 'बेज / XS'),
'XS':('XS', 'XS', 'XS', 'XS', 'XS', 'XS', 'XS', 'XS', 'XS', 'XS'),
'Lila / L':('Lila / L', 'Purple / L', 'Violet / L', 'Morado / L', 'Viola / L', 'Paars / L', 'Fioletowy / L', 'Roxo / L', 'بنفسجي / L', 'बैंगनी / L'),
'Lila / M':('Lila / M', 'Purple / M', 'Violet / M', 'Morado / M', 'Viola / M', 'Paars / M', 'Fioletowy / M', 'Roxo / M', 'بنفسجي / M', 'बैंगनी / M'),
'Lila / S':('Lila / S', 'Purple / S', 'Violet / S', 'Morado / S', 'Viola / S', 'Paars / S', 'Fioletowy / S', 'Roxo / S', 'بنفسجي / S', 'बैंगनी / S'),
'Lila / XL':('Lila / XL', 'Purple / XL', 'Violet / XL', 'Morado / XL', 'Viola / XL', 'Paars / XL', 'Fioletowy / XL', 'Roxo / XL', 'بنفسجي / XL', 'बैंगनी / XL'),
'Khaki':('Khaki', 'Khaki', 'Kaki', 'Caqui', 'Kaki', 'Kaki', 'Khaki', 'Caqui', 'كاكي', 'खाकी'),
'Braungrau':('Braungrau', 'Brown-grey', 'Brun-gris', 'Marrón-gris', 'Marrone-grigio', 'Bruin-grijs', 'Brązowo-szary', 'Castanho-cinzento', 'بني رمادي', 'भूरा-धूसर'),
'Titangrau':('Titangrau', 'Titanium grey', 'Gris titane', 'Gris titanio', 'Grigio titanio', 'Titaniumgrijs', 'Tytanowoszary', 'Cinzento titânio', 'رمادي تيتانيوم', 'टाइटेनियम धूसर'),
'Weiß / 3XL':('Weiß / 3XL', 'White / 3XL', 'Blanc / 3XL', 'Blanco / 3XL', 'Bianco / 3XL', 'Wit / 3XL', 'Biały / 3XL', 'Branco / 3XL', 'أبيض / 3XL', 'सफेद / 3XL'),
'Khaki / 2XL':('Khaki / 2XL', 'Khaki / 2XL', 'Kaki / 2XL', 'Caqui / 2XL', 'Kaki / 2XL', 'Kaki / 2XL', 'Khaki / 2XL', 'Caqui / 2XL', 'كاكي / 2XL', 'खाकी / 2XL'),
'Khaki / 3XL':('Khaki / 3XL', 'Khaki / 3XL', 'Kaki / 3XL', 'Caqui / 3XL', 'Kaki / 3XL', 'Kaki / 3XL', 'Khaki / 3XL', 'Caqui / 3XL', 'كاكي / 3XL', 'खाकी / 3XL'),
'Khaki / 4XL':('Khaki / 4XL', 'Khaki / 4XL', 'Kaki / 4XL', 'Caqui / 4XL', 'Kaki / 4XL', 'Kaki / 4XL', 'Khaki / 4XL', 'Caqui / 4XL', 'كاكي / 4XL', 'खाकी / 4XL'),
'Khaki / L':('Khaki / L', 'Khaki / L', 'Kaki / L', 'Caqui / L', 'Kaki / L', 'Kaki / L', 'Khaki / L', 'Caqui / L', 'كاكي / L', 'खाकी / L'),
'Khaki / M':('Khaki / M', 'Khaki / M', 'Kaki / M', 'Caqui / M', 'Kaki / M', 'Kaki / M', 'Khaki / M', 'Caqui / M', 'كاكي / M', 'खाकी / M'),
'Khaki / XL':('Khaki / XL', 'Khaki / XL', 'Kaki / XL', 'Caqui / XL', 'Kaki / XL', 'Kaki / XL', 'Khaki / XL', 'Caqui / XL', 'كاكي / XL', 'खाकी / XL'),
'Braungrau / M':('Braungrau / M', 'Brown-grey / M', 'Brun-gris / M', 'Marrón-gris / M', 'Marrone-grigio / M', 'Bruin-grijs / M', 'Brązowo-szary / M', 'Castanho-cinzento / M', 'بني رمادي / M', 'भूरा-धूसर / M'),
'Braungrau / S':('Braungrau / S', 'Brown-grey / S', 'Brun-gris / S', 'Marrón-gris / S', 'Marrone-grigio / S', 'Bruin-grijs / S', 'Brązowo-szary / S', 'Castanho-cinzento / S', 'بني رمادي / S', 'भूरा-धूसर / S'),
'Titangrau / S':('Titangrau / S', 'Titanium grey / S', 'Gris titane / S', 'Gris titanio / S', 'Grigio titanio / S', 'Titaniumgrijs / S', 'Tytanowoszary / S', 'Cinzento titânio / S', 'رمادي تيتانيوم / S', 'टाइटेनियम धूसर / S'),
'Titangrau / XS':('Titangrau / XS', 'Titanium grey / XS', 'Gris titane / XS', 'Gris titanio / XS', 'Grigio titanio / XS', 'Titaniumgrijs / XS', 'Tytanowoszary / XS', 'Cinzento titânio / XS', 'رمادي تيتانيوم / XS', 'टाइटेनियम धूसर / XS'),
'Gelb / 2XL':('Gelb / 2XL', 'Yellow / 2XL', 'Jaune / 2XL', 'Amarillo / 2XL', 'Giallo / 2XL', 'Geel / 2XL', 'Żółty / 2XL', 'Amarelo / 2XL', 'أصفر / 2XL', 'पीला / 2XL'),
'Gelb / L':('Gelb / L', 'Yellow / L', 'Jaune / L', 'Amarillo / L', 'Giallo / L', 'Geel / L', 'Żółty / L', 'Amarelo / L', 'أصفر / L', 'पीला / L'),
'Gelb / M':('Gelb / M', 'Yellow / M', 'Jaune / M', 'Amarillo / M', 'Giallo / M', 'Geel / M', 'Żółty / M', 'Amarelo / M', 'أصفر / M', 'पीला / M'),
'Gelb / S':('Gelb / S', 'Yellow / S', 'Jaune / S', 'Amarillo / S', 'Giallo / S', 'Geel / S', 'Żółty / S', 'Amarelo / S', 'أصفر / S', 'पीला / S'),
'Grün / 3XL':('Grün / 3XL', 'Green / 3XL', 'Vert / 3XL', 'Verde / 3XL', 'Verde / 3XL', 'Groen / 3XL', 'Zielony / 3XL', 'Verde / 3XL', 'أخضر / 3XL', 'हरा / 3XL'),
'Weiß - Blau':('Weiß - Blau', 'White-blue', 'Blanc-bleu', 'Blanco-azul', 'Bianco-blu', 'Wit-blauw', 'Biały-niebieski', 'Branco-azul', 'أبيض وأزرق', 'सफेद-नीला'),
'Weiß - Braun':('Weiß - Braun', 'White-brown', 'Blanc-brun', 'Blanco-marrón', 'Bianco-marrone', 'Wit-bruin', 'Biały-brązowy', 'Branco-castanho', 'أبيض وبني', 'सफेद-भूरा'),
'Weiß - Dunkelblau':('Weiß - Dunkelblau', 'White-dark blue', 'Blanc-bleu foncé', 'Blanco-azul oscuro', 'Bianco-blu scuro', 'Wit-donkerblauw', 'Biały-ciemnoniebieski', 'Branco-azul escuro', 'أبيض وأزرق داكن', 'सफेद-गहरा नीला'),
'Dunkelgrün':('Dunkelgrün', 'Dark green', 'Vert foncé', 'Verde oscuro', 'Verde scuro', 'Donkergroen', 'Ciemnozielony', 'Verde escuro', 'أخضر داكن', 'गहरा हरा'),
'Weiß - Blau / L':('Weiß - Blau / L', 'White-blue / L', 'Blanc-bleu / L', 'Blanco-azul / L', 'Bianco-blu / L', 'Wit-blauw / L', 'Biały-niebieski / L', 'Branco-azul / L', 'أبيض وأزرق / L', 'सफेद-नीला / L'),
'Weiß - Blau / M':('Weiß - Blau / M', 'White-blue / M', 'Blanc-bleu / M', 'Blanco-azul / M', 'Bianco-blu / M', 'Wit-blauw / M', 'Biały-niebieski / M', 'Branco-azul / M', 'أبيض وأزرق / M', 'सफेद-नीला / M'),
'Weiß - Blau / S':('Weiß - Blau / S', 'White-blue / S', 'Blanc-bleu / S', 'Blanco-azul / S', 'Bianco-blu / S', 'Wit-blauw / S', 'Biały-niebieski / S', 'Branco-azul / S', 'أبيض وأزرق / S', 'सफेद-नीला / S'),
'Weiß - Blau / XL':('Weiß - Blau / XL', 'White-blue / XL', 'Blanc-bleu / XL', 'Blanco-azul / XL', 'Bianco-blu / XL', 'Wit-blauw / XL', 'Biały-niebieski / XL', 'Branco-azul / XL', 'أبيض وأزرق / XL', 'सफेद-नीला / XL'),
'Weiß - Braun / M':('Weiß - Braun / M', 'White-brown / M', 'Blanc-brun / M', 'Blanco-marrón / M', 'Bianco-marrone / M', 'Wit-bruin / M', 'Biały-brązowy / M', 'Branco-castanho / M', 'أبيض وبني / M', 'सफेद-भूरा / M'),
'Weiß - Braun / XL':('Weiß - Braun / XL', 'White-brown / XL', 'Blanc-brun / XL', 'Blanco-marrón / XL', 'Bianco-marrone / XL', 'Wit-bruin / XL', 'Biały-brązowy / XL', 'Branco-castanho / XL', 'أبيض وبني / XL', 'सफेद-भूरा / XL'),
'Weiß - Dunkelblau / L':('Weiß - Dunkelblau / L', 'White-dark blue / L', 'Blanc-bleu foncé / L', 'Blanco-azul oscuro / L', 'Bianco-blu scuro / L', 'Wit-donkerblauw / L', 'Biały-ciemnoniebieski / L', 'Branco-azul escuro / L', 'أبيض وأزرق داكن / L', 'सफेद-गहरा नीला / L'),
'Weiß - Dunkelblau / M':('Weiß - Dunkelblau / M', 'White-dark blue / M', 'Blanc-bleu foncé / M', 'Blanco-azul oscuro / M', 'Bianco-blu scuro / M', 'Wit-donkerblauw / M', 'Biały-ciemnoniebieski / M', 'Branco-azul escuro / M', 'أبيض وأزرق داكن / M', 'सफेद-गहरा नीला / M'),
'Weiß - Dunkelblau / XL':('Weiß - Dunkelblau / XL', 'White-dark blue / XL', 'Blanc-bleu foncé / XL', 'Blanco-azul oscuro / XL', 'Bianco-blu scuro / XL', 'Wit-donkerblauw / XL', 'Biały-ciemnoniebieski / XL', 'Branco-azul escuro / XL', 'أبيض وأزرق داكن / XL', 'सफेद-गहरा नीला / XL'),
'Grau / 4XL':('Grau / 4XL', 'Grey / 4XL', 'Gris / 4XL', 'Gris / 4XL', 'Grigio / 4XL', 'Grijs / 4XL', 'Szary / 4XL', 'Cinzento / 4XL', 'رمادي / 4XL', 'धूसर / 4XL'),
'Grau / XXL':('Grau / XXL', 'Grey / XXL', 'Gris / XXL', 'Gris / XXL', 'Grigio / XXL', 'Grijs / XXL', 'Szary / XXL', 'Cinzento / XXL', 'رمادي / XXL', 'धूसर / XXL'),
'Khaki / XXL':('Khaki / XXL', 'Khaki / XXL', 'Kaki / XXL', 'Caqui / XXL', 'Kaki / XXL', 'Kaki / XXL', 'Khaki / XXL', 'Caqui / XXL', 'كاكي / XXL', 'खाकी / XXL'),
'Schwarz / 4XL':('Schwarz / 4XL', 'Black / 4XL', 'Noir / 4XL', 'Negro / 4XL', 'Nero / 4XL', 'Zwart / 4XL', 'Czarny / 4XL', 'Preto / 4XL', 'أسود / 4XL', 'काला / 4XL'),
'Schwarz / XXL':('Schwarz / XXL', 'Black / XXL', 'Noir / XXL', 'Negro / XXL', 'Nero / XXL', 'Zwart / XXL', 'Czarny / XXL', 'Preto / XXL', 'أسود / XXL', 'काला / XXL'),
'Blau / 3.6L':('Blau / 3.6L', 'Blue / 3.6L', 'Bleu / 3.6L', 'Azul / 3.6L', 'Blu / 3.6L', 'Blauw / 3.6L', 'Niebieski / 3.6L', 'Azul / 3.6L', 'أزرق / 3.6L', 'नीला / 3.6L'),
'Rot / 2L':('Rot / 2L', 'Red / 2L', 'Rouge / 2L', 'Rojo / 2L', 'Rosso / 2L', 'Rood / 2L', 'Czerwony / 2L', 'Vermelho / 2L', 'أحمر / 2L', 'लाल / 2L'),
'Rot / 3.6L':('Rot / 3.6L', 'Red / 3.6L', 'Rouge / 3.6L', 'Rojo / 3.6L', 'Rosso / 3.6L', 'Rood / 3.6L', 'Czerwony / 3.6L', 'Vermelho / 3.6L', 'أحمر / 3.6L', 'लाल / 3.6L'),
'Schwarz / 2L':('Schwarz / 2L', 'Black / 2L', 'Noir / 2L', 'Negro / 2L', 'Nero / 2L', 'Zwart / 2L', 'Czarny / 2L', 'Preto / 2L', 'أسود / 2L', 'काला / 2L'),
'Schwarz / 3.6L':('Schwarz / 3.6L', 'Black / 3.6L', 'Noir / 3.6L', 'Negro / 3.6L', 'Nero / 3.6L', 'Zwart / 3.6L', 'Czarny / 3.6L', 'Preto / 3.6L', 'أسود / 3.6L', 'काला / 3.6L'),
'Blau / L(0.9L)':('Blau / L(0.9L)', 'Blue / L(0.9L)', 'Bleu / L(0.9L)', 'Azul / L(0.9L)', 'Blu / L(0.9L)', 'Blauw / L(0.9L)', 'Niebieski / L(0.9L)', 'Azul / L(0.9L)', 'أزرق / L(0.9L)', 'नीला / L(0.9L)'),
'Blau / S(0.6L)':('Blau / S(0.6L)', 'Blue / S(0.6L)', 'Bleu / S(0.6L)', 'Azul / S(0.6L)', 'Blu / S(0.6L)', 'Blauw / S(0.6L)', 'Niebieski / S(0.6L)', 'Azul / S(0.6L)', 'أزرق / S(0.6L)', 'नीला / S(0.6L)'),
'Rot / L(0.9L)':('Rot / L(0.9L)', 'Red / L(0.9L)', 'Rouge / L(0.9L)', 'Rojo / L(0.9L)', 'Rosso / L(0.9L)', 'Rood / L(0.9L)', 'Czerwony / L(0.9L)', 'Vermelho / L(0.9L)', 'أحمر / L(0.9L)', 'लाल / L(0.9L)'),
'Rot / S(0.6L)':('Rot / S(0.6L)', 'Red / S(0.6L)', 'Rouge / S(0.6L)', 'Rojo / S(0.6L)', 'Rosso / S(0.6L)', 'Rood / S(0.6L)', 'Czerwony / S(0.6L)', 'Vermelho / S(0.6L)', 'أحمر / S(0.6L)', 'लाल / S(0.6L)'),
'Schwarz / L(0.9L)':('Schwarz / L(0.9L)', 'Black / L(0.9L)', 'Noir / L(0.9L)', 'Negro / L(0.9L)', 'Nero / L(0.9L)', 'Zwart / L(0.9L)', 'Czarny / L(0.9L)', 'Preto / L(0.9L)', 'أسود / L(0.9L)', 'काला / L(0.9L)'),
'Schwarz / S(0.6L)':('Schwarz / S(0.6L)', 'Black / S(0.6L)', 'Noir / S(0.6L)', 'Negro / S(0.6L)', 'Nero / S(0.6L)', 'Zwart / S(0.6L)', 'Czarny / S(0.6L)', 'Preto / S(0.6L)', 'أسود / S(0.6L)', 'काला / S(0.6L)'),
'Gelb / 20L':('Gelb / 20L', 'Yellow / 20L', 'Jaune / 20L', 'Amarillo / 20L', 'Giallo / 20L', 'Geel / 20L', 'Żółty / 20L', 'Amarelo / 20L', 'أصفر / 20L', 'पीला / 20L'),
'Gelb / 55L':('Gelb / 55L', 'Yellow / 55L', 'Jaune / 55L', 'Amarillo / 55L', 'Giallo / 55L', 'Geel / 55L', 'Żółty / 55L', 'Amarelo / 55L', 'أصفر / 55L', 'पीला / 55L'),
'Schwarz / 20L':('Schwarz / 20L', 'Black / 20L', 'Noir / 20L', 'Negro / 20L', 'Nero / 20L', 'Zwart / 20L', 'Czarny / 20L', 'Preto / 20L', 'أسود / 20L', 'काला / 20L'),
'Schwarz / 40L':('Schwarz / 40L', 'Black / 40L', 'Noir / 40L', 'Negro / 40L', 'Nero / 40L', 'Zwart / 40L', 'Czarny / 40L', 'Preto / 40L', 'أسود / 40L', 'काला / 40L'),
'Schwarz / 55L':('Schwarz / 55L', 'Black / 55L', 'Noir / 55L', 'Negro / 55L', 'Nero / 55L', 'Zwart / 55L', 'Czarny / 55L', 'Preto / 55L', 'أسود / 55L', 'काला / 55L'),
'Blau / 4XL':('Blau / 4XL', 'Blue / 4XL', 'Bleu / 4XL', 'Azul / 4XL', 'Blu / 4XL', 'Blauw / 4XL', 'Niebieski / 4XL', 'Azul / 4XL', 'أزرق / 4XL', 'नीला / 4XL'),
'Weiß / 4XL':('Weiß / 4XL', 'White / 4XL', 'Blanc / 4XL', 'Blanco / 4XL', 'Bianco / 4XL', 'Wit / 4XL', 'Biały / 4XL', 'Branco / 4XL', 'أبيض / 4XL', 'सफेद / 4XL'),
'Mattschwarz / M':('Mattschwarz / M', 'Matte black / M', 'Noir mat / M', 'Negro mate / M', 'Nero opaco / M', 'Matzwart / M', 'Matowy czarny / M', 'Preto mate / M', 'أسود مطفي / M', 'मैट काला / M'),
'Rosa / M':('Rosa / M', 'Pink / M', 'Rose / M', 'Rosa / M', 'Rosa / M', 'Roze / M', 'Różowy / M', 'Rosa / M', 'وردي / M', 'गुलाबी / M'),
'Rosa / S':('Rosa / S', 'Pink / S', 'Rose / S', 'Rosa / S', 'Rosa / S', 'Roze / S', 'Różowy / S', 'Rosa / S', 'وردي / S', 'गुलाबी / S'),
'Schieferblau / XL':('Schieferblau / XL', 'Slate blue / XL', 'Bleu ardoise / XL', 'Azul pizarra / XL', 'Blu ardesia / XL', 'Leiblauw / XL', 'Łupkowy niebieski / XL', 'Azul ardósia / XL', 'أزرق أردوازي / XL', 'स्लेट नीला / XL'),
'Schwarz-Weiß / L':('Schwarz-Weiß / L', 'Black-White / L', 'Noir-blanc / L', 'Negro-blanco / L', 'Nero-bianco / L', 'Zwart-wit / L', 'Czarny-biały / L', 'Preto-branco / L', 'أسود وأبيض / L', 'काला-सफेद / L'),
'Türkisgrün / S':('Türkisgrün / S', 'Turquoise green / S', 'Vert turquoise / S', 'Verde turquesa / S', 'Verde turchese / S', 'Turquoisegroen / S', 'Turkusowozielony / S', 'Verde-turquesa / S', 'أخضر تركوازي / S', 'फ़िरोज़ी हरा / S'),
'Weiß / XXL':('Weiß / XXL', 'White / XXL', 'Blanc / XXL', 'Blanco / XXL', 'Bianco / XXL', 'Wit / XXL', 'Biały / XXL', 'Branco / XXL', 'أبيض / XXL', 'सफेद / XXL'),
'Mattschwarz / S / 28 Zähne':('Mattschwarz / S / 28 Zähne', 'Matte black / S / 28 teeth', 'Noir mat / S / 28 dents', 'Negro mate / S / 28 dientes', 'Nero opaco / S / 28 denti', 'Matzwart / S / 28 tanden', 'Matowy czarny / S / 28 zębów', 'Preto mate / S / 28 dentes', 'أسود مطفي / S / 28 سنًا', 'मैट काला / S / 28 दाँत'),
'Rosa / M / 28 Zähne':('Rosa / M / 28 Zähne', 'Pink / M / 28 teeth', 'Rose / M / 28 dents', 'Rosa / M / 28 dientes', 'Rosa / M / 28 denti', 'Roze / M / 28 tanden', 'Różowy / M / 28 zębów', 'Rosa / M / 28 dentes', 'وردي / M / 28 سنًا', 'गुलाबी / M / 28 दाँत'),
'Rosa / S / 28 Zähne':('Rosa / S / 28 Zähne', 'Pink / S / 28 teeth', 'Rose / S / 28 dents', 'Rosa / S / 28 dientes', 'Rosa / S / 28 denti', 'Roze / S / 28 tanden', 'Różowy / S / 28 zębów', 'Rosa / S / 28 dentes', 'وردي / S / 28 سنًا', 'गुलाबी / S / 28 दाँत'),
'Schwarz-Weiß / XL / 28 Zähne':('Schwarz-Weiß / XL / 28 Zähne', 'Black-White / XL / 28 teeth', 'Noir-blanc / XL / 28 dents', 'Negro-blanco / XL / 28 dientes', 'Nero-bianco / XL / 28 denti', 'Zwart-wit / XL / 28 tanden', 'Czarny-biały / XL / 28 zębów', 'Preto-branco / XL / 28 dentes', 'أسود وأبيض / XL / 28 سنًا', 'काला-सफेद / XL / 28 दाँत'),
'Schwarz-Weiß / XXL / 28 Zähne':('Schwarz-Weiß / XXL / 28 Zähne', 'Black-White / XXL / 28 teeth', 'Noir-blanc / XXL / 28 dents', 'Negro-blanco / XXL / 28 dientes', 'Nero-bianco / XXL / 28 denti', 'Zwart-wit / XXL / 28 tanden', 'Czarny-biały / XXL / 28 zębów', 'Preto-branco / XXL / 28 dentes', 'أسود وأبيض / XXL / 28 سنًا', 'काला-सफेद / XXL / 28 दाँत'),
'Türkisgrün / XXL / 28 Zähne':('Türkisgrün / XXL / 28 Zähne', 'Turquoise green / XXL / 28 teeth', 'Vert turquoise / XXL / 28 dents', 'Verde turquesa / XXL / 28 dientes', 'Verde turchese / XXL / 28 denti', 'Turquoisegroen / XXL / 28 tanden', 'Turkusowozielony / XXL / 28 zębów', 'Verde-turquesa / XXL / 28 dentes', 'أخضر تركوازي / XXL / 28 سنًا', 'फ़िरोज़ी हरा / XXL / 28 दाँत'),
'Weiß / XXL / 28 Zähne':('Weiß / XXL / 28 Zähne', 'White / XXL / 28 teeth', 'Blanc / XXL / 28 dents', 'Blanco / XXL / 28 dientes', 'Bianco / XXL / 28 denti', 'Wit / XXL / 28 tanden', 'Biały / XXL / 28 zębów', 'Branco / XXL / 28 dentes', 'أبيض / XXL / 28 سنًا', 'सफेद / XXL / 28 दाँत'),
'Mattschwarz / XL':('Mattschwarz / XL', 'Matte black / XL', 'Noir mat / XL', 'Negro mate / XL', 'Nero opaco / XL', 'Matzwart / XL', 'Matowy czarny / XL', 'Preto mate / XL', 'أسود مطفي / XL', 'मैट काला / XL'),
'Mattschwarz / XXL':('Mattschwarz / XXL', 'Matte black / XXL', 'Noir mat / XXL', 'Negro mate / XXL', 'Nero opaco / XXL', 'Matzwart / XXL', 'Matowy czarny / XXL', 'Preto mate / XXL', 'أسود مطفي / XXL', 'मैट काला / XXL'),
'Türkisgrün / XL':('Türkisgrün / XL', 'Turquoise green / XL', 'Vert turquoise / XL', 'Verde turquesa / XL', 'Verde turchese / XL', 'Turquoisegroen / XL', 'Turkusowozielony / XL', 'Verde-turquesa / XL', 'أخضر تركوازي / XL', 'फ़िरोज़ी हरा / XL'),
'Lila-Schwarz':('Lila-Schwarz', 'Purple–Black', 'Violet–Noir', 'Morado–Negro', 'Viola–Nero', 'Paars–Zwart', 'Fioletowy–Czarny', 'Roxo–Preto', 'بنفسجي–أسود', 'बैंगनी–काला'),
'Lila-Weiß':('Lila-Weiß', 'Purple–White', 'Violet–Blanc', 'Morado–Blanco', 'Viola–Bianco', 'Paars–Wit', 'Fioletowy–Biały', 'Roxo–Branco', 'بنفسجي–أبيض', 'बैंगनी–सफेद'),
'Rosa-Weiß':('Rosa-Weiß', 'Pink–White', 'Rose–Blanc', 'Rosa–Blanco', 'Rosa–Bianco', 'Roze–Wit', 'Różowy–Biały', 'Rosa–Branco', 'وردي–أبيض', 'गुलाबी–सफेद'),
'Rot-Rosa':('Rot-Rosa', 'Red–Pink', 'Rouge–Rose', 'Rojo–Rosa', 'Rosso–Rosa', 'Rood–Roze', 'Czerwony–Różowy', 'Vermelho–Rosa', 'أحمر–وردي', 'लाल–गुलाबी'),
'Transparent':('Transparent', 'Clear', 'Transparent', 'Transparente', 'Trasparente', 'Transparant', 'Przezroczysty', 'Transparente', 'شفاف', 'पारदर्शी'),
'Weiß-Photochrom':('Weiß-Photochrom', 'White photochromic', 'Blanc photochromique', 'Blanco fotocromático', 'Bianco fotocromatico', 'Wit meekleurend', 'Biały fotochromowy', 'Branco fotocromático', 'أبيض متغيّر التعتيم', 'सफेद फोटोक्रोमिक'),
'Dunkel-Schwarz':('Dunkel-Schwarz', 'Dark black', 'Noir foncé', 'Negro oscuro', 'Nero scuro', 'Donkerzwart', 'Ciemny czarny', 'Preto escuro', 'أسود داكن', 'गहरा काला'),
'Schwarz-Blau':('Schwarz-Blau', 'Black–Blue', 'Noir–Bleu', 'Negro–Azul', 'Nero–Blu', 'Zwart–Blauw', 'Czarny–Niebieski', 'Preto–Azul', 'أسود–أزرق', 'काला–नीला'),
'Transparent Grau':('Transparent Grau', 'Clear grey', 'Gris transparent', 'Gris transparente', 'Grigio trasparente', 'Transparant grijs', 'Przezroczysty szary', 'Cinzento transparente', 'رمادي شفاف', 'पारदर्शी धूसर'),
'Transparent Grau-Rot':('Transparent Grau-Rot', 'Clear grey–Red', 'Gris transparent–Rouge', 'Gris transparente–Rojo', 'Grigio trasparente–Rosso', 'Transparant grijs–Rood', 'Przezroczysty szary–Czerwony', 'Cinzento transparente–Vermelho', 'رمادي شفاف–أحمر', 'पारदर्शी धूसर–लाल'),
'Schwarz-Rot':('Schwarz-Rot', 'Black–Red', 'Noir–Rouge', 'Negro–Rojo', 'Nero–Rosso', 'Zwart–Rood', 'Czarny–Czerwony', 'Preto–Vermelho', 'أسود–أحمر', 'काला–लाल'),
'Silber-Blau':('Silber-Blau', 'Silver–Blue', 'Argent–Bleu', 'Plata–Azul', 'Argento–Blu', 'Zilver–Blauw', 'Srebrny–Niebieski', 'Prateado–Azul', 'فضي–أزرق', 'सिल्वर–नीला'),
'Silber-Rosa':('Silber-Rosa', 'Silver–Pink', 'Argent–Rose', 'Plata–Rosa', 'Argento–Rosa', 'Zilver–Roze', 'Srebrny–Różowy', 'Prateado–Rosa', 'فضي–وردي', 'सिल्वर–गुलाबी'),
'Weiß-Blau':('Weiß-Blau', 'White–Blue', 'Blanc–Bleu', 'Blanco–Azul', 'Bianco–Blu', 'Wit–Blauw', 'Biały–Niebieski', 'Branco–Azul', 'أبيض–أزرق', 'सफेद–नीला'),
'EU size L (Asian Size XL)':('EU size L (Asian Size XL)', 'EU size L (Asian size XL)', 'Taille UE L (taille asiatique XL)', 'Talla UE L (talla asiática XL)', 'Taglia UE L (taglia asiatica XL)', 'EU-maat L (Aziatische maat XL)', 'Rozmiar UE L (rozmiar azjatycki XL)', 'Tamanho UE L (tamanho asiático XL)', 'مقاس أوروبي L (مقاس آسيوي XL)', 'EU आकार L (एशियाई आकार XL)'),
'EU size M (Asian Size L)':('EU size M (Asian Size L)', 'EU size M (Asian size L)', 'Taille UE M (taille asiatique L)', 'Talla UE M (talla asiática L)', 'Taglia UE M (taglia asiatica L)', 'EU-maat M (Aziatische maat L)', 'Rozmiar UE M (rozmiar azjatycki L)', 'Tamanho UE M (tamanho asiático L)', 'مقاس أوروبي M (مقاس آسيوي L)', 'EU आकार M (एशियाई आकार L)'),
'EU size S (Asian Size M)':('EU size S (Asian Size M)', 'EU size S (Asian size M)', 'Taille UE S (taille asiatique M)', 'Talla UE S (talla asiática M)', 'Taglia UE S (taglia asiatica M)', 'EU-maat S (Aziatische maat M)', 'Rozmiar UE S (rozmiar azjatycki M)', 'Tamanho UE S (tamanho asiático M)', 'مقاس أوروبي S (مقاس آسيوي M)', 'EU आकार S (एशियाई आकार M)'),
'EU size XS (Asian Size S)':('EU size XS (Asian Size S)', 'EU size XS (Asian size S)', 'Taille UE XS (taille asiatique S)', 'Talla UE XS (talla asiática S)', 'Taglia UE XS (taglia asiatica S)', 'EU-maat XS (Aziatische maat S)', 'Rozmiar UE XS (rozmiar azjatycki S)', 'Tamanho UE XS (tamanho asiático S)', 'مقاس أوروبي XS (مقاس آسيوي S)', 'EU आकार XS (एशियाई आकार S)'),
'30 L':('30 L', '30 L', '30 L', '30 L', '30 L', '30 L', '30 L', '30 L', '30 L', '30 L'),
'55 L':('55 L', '55 L', '55 L', '55 L', '55 L', '55 L', '55 L', '55 L', '55 L', '55 L'),
'Khaki / S':('Khaki / S', 'Khaki / S', 'Kaki / S', 'Caqui / S', 'Kaki / S', 'Kaki / S', 'Khaki / S', 'Caqui / S', 'كاكي / S', 'खाकी / S'),
'16 L':('16 L', '16 L', '16 L', '16 L', '16 L', '16 L', '16 L', '16 L', '16 L', '16 L'),
'35 L':('35 L', '35 L', '35 L', '35 L', '35 L', '35 L', '35 L', '35 L', '35 L', '35 L'),
'42 L':('42 L', '42 L', '42 L', '42 L', '42 L', '42 L', '42 L', '42 L', '42 L', '42 L'),
'Bernsteinfarben':('Bernsteinfarben', 'Amber', 'Ambré', 'Ámbar', 'Ambra', 'Amberkleurig', 'Bursztynowy', 'Âmbar', 'كهرماني', 'अंबर'),
'Grau / 25-28':('Grau / 25-28', 'Grey / 25-28', 'Gris / 25-28', 'Gris / 25-28', 'Grigio / 25-28', 'Grijs / 25-28', 'Szary / 25-28', 'Cinzento / 25-28', 'رمادي / 25-28', 'धूसर / 25-28'),
'Grau / 29-32':('Grau / 29-32', 'Grey / 29-32', 'Gris / 29-32', 'Gris / 29-32', 'Grigio / 29-32', 'Grijs / 29-32', 'Szary / 29-32', 'Cinzento / 29-32', 'رمادي / 29-32', 'धूसर / 29-32'),
'Rosa Grün / 25-28':('Rosa Grün / 25-28', 'Pink / Green / 25-28', 'Rose / Vert / 25-28', 'Rosa / Verde / 25-28', 'Rosa / Verde / 25-28', 'Roze / Groen / 25-28', 'Różowy / Zielony / 25-28', 'Rosa / Verde / 25-28', 'وردي / أخضر / 25-28', 'गुलाबी / हरा / 25-28'),
'Rosa Grün / 29-32':('Rosa Grün / 29-32', 'Pink / Green / 29-32', 'Rose / Vert / 29-32', 'Rosa / Verde / 29-32', 'Rosa / Verde / 29-32', 'Roze / Groen / 29-32', 'Różowy / Zielony / 29-32', 'Rosa / Verde / 29-32', 'وردي / أخضر / 29-32', 'गुलाबी / हरा / 29-32'),
'Rosa Lila / 25-28':('Rosa Lila / 25-28', 'Pink / Purple / 25-28', 'Rose / Violet / 25-28', 'Rosa / Morado / 25-28', 'Rosa / Viola / 25-28', 'Roze / Paars / 25-28', 'Różowy / Fioletowy / 25-28', 'Rosa / Roxo / 25-28', 'وردي / بنفسجي / 25-28', 'गुलाबी / बैंगनी / 25-28'),
'Khaki / 12L':('Khaki / 12L', 'Khaki / 12L', 'Kaki / 12L', 'Caqui / 12L', 'Kaki / 12L', 'Kaki / 12L', 'Khaki / 12L', 'Caqui / 12L', 'كاكي / 12L', 'खाकी / 12L'),
'Khaki / 6L':('Khaki / 6L', 'Khaki / 6L', 'Kaki / 6L', 'Caqui / 6L', 'Kaki / 6L', 'Kaki / 6L', 'Khaki / 6L', 'Caqui / 6L', 'كاكي / 6L', 'खाकी / 6L'),
'Schwarz / 12L':('Schwarz / 12L', 'Black / 12L', 'Noir / 12L', 'Negro / 12L', 'Nero / 12L', 'Zwart / 12L', 'Czarny / 12L', 'Preto / 12L', 'أسود / 12L', 'काला / 12L'),
'Schwarz / 6L':('Schwarz / 6L', 'Black / 6L', 'Noir / 6L', 'Negro / 6L', 'Nero / 6L', 'Zwart / 6L', 'Czarny / 6L', 'Preto / 6L', 'أسود / 6L', 'काला / 6L'),
'Weiß / 12L':('Weiß / 12L', 'White / 12L', 'Blanc / 12L', 'Blanco / 12L', 'Bianco / 12L', 'Wit / 12L', 'Biały / 12L', 'Branco / 12L', 'أبيض / 12L', 'सफेद / 12L'),
'Weiß / 6L':('Weiß / 6L', 'White / 6L', 'Blanc / 6L', 'Blanco / 6L', 'Bianco / 6L', 'Wit / 6L', 'Biały / 6L', 'Branco / 6L', 'أبيض / 6L', 'सफेद / 6L'),
'Weiß / Asian Size L(EU size M)':('Weiß / Asian Size L(EU size M)', 'White / Asian size L (EU size M)', 'Blanc / Taille asiatique L (taille UE M)', 'Blanco / Talla asiática L (talla UE M)', 'Bianco / Taglia asiatica L (taglia UE M)', 'Wit / Aziatische maat L (EU-maat M)', 'Biały / Rozmiar azjatycki L (rozmiar UE M)', 'Branco / Tamanho asiático L (tamanho UE M)', 'أبيض / مقاس آسيوي L (مقاس أوروبي M)', 'सफेद / एशियाई आकार L (EU आकार M)'),
'Weiß / Asian Size M(EU size S)':('Weiß / Asian Size M(EU size S)', 'White / Asian size M (EU size S)', 'Blanc / Taille asiatique M (taille UE S)', 'Blanco / Talla asiática M (talla UE S)', 'Bianco / Taglia asiatica M (taglia UE S)', 'Wit / Aziatische maat M (EU-maat S)', 'Biały / Rozmiar azjatycki M (rozmiar UE S)', 'Branco / Tamanho asiático M (tamanho UE S)', 'أبيض / مقاس آسيوي M (مقاس أوروبي S)', 'सफेद / एशियाई आकार M (EU आकार S)'),
'Weiß / Asian Size S(EU size XS)':('Weiß / Asian Size S(EU size XS)', 'White / Asian size S (EU size XS)', 'Blanc / Taille asiatique S (taille UE XS)', 'Blanco / Talla asiática S (talla UE XS)', 'Bianco / Taglia asiatica S (taglia UE XS)', 'Wit / Aziatische maat S (EU-maat XS)', 'Biały / Rozmiar azjatycki S (rozmiar UE XS)', 'Branco / Tamanho asiático S (tamanho UE XS)', 'أبيض / مقاس آسيوي S (مقاس أوروبي XS)', 'सफेद / एशियाई आकार S (EU आकार XS)'),
'Weiß / Asian Size XL(EU size L)':('Weiß / Asian Size XL(EU size L)', 'White / Asian size XL (EU size L)', 'Blanc / Taille asiatique XL (taille UE L)', 'Blanco / Talla asiática XL (talla UE L)', 'Bianco / Taglia asiatica XL (taglia UE L)', 'Wit / Aziatische maat XL (EU-maat L)', 'Biały / Rozmiar azjatycki XL (rozmiar UE L)', 'Branco / Tamanho asiático XL (tamanho UE L)', 'أبيض / مقاس آسيوي XL (مقاس أوروبي L)', 'सफेद / एशियाई आकार XL (EU आकार L)'),
'Grau / 33-36':('Grau / 33-36', 'Grey / 33-36', 'Gris / 33-36', 'Gris / 33-36', 'Grigio / 33-36', 'Grijs / 33-36', 'Szary / 33-36', 'Cinzento / 33-36', 'رمادي / 33-36', 'धूसर / 33-36'),
'Schieferblau / 25-28':('Schieferblau / 25-28', 'Slate blue / 25-28', 'Bleu ardoise / 25-28', 'Azul pizarra / 25-28', 'Blu ardesia / 25-28', 'Leiblauw / 25-28', 'Łupkowy niebieski / 25-28', 'Azul ardósia / 25-28', 'أزرق أردوازي / 25-28', 'स्लेट नीला / 25-28'),
'Schieferblau / 29-32':('Schieferblau / 29-32', 'Slate blue / 29-32', 'Bleu ardoise / 29-32', 'Azul pizarra / 29-32', 'Blu ardesia / 29-32', 'Leiblauw / 29-32', 'Łupkowy niebieski / 29-32', 'Azul ardósia / 29-32', 'أزرق أردوازي / 29-32', 'स्लेट नीला / 29-32'),
'Schieferblau / 33-36':('Schieferblau / 33-36', 'Slate blue / 33-36', 'Bleu ardoise / 33-36', 'Azul pizarra / 33-36', 'Blu ardesia / 33-36', 'Leiblauw / 33-36', 'Łupkowy niebieski / 33-36', 'Azul ardósia / 33-36', 'أزرق أردوازي / 33-36', 'स्लेट नीला / 33-36'),
'Schwarz / 25-28':('Schwarz / 25-28', 'Black / 25-28', 'Noir / 25-28', 'Negro / 25-28', 'Nero / 25-28', 'Zwart / 25-28', 'Czarny / 25-28', 'Preto / 25-28', 'أسود / 25-28', 'काला / 25-28'),
'Schwarz / 29-32':('Schwarz / 29-32', 'Black / 29-32', 'Noir / 29-32', 'Negro / 29-32', 'Nero / 29-32', 'Zwart / 29-32', 'Czarny / 29-32', 'Preto / 29-32', 'أسود / 29-32', 'काला / 29-32'),
'Schwarz / 33-36':('Schwarz / 33-36', 'Black / 33-36', 'Noir / 33-36', 'Negro / 33-36', 'Nero / 33-36', 'Zwart / 33-36', 'Czarny / 33-36', 'Preto / 33-36', 'أسود / 33-36', 'काला / 33-36'),
'Rosa / L':('Rosa / L', 'Pink / L', 'Rose / L', 'Rosa / L', 'Rosa / L', 'Roze / L', 'Różowy / L', 'Rosa / L', 'وردي / L', 'गुलाबी / L'),
'White / L':('White / L', 'White / L', 'Blanc / L', 'Blanco / L', 'Bianco / L', 'Wit / L', 'Biały / L', 'Branco / L', 'أبيض / L', 'सफेद / L'),
'White / M':('White / M', 'White / M', 'Blanc / M', 'Blanco / M', 'Bianco / M', 'Wit / M', 'Biały / M', 'Branco / M', 'أبيض / M', 'सफेद / M'),
'Braun / Ein Paar':('Braun / Ein Paar', 'Brown / 1 pair', 'Marron / 1 paire', 'Marrón / 1 par', 'Marrone / 1 paio', 'Bruin / 1 paar', 'Brązowy / 1 para', 'Castanho / 1 par', 'بني / زوج واحد', 'भूरा / 1 जोड़ी'),
'Lila / Ein Paar':('Lila / Ein Paar', 'Purple / 1 pair', 'Violet / 1 paire', 'Morado / 1 par', 'Viola / 1 paio', 'Paars / 1 paar', 'Fioletowy / 1 para', 'Roxo / 1 par', 'بنفسجي / زوج واحد', 'बैंगनी / 1 जोड़ी'),
'Lila / Ein Stück':('Lila / Ein Stück', 'Purple / 1 piece', 'Violet / 1 pièce', 'Morado / 1 unidad', 'Viola / 1 pezzo', 'Paars / 1 stuk', 'Fioletowy / 1 sztuka', 'Roxo / 1 unidade', 'بنفسجي / قطعة واحدة', 'बैंगनी / 1 पीस'),
'Khaki / 3 L':('Khaki / 3 L', 'Khaki / 3 L', 'Kaki / 3 L', 'Caqui / 3 L', 'Kaki / 3 L', 'Kaki / 3 L', 'Khaki / 3 L', 'Caqui / 3 L', 'كاكي / 3 L', 'खाकी / 3 L'),
'Khaki / 6 L':('Khaki / 6 L', 'Khaki / 6 L', 'Kaki / 6 L', 'Caqui / 6 L', 'Kaki / 6 L', 'Kaki / 6 L', 'Khaki / 6 L', 'Caqui / 6 L', 'كاكي / 6 L', 'खाकी / 6 L'),
'Schwarz / 3 L':('Schwarz / 3 L', 'Black / 3 L', 'Noir / 3 L', 'Negro / 3 L', 'Nero / 3 L', 'Zwart / 3 L', 'Czarny / 3 L', 'Preto / 3 L', 'أسود / 3 L', 'काला / 3 L'),
'Schwarz / 6 L':('Schwarz / 6 L', 'Black / 6 L', 'Noir / 6 L', 'Negro / 6 L', 'Nero / 6 L', 'Zwart / 6 L', 'Czarny / 6 L', 'Preto / 6 L', 'أسود / 6 L', 'काला / 6 L'),
'Blau / XL / 1 Paar':('Blau / XL / 1 Paar', 'Blue / XL / 1 pair', 'Bleu / XL / 1 paire', 'Azul / XL / 1 par', 'Blu / XL / 1 paio', 'Blauw / XL / 1 paar', 'Niebieski / XL / 1 para', 'Azul / XL / 1 par', 'أزرق / XL / زوج واحد', 'नीला / XL / 1 जोड़ी'),
'Braun / L / 1 Paar':('Braun / L / 1 Paar', 'Brown / L / 1 pair', 'Marron / L / 1 paire', 'Marrón / L / 1 par', 'Marrone / L / 1 paio', 'Bruin / L / 1 paar', 'Brązowy / L / 1 para', 'Castanho / L / 1 par', 'بني / L / زوج واحد', 'भूरा / L / 1 जोड़ी'),
'Braun / S / 1 Paar':('Braun / S / 1 Paar', 'Brown / S / 1 pair', 'Marron / S / 1 paire', 'Marrón / S / 1 par', 'Marrone / S / 1 paio', 'Bruin / S / 1 paar', 'Brązowy / S / 1 para', 'Castanho / S / 1 par', 'بني / S / زوج واحد', 'भूरा / S / 1 जोड़ी'),
'Braun / XL / 1 Paar':('Braun / XL / 1 Paar', 'Brown / XL / 1 pair', 'Marron / XL / 1 paire', 'Marrón / XL / 1 par', 'Marrone / XL / 1 paio', 'Bruin / XL / 1 paar', 'Brązowy / XL / 1 para', 'Castanho / XL / 1 par', 'بني / XL / زوج واحد', 'भूरा / XL / 1 जोड़ी'),
'Schwarz / L / 1 Paar':('Schwarz / L / 1 Paar', 'Black / L / 1 pair', 'Noir / L / 1 paire', 'Negro / L / 1 par', 'Nero / L / 1 paio', 'Zwart / L / 1 paar', 'Czarny / L / 1 para', 'Preto / L / 1 par', 'أسود / L / زوج واحد', 'काला / L / 1 जोड़ी'),
'Schwarz / M / 1 Paar':('Schwarz / M / 1 Paar', 'Black / M / 1 pair', 'Noir / M / 1 paire', 'Negro / M / 1 par', 'Nero / M / 1 paio', 'Zwart / M / 1 paar', 'Czarny / M / 1 para', 'Preto / M / 1 par', 'أسود / M / زوج واحد', 'काला / M / 1 जोड़ी'),
'Schwarz / S / 1 Paar':('Schwarz / S / 1 Paar', 'Black / S / 1 pair', 'Noir / S / 1 paire', 'Negro / S / 1 par', 'Nero / S / 1 paio', 'Zwart / S / 1 paar', 'Czarny / S / 1 para', 'Preto / S / 1 par', 'أسود / S / زوج واحد', 'काला / S / 1 जोड़ी'),
'Schwarz / XL / 1 Paar':('Schwarz / XL / 1 Paar', 'Black / XL / 1 pair', 'Noir / XL / 1 paire', 'Negro / XL / 1 par', 'Nero / XL / 1 paio', 'Zwart / XL / 1 paar', 'Czarny / XL / 1 para', 'Preto / XL / 1 par', 'أسود / XL / زوج واحد', 'काला / XL / 1 जोड़ी'),
'Grau / EU size L (Asian Size XL)':('Grau / EU size L (Asian Size XL)', 'Grey / EU size L (Asian size XL)', 'Gris / Taille UE L (taille asiatique XL)', 'Gris / Talla UE L (talla asiática XL)', 'Grigio / Taglia UE L (taglia asiatica XL)', 'Grijs / EU-maat L (Aziatische maat XL)', 'Szary / Rozmiar UE L (rozmiar azjatycki XL)', 'Cinzento / Tamanho UE L (tamanho asiático XL)', 'رمادي / مقاس أوروبي L (مقاس آسيوي XL)', 'धूसर / EU आकार L (एशियाई आकार XL)'),
'Grau / EU size M (Asian Size L)':('Grau / EU size M (Asian Size L)', 'Grey / EU size M (Asian size L)', 'Gris / Taille UE M (taille asiatique L)', 'Gris / Talla UE M (talla asiática L)', 'Grigio / Taglia UE M (taglia asiatica L)', 'Grijs / EU-maat M (Aziatische maat L)', 'Szary / Rozmiar UE M (rozmiar azjatycki L)', 'Cinzento / Tamanho UE M (tamanho asiático L)', 'رمادي / مقاس أوروبي M (مقاس آسيوي L)', 'धूसर / EU आकार M (एशियाई आकार L)'),
'Grau / EU size XS (Asian Size S)':('Grau / EU size XS (Asian Size S)', 'Grey / EU size XS (Asian size S)', 'Gris / Taille UE XS (taille asiatique S)', 'Gris / Talla UE XS (talla asiática S)', 'Grigio / Taglia UE XS (taglia asiatica S)', 'Grijs / EU-maat XS (Aziatische maat S)', 'Szary / Rozmiar UE XS (rozmiar azjatycki S)', 'Cinzento / Tamanho UE XS (tamanho asiático S)', 'رمادي / مقاس أوروبي XS (مقاس آسيوي S)', 'धूसर / EU आकार XS (एशियाई आकार S)'),
'Grau / EU size XXS (Asian Size XS)':('Grau / EU size XXS (Asian Size XS)', 'Grey / EU size XXS (Asian size XS)', 'Gris / Taille UE XXS (taille asiatique XS)', 'Gris / Talla UE XXS (talla asiática XS)', 'Grigio / Taglia UE XXS (taglia asiatica XS)', 'Grijs / EU-maat XXS (Aziatische maat XS)', 'Szary / Rozmiar UE XXS (rozmiar azjatycki XS)', 'Cinzento / Tamanho UE XXS (tamanho asiático XS)', 'رمادي / مقاس أوروبي XXS (مقاس آسيوي XS)', 'धूसर / EU आकार XXS (एशियाई आकार XS)'),
'Rosa / EU size L (Asian Size XL)':('Rosa / EU size L (Asian Size XL)', 'Pink / EU size L (Asian size XL)', 'Rose / Taille UE L (taille asiatique XL)', 'Rosa / Talla UE L (talla asiática XL)', 'Rosa / Taglia UE L (taglia asiatica XL)', 'Roze / EU-maat L (Aziatische maat XL)', 'Różowy / Rozmiar UE L (rozmiar azjatycki XL)', 'Rosa / Tamanho UE L (tamanho asiático XL)', 'وردي / مقاس أوروبي L (مقاس آسيوي XL)', 'गुलाबी / EU आकार L (एशियाई आकार XL)'),
'Rosa / EU size M (Asian Size L)':('Rosa / EU size M (Asian Size L)', 'Pink / EU size M (Asian size L)', 'Rose / Taille UE M (taille asiatique L)', 'Rosa / Talla UE M (talla asiática L)', 'Rosa / Taglia UE M (taglia asiatica L)', 'Roze / EU-maat M (Aziatische maat L)', 'Różowy / Rozmiar UE M (rozmiar azjatycki L)', 'Rosa / Tamanho UE M (tamanho asiático L)', 'وردي / مقاس أوروبي M (مقاس آسيوي L)', 'गुलाबी / EU आकार M (एशियाई आकार L)'),
'Schwarz / EU size M (Asian Size L)':('Schwarz / EU size M (Asian Size L)', 'Black / EU size M (Asian size L)', 'Noir / Taille UE M (taille asiatique L)', 'Negro / Talla UE M (talla asiática L)', 'Nero / Taglia UE M (taglia asiatica L)', 'Zwart / EU-maat M (Aziatische maat L)', 'Czarny / Rozmiar UE M (rozmiar azjatycki L)', 'Preto / Tamanho UE M (tamanho asiático L)', 'أسود / مقاس أوروبي M (مقاس آسيوي L)', 'काला / EU आकार M (एशियाई आकार L)'),
'Schwarz / EU size S (Asian Size M)':('Schwarz / EU size S (Asian Size M)', 'Black / EU size S (Asian size M)', 'Noir / Taille UE S (taille asiatique M)', 'Negro / Talla UE S (talla asiática M)', 'Nero / Taglia UE S (taglia asiatica M)', 'Zwart / EU-maat S (Aziatische maat M)', 'Czarny / Rozmiar UE S (rozmiar azjatycki M)', 'Preto / Tamanho UE S (tamanho asiático M)', 'أسود / مقاس أوروبي S (مقاس آسيوي M)', 'काला / EU आकार S (एशियाई आकार M)'),
'Weiß / EU size L (Asian Size XL)':('Weiß / EU size L (Asian Size XL)', 'White / EU size L (Asian size XL)', 'Blanc / Taille UE L (taille asiatique XL)', 'Blanco / Talla UE L (talla asiática XL)', 'Bianco / Taglia UE L (taglia asiatica XL)', 'Wit / EU-maat L (Aziatische maat XL)', 'Biały / Rozmiar UE L (rozmiar azjatycki XL)', 'Branco / Tamanho UE L (tamanho asiático XL)', 'أبيض / مقاس أوروبي L (مقاس آسيوي XL)', 'सफेद / EU आकार L (एशियाई आकार XL)'),
'Weiß / EU size M (Asian Size L)':('Weiß / EU size M (Asian Size L)', 'White / EU size M (Asian size L)', 'Blanc / Taille UE M (taille asiatique L)', 'Blanco / Talla UE M (talla asiática L)', 'Bianco / Taglia UE M (taglia asiatica L)', 'Wit / EU-maat M (Aziatische maat L)', 'Biały / Rozmiar UE M (rozmiar azjatycki L)', 'Branco / Tamanho UE M (tamanho asiático L)', 'أبيض / مقاس أوروبي M (مقاس آسيوي L)', 'सफेद / EU आकार M (एशियाई आकार L)'),
'Weiß / EU size S (Asian Size M)':('Weiß / EU size S (Asian Size M)', 'White / EU size S (Asian size M)', 'Blanc / Taille UE S (taille asiatique M)', 'Blanco / Talla UE S (talla asiática M)', 'Bianco / Taglia UE S (taglia asiatica M)', 'Wit / EU-maat S (Aziatische maat M)', 'Biały / Rozmiar UE S (rozmiar azjatycki M)', 'Branco / Tamanho UE S (tamanho asiático M)', 'أبيض / مقاس أوروبي S (مقاس آسيوي M)', 'सफेद / EU आकार S (एशियाई आकार M)'),
'Weiß / EU size XS (Asian Size S)':('Weiß / EU size XS (Asian Size S)', 'White / EU size XS (Asian size S)', 'Blanc / Taille UE XS (taille asiatique S)', 'Blanco / Talla UE XS (talla asiática S)', 'Bianco / Taglia UE XS (taglia asiatica S)', 'Wit / EU-maat XS (Aziatische maat S)', 'Biały / Rozmiar UE XS (rozmiar azjatycki S)', 'Branco / Tamanho UE XS (tamanho asiático S)', 'أبيض / مقاس أوروبي XS (مقاس آسيوي S)', 'सफेद / EU आकार XS (एशियाई आकार S)'),
'Weiß / EU size XXS (Asian Size XS)':('Weiß / EU size XXS (Asian Size XS)', 'White / EU size XXS (Asian size XS)', 'Blanc / Taille UE XXS (taille asiatique XS)', 'Blanco / Talla UE XXS (talla asiática XS)', 'Bianco / Taglia UE XXS (taglia asiatica XS)', 'Wit / EU-maat XXS (Aziatische maat XS)', 'Biały / Rozmiar UE XXS (rozmiar azjatycki XS)', 'Branco / Tamanho UE XXS (tamanho asiático XS)', 'أبيض / مقاس أوروبي XXS (مقاس آسيوي XS)', 'सफेद / EU आकार XXS (एशियाई आकार XS)'),
'Beige / EU size M (Asian Size L)':('Beige / EU size M (Asian Size L)', 'Beige / EU size M (Asian size L)', 'Beige / Taille UE M (taille asiatique L)', 'Beige / Talla UE M (talla asiática L)', 'Beige / Taglia UE M (taglia asiatica L)', 'Beige / EU-maat M (Aziatische maat L)', 'Beżowy / Rozmiar UE M (rozmiar azjatycki L)', 'Bege / Tamanho UE M (tamanho asiático L)', 'بيج / مقاس أوروبي M (مقاس آسيوي L)', 'बेज / EU आकार M (एशियाई आकार L)'),
'Beige / EU size S (Asian Size M)':('Beige / EU size S (Asian Size M)', 'Beige / EU size S (Asian size M)', 'Beige / Taille UE S (taille asiatique M)', 'Beige / Talla UE S (talla asiática M)', 'Beige / Taglia UE S (taglia asiatica M)', 'Beige / EU-maat S (Aziatische maat M)', 'Beżowy / Rozmiar UE S (rozmiar azjatycki M)', 'Bege / Tamanho UE S (tamanho asiático M)', 'بيج / مقاس أوروبي S (مقاس آسيوي M)', 'बेज / EU आकार S (एशियाई आकार M)'),
'Beige / EU size XS (Asian Size S)':('Beige / EU size XS (Asian Size S)', 'Beige / EU size XS (Asian size S)', 'Beige / Taille UE XS (taille asiatique S)', 'Beige / Talla UE XS (talla asiática S)', 'Beige / Taglia UE XS (taglia asiatica S)', 'Beige / EU-maat XS (Aziatische maat S)', 'Beżowy / Rozmiar UE XS (rozmiar azjatycki S)', 'Bege / Tamanho UE XS (tamanho asiático S)', 'بيج / مقاس أوروبي XS (مقاس آسيوي S)', 'बेज / EU आकार XS (एशियाई आकार S)'),
'Dunkelgrau / EU size M (Asian Size L)':('Dunkelgrau / EU size M (Asian Size L)', 'Dark grey / EU size M (Asian size L)', 'Gris foncé / Taille UE M (taille asiatique L)', 'Gris oscuro / Talla UE M (talla asiática L)', 'Grigio scuro / Taglia UE M (taglia asiatica L)', 'Donkergrijs / EU-maat M (Aziatische maat L)', 'Ciemnoszary / Rozmiar UE M (rozmiar azjatycki L)', 'Cinzento escuro / Tamanho UE M (tamanho asiático L)', 'رمادي داكن / مقاس أوروبي M (مقاس آسيوي L)', 'गहरा धूसर / EU आकार M (एशियाई आकार L)'),
'Dunkelgrau / EU size S (Asian Size M)':('Dunkelgrau / EU size S (Asian Size M)', 'Dark grey / EU size S (Asian size M)', 'Gris foncé / Taille UE S (taille asiatique M)', 'Gris oscuro / Talla UE S (talla asiática M)', 'Grigio scuro / Taglia UE S (taglia asiatica M)', 'Donkergrijs / EU-maat S (Aziatische maat M)', 'Ciemnoszary / Rozmiar UE S (rozmiar azjatycki M)', 'Cinzento escuro / Tamanho UE S (tamanho asiático M)', 'رمادي داكن / مقاس أوروبي S (مقاس آسيوي M)', 'गहरा धूसर / EU आकार S (एशियाई आकार M)'),
'Dunkelgrau / EU size XS (Asian Size S)':('Dunkelgrau / EU size XS (Asian Size S)', 'Dark grey / EU size XS (Asian size S)', 'Gris foncé / Taille UE XS (taille asiatique S)', 'Gris oscuro / Talla UE XS (talla asiática S)', 'Grigio scuro / Taglia UE XS (taglia asiatica S)', 'Donkergrijs / EU-maat XS (Aziatische maat S)', 'Ciemnoszary / Rozmiar UE XS (rozmiar azjatycki S)', 'Cinzento escuro / Tamanho UE XS (tamanho asiático S)', 'رمادي داكن / مقاس أوروبي XS (مقاس آسيوي S)', 'गहरा धूसर / EU आकार XS (एशियाई आकार S)'),
'Hellgrün / EU size M (Asian Size L)':('Hellgrün / EU size M (Asian Size L)', 'Light green / EU size M (Asian size L)', 'Vert clair / Taille UE M (taille asiatique L)', 'Verde claro / Talla UE M (talla asiática L)', 'Verde chiaro / Taglia UE M (taglia asiatica L)', 'Lichtgroen / EU-maat M (Aziatische maat L)', 'Jasnozielony / Rozmiar UE M (rozmiar azjatycki L)', 'Verde claro / Tamanho UE M (tamanho asiático L)', 'أخضر فاتح / مقاس أوروبي M (مقاس آسيوي L)', 'हल्का हरा / EU आकार M (एशियाई आकार L)'),
'Hellgrün / EU size S (Asian Size M)':('Hellgrün / EU size S (Asian Size M)', 'Light green / EU size S (Asian size M)', 'Vert clair / Taille UE S (taille asiatique M)', 'Verde claro / Talla UE S (talla asiática M)', 'Verde chiaro / Taglia UE S (taglia asiatica M)', 'Lichtgroen / EU-maat S (Aziatische maat M)', 'Jasnozielony / Rozmiar UE S (rozmiar azjatycki M)', 'Verde claro / Tamanho UE S (tamanho asiático M)', 'أخضر فاتح / مقاس أوروبي S (مقاس آسيوي M)', 'हल्का हरा / EU आकार S (एशियाई आकार M)'),
'Hellgrün / EU size XS (Asian Size S)':('Hellgrün / EU size XS (Asian Size S)', 'Light green / EU size XS (Asian size S)', 'Vert clair / Taille UE XS (taille asiatique S)', 'Verde claro / Talla UE XS (talla asiática S)', 'Verde chiaro / Taglia UE XS (taglia asiatica S)', 'Lichtgroen / EU-maat XS (Aziatische maat S)', 'Jasnozielony / Rozmiar UE XS (rozmiar azjatycki S)', 'Verde claro / Tamanho UE XS (tamanho asiático S)', 'أخضر فاتح / مقاس أوروبي XS (مقاس آسيوي S)', 'हल्का हरा / EU आकार XS (एशियाई आकार S)'),
'Lila / EU size M (Asian Size L)':('Lila / EU size M (Asian Size L)', 'Purple / EU size M (Asian size L)', 'Violet / Taille UE M (taille asiatique L)', 'Morado / Talla UE M (talla asiática L)', 'Viola / Taglia UE M (taglia asiatica L)', 'Paars / EU-maat M (Aziatische maat L)', 'Fioletowy / Rozmiar UE M (rozmiar azjatycki L)', 'Roxo / Tamanho UE M (tamanho asiático L)', 'بنفسجي / مقاس أوروبي M (مقاس آسيوي L)', 'बैंगनी / EU आकार M (एशियाई आकार L)'),
'Lila / EU size S (Asian Size M)':('Lila / EU size S (Asian Size M)', 'Purple / EU size S (Asian size M)', 'Violet / Taille UE S (taille asiatique M)', 'Morado / Talla UE S (talla asiática M)', 'Viola / Taglia UE S (taglia asiatica M)', 'Paars / EU-maat S (Aziatische maat M)', 'Fioletowy / Rozmiar UE S (rozmiar azjatycki M)', 'Roxo / Tamanho UE S (tamanho asiático M)', 'بنفسجي / مقاس أوروبي S (مقاس آسيوي M)', 'बैंगनी / EU आकार S (एशियाई आकार M)'),
'Lila / EU size XS (Asian Size S)':('Lila / EU size XS (Asian Size S)', 'Purple / EU size XS (Asian size S)', 'Violet / Taille UE XS (taille asiatique S)', 'Morado / Talla UE XS (talla asiática S)', 'Viola / Taglia UE XS (taglia asiatica S)', 'Paars / EU-maat XS (Aziatische maat S)', 'Fioletowy / Rozmiar UE XS (rozmiar azjatycki S)', 'Roxo / Tamanho UE XS (tamanho asiático S)', 'بنفسجي / مقاس أوروبي XS (مقاس آسيوي S)', 'बैंगनी / EU आकार XS (एशियाई आकार S)'),
'Schwarz / EU size XS (Asian Size S)':('Schwarz / EU size XS (Asian Size S)', 'Black / EU size XS (Asian size S)', 'Noir / Taille UE XS (taille asiatique S)', 'Negro / Talla UE XS (talla asiática S)', 'Nero / Taglia UE XS (taglia asiatica S)', 'Zwart / EU-maat XS (Aziatische maat S)', 'Czarny / Rozmiar UE XS (rozmiar azjatycki S)', 'Preto / Tamanho UE XS (tamanho asiático S)', 'أسود / مقاس أوروبي XS (مقاس آسيوي S)', 'काला / EU आकार XS (एशियाई आकार S)'),
'Grün / EU size L (Asian Size XL)':('Grün / EU size L (Asian Size XL)', 'Green / EU size L (Asian size XL)', 'Vert / Taille UE L (taille asiatique XL)', 'Verde / Talla UE L (talla asiática XL)', 'Verde / Taglia UE L (taglia asiatica XL)', 'Groen / EU-maat L (Aziatische maat XL)', 'Zielony / Rozmiar UE L (rozmiar azjatycki XL)', 'Verde / Tamanho UE L (tamanho asiático XL)', 'أخضر / مقاس أوروبي L (مقاس آسيوي XL)', 'हरा / EU आकार L (एशियाई आकार XL)'),
'Grün / EU size S (Asian Size M)':('Grün / EU size S (Asian Size M)', 'Green / EU size S (Asian size M)', 'Vert / Taille UE S (taille asiatique M)', 'Verde / Talla UE S (talla asiática M)', 'Verde / Taglia UE S (taglia asiatica M)', 'Groen / EU-maat S (Aziatische maat M)', 'Zielony / Rozmiar UE S (rozmiar azjatycki M)', 'Verde / Tamanho UE S (tamanho asiático M)', 'أخضر / مقاس أوروبي S (مقاس آسيوي M)', 'हरा / EU आकार S (एशियाई आकार M)'),
'Grün / EU size XS (Asian Size S)':('Grün / EU size XS (Asian Size S)', 'Green / EU size XS (Asian size S)', 'Vert / Taille UE XS (taille asiatique S)', 'Verde / Talla UE XS (talla asiática S)', 'Verde / Taglia UE XS (taglia asiatica S)', 'Groen / EU-maat XS (Aziatische maat S)', 'Zielony / Rozmiar UE XS (rozmiar azjatycki S)', 'Verde / Tamanho UE XS (tamanho asiático S)', 'أخضر / مقاس أوروبي XS (مقاس آسيوي S)', 'हरा / EU आकार XS (एशियाई आकार S)'),
'Grün / EU size XXS (Asian Size XS)':('Grün / EU size XXS (Asian Size XS)', 'Green / EU size XXS (Asian size XS)', 'Vert / Taille UE XXS (taille asiatique XS)', 'Verde / Talla UE XXS (talla asiática XS)', 'Verde / Taglia UE XXS (taglia asiatica XS)', 'Groen / EU-maat XXS (Aziatische maat XS)', 'Zielony / Rozmiar UE XXS (rozmiar azjatycki XS)', 'Verde / Tamanho UE XXS (tamanho asiático XS)', 'أخضر / مقاس أوروبي XXS (مقاس آسيوي XS)', 'हरा / EU आकार XXS (एशियाई आकार XS)'),
'Rosa / EU size S (Asian Size M)':('Rosa / EU size S (Asian Size M)', 'Pink / EU size S (Asian size M)', 'Rose / Taille UE S (taille asiatique M)', 'Rosa / Talla UE S (talla asiática M)', 'Rosa / Taglia UE S (taglia asiatica M)', 'Roze / EU-maat S (Aziatische maat M)', 'Różowy / Rozmiar UE S (rozmiar azjatycki M)', 'Rosa / Tamanho UE S (tamanho asiático M)', 'وردي / مقاس أوروبي S (مقاس آسيوي M)', 'गुलाबी / EU आकार S (एशियाई आकार M)'),
'Beige / EU size L (Asian Size XL)':('Beige / EU size L (Asian Size XL)', 'Beige / EU size L (Asian size XL)', 'Beige / Taille UE L (taille asiatique XL)', 'Beige / Talla UE L (talla asiática XL)', 'Beige / Taglia UE L (taglia asiatica XL)', 'Beige / EU-maat L (Aziatische maat XL)', 'Beżowy / Rozmiar UE L (rozmiar azjatycki XL)', 'Bege / Tamanho UE L (tamanho asiático XL)', 'بيج / مقاس أوروبي L (مقاس آسيوي XL)', 'बेज / EU आकार L (एशियाई आकार XL)'),
'Beige / EU size XXS (Asian Size XS)':('Beige / EU size XXS (Asian Size XS)', 'Beige / EU size XXS (Asian size XS)', 'Beige / Taille UE XXS (taille asiatique XS)', 'Beige / Talla UE XXS (talla asiática XS)', 'Beige / Taglia UE XXS (taglia asiatica XS)', 'Beige / EU-maat XXS (Aziatische maat XS)', 'Beżowy / Rozmiar UE XXS (rozmiar azjatycki XS)', 'Bege / Tamanho UE XXS (tamanho asiático XS)', 'بيج / مقاس أوروبي XXS (مقاس آسيوي XS)', 'बेज / EU आकार XXS (एशियाई आकार XS)'),
'Schwarz / EU size XXS (Asian Size XS)':('Schwarz / EU size XXS (Asian Size XS)', 'Black / EU size XXS (Asian size XS)', 'Noir / Taille UE XXS (taille asiatique XS)', 'Negro / Talla UE XXS (talla asiática XS)', 'Nero / Taglia UE XXS (taglia asiatica XS)', 'Zwart / EU-maat XXS (Aziatische maat XS)', 'Czarny / Rozmiar UE XXS (rozmiar azjatycki XS)', 'Preto / Tamanho UE XXS (tamanho asiático XS)', 'أسود / مقاس أوروبي XXS (مقاس آسيوي XS)', 'काला / EU आकार XXS (एशियाई आकार XS)'),
'Grau / L: 50-58 cm':('Grau / L: 50-58 cm', 'Grey / L: 50-58 cm', 'Gris / L: 50-58 cm', 'Gris / L: 50-58 cm', 'Grigio / L: 50-58 cm', 'Grijs / L: 50-58 cm', 'Szary / L: 50-58 cm', 'Cinzento / L: 50-58 cm', 'رمادي / L: 50-58 cm', 'धूसर / L: 50-58 cm'),
'Grau / M: 40-48 cm':('Grau / M: 40-48 cm', 'Grey / M: 40-48 cm', 'Gris / M: 40-48 cm', 'Gris / M: 40-48 cm', 'Grigio / M: 40-48 cm', 'Grijs / M: 40-48 cm', 'Szary / M: 40-48 cm', 'Cinzento / M: 40-48 cm', 'رمادي / M: 40-48 cm', 'धूसर / M: 40-48 cm'),
'Militärgrün / L: 50-58 cm':('Militärgrün / L: 50-58 cm', 'Military green / L: 50-58 cm', 'Vert militaire / L: 50-58 cm', 'Verde militar / L: 50-58 cm', 'Verde militare / L: 50-58 cm', 'Legergroen / L: 50-58 cm', 'Zieleń wojskowa / L: 50-58 cm', 'Verde militar / L: 50-58 cm', 'أخضر عسكري / L: 50-58 cm', 'मिलिट्री हरा / L: 50-58 cm'),
'Militärgrün / M: 40-48 cm':('Militärgrün / M: 40-48 cm', 'Military green / M: 40-48 cm', 'Vert militaire / M: 40-48 cm', 'Verde militar / M: 40-48 cm', 'Verde militare / M: 40-48 cm', 'Legergroen / M: 40-48 cm', 'Zieleń wojskowa / M: 40-48 cm', 'Verde militar / M: 40-48 cm', 'أخضر عسكري / M: 40-48 cm', 'मिलिट्री हरा / M: 40-48 cm'),
'Schwarz / L: 50-58 cm':('Schwarz / L: 50-58 cm', 'Black / L: 50-58 cm', 'Noir / L: 50-58 cm', 'Negro / L: 50-58 cm', 'Nero / L: 50-58 cm', 'Zwart / L: 50-58 cm', 'Czarny / L: 50-58 cm', 'Preto / L: 50-58 cm', 'أسود / L: 50-58 cm', 'काला / L: 50-58 cm'),
'Schwarz / M: 40-48 cm':('Schwarz / M: 40-48 cm', 'Black / M: 40-48 cm', 'Noir / M: 40-48 cm', 'Negro / M: 40-48 cm', 'Nero / M: 40-48 cm', 'Zwart / M: 40-48 cm', 'Czarny / M: 40-48 cm', 'Preto / M: 40-48 cm', 'أسود / M: 40-48 cm', 'काला / M: 40-48 cm'),
'Grün / 4XL':('Grün / 4XL', 'Green / 4XL', 'Vert / 4XL', 'Verde / 4XL', 'Verde / 4XL', 'Groen / 4XL', 'Zielony / 4XL', 'Verde / 4XL', 'أخضر / 4XL', 'हरा / 4XL'),
'Dunkelblau / 2XL':('Dunkelblau / 2XL', 'Dark blue / 2XL', 'Bleu foncé / 2XL', 'Azul oscuro / 2XL', 'Blu scuro / 2XL', 'Donkerblauw / 2XL', 'Ciemnoniebieski / 2XL', 'Azul escuro / 2XL', 'أزرق داكن / 2XL', 'गहरा नीला / 2XL'),
'Dunkelblau / M':('Dunkelblau / M', 'Dark blue / M', 'Bleu foncé / M', 'Azul oscuro / M', 'Blu scuro / M', 'Donkerblauw / M', 'Ciemnoniebieski / M', 'Azul escuro / M', 'أزرق داكن / M', 'गहरा नीला / M'),
'Dunkelblau / S':('Dunkelblau / S', 'Dark blue / S', 'Bleu foncé / S', 'Azul oscuro / S', 'Blu scuro / S', 'Donkerblauw / S', 'Ciemnoniebieski / S', 'Azul escuro / S', 'أزرق داكن / S', 'गहरा नीला / S'),
'Dunkelblau / XL':('Dunkelblau / XL', 'Dark blue / XL', 'Bleu foncé / XL', 'Azul oscuro / XL', 'Blu scuro / XL', 'Donkerblauw / XL', 'Ciemnoniebieski / XL', 'Azul escuro / XL', 'أزرق داكن / XL', 'गहरा नीला / XL'),
'Blau / 0.8L':('Blau / 0.8L', 'Blue / 0.8L', 'Bleu / 0.8L', 'Azul / 0.8L', 'Blu / 0.8L', 'Blauw / 0.8L', 'Niebieski / 0.8L', 'Azul / 0.8L', 'أزرق / 0.8L', 'नीला / 0.8L'),
'Blau / 1.4L':('Blau / 1.4L', 'Blue / 1.4L', 'Bleu / 1.4L', 'Azul / 1.4L', 'Blu / 1.4L', 'Blauw / 1.4L', 'Niebieski / 1.4L', 'Azul / 1.4L', 'أزرق / 1.4L', 'नीला / 1.4L'),
'Rot / 0.8L':('Rot / 0.8L', 'Red / 0.8L', 'Rouge / 0.8L', 'Rojo / 0.8L', 'Rosso / 0.8L', 'Rood / 0.8L', 'Czerwony / 0.8L', 'Vermelho / 0.8L', 'أحمر / 0.8L', 'लाल / 0.8L'),
'Rot / 1.4L':('Rot / 1.4L', 'Red / 1.4L', 'Rouge / 1.4L', 'Rojo / 1.4L', 'Rosso / 1.4L', 'Rood / 1.4L', 'Czerwony / 1.4L', 'Vermelho / 1.4L', 'أحمر / 1.4L', 'लाल / 1.4L'),
'Schwarz / 0.8L':('Schwarz / 0.8L', 'Black / 0.8L', 'Noir / 0.8L', 'Negro / 0.8L', 'Nero / 0.8L', 'Zwart / 0.8L', 'Czarny / 0.8L', 'Preto / 0.8L', 'أسود / 0.8L', 'काला / 0.8L'),
'Schwarz / 1.4L':('Schwarz / 1.4L', 'Black / 1.4L', 'Noir / 1.4L', 'Negro / 1.4L', 'Nero / 1.4L', 'Zwart / 1.4L', 'Czarny / 1.4L', 'Preto / 1.4L', 'أسود / 1.4L', 'काला / 1.4L'),
'Set (Link+Recht)':('Set (Link+Recht)', 'Set (left+right)', 'Ensemble (gauche+droite)', 'Juego (izquierda+derecha)', 'Set (sinistra+destra)', 'Set (links+rechts)', 'Zestaw (lewy+prawy)', 'Conjunto (esquerda+direita)', 'طقم (يسار+يمين)', 'सेट (बायाँ+दायाँ)'),
'Braun / M(700C*440)':('Braun / M(700C*440)', 'Brown / M(700C*440)', 'Marron / M(700C*440)', 'Marrón / M(700C*440)', 'Marrone / M(700C*440)', 'Bruin / M(700C*440)', 'Brązowy / M(700C*440)', 'Castanho / M(700C*440)', 'بني / M(700C*440)', 'भूरा / M(700C*440)'),
'Farbverlauf in Grün / L(700C*473)':('Farbverlauf in Grün / L(700C*473)', 'Green gradient / L(700C*473)', 'Dégradé vert / L(700C*473)', 'Degradado verde / L(700C*473)', 'Sfumatura verde / L(700C*473)', 'Groen kleurverloop / L(700C*473)', 'Zielony gradient / L(700C*473)', 'Degradé verde / L(700C*473)', 'تدرّج أخضر / L(700C*473)', 'हरा ग्रेडिएंट / L(700C*473)'),
'Farbverlauf in Grün / M(700C*440)':('Farbverlauf in Grün / M(700C*440)', 'Green gradient / M(700C*440)', 'Dégradé vert / M(700C*440)', 'Degradado verde / M(700C*440)', 'Sfumatura verde / M(700C*440)', 'Groen kleurverloop / M(700C*440)', 'Zielony gradient / M(700C*440)', 'Degradé verde / M(700C*440)', 'تدرّج أخضر / M(700C*440)', 'हरा ग्रेडिएंट / M(700C*440)'),
'Grau / L(700C*473)':('Grau / L(700C*473)', 'Grey / L(700C*473)', 'Gris / L(700C*473)', 'Gris / L(700C*473)', 'Grigio / L(700C*473)', 'Grijs / L(700C*473)', 'Szary / L(700C*473)', 'Cinzento / L(700C*473)', 'رمادي / L(700C*473)', 'धूसर / L(700C*473)'),
'Grau / M(700C*440)':('Grau / M(700C*440)', 'Grey / M(700C*440)', 'Gris / M(700C*440)', 'Gris / M(700C*440)', 'Grigio / M(700C*440)', 'Grijs / M(700C*440)', 'Szary / M(700C*440)', 'Cinzento / M(700C*440)', 'رمادي / M(700C*440)', 'धूसर / M(700C*440)'),
'Weiß / M(700C*440)':('Weiß / M(700C*440)', 'White / M(700C*440)', 'Blanc / M(700C*440)', 'Blanco / M(700C*440)', 'Bianco / M(700C*440)', 'Wit / M(700C*440)', 'Biały / M(700C*440)', 'Branco / M(700C*440)', 'أبيض / M(700C*440)', 'सफेद / M(700C*440)'),
'Asian Size 2XL (EU size XL)':('Asian Size 2XL (EU size XL)', 'Asian size 2XL (EU size XL)', 'Taille asiatique 2XL (taille UE XL)', 'Talla asiática 2XL (talla UE XL)', 'Taglia asiatica 2XL (taglia UE XL)', 'Aziatische maat 2XL (EU-maat XL)', 'Rozmiar azjatycki 2XL (rozmiar UE XL)', 'Tamanho asiático 2XL (tamanho UE XL)', 'مقاس آسيوي 2XL (مقاس أوروبي XL)', 'एशियाई आकार 2XL (EU आकार XL)'),
'Asian Size XL (EU size L)':('Asian Size XL (EU size L)', 'Asian size XL (EU size L)', 'Taille asiatique XL (taille UE L)', 'Talla asiática XL (talla UE L)', 'Taglia asiatica XL (taglia UE L)', 'Aziatische maat XL (EU-maat L)', 'Rozmiar azjatycki XL (rozmiar UE L)', 'Tamanho asiático XL (tamanho UE L)', 'مقاس آسيوي XL (مقاس أوروبي L)', 'एशियाई आकार XL (EU आकार L)'),
'Asian Size XS (EU size XXS)':('Asian Size XS (EU size XXS)', 'Asian size XS (EU size XXS)', 'Taille asiatique XS (taille UE XXS)', 'Talla asiática XS (talla UE XXS)', 'Taglia asiatica XS (taglia UE XXS)', 'Aziatische maat XS (EU-maat XXS)', 'Rozmiar azjatycki XS (rozmiar UE XXS)', 'Tamanho asiático XS (tamanho UE XXS)', 'مقاس آسيوي XS (مقاس أوروبي XXS)', 'एशियाई आकार XS (EU आकार XXS)'),
'Dunkelbraun / 2XL':('Dunkelbraun / 2XL', 'Dark brown / 2XL', 'Brun foncé / 2XL', 'Marrón oscuro / 2XL', 'Marrone scuro / 2XL', 'Donkerbruin / 2XL', 'Ciemnobrązowy / 2XL', 'Castanho escuro / 2XL', 'بني داكن / 2XL', 'गहरा भूरा / 2XL'),
'Dunkelbraun / L':('Dunkelbraun / L', 'Dark brown / L', 'Brun foncé / L', 'Marrón oscuro / L', 'Marrone scuro / L', 'Donkerbruin / L', 'Ciemnobrązowy / L', 'Castanho escuro / L', 'بني داكن / L', 'गहरा भूरा / L'),
'Dunkelbraun / M':('Dunkelbraun / M', 'Dark brown / M', 'Brun foncé / M', 'Marrón oscuro / M', 'Marrone scuro / M', 'Donkerbruin / M', 'Ciemnobrązowy / M', 'Castanho escuro / M', 'بني داكن / M', 'गहरा भूरा / M'),
'Dunkelbraun / S':('Dunkelbraun / S', 'Dark brown / S', 'Brun foncé / S', 'Marrón oscuro / S', 'Marrone scuro / S', 'Donkerbruin / S', 'Ciemnobrązowy / S', 'Castanho escuro / S', 'بني داكن / S', 'गहरा भूरा / S'),
'Dunkelbraun / XL':('Dunkelbraun / XL', 'Dark brown / XL', 'Brun foncé / XL', 'Marrón oscuro / XL', 'Marrone scuro / XL', 'Donkerbruin / XL', 'Ciemnobrązowy / XL', 'Castanho escuro / XL', 'بني داكن / XL', 'गहरा भूरा / XL'),
'Dunkelbraun / XS':('Dunkelbraun / XS', 'Dark brown / XS', 'Brun foncé / XS', 'Marrón oscuro / XS', 'Marrone scuro / XS', 'Donkerbruin / XS', 'Ciemnobrązowy / XS', 'Castanho escuro / XS', 'بني داكن / XS', 'गहरा भूरा / XS'),
'Dunkelbraun / XXS':('Dunkelbraun / XXS', 'Dark brown / XXS', 'Brun foncé / XXS', 'Marrón oscuro / XXS', 'Marrone scuro / XXS', 'Donkerbruin / XXS', 'Ciemnobrązowy / XXS', 'Castanho escuro / XXS', 'بني داكن / XXS', 'गहरा भूरा / XXS'),
'Erdgrau / 2XL':('Erdgrau / 2XL', 'Earth grey / 2XL', 'Gris terre / 2XL', 'Gris tierra / 2XL', 'Grigio terra / 2XL', 'Aardegrijs / 2XL', 'Szary ziemisty / 2XL', 'Cinzento terra / 2XL', 'رمادي ترابي / 2XL', 'मिट्टी जैसा धूसर / 2XL'),
'Erdgrau / L':('Erdgrau / L', 'Earth grey / L', 'Gris terre / L', 'Gris tierra / L', 'Grigio terra / L', 'Aardegrijs / L', 'Szary ziemisty / L', 'Cinzento terra / L', 'رمادي ترابي / L', 'मिट्टी जैसा धूसर / L'),
'Erdgrau / XL':('Erdgrau / XL', 'Earth grey / XL', 'Gris terre / XL', 'Gris tierra / XL', 'Grigio terra / XL', 'Aardegrijs / XL', 'Szary ziemisty / XL', 'Cinzento terra / XL', 'رمادي ترابي / XL', 'मिट्टी जैसा धूसर / XL'),
'Erdgrau / XXS':('Erdgrau / XXS', 'Earth grey / XXS', 'Gris terre / XXS', 'Gris tierra / XXS', 'Grigio terra / XXS', 'Aardegrijs / XXS', 'Szary ziemisty / XXS', 'Cinzento terra / XXS', 'رمادي ترابي / XXS', 'मिट्टी जैसा धूसर / XXS'),
'Pink-Orange / M':('Pink-Orange / M', 'Pink-orange / M', 'Rose-orange / M', 'Rosa-naranja / M', 'Rosa-arancione / M', 'Roze-oranje / M', 'Różowy-pomarańczowy / M', 'Rosa-laranja / M', 'وردي وبرتقالي / M', 'गुलाबी-नारंगी / M'),
'Pink-Orange / S':('Pink-Orange / S', 'Pink-orange / S', 'Rose-orange / S', 'Rosa-naranja / S', 'Rosa-arancione / S', 'Roze-oranje / S', 'Różowy-pomarańczowy / S', 'Rosa-laranja / S', 'وردي وبرتقالي / S', 'गुलाबी-नारंगी / S'),
'Pink-Orange / XS':('Pink-Orange / XS', 'Pink-orange / XS', 'Rose-orange / XS', 'Rosa-naranja / XS', 'Rosa-arancione / XS', 'Roze-oranje / XS', 'Różowy-pomarańczowy / XS', 'Rosa-laranja / XS', 'وردي وبرتقالي / XS', 'गुलाबी-नारंगी / XS'),
'Weiß / XXS':('Weiß / XXS', 'White / XXS', 'Blanc / XXS', 'Blanco / XXS', 'Bianco / XXS', 'Wit / XXS', 'Biały / XXS', 'Branco / XXS', 'أبيض / XXS', 'सफेद / XXS'),
'Lila / Asian Size S (EU size XS)':('Lila / Asian Size S (EU size XS)', 'Purple / Asian size S (EU size XS)', 'Violet / Taille asiatique S (taille UE XS)', 'Morado / Talla asiática S (talla UE XS)', 'Viola / Taglia asiatica S (taglia UE XS)', 'Paars / Aziatische maat S (EU-maat XS)', 'Fioletowy / Rozmiar azjatycki S (rozmiar UE XS)', 'Roxo / Tamanho asiático S (tamanho UE XS)', 'بنفسجي / مقاس آسيوي S (مقاس أوروبي XS)', 'बैंगनी / एशियाई आकार S (EU आकार XS)'),
'Lila / Asian Size XL (EU size L)':('Lila / Asian Size XL (EU size L)', 'Purple / Asian size XL (EU size L)', 'Violet / Taille asiatique XL (taille UE L)', 'Morado / Talla asiática XL (talla UE L)', 'Viola / Taglia asiatica XL (taglia UE L)', 'Paars / Aziatische maat XL (EU-maat L)', 'Fioletowy / Rozmiar azjatycki XL (rozmiar UE L)', 'Roxo / Tamanho asiático XL (tamanho UE L)', 'بنفسجي / مقاس آسيوي XL (مقاس أوروبي L)', 'बैंगनी / एशियाई आकार XL (EU आकार L)'),
'Lila / XS':('Lila / XS', 'Purple / XS', 'Violet / XS', 'Morado / XS', 'Viola / XS', 'Paars / XS', 'Fioletowy / XS', 'Roxo / XS', 'بنفسجي / XS', 'बैंगनी / XS'),
'Marineblau / Asian Size S (EU size XS)':('Marineblau / Asian Size S (EU size XS)', 'Navy blue / Asian size S (EU size XS)', 'Bleu marine / Taille asiatique S (taille UE XS)', 'Azul marino / Talla asiática S (talla UE XS)', 'Blu navy / Taglia asiatica S (taglia UE XS)', 'Marineblauw / Aziatische maat S (EU-maat XS)', 'Granatowy / Rozmiar azjatycki S (rozmiar UE XS)', 'Azul-marinho / Tamanho asiático S (tamanho UE XS)', 'أزرق بحري / مقاس آسيوي S (مقاس أوروبي XS)', 'नेवी नीला / एशियाई आकार S (EU आकार XS)'),
'Marineblau / XS':('Marineblau / XS', 'Navy blue / XS', 'Bleu marine / XS', 'Azul marino / XS', 'Blu navy / XS', 'Marineblauw / XS', 'Granatowy / XS', 'Azul-marinho / XS', 'أزرق بحري / XS', 'नेवी नीला / XS'),
'Braun / Asian Size 2XL':('Braun / Asian Size 2XL', 'Brown / Asian size 2XL', 'Marron / Taille asiatique 2XL', 'Marrón / Talla asiática 2XL', 'Marrone / Taglia asiatica 2XL', 'Bruin / Aziatische maat 2XL', 'Brązowy / Rozmiar azjatycki 2XL', 'Castanho / Tamanho asiático 2XL', 'بني / مقاس آسيوي 2XL', 'भूरा / एशियाई आकार 2XL'),
'Braun / Asian Size 3XL':('Braun / Asian Size 3XL', 'Brown / Asian size 3XL', 'Marron / Taille asiatique 3XL', 'Marrón / Talla asiática 3XL', 'Marrone / Taglia asiatica 3XL', 'Bruin / Aziatische maat 3XL', 'Brązowy / Rozmiar azjatycki 3XL', 'Castanho / Tamanho asiático 3XL', 'بني / مقاس آسيوي 3XL', 'भूरा / एशियाई आकार 3XL'),
'Braun / Asian Size L':('Braun / Asian Size L', 'Brown / Asian size L', 'Marron / Taille asiatique L', 'Marrón / Talla asiática L', 'Marrone / Taglia asiatica L', 'Bruin / Aziatische maat L', 'Brązowy / Rozmiar azjatycki L', 'Castanho / Tamanho asiático L', 'بني / مقاس آسيوي L', 'भूरा / एशियाई आकार L'),
'Braun / Asian Size M':('Braun / Asian Size M', 'Brown / Asian size M', 'Marron / Taille asiatique M', 'Marrón / Talla asiática M', 'Marrone / Taglia asiatica M', 'Bruin / Aziatische maat M', 'Brązowy / Rozmiar azjatycki M', 'Castanho / Tamanho asiático M', 'بني / مقاس آسيوي M', 'भूरा / एशियाई आकार M'),
'Braun / Asian Size S':('Braun / Asian Size S', 'Brown / Asian size S', 'Marron / Taille asiatique S', 'Marrón / Talla asiática S', 'Marrone / Taglia asiatica S', 'Bruin / Aziatische maat S', 'Brązowy / Rozmiar azjatycki S', 'Castanho / Tamanho asiático S', 'بني / مقاس آسيوي S', 'भूरा / एशियाई आकार S'),
'Braun / Asian Size XL':('Braun / Asian Size XL', 'Brown / Asian size XL', 'Marron / Taille asiatique XL', 'Marrón / Talla asiática XL', 'Marrone / Taglia asiatica XL', 'Bruin / Aziatische maat XL', 'Brązowy / Rozmiar azjatycki XL', 'Castanho / Tamanho asiático XL', 'بني / مقاس آسيوي XL', 'भूरा / एशियाई आकार XL'),
'Braun / Asian Size XS':('Braun / Asian Size XS', 'Brown / Asian size XS', 'Marron / Taille asiatique XS', 'Marrón / Talla asiática XS', 'Marrone / Taglia asiatica XS', 'Bruin / Aziatische maat XS', 'Brązowy / Rozmiar azjatycki XS', 'Castanho / Tamanho asiático XS', 'بني / مقاس آسيوي XS', 'भूरा / एशियाई आकार XS'),
'Hellbraun / Asian Size 2XL':('Hellbraun / Asian Size 2XL', 'Light brown / Asian size 2XL', 'Brun clair / Taille asiatique 2XL', 'Marrón claro / Talla asiática 2XL', 'Marrone chiaro / Taglia asiatica 2XL', 'Lichtbruin / Aziatische maat 2XL', 'Jasnobrązowy / Rozmiar azjatycki 2XL', 'Castanho claro / Tamanho asiático 2XL', 'بني فاتح / مقاس آسيوي 2XL', 'हल्का भूरा / एशियाई आकार 2XL'),
'Hellbraun / Asian Size 3XL':('Hellbraun / Asian Size 3XL', 'Light brown / Asian size 3XL', 'Brun clair / Taille asiatique 3XL', 'Marrón claro / Talla asiática 3XL', 'Marrone chiaro / Taglia asiatica 3XL', 'Lichtbruin / Aziatische maat 3XL', 'Jasnobrązowy / Rozmiar azjatycki 3XL', 'Castanho claro / Tamanho asiático 3XL', 'بني فاتح / مقاس آسيوي 3XL', 'हल्का भूरा / एशियाई आकार 3XL'),
'Lila / Asian Size 2XL (EU size XL)':('Lila / Asian Size 2XL (EU size XL)', 'Purple / Asian size 2XL (EU size XL)', 'Violet / Taille asiatique 2XL (taille UE XL)', 'Morado / Talla asiática 2XL (talla UE XL)', 'Viola / Taglia asiatica 2XL (taglia UE XL)', 'Paars / Aziatische maat 2XL (EU-maat XL)', 'Fioletowy / Rozmiar azjatycki 2XL (rozmiar UE XL)', 'Roxo / Tamanho asiático 2XL (tamanho UE XL)', 'بنفسجي / مقاس آسيوي 2XL (مقاس أوروبي XL)', 'बैंगनी / एशियाई आकार 2XL (EU आकार XL)'),
'Marineblau / Asian Size 2XL (EU size XL)':('Marineblau / Asian Size 2XL (EU size XL)', 'Navy blue / Asian size 2XL (EU size XL)', 'Bleu marine / Taille asiatique 2XL (taille UE XL)', 'Azul marino / Talla asiática 2XL (talla UE XL)', 'Blu navy / Taglia asiatica 2XL (taglia UE XL)', 'Marineblauw / Aziatische maat 2XL (EU-maat XL)', 'Granatowy / Rozmiar azjatycki 2XL (rozmiar UE XL)', 'Azul-marinho / Tamanho asiático 2XL (tamanho UE XL)', 'أزرق بحري / مقاس آسيوي 2XL (مقاس أوروبي XL)', 'नेवी नीला / एशियाई आकार 2XL (EU आकार XL)'),
'Marineblau / Asian Size L (EU size M)':('Marineblau / Asian Size L (EU size M)', 'Navy blue / Asian size L (EU size M)', 'Bleu marine / Taille asiatique L (taille UE M)', 'Azul marino / Talla asiática L (talla UE M)', 'Blu navy / Taglia asiatica L (taglia UE M)', 'Marineblauw / Aziatische maat L (EU-maat M)', 'Granatowy / Rozmiar azjatycki L (rozmiar UE M)', 'Azul-marinho / Tamanho asiático L (tamanho UE M)', 'أزرق بحري / مقاس آسيوي L (مقاس أوروبي M)', 'नेवी नीला / एशियाई आकार L (EU आकार M)'),
'Marineblau / Asian Size M (EU size S)':('Marineblau / Asian Size M (EU size S)', 'Navy blue / Asian size M (EU size S)', 'Bleu marine / Taille asiatique M (taille UE S)', 'Azul marino / Talla asiática M (talla UE S)', 'Blu navy / Taglia asiatica M (taglia UE S)', 'Marineblauw / Aziatische maat M (EU-maat S)', 'Granatowy / Rozmiar azjatycki M (rozmiar UE S)', 'Azul-marinho / Tamanho asiático M (tamanho UE S)', 'أزرق بحري / مقاس آسيوي M (مقاس أوروبي S)', 'नेवी नीला / एशियाई आकार M (EU आकार S)'),
'Marineblau / Asian Size XL (EU size L)':('Marineblau / Asian Size XL (EU size L)', 'Navy blue / Asian size XL (EU size L)', 'Bleu marine / Taille asiatique XL (taille UE L)', 'Azul marino / Talla asiática XL (talla UE L)', 'Blu navy / Taglia asiatica XL (taglia UE L)', 'Marineblauw / Aziatische maat XL (EU-maat L)', 'Granatowy / Rozmiar azjatycki XL (rozmiar UE L)', 'Azul-marinho / Tamanho asiático XL (tamanho UE L)', 'أزرق بحري / مقاس آسيوي XL (مقاس أوروبي L)', 'नेवी नीला / एशियाई आकार XL (EU आकार L)'),
'Rosa / Asian Size 2XL':('Rosa / Asian Size 2XL', 'Pink / Asian size 2XL', 'Rose / Taille asiatique 2XL', 'Rosa / Talla asiática 2XL', 'Rosa / Taglia asiatica 2XL', 'Roze / Aziatische maat 2XL', 'Różowy / Rozmiar azjatycki 2XL', 'Rosa / Tamanho asiático 2XL', 'وردي / مقاس آسيوي 2XL', 'गुलाबी / एशियाई आकार 2XL'),
'Rosa / Asian Size 3XL':('Rosa / Asian Size 3XL', 'Pink / Asian size 3XL', 'Rose / Taille asiatique 3XL', 'Rosa / Talla asiática 3XL', 'Rosa / Taglia asiatica 3XL', 'Roze / Aziatische maat 3XL', 'Różowy / Rozmiar azjatycki 3XL', 'Rosa / Tamanho asiático 3XL', 'وردي / مقاس آسيوي 3XL', 'गुलाबी / एशियाई आकार 3XL'),
'Rosa / Asian Size L':('Rosa / Asian Size L', 'Pink / Asian size L', 'Rose / Taille asiatique L', 'Rosa / Talla asiática L', 'Rosa / Taglia asiatica L', 'Roze / Aziatische maat L', 'Różowy / Rozmiar azjatycki L', 'Rosa / Tamanho asiático L', 'وردي / مقاس آسيوي L', 'गुलाबी / एशियाई आकार L'),
'Rosa / Asian Size M':('Rosa / Asian Size M', 'Pink / Asian size M', 'Rose / Taille asiatique M', 'Rosa / Talla asiática M', 'Rosa / Taglia asiatica M', 'Roze / Aziatische maat M', 'Różowy / Rozmiar azjatycki M', 'Rosa / Tamanho asiático M', 'وردي / مقاس آسيوي M', 'गुलाबी / एशियाई आकार M'),
'Rosa / Asian Size S':('Rosa / Asian Size S', 'Pink / Asian size S', 'Rose / Taille asiatique S', 'Rosa / Talla asiática S', 'Rosa / Taglia asiatica S', 'Roze / Aziatische maat S', 'Różowy / Rozmiar azjatycki S', 'Rosa / Tamanho asiático S', 'وردي / مقاس آسيوي S', 'गुलाबी / एशियाई आकार S'),
'Rosa / Asian Size XL':('Rosa / Asian Size XL', 'Pink / Asian size XL', 'Rose / Taille asiatique XL', 'Rosa / Talla asiática XL', 'Rosa / Taglia asiatica XL', 'Roze / Aziatische maat XL', 'Różowy / Rozmiar azjatycki XL', 'Rosa / Tamanho asiático XL', 'وردي / مقاس آسيوي XL', 'गुलाबी / एशियाई आकार XL'),
'Rosa / Asian Size XS':('Rosa / Asian Size XS', 'Pink / Asian size XS', 'Rose / Taille asiatique XS', 'Rosa / Talla asiática XS', 'Rosa / Taglia asiatica XS', 'Roze / Aziatische maat XS', 'Różowy / Rozmiar azjatycki XS', 'Rosa / Tamanho asiático XS', 'وردي / مقاس آسيوي XS', 'गुलाबी / एशियाई आकार XS'),
'Weiß / Asian Size 2XL':('Weiß / Asian Size 2XL', 'White / Asian size 2XL', 'Blanc / Taille asiatique 2XL', 'Blanco / Talla asiática 2XL', 'Bianco / Taglia asiatica 2XL', 'Wit / Aziatische maat 2XL', 'Biały / Rozmiar azjatycki 2XL', 'Branco / Tamanho asiático 2XL', 'أبيض / مقاس آسيوي 2XL', 'सफेद / एशियाई आकार 2XL'),
'Weiß / Asian Size 3XL':('Weiß / Asian Size 3XL', 'White / Asian size 3XL', 'Blanc / Taille asiatique 3XL', 'Blanco / Talla asiática 3XL', 'Bianco / Taglia asiatica 3XL', 'Wit / Aziatische maat 3XL', 'Biały / Rozmiar azjatycki 3XL', 'Branco / Tamanho asiático 3XL', 'أبيض / مقاس آسيوي 3XL', 'सफेद / एशियाई आकार 3XL'),
'Weiß / Asian Size XL':('Weiß / Asian Size XL', 'White / Asian size XL', 'Blanc / Taille asiatique XL', 'Blanco / Talla asiática XL', 'Bianco / Taglia asiatica XL', 'Wit / Aziatische maat XL', 'Biały / Rozmiar azjatycki XL', 'Branco / Tamanho asiático XL', 'أبيض / مقاس آسيوي XL', 'सफेद / एशियाई आकार XL'),
'Weiß / Asian Size XS':('Weiß / Asian Size XS', 'White / Asian size XS', 'Blanc / Taille asiatique XS', 'Blanco / Talla asiática XS', 'Bianco / Taglia asiatica XS', 'Wit / Aziatische maat XS', 'Biały / Rozmiar azjatycki XS', 'Branco / Tamanho asiático XS', 'أبيض / مقاس آسيوي XS', 'सफेद / एशियाई आकार XS'),
'Blau / Asian Size L (EU size M)':('Blau / Asian Size L (EU size M)', 'Blue / Asian size L (EU size M)', 'Bleu / Taille asiatique L (taille UE M)', 'Azul / Talla asiática L (talla UE M)', 'Blu / Taglia asiatica L (taglia UE M)', 'Blauw / Aziatische maat L (EU-maat M)', 'Niebieski / Rozmiar azjatycki L (rozmiar UE M)', 'Azul / Tamanho asiático L (tamanho UE M)', 'أزرق / مقاس آسيوي L (مقاس أوروبي M)', 'नीला / एशियाई आकार L (EU आकार M)'),
'Blau / Asian Size XS (EU size XXS)':('Blau / Asian Size XS (EU size XXS)', 'Blue / Asian size XS (EU size XXS)', 'Bleu / Taille asiatique XS (taille UE XXS)', 'Azul / Talla asiática XS (talla UE XXS)', 'Blu / Taglia asiatica XS (taglia UE XXS)', 'Blauw / Aziatische maat XS (EU-maat XXS)', 'Niebieski / Rozmiar azjatycki XS (rozmiar UE XXS)', 'Azul / Tamanho asiático XS (tamanho UE XXS)', 'أزرق / مقاس آسيوي XS (مقاس أوروبي XXS)', 'नीला / एशियाई आकार XS (EU आकार XXS)'),
'Gelb / XL':('Gelb / XL', 'Yellow / XL', 'Jaune / XL', 'Amarillo / XL', 'Giallo / XL', 'Geel / XL', 'Żółty / XL', 'Amarelo / XL', 'أصفر / XL', 'पीला / XL'),
'Orange / 2XL':('Orange / 2XL', 'Orange / 2XL', 'Orange / 2XL', 'Naranja / 2XL', 'Arancione / 2XL', 'Oranje / 2XL', 'Pomarańczowy / 2XL', 'Laranja / 2XL', 'برتقالي / 2XL', 'नारंगी / 2XL'),
'Orange / 4XL':('Orange / 4XL', 'Orange / 4XL', 'Orange / 4XL', 'Naranja / 4XL', 'Arancione / 4XL', 'Oranje / 4XL', 'Pomarańczowy / 4XL', 'Laranja / 4XL', 'برتقالي / 4XL', 'नारंगी / 4XL'),
'Orange / L':('Orange / L', 'Orange / L', 'Orange / L', 'Naranja / L', 'Arancione / L', 'Oranje / L', 'Pomarańczowy / L', 'Laranja / L', 'برتقالي / L', 'नारंगी / L'),
'Orange / M':('Orange / M', 'Orange / M', 'Orange / M', 'Naranja / M', 'Arancione / M', 'Oranje / M', 'Pomarańczowy / M', 'Laranja / M', 'برتقالي / M', 'नारंगी / M'),
'Schwarz / L（44-47）':('Schwarz / L（44-47）', 'Black / L (44-47)', 'Noir / L (44-47)', 'Negro / L (44-47)', 'Nero / L (44-47)', 'Zwart / L (44-47)', 'Czarny / L (44-47)', 'Preto / L (44-47)', 'أسود / L (44-47)', 'काला / L (44-47)'),
'Schwarz / M（41-44）':('Schwarz / M（41-44）', 'Black / M (41-44)', 'Noir / M (41-44)', 'Negro / M (41-44)', 'Nero / M (41-44)', 'Zwart / M (41-44)', 'Czarny / M (41-44)', 'Preto / M (41-44)', 'أسود / M (41-44)', 'काला / M (41-44)'),
'Schwarz / S（37-41）':('Schwarz / S（37-41）', 'Black / S (37-41)', 'Noir / S (37-41)', 'Negro / S (37-41)', 'Nero / S (37-41)', 'Zwart / S (37-41)', 'Czarny / S (37-41)', 'Preto / S (37-41)', 'أسود / S (37-41)', 'काला / S (37-41)'),
'Weiß / L（44-47）':('Weiß / L（44-47）', 'White / L (44-47)', 'Blanc / L (44-47)', 'Blanco / L (44-47)', 'Bianco / L (44-47)', 'Wit / L (44-47)', 'Biały / L (44-47)', 'Branco / L (44-47)', 'أبيض / L (44-47)', 'सफेद / L (44-47)'),
'Weiß / M（41-44）':('Weiß / M（41-44）', 'White / M (41-44)', 'Blanc / M (41-44)', 'Blanco / M (41-44)', 'Bianco / M (41-44)', 'Wit / M (41-44)', 'Biały / M (41-44)', 'Branco / M (41-44)', 'أبيض / M (41-44)', 'सफेद / M (41-44)'),
'Weiß / S（37-41）':('Weiß / S（37-41）', 'White / S (37-41)', 'Blanc / S (37-41)', 'Blanco / S (37-41)', 'Bianco / S (37-41)', 'Wit / S (37-41)', 'Biały / S (37-41)', 'Branco / S (37-41)', 'أبيض / S (37-41)', 'सफेद / S (37-41)'),
'Armeegrün / EU S / Asien M':('Armeegrün / EU S / Asien M', 'Army green / EU S / Asia M', 'Vert armée / UE S / Asie M', 'Verde militar / UE S / Asia M', 'Verde militare / UE S / Asia M', 'Legergroen / EU S / Azië M', 'Zieleń wojskowa / UE S / Azja M', 'Verde militar / UE S / Ásia M', 'أخضر عسكري / أوروبا S / آسيا M', 'आर्मी ग्रीन / EU S / एशिया M'),
'Khaki / EU L / Asien XL':('Khaki / EU L / Asien XL', 'Khaki / EU L / Asia XL', 'Kaki / UE L / Asie XL', 'Caqui / UE L / Asia XL', 'Kaki / UE L / Asia XL', 'Kaki / EU L / Azië XL', 'Khaki / UE L / Azja XL', 'Caqui / UE L / Ásia XL', 'كاكي / أوروبا L / آسيا XL', 'खाकी / EU L / एशिया XL'),
'Khaki / EU M / Asien L':('Khaki / EU M / Asien L', 'Khaki / EU M / Asia L', 'Kaki / UE M / Asie L', 'Caqui / UE M / Asia L', 'Kaki / UE M / Asia L', 'Kaki / EU M / Azië L', 'Khaki / UE M / Azja L', 'Caqui / UE M / Ásia L', 'كاكي / أوروبا M / آسيا L', 'खाकी / EU M / एशिया L'),
'Khaki / EU S / Asien M':('Khaki / EU S / Asien M', 'Khaki / EU S / Asia M', 'Kaki / UE S / Asie M', 'Caqui / UE S / Asia M', 'Kaki / UE S / Asia M', 'Kaki / EU S / Azië M', 'Khaki / UE S / Azja M', 'Caqui / UE S / Ásia M', 'كاكي / أوروبا S / آسيا M', 'खाकी / EU S / एशिया M'),
'Khaki / EU XL / Asien 2XL':('Khaki / EU XL / Asien 2XL', 'Khaki / EU XL / Asia 2XL', 'Kaki / UE XL / Asie 2XL', 'Caqui / UE XL / Asia 2XL', 'Kaki / UE XL / Asia 2XL', 'Kaki / EU XL / Azië 2XL', 'Khaki / UE XL / Azja 2XL', 'Caqui / UE XL / Ásia 2XL', 'كاكي / أوروبا XL / آسيا 2XL', 'खाकी / EU XL / एशिया 2XL'),
'Orange / EU L / Asien XL':('Orange / EU L / Asien XL', 'Orange / EU L / Asia XL', 'Orange / UE L / Asie XL', 'Naranja / UE L / Asia XL', 'Arancione / UE L / Asia XL', 'Oranje / EU L / Azië XL', 'Pomarańczowy / UE L / Azja XL', 'Laranja / UE L / Ásia XL', 'برتقالي / أوروبا L / آسيا XL', 'नारंगी / EU L / एशिया XL'),
'Orange / EU S / Asien M':('Orange / EU S / Asien M', 'Orange / EU S / Asia M', 'Orange / UE S / Asie M', 'Naranja / UE S / Asia M', 'Arancione / UE S / Asia M', 'Oranje / EU S / Azië M', 'Pomarańczowy / UE S / Azja M', 'Laranja / UE S / Ásia M', 'برتقالي / أوروبا S / آسيا M', 'नारंगी / EU S / एशिया M'),
'Schwarz / EU XS / Asien S':('Schwarz / EU XS / Asien S', 'Black / EU XS / Asia S', 'Noir / UE XS / Asie S', 'Negro / UE XS / Asia S', 'Nero / UE XS / Asia S', 'Zwart / EU XS / Azië S', 'Czarny / UE XS / Azja S', 'Preto / UE XS / Ásia S', 'أسود / أوروبا XS / آسيا S', 'काला / EU XS / एशिया S'),
'Asian Size M (EU size S)':('Asian Size M (EU size S)', 'Asian size M (EU S)', 'Taille Asie M (UE S)', 'Talla Asia M (UE S)', 'Taglia Asia M (UE S)', 'Aziatische maat M (EU S)', 'Rozmiar azjatycki M (UE S)', 'Tamanho asiático M (UE S)', 'مقاس آسيا M (أوروبا S)', 'एशियाई साइज़ M (EU S)'),
'Asian Size S (EU size XS)':('Asian Size S (EU size XS)', 'Asian size S (EU XS)', 'Taille Asie S (UE XS)', 'Talla Asia S (UE XS)', 'Taglia Asia S (UE XS)', 'Aziatische maat S (EU XS)', 'Rozmiar azjatycki S (UE XS)', 'Tamanho asiático S (UE XS)', 'مقاس آسيا S (أوروبا XS)', 'एशियाई साइज़ S (EU XS)'),
'Grün / EU L / Asien XL':('Grün / EU L / Asien XL', 'Green / EU L / Asia XL', 'Vert / UE L / Asie XL', 'Verde / UE L / Asia XL', 'Verde / UE L / Asia XL', 'Groen / EU L / Azië XL', 'Zielony / UE L / Azja XL', 'Verde / UE L / Ásia XL', 'أخضر / أوروبا L / آسيا XL', 'हरा / EU L / एशिया XL'),
'Grün / EU M / Asien L':('Grün / EU M / Asien L', 'Green / EU M / Asia L', 'Vert / UE M / Asie L', 'Verde / UE M / Asia L', 'Verde / UE M / Asia L', 'Groen / EU M / Azië L', 'Zielony / UE M / Azja L', 'Verde / UE M / Ásia L', 'أخضر / أوروبا M / آسيا L', 'हरा / EU M / एशिया L'),
'Grün / EU S / Asien M':('Grün / EU S / Asien M', 'Green / EU S / Asia M', 'Vert / UE S / Asie M', 'Verde / UE S / Asia M', 'Verde / UE S / Asia M', 'Groen / EU S / Azië M', 'Zielony / UE S / Azja M', 'Verde / UE S / Ásia M', 'أخضر / أوروبا S / آسيا M', 'हरा / EU S / एशिया M'),
'Grün / EU XL / Asien 2XL':('Grün / EU XL / Asien 2XL', 'Green / EU XL / Asia 2XL', 'Vert / UE XL / Asie 2XL', 'Verde / UE XL / Asia 2XL', 'Verde / UE XL / Asia 2XL', 'Groen / EU XL / Azië 2XL', 'Zielony / UE XL / Azja 2XL', 'Verde / UE XL / Ásia 2XL', 'أخضر / أوروبا XL / آسيا 2XL', 'हरा / EU XL / एशिया 2XL'),
'Grün / EU XS / Asien S':('Grün / EU XS / Asien S', 'Green / EU XS / Asia S', 'Vert / UE XS / Asie S', 'Verde / UE XS / Asia S', 'Verde / UE XS / Asia S', 'Groen / EU XS / Azië S', 'Zielony / UE XS / Azja S', 'Verde / UE XS / Ásia S', 'أخضر / أوروبا XS / آسيا S', 'हरा / EU XS / एशिया S'),
'Schwarz / EU L / Asien XL':('Schwarz / EU L / Asien XL', 'Black / EU L / Asia XL', 'Noir / UE L / Asie XL', 'Negro / UE L / Asia XL', 'Nero / UE L / Asia XL', 'Zwart / EU L / Azië XL', 'Czarny / UE L / Azja XL', 'Preto / UE L / Ásia XL', 'أسود / أوروبا L / آسيا XL', 'काला / EU L / एशिया XL'),
'Schwarz / EU S / Asien M':('Schwarz / EU S / Asien M', 'Black / EU S / Asia M', 'Noir / UE S / Asie M', 'Negro / UE S / Asia M', 'Nero / UE S / Asia M', 'Zwart / EU S / Azië M', 'Czarny / UE S / Azja M', 'Preto / UE S / Ásia M', 'أسود / أوروبا S / آسيا M', 'काला / EU S / एशिया M'),
'Schwarz / EU XL / Asien 2XL':('Schwarz / EU XL / Asien 2XL', 'Black / EU XL / Asia 2XL', 'Noir / UE XL / Asie 2XL', 'Negro / UE XL / Asia 2XL', 'Nero / UE XL / Asia 2XL', 'Zwart / EU XL / Azië 2XL', 'Czarny / UE XL / Azja 2XL', 'Preto / UE XL / Ásia 2XL', 'أسود / أوروبا XL / آسيا 2XL', 'काला / EU XL / एशिया 2XL'),
'Weiß / EU M / Asien L':('Weiß / EU M / Asien L', 'White / EU M / Asia L', 'Blanc / UE M / Asie L', 'Blanco / UE M / Asia L', 'Bianco / UE M / Asia L', 'Wit / EU M / Azië L', 'Biały / UE M / Azja L', 'Branco / UE M / Ásia L', 'أبيض / أوروبا M / آسيا L', 'सफेद / EU M / एशिया L'),
'Weiß / EU S / Asien M':('Weiß / EU S / Asien M', 'White / EU S / Asia M', 'Blanc / UE S / Asie M', 'Blanco / UE S / Asia M', 'Bianco / UE S / Asia M', 'Wit / EU S / Azië M', 'Biały / UE S / Azja M', 'Branco / UE S / Ásia M', 'أبيض / أوروبا S / آسيا M', 'सफेद / EU S / एशिया M'),
'Weiß / EU XL / Asien 2XL':('Weiß / EU XL / Asien 2XL', 'White / EU XL / Asia 2XL', 'Blanc / UE XL / Asie 2XL', 'Blanco / UE XL / Asia 2XL', 'Bianco / UE XL / Asia 2XL', 'Wit / EU XL / Azië 2XL', 'Biały / UE XL / Azja 2XL', 'Branco / UE XL / Ásia 2XL', 'أبيض / أوروبا XL / آسيا 2XL', 'सफेद / EU XL / एशिया 2XL'),
'Armeegrün / Asian Size 4XL (EU size 3XL)':('Armeegrün / Asian Size 4XL (EU size 3XL)', 'Army green / Asian size 4XL (EU 3XL)', 'Vert armée / Taille Asie 4XL (UE 3XL)', 'Verde militar / Talla Asia 4XL (UE 3XL)', 'Verde militare / Taglia Asia 4XL (UE 3XL)', 'Legergroen / Aziatische maat 4XL (EU 3XL)', 'Zieleń wojskowa / Rozmiar azjatycki 4XL (UE 3XL)', 'Verde militar / Tamanho asiático 4XL (UE 3XL)', 'أخضر عسكري / مقاس آسيا 4XL (أوروبا 3XL)', 'आर्मी ग्रीन / एशियाई साइज़ 4XL (EU 3XL)'),
'Armeegrün / Asian Size S (EU size XS)':('Armeegrün / Asian Size S (EU size XS)', 'Army green / Asian size S (EU XS)', 'Vert armée / Taille Asie S (UE XS)', 'Verde militar / Talla Asia S (UE XS)', 'Verde militare / Taglia Asia S (UE XS)', 'Legergroen / Aziatische maat S (EU XS)', 'Zieleń wojskowa / Rozmiar azjatycki S (UE XS)', 'Verde militar / Tamanho asiático S (UE XS)', 'أخضر عسكري / مقاس آسيا S (أوروبا XS)', 'आर्मी ग्रीन / एशियाई साइज़ S (EU XS)'),
'Marineblau / Asian Size 3XL (EU size 2XL)':('Marineblau / Asian Size 3XL (EU size 2XL)', 'Navy blue / Asian size 3XL (EU 2XL)', 'Bleu marine / Taille Asie 3XL (UE 2XL)', 'Azul marino / Talla Asia 3XL (UE 2XL)', 'Blu navy / Taglia Asia 3XL (UE 2XL)', 'Marineblauw / Aziatische maat 3XL (EU 2XL)', 'Granatowy / Rozmiar azjatycki 3XL (UE 2XL)', 'Azul-marinho / Tamanho asiático 3XL (UE 2XL)', 'أزرق كحلي / مقاس آسيا 3XL (أوروبا 2XL)', 'नेवी ब्लू / एशियाई साइज़ 3XL (EU 2XL)'),
'Marineblau / Asian Size 4XL (EU size 3XL)':('Marineblau / Asian Size 4XL (EU size 3XL)', 'Navy blue / Asian size 4XL (EU 3XL)', 'Bleu marine / Taille Asie 4XL (UE 3XL)', 'Azul marino / Talla Asia 4XL (UE 3XL)', 'Blu navy / Taglia Asia 4XL (UE 3XL)', 'Marineblauw / Aziatische maat 4XL (EU 3XL)', 'Granatowy / Rozmiar azjatycki 4XL (UE 3XL)', 'Azul-marinho / Tamanho asiático 4XL (UE 3XL)', 'أزرق كحلي / مقاس آسيا 4XL (أوروبا 3XL)', 'नेवी ब्लू / एशियाई साइज़ 4XL (EU 3XL)'),
'Armeegrün / Asian Size 2XL (EU size XL)':('Armeegrün / Asian Size 2XL (EU size XL)', 'Army green / Asian size 2XL (EU size XL)', 'Vert armée / Taille asiatique 2XL (taille UE XL)', 'Verde militar / Talla asiática 2XL (talla UE XL)', 'Verde militare / Taglia asiatica 2XL (taglia UE XL)', 'Legergroen / Aziatische maat 2XL (EU-maat XL)', 'Zieleń wojskowa / Rozmiar azjatycki 2XL (rozmiar UE XL)', 'Verde militar / Tamanho asiático 2XL (tamanho UE XL)', 'أخضر عسكري / مقاس آسيوي 2XL (مقاس أوروبي XL)', 'आर्मी ग्रीन / एशियाई आकार 2XL (EU आकार XL)'),
'Armeegrün / Asian Size 3XL (EU size 2XL)':('Armeegrün / Asian Size 3XL (EU size 2XL)', 'Army green / Asian size 3XL (EU 2XL)', 'Vert armée / Taille Asie 3XL (UE 2XL)', 'Verde militar / Talla Asia 3XL (UE 2XL)', 'Verde militare / Taglia Asia 3XL (UE 2XL)', 'Legergroen / Aziatische maat 3XL (EU 2XL)', 'Zieleń wojskowa / Rozmiar azjatycki 3XL (UE 2XL)', 'Verde militar / Tamanho asiático 3XL (UE 2XL)', 'أخضر عسكري / مقاس آسيا 3XL (أوروبا 2XL)', 'आर्मी ग्रीन / एशियाई साइज़ 3XL (EU 2XL)'),
'Rotbraun / S':('Rotbraun / S', 'Reddish brown / S', 'Brun rouge / S', 'Marrón rojizo / S', 'Marrone rossiccio / S', 'Roodbruin / S', 'Czerwonobrązowy / S', 'Castanho avermelhado / S', 'بني محمر / S', 'लाल-भूरा / S'),
'Braun / Asian Size 2XL (EU size XL)':('Braun / Asian Size 2XL (EU size XL)', 'Brown / Asian size 2XL (EU size XL)', 'Marron / Taille asiatique 2XL (taille UE XL)', 'Marrón / Talla asiática 2XL (talla UE XL)', 'Marrone / Taglia asiatica 2XL (taglia UE XL)', 'Bruin / Aziatische maat 2XL (EU-maat XL)', 'Brązowy / Rozmiar azjatycki 2XL (rozmiar UE XL)', 'Castanho / Tamanho asiático 2XL (tamanho UE XL)', 'بني / مقاس آسيوي 2XL (مقاس أوروبي XL)', 'भूरा / एशियाई आकार 2XL (EU आकार XL)'),
'Braun / Asian Size 3XL (EU size 2XL)':('Braun / Asian Size 3XL (EU size 2XL)', 'Brown / Asian size 3XL (EU 2XL)', 'Marron / Taille Asie 3XL (UE 2XL)', 'Marrón / Talla Asia 3XL (UE 2XL)', 'Marrone / Taglia Asia 3XL (UE 2XL)', 'Bruin / Aziatische maat 3XL (EU 2XL)', 'Brązowy / Rozmiar azjatycki 3XL (UE 2XL)', 'Castanho / Tamanho asiático 3XL (UE 2XL)', 'بني / مقاس آسيا 3XL (أوروبا 2XL)', 'भूरा / एशियाई साइज़ 3XL (EU 2XL)'),
'Braun / Asian Size 4XL (EU size 3XL)':('Braun / Asian Size 4XL (EU size 3XL)', 'Brown / Asian size 4XL (EU 3XL)', 'Marron / Taille Asie 4XL (UE 3XL)', 'Marrón / Talla Asia 4XL (UE 3XL)', 'Marrone / Taglia Asia 4XL (UE 3XL)', 'Bruin / Aziatische maat 4XL (EU 3XL)', 'Brązowy / Rozmiar azjatycki 4XL (UE 3XL)', 'Castanho / Tamanho asiático 4XL (UE 3XL)', 'بني / مقاس آسيا 4XL (أوروبا 3XL)', 'भूरा / एशियाई साइज़ 4XL (EU 3XL)'),
'Braun / Asian Size L (EU size M)':('Braun / Asian Size L (EU size M)', 'Brown / Asian size L (EU M)', 'Marron / Taille Asie L (UE M)', 'Marrón / Talla Asia L (UE M)', 'Marrone / Taglia Asia L (UE M)', 'Bruin / Aziatische maat L (EU M)', 'Brązowy / Rozmiar azjatycki L (UE M)', 'Castanho / Tamanho asiático L (UE M)', 'بني / مقاس آسيا L (أوروبا M)', 'भूरा / एशियाई साइज़ L (EU M)'),
'Braun / Asian Size M (EU size S)':('Braun / Asian Size M (EU size S)', 'Brown / Asian size M (EU S)', 'Marron / Taille Asie M (UE S)', 'Marrón / Talla Asia M (UE S)', 'Marrone / Taglia Asia M (UE S)', 'Bruin / Aziatische maat M (EU S)', 'Brązowy / Rozmiar azjatycki M (UE S)', 'Castanho / Tamanho asiático M (UE S)', 'بني / مقاس آسيا M (أوروبا S)', 'भूरा / एशियाई साइज़ M (EU S)'),
'Braun / Asian Size S (EU size XS)':('Braun / Asian Size S (EU size XS)', 'Brown / Asian size S (EU XS)', 'Marron / Taille Asie S (UE XS)', 'Marrón / Talla Asia S (UE XS)', 'Marrone / Taglia Asia S (UE XS)', 'Bruin / Aziatische maat S (EU XS)', 'Brązowy / Rozmiar azjatycki S (UE XS)', 'Castanho / Tamanho asiático S (UE XS)', 'بني / مقاس آسيا S (أوروبا XS)', 'भूरा / एशियाई साइज़ S (EU XS)'),
'Braun / Asian Size XL (EU size L)':('Braun / Asian Size XL (EU size L)', 'Brown / Asian size XL (EU size L)', 'Marron / Taille asiatique XL (taille UE L)', 'Marrón / Talla asiática XL (talla UE L)', 'Marrone / Taglia asiatica XL (taglia UE L)', 'Bruin / Aziatische maat XL (EU-maat L)', 'Brązowy / Rozmiar azjatycki XL (rozmiar UE L)', 'Castanho / Tamanho asiático XL (tamanho UE L)', 'بني / مقاس آسيوي XL (مقاس أوروبي L)', 'भूरा / एशियाई आकार XL (EU आकार L)'),
'Grün / Asian Size 3XL (EU size 2XL)':('Grün / Asian Size 3XL (EU size 2XL)', 'Green / Asian size 3XL (EU 2XL)', 'Vert / Taille Asie 3XL (UE 2XL)', 'Verde / Talla Asia 3XL (UE 2XL)', 'Verde / Taglia Asia 3XL (UE 2XL)', 'Groen / Aziatische maat 3XL (EU 2XL)', 'Zielony / Rozmiar azjatycki 3XL (UE 2XL)', 'Verde / Tamanho asiático 3XL (UE 2XL)', 'أخضر / مقاس آسيا 3XL (أوروبا 2XL)', 'हरा / एशियाई साइज़ 3XL (EU 2XL)'),
'Grün / Asian Size 4XL (EU size 3XL)':('Grün / Asian Size 4XL (EU size 3XL)', 'Green / Asian size 4XL (EU 3XL)', 'Vert / Taille Asie 4XL (UE 3XL)', 'Verde / Talla Asia 4XL (UE 3XL)', 'Verde / Taglia Asia 4XL (UE 3XL)', 'Groen / Aziatische maat 4XL (EU 3XL)', 'Zielony / Rozmiar azjatycki 4XL (UE 3XL)', 'Verde / Tamanho asiático 4XL (UE 3XL)', 'أخضر / مقاس آسيا 4XL (أوروبا 3XL)', 'हरा / एशियाई साइज़ 4XL (EU 3XL)'),
'Grün / Asian Size S (EU size XS)':('Grün / Asian Size S (EU size XS)', 'Green / Asian size S (EU XS)', 'Vert / Taille Asie S (UE XS)', 'Verde / Talla Asia S (UE XS)', 'Verde / Taglia Asia S (UE XS)', 'Groen / Aziatische maat S (EU XS)', 'Zielony / Rozmiar azjatycki S (UE XS)', 'Verde / Tamanho asiático S (UE XS)', 'أخضر / مقاس آسيا S (أوروبا XS)', 'हरा / एशियाई साइज़ S (EU XS)'),
'Orange / Asian Size 2XL (EU size XL)':('Orange / Asian Size 2XL (EU size XL)', 'Orange / Asian size 2XL (EU size XL)', 'Orange / Taille asiatique 2XL (taille UE XL)', 'Naranja / Talla asiática 2XL (talla UE XL)', 'Arancione / Taglia asiatica 2XL (taglia UE XL)', 'Oranje / Aziatische maat 2XL (EU-maat XL)', 'Pomarańczowy / Rozmiar azjatycki 2XL (rozmiar UE XL)', 'Laranja / Tamanho asiático 2XL (tamanho UE XL)', 'برتقالي / مقاس آسيوي 2XL (مقاس أوروبي XL)', 'नारंगी / एशियाई आकार 2XL (EU आकार XL)'),
'Orange / Asian Size 3XL (EU size 2XL)':('Orange / Asian Size 3XL (EU size 2XL)', 'Orange / Asian size 3XL (EU 2XL)', 'Orange / Taille Asie 3XL (UE 2XL)', 'Naranja / Talla Asia 3XL (UE 2XL)', 'Arancione / Taglia Asia 3XL (UE 2XL)', 'Oranje / Aziatische maat 3XL (EU 2XL)', 'Pomarańczowy / Rozmiar azjatycki 3XL (UE 2XL)', 'Laranja / Tamanho asiático 3XL (UE 2XL)', 'برتقالي / مقاس آسيا 3XL (أوروبا 2XL)', 'नारंगी / एशियाई साइज़ 3XL (EU 2XL)'),
'Orange / Asian Size L (EU size M)':('Orange / Asian Size L (EU size M)', 'Orange / Asian size L (EU M)', 'Orange / Taille Asie L (UE M)', 'Naranja / Talla Asia L (UE M)', 'Arancione / Taglia Asia L (UE M)', 'Oranje / Aziatische maat L (EU M)', 'Pomarańczowy / Rozmiar azjatycki L (UE M)', 'Laranja / Tamanho asiático L (UE M)', 'برتقالي / مقاس آسيا L (أوروبا M)', 'नारंगी / एशियाई साइज़ L (EU M)'),
'Orange / Asian Size M (EU size S)':('Orange / Asian Size M (EU size S)', 'Orange / Asian size M (EU S)', 'Orange / Taille Asie M (UE S)', 'Naranja / Talla Asia M (UE S)', 'Arancione / Taglia Asia M (UE S)', 'Oranje / Aziatische maat M (EU S)', 'Pomarańczowy / Rozmiar azjatycki M (UE S)', 'Laranja / Tamanho asiático M (UE S)', 'برتقالي / مقاس آسيا M (أوروبا S)', 'नारंगी / एशियाई साइज़ M (EU S)'),
'Orange / Asian Size S (EU size XS)':('Orange / Asian Size S (EU size XS)', 'Orange / Asian size S (EU XS)', 'Orange / Taille Asie S (UE XS)', 'Naranja / Talla Asia S (UE XS)', 'Arancione / Taglia Asia S (UE XS)', 'Oranje / Aziatische maat S (EU XS)', 'Pomarańczowy / Rozmiar azjatycki S (UE XS)', 'Laranja / Tamanho asiático S (UE XS)', 'برتقالي / مقاس آسيا S (أوروبا XS)', 'नारंगी / एशियाई साइज़ S (EU XS)'),
'Orange / Asian Size XL (EU size L)':('Orange / Asian Size XL (EU size L)', 'Orange / Asian size XL (EU size L)', 'Orange / Taille asiatique XL (taille UE L)', 'Naranja / Talla asiática XL (talla UE L)', 'Arancione / Taglia asiatica XL (taglia UE L)', 'Oranje / Aziatische maat XL (EU-maat L)', 'Pomarańczowy / Rozmiar azjatycki XL (rozmiar UE L)', 'Laranja / Tamanho asiático XL (tamanho UE L)', 'برتقالي / مقاس آسيوي XL (مقاس أوروبي L)', 'नारंगी / एशियाई आकार XL (EU आकार L)'),
'Schwarz / Asian Size 3XL (EU size 2XL)':('Schwarz / Asian Size 3XL (EU size 2XL)', 'Black / Asian size 3XL (EU 2XL)', 'Noir / Taille Asie 3XL (UE 2XL)', 'Negro / Talla Asia 3XL (UE 2XL)', 'Nero / Taglia Asia 3XL (UE 2XL)', 'Zwart / Aziatische maat 3XL (EU 2XL)', 'Czarny / Rozmiar azjatycki 3XL (UE 2XL)', 'Preto / Tamanho asiático 3XL (UE 2XL)', 'أسود / مقاس آسيا 3XL (أوروبا 2XL)', 'काला / एशियाई साइज़ 3XL (EU 2XL)'),
'Schwarz / Asian Size 4XL (EU size 3XL)':('Schwarz / Asian Size 4XL (EU size 3XL)', 'Black / Asian size 4XL (EU 3XL)', 'Noir / Taille Asie 4XL (UE 3XL)', 'Negro / Talla Asia 4XL (UE 3XL)', 'Nero / Taglia Asia 4XL (UE 3XL)', 'Zwart / Aziatische maat 4XL (EU 3XL)', 'Czarny / Rozmiar azjatycki 4XL (UE 3XL)', 'Preto / Tamanho asiático 4XL (UE 3XL)', 'أسود / مقاس آسيا 4XL (أوروبا 3XL)', 'काला / एशियाई साइज़ 4XL (EU 3XL)'),
'Schwarz / Asian Size S (EU size XS)':('Schwarz / Asian Size S (EU size XS)', 'Black / Asian size S (EU XS)', 'Noir / Taille Asie S (UE XS)', 'Negro / Talla Asia S (UE XS)', 'Nero / Taglia Asia S (UE XS)', 'Zwart / Aziatische maat S (EU XS)', 'Czarny / Rozmiar azjatycki S (UE XS)', 'Preto / Tamanho asiático S (UE XS)', 'أسود / مقاس آسيا S (أوروبا XS)', 'काला / एशियाई साइज़ S (EU XS)'),
'Braun / 2XL':('Braun / 2XL', 'Brown / 2XL', 'Marron / 2XL', 'Marrón / 2XL', 'Marrone / 2XL', 'Bruin / 2XL', 'Brązowy / 2XL', 'Castanho / 2XL', 'بني / 2XL', 'भूरा / 2XL'),
'Braun / 3XL':('Braun / 3XL', 'Brown / 3XL', 'Marron / 3XL', 'Marrón / 3XL', 'Marrone / 3XL', 'Bruin / 3XL', 'Brązowy / 3XL', 'Castanho / 3XL', 'بني / 3XL', 'भूरा / 3XL'),
'Erdgrau / 3XL':('Erdgrau / 3XL', 'Earth grey / 3XL', 'Gris terre / 3XL', 'Gris tierra / 3XL', 'Grigio terra / 3XL', 'Aardgrijs / 3XL', 'Ziemisty szary / 3XL', 'Cinzento terra / 3XL', 'رمادي ترابي / 3XL', 'अर्थ ग्रे / 3XL'),
'Erdgrau / M':('Erdgrau / M', 'Earth grey / M', 'Gris terre / M', 'Gris tierra / M', 'Grigio terra / M', 'Aardgrijs / M', 'Ziemisty szary / M', 'Cinzento terra / M', 'رمادي ترابي / M', 'अर्थ ग्रे / M'),
'Erdgrau / S':('Erdgrau / S', 'Earth grey / S', 'Gris terre / S', 'Gris tierra / S', 'Grigio terra / S', 'Aardgrijs / S', 'Ziemisty szary / S', 'Cinzento terra / S', 'رمادي ترابي / S', 'अर्थ ग्रे / S'),
'Blau / EU 3XL /Asien 4XL':('Blau / EU 3XL /Asien 4XL', 'Blue / EU 3XL / Asia 4XL', 'Bleu / UE 3XL / Asie 4XL', 'Azul / UE 3XL / Asia 4XL', 'Blu / UE 3XL / Asia 4XL', 'Blauw / EU 3XL / Azië 4XL', 'Niebieski / UE 3XL / Azja 4XL', 'Azul / UE 3XL / Ásia 4XL', 'أزرق / أوروبا 3XL / آسيا 4XL', 'नीला / EU 3XL / एशिया 4XL'),
'Blau / EU L /Asien XL':('Blau / EU L /Asien XL', 'Blue / EU L / Asia XL', 'Bleu / UE L / Asie XL', 'Azul / UE L / Asia XL', 'Blu / UE L / Asia XL', 'Blauw / EU L / Azië XL', 'Niebieski / UE L / Azja XL', 'Azul / UE L / Ásia XL', 'أزرق / أوروبا L / آسيا XL', 'नीला / EU L / एशिया XL'),
'Blau / EU M /Asien L':('Blau / EU M /Asien L', 'Blue / EU M / Asia L', 'Bleu / UE M / Asie L', 'Azul / UE M / Asia L', 'Blu / UE M / Asia L', 'Blauw / EU M / Azië L', 'Niebieski / UE M / Azja L', 'Azul / UE M / Ásia L', 'أزرق / أوروبا M / آسيا L', 'नीला / EU M / एशिया L'),
'Blau / EU S /Asien M':('Blau / EU S /Asien M', 'Blue / EU S / Asia M', 'Bleu / UE S / Asie M', 'Azul / UE S / Asia M', 'Blu / UE S / Asia M', 'Blauw / EU S / Azië M', 'Niebieski / UE S / Azja M', 'Azul / UE S / Ásia M', 'أزرق / أوروبا S / آسيا M', 'नीला / EU S / एशिया M'),
'Blau / EU XL /Asien 2XL':('Blau / EU XL /Asien 2XL', 'Blue / EU XL / Asia 2XL', 'Bleu / UE XL / Asie 2XL', 'Azul / UE XL / Asia 2XL', 'Blu / UE XL / Asia 2XL', 'Blauw / EU XL / Azië 2XL', 'Niebieski / UE XL / Azja 2XL', 'Azul / UE XL / Ásia 2XL', 'أزرق / أوروبا XL / آسيا 2XL', 'नीला / EU XL / एशिया 2XL'),
'Gelb / EU 2XL /Asien 3XL':('Gelb / EU 2XL /Asien 3XL', 'Yellow / EU 2XL / Asia 3XL', 'Jaune / UE 2XL / Asie 3XL', 'Amarillo / UE 2XL / Asia 3XL', 'Giallo / UE 2XL / Asia 3XL', 'Geel / EU 2XL / Azië 3XL', 'Żółty / UE 2XL / Azja 3XL', 'Amarelo / UE 2XL / Ásia 3XL', 'أصفر / أوروبا 2XL / آسيا 3XL', 'पीला / EU 2XL / एशिया 3XL'),
'Gelb / EU 3XL /Asien 4XL':('Gelb / EU 3XL /Asien 4XL', 'Yellow / EU 3XL / Asia 4XL', 'Jaune / UE 3XL / Asie 4XL', 'Amarillo / UE 3XL / Asia 4XL', 'Giallo / UE 3XL / Asia 4XL', 'Geel / EU 3XL / Azië 4XL', 'Żółty / UE 3XL / Azja 4XL', 'Amarelo / UE 3XL / Ásia 4XL', 'أصفر / أوروبا 3XL / آسيا 4XL', 'पीला / EU 3XL / एशिया 4XL'),
'Gelb / EU L /Asien XL':('Gelb / EU L /Asien XL', 'Yellow / EU L / Asia XL', 'Jaune / UE L / Asie XL', 'Amarillo / UE L / Asia XL', 'Giallo / UE L / Asia XL', 'Geel / EU L / Azië XL', 'Żółty / UE L / Azja XL', 'Amarelo / UE L / Ásia XL', 'أصفر / أوروبا L / آسيا XL', 'पीला / EU L / एशिया XL'),
'Gelb / EU M /Asien L':('Gelb / EU M /Asien L', 'Yellow / EU M / Asia L', 'Jaune / UE M / Asie L', 'Amarillo / UE M / Asia L', 'Giallo / UE M / Asia L', 'Geel / EU M / Azië L', 'Żółty / UE M / Azja L', 'Amarelo / UE M / Ásia L', 'أصفر / أوروبا M / آسيا L', 'पीला / EU M / एशिया L'),
'Gelb / EU S /Asien M':('Gelb / EU S /Asien M', 'Yellow / EU S / Asia M', 'Jaune / UE S / Asie M', 'Amarillo / UE S / Asia M', 'Giallo / UE S / Asia M', 'Geel / EU S / Azië M', 'Żółty / UE S / Azja M', 'Amarelo / UE S / Ásia M', 'أصفر / أوروبا S / آسيا M', 'पीला / EU S / एशिया M'),
'Gelb / EU XL /Asien 2XL':('Gelb / EU XL /Asien 2XL', 'Yellow / EU XL / Asia 2XL', 'Jaune / UE XL / Asie 2XL', 'Amarillo / UE XL / Asia 2XL', 'Giallo / UE XL / Asia 2XL', 'Geel / EU XL / Azië 2XL', 'Żółty / UE XL / Azja 2XL', 'Amarelo / UE XL / Ásia 2XL', 'أصفر / أوروبا XL / آسيا 2XL', 'पीला / EU XL / एशिया 2XL'),
'0.6L':('0.6L', '0.6L', '0.6L', '0.6L', '0.6L', '0.6L', '0.6L', '0.6L', '0.6L', '0.6L'),
'0.9L':('0.9L', '0.9L', '0.9L', '0.9L', '0.9L', '0.9L', '0.9L', '0.9L', '0.9L', '0.9L'),
'Armeegrün':('Armeegrün', 'Army green', 'Vert armée', 'Verde militar', 'Verde militare', 'Legergroen', 'Zieleń wojskowa', 'Verde militar', 'أخضر عسكري', 'आर्मी ग्रीन'),
'Leinengrau':('Leinengrau', 'Linen grey', 'Gris lin', 'Gris lino', 'Grigio lino', 'Linnen grijs', 'Lniany szary', 'Cinzento linho', 'رمادي كتاني', 'लिनन ग्रे'),
'Violett / L':('Violett / L', 'Violet / L', 'Violet / L', 'Violeta / L', 'Viola / L', 'Violet / L', 'Fioletowy / L', 'Violeta / L', 'بنفسجي / L', 'बैंगनी / L'),
'Violett / M':('Violett / M', 'Violet / M', 'Violet / M', 'Violeta / M', 'Viola / M', 'Violet / M', 'Fioletowy / M', 'Violeta / M', 'بنفسجي / M', 'बैंगनी / M'),
'Violett / S':('Violett / S', 'Violet / S', 'Violet / S', 'Violeta / S', 'Viola / S', 'Violet / S', 'Fioletowy / S', 'Violeta / S', 'بنفسجي / S', 'बैंगनी / S'),
'Schwarz / XS':('Schwarz / XS', 'Black / XS', 'Noir / XS', 'Negro / XS', 'Nero / XS', 'Zwart / XS', 'Czarny / XS', 'Preto / XS', 'أسود / XS', 'काला / XS'),
'Asian Size 3XL (EU size 2XL)':('Asian Size 3XL (EU size 2XL)', 'Asian size 3XL (EU 2XL)', 'Taille Asie 3XL (UE 2XL)', 'Talla Asia 3XL (UE 2XL)', 'Taglia Asia 3XL (UE 2XL)', 'Aziatische maat 3XL (EU 2XL)', 'Rozmiar azjatycki 3XL (UE 2XL)', 'Tamanho asiático 3XL (UE 2XL)', 'مقاس آسيا 3XL (أوروبا 2XL)', 'एशियाई साइज़ 3XL (EU 2XL)'),
'Asian Size 4XL (EU size 3XL)':('Asian Size 4XL (EU size 3XL)', 'Asian size 4XL (EU 3XL)', 'Taille Asie 4XL (UE 3XL)', 'Talla Asia 4XL (UE 3XL)', 'Taglia Asia 4XL (UE 3XL)', 'Aziatische maat 4XL (EU 3XL)', 'Rozmiar azjatycki 4XL (UE 3XL)', 'Tamanho asiático 4XL (UE 3XL)', 'مقاس آسيا 4XL (أوروبا 3XL)', 'एशियाई साइज़ 4XL (EU 3XL)'),
'Grün / Asian Size M (EU size S)':('Grün / Asian Size M (EU size S)', 'Green / Asian size M (EU S)', 'Vert / Taille Asie M (UE S)', 'Verde / Talla Asia M (UE S)', 'Verde / Taglia Asia M (UE S)', 'Groen / Aziatische maat M (EU S)', 'Zielony / Rozmiar azjatycki M (UE S)', 'Verde / Tamanho asiático M (UE S)', 'أخضر / مقاس آسيا M (أوروبا S)', 'हरा / एशियाई साइज़ M (EU S)'),
'Grün / Asian Size XS (EU size XXS)':('Grün / Asian Size XS (EU size XXS)', 'Green / Asian size XS (EU size XXS)', 'Vert / Taille asiatique XS (taille UE XXS)', 'Verde / Talla asiática XS (talla UE XXS)', 'Verde / Taglia asiatica XS (taglia UE XXS)', 'Groen / Aziatische maat XS (EU-maat XXS)', 'Zielony / Rozmiar azjatycki XS (rozmiar UE XXS)', 'Verde / Tamanho asiático XS (tamanho UE XXS)', 'أخضر / مقاس آسيوي XS (مقاس أوروبي XXS)', 'हरा / एशियाई आकार XS (EU आकार XXS)'),
'Orange / Asian Size XS (EU size XXS)':('Orange / Asian Size XS (EU size XXS)', 'Orange / Asian size XS (EU size XXS)', 'Orange / Taille asiatique XS (taille UE XXS)', 'Naranja / Talla asiática XS (talla UE XXS)', 'Arancione / Taglia asiatica XS (taglia UE XXS)', 'Oranje / Aziatische maat XS (EU-maat XXS)', 'Pomarańczowy / Rozmiar azjatycki XS (rozmiar UE XXS)', 'Laranja / Tamanho asiático XS (tamanho UE XXS)', 'برتقالي / مقاس آسيوي XS (مقاس أوروبي XXS)', 'नारंगी / एशियाई आकार XS (EU आकार XXS)'),
'Schwarz / Asian Size 2XL (EU size XL)':('Schwarz / Asian Size 2XL (EU size XL)', 'Black / Asian size 2XL (EU size XL)', 'Noir / Taille asiatique 2XL (taille UE XL)', 'Negro / Talla asiática 2XL (talla UE XL)', 'Nero / Taglia asiatica 2XL (taglia UE XL)', 'Zwart / Aziatische maat 2XL (EU-maat XL)', 'Czarny / Rozmiar azjatycki 2XL (rozmiar UE XL)', 'Preto / Tamanho asiático 2XL (tamanho UE XL)', 'أسود / مقاس آسيوي 2XL (مقاس أوروبي XL)', 'काला / एशियाई आकार 2XL (EU आकार XL)'),
'Schwarz / Asian Size XL (EU size L)':('Schwarz / Asian Size XL (EU size L)', 'Black / Asian size XL (EU size L)', 'Noir / Taille asiatique XL (taille UE L)', 'Negro / Talla asiática XL (talla UE L)', 'Nero / Taglia asiatica XL (taglia UE L)', 'Zwart / Aziatische maat XL (EU-maat L)', 'Czarny / Rozmiar azjatycki XL (rozmiar UE L)', 'Preto / Tamanho asiático XL (tamanho UE L)', 'أسود / مقاس آسيوي XL (مقاس أوروبي L)', 'काला / एशियाई आकार XL (EU आकार L)'),
'Schwarz / Asian Size XS (EU size XXS)':('Schwarz / Asian Size XS (EU size XXS)', 'Black / Asian size XS (EU size XXS)', 'Noir / Taille asiatique XS (taille UE XXS)', 'Negro / Talla asiática XS (talla UE XXS)', 'Nero / Taglia asiatica XS (taglia UE XXS)', 'Zwart / Aziatische maat XS (EU-maat XXS)', 'Czarny / Rozmiar azjatycki XS (rozmiar UE XXS)', 'Preto / Tamanho asiático XS (tamanho UE XXS)', 'أسود / مقاس آسيوي XS (مقاس أوروبي XXS)', 'काला / एशियाई आकार XS (EU आकार XXS)'),
'Weiß / Asian Size M (EU size S)':('Weiß / Asian Size M (EU size S)', 'White / Asian size M (EU S)', 'Blanc / Taille Asie M (UE S)', 'Blanco / Talla Asia M (UE S)', 'Bianco / Taglia Asia M (UE S)', 'Wit / Aziatische maat M (EU S)', 'Biały / Rozmiar azjatycki M (UE S)', 'Branco / Tamanho asiático M (UE S)', 'أبيض / مقاس آسيا M (أوروبا S)', 'सफेद / एशियाई साइज़ M (EU S)'),
'Weiß / Asian Size S (EU size XS)':('Weiß / Asian Size S (EU size XS)', 'White / Asian size S (EU XS)', 'Blanc / Taille Asie S (UE XS)', 'Blanco / Talla Asia S (UE XS)', 'Bianco / Taglia Asia S (UE XS)', 'Wit / Aziatische maat S (EU XS)', 'Biały / Rozmiar azjatycki S (UE XS)', 'Branco / Tamanho asiático S (UE XS)', 'أبيض / مقاس آسيا S (أوروبا XS)', 'सफेद / एशियाई साइज़ S (EU XS)'),
'Weiß / Asian Size XS (EU size XXS)':('Weiß / Asian Size XS (EU size XXS)', 'White / Asian size XS (EU size XXS)', 'Blanc / Taille asiatique XS (taille UE XXS)', 'Blanco / Talla asiática XS (talla UE XXS)', 'Bianco / Taglia asiatica XS (taglia UE XXS)', 'Wit / Aziatische maat XS (EU-maat XXS)', 'Biały / Rozmiar azjatycki XS (rozmiar UE XXS)', 'Branco / Tamanho asiático XS (tamanho UE XXS)', 'أبيض / مقاس آسيوي XS (مقاس أوروبي XXS)', 'सफेद / एशियाई आकार XS (EU आकार XXS)'),
'Gelb / 1 Paar':('Gelb / 1 Paar', 'Yellow / 1 pair', 'Jaune / 1 paire', 'Amarillo / 1 par', 'Giallo / 1 paio', 'Geel / 1 paar', 'Żółty / 1 para', 'Amarelo / 1 par', 'أصفر / زوج واحد', 'पीला / 1 जोड़ी'),
'Schwarz / 1 Paar':('Schwarz / 1 Paar', 'Black / 1 pair', 'Noir / 1 paire', 'Negro / 1 par', 'Nero / 1 paio', 'Zwart / 1 paar', 'Czarny / 1 para', 'Preto / 1 par', 'أسود / زوج واحد', 'काला / 1 जोड़ी'),
'1 Paar / Blau Lila':('1 Paar / Blau Lila', '1 pair / Blue / Purple', '1 paire / Bleu / Violet', '1 par / Azul / Morado', '1 paio / Blu / Viola', '1 paar / Blauw / Paars', '1 para / Niebieski / Fioletowy', '1 par / Azul / Roxo', 'زوج واحد / أزرق / بنفسجي', '1 जोड़ी / नीला / बैंगनी'),
'1 Paar / Rot Gelb':('1 Paar / Rot Gelb', '1 pair / Red / Yellow', '1 paire / Rouge / Jaune', '1 par / Rojo / Amarillo', '1 paio / Rosso / Giallo', '1 paar / Rood / Geel', '1 para / Czerwony / Żółty', '1 par / Vermelho / Amarelo', 'زوج واحد / أحمر / أصفر', '1 जोड़ी / लाल / पीला'),
'1 Paar / Schwarz':('1 Paar / Schwarz', '1 pair / Black', '1 paire / Noir', '1 par / Negro', '1 paio / Nero', '1 paar / Zwart', '1 para / Czarny', '1 par / Preto', 'زوج واحد / أسود', '1 जोड़ी / काला'),
'1 Paar / Schwarz Blau':('1 Paar / Schwarz Blau', '1 pair / Black / Blue', '1 paire / Noir / Bleu', '1 par / Negro / Azul', '1 paio / Nero / Blu', '1 paar / Zwart / Blauw', '1 para / Czarny / Niebieski', '1 par / Preto / Azul', 'زوج واحد / أسود / أزرق', '1 जोड़ी / काला / नीला'),
'1 Paar / Schwarz Rot':('1 Paar / Schwarz Rot', '1 pair / Black / Red', '1 paire / Noir / Rouge', '1 par / Negro / Rojo', '1 paio / Nero / Rosso', '1 paar / Zwart / Rood', '1 para / Czarny / Czerwony', '1 par / Preto / Vermelho', 'زوج واحد / أسود / أحمر', '1 जोड़ी / काला / लाल'),
'1 Stück / Blau Lila':('1 Stück / Blau Lila', '1 piece / Blue / Purple', '1 pièce / Bleu / Violet', '1 unidad / Azul / Morado', '1 pezzo / Blu / Viola', '1 stuk / Blauw / Paars', '1 sztuka / Niebieski / Fioletowy', '1 unidade / Azul / Roxo', 'قطعة واحدة / أزرق / بنفسجي', '1 पीस / नीला / बैंगनी'),
'1 Stück / Rot Gelb':('1 Stück / Rot Gelb', '1 piece / Red / Yellow', '1 pièce / Rouge / Jaune', '1 unidad / Rojo / Amarillo', '1 pezzo / Rosso / Giallo', '1 stuk / Rood / Geel', '1 sztuka / Czerwony / Żółty', '1 unidade / Vermelho / Amarelo', 'قطعة واحدة / أحمر / أصفر', '1 पीस / लाल / पीला'),
'1 Stück / Schwarz':('1 Stück / Schwarz', '1 piece / Black', '1 pièce / Noir', '1 unidad / Negro', '1 pezzo / Nero', '1 stuk / Zwart', '1 sztuka / Czarny', '1 unidade / Preto', 'قطعة واحدة / أسود', '1 पीस / काला'),
'1 Stück / Schwarz Blau':('1 Stück / Schwarz Blau', '1 piece / Black / Blue', '1 pièce / Noir / Bleu', '1 unidad / Negro / Azul', '1 pezzo / Nero / Blu', '1 stuk / Zwart / Blauw', '1 sztuka / Czarny / Niebieski', '1 unidade / Preto / Azul', 'قطعة واحدة / أسود / أزرق', '1 पीस / काला / नीला'),
'1 Stück / Schwarz Rot':('1 Stück / Schwarz Rot', '1 piece / Black / Red', '1 pièce / Noir / Rouge', '1 unidad / Negro / Rojo', '1 pezzo / Nero / Rosso', '1 stuk / Zwart / Rood', '1 sztuka / Czarny / Czerwony', '1 unidade / Preto / Vermelho', 'قطعة واحدة / أسود / أحمر', '1 पीस / काला / लाल'),
'1 Paar':('1 Paar', '1 pair', '1 paire', '1 par', '1 paio', '1 paar', '1 para', '1 par', 'زوج واحد', '1 जोड़ी'),
'1 Stück':('1 Stück', '1 piece', '1 pièce', '1 unidad', '1 pezzo', '1 stuk', '1 sztuka', '1 unidade', 'قطعة واحدة', '1 पीस'),
'Ti':('Ti', 'Ti', 'Ti', 'Ti', 'Ti', 'Ti', 'Ti', 'Ti', 'Ti', 'Ti'),
'Rosa / XL':('Rosa / XL', 'Pink / XL', 'Rose / XL', 'Rosa / XL', 'Rosa / XL', 'Roze / XL', 'Różowy / XL', 'Rosa / XL', 'وردي / XL', 'गुलाबी / XL'),
'Schwarz Grau':('Schwarz Grau', 'Black / Grey', 'Noir / Gris', 'Negro / Gris', 'Nero / Grigio', 'Zwart / Grijs', 'Czarny / Szary', 'Preto / Cinzento', 'أسود / رمادي', 'काला / धूसर'),
'Schwarz Orange':('Schwarz Orange', 'Black / Orange', 'Noir / Orange', 'Negro / Naranja', 'Nero / Arancione', 'Zwart / Oranje', 'Czarny / Pomarańczowy', 'Preto / Laranja', 'أسود / برتقالي', 'काला / नारंगी'),
'ein Ton-Schwarz':('ein Ton-Schwarz', 'One tone-Black', 'Un ton-Noir', 'Un tono-Negro', 'Un tono-Nero', 'Eén toon-Zwart', 'Jeden ton-Czarny', 'Um tom-Preto', 'نغمة واحدة-أسود', 'एक टोन-काला'),
'zwei Töne-Golden':('zwei Töne-Golden', 'Two tones-Gold', 'Deux tons-Or', 'Dos tonos-Dorado', 'Due toni-Oro', 'Twee tonen-Goud', 'Dwa tony-Złoty', 'Dois tons-Dourado', 'نغمتان-ذهبي', 'दो टोन-सुनहरा'),
'zwei Töne-Silber':('zwei Töne-Silber', 'Two tones-Silver', 'Deux tons-Argent', 'Dos tonos-Plata', 'Due toni-Argento', 'Twee tonen-Zilver', 'Dwa tony-Srebrny', 'Dois tons-Prateado', 'نغمتان-فضي', 'दो टोन-सिल्वर'),
'12*100 MM':('12*100 MM', '12*100 MM', '12*100 MM', '12*100 MM', '12*100 MM', '12*100 MM', '12*100 MM', '12*100 MM', '12*100 MM', '12*100 MM'),
'15*100 MM':('15*100 MM', '15*100 MM', '15*100 MM', '15*100 MM', '15*100 MM', '15*100 MM', '15*100 MM', '15*100 MM', '15*100 MM', '15*100 MM'),
'15*110 MM':('15*110 MM', '15*110 MM', '15*110 MM', '15*110 MM', '15*110 MM', '15*110 MM', '15*110 MM', '15*110 MM', '15*110 MM', '15*110 MM'),
'20*110 MM':('20*110 MM', '20*110 MM', '20*110 MM', '20*110 MM', '20*110 MM', '20*110 MM', '20*110 MM', '20*110 MM', '20*110 MM', '20*110 MM'),
'9*100 MM':('9*100 MM', '9*100 MM', '9*100 MM', '9*100 MM', '9*100 MM', '9*100 MM', '9*100 MM', '9*100 MM', '9*100 MM', '9*100 MM'),
'EU L / Asien XL':('EU L / Asien XL', 'EU L / Asia XL', 'UE L / Asie XL', 'UE L / Asia XL', 'UE L / Asia XL', 'EU L / Azië XL', 'UE L / Azja XL', 'UE L / Ásia XL', 'أوروبا L / آسيا XL', 'EU L / एशिया XL'),
'EU M / Asien L':('EU M / Asien L', 'EU M / Asia L', 'UE M / Asie L', 'UE M / Asia L', 'UE M / Asia L', 'EU M / Azië L', 'UE M / Azja L', 'UE M / Ásia L', 'أوروبا M / آسيا L', 'EU M / एशिया L'),
'EU S / Asien M':('EU S / Asien M', 'EU S / Asia M', 'UE S / Asie M', 'UE S / Asia M', 'UE S / Asia M', 'EU S / Azië M', 'UE S / Azja M', 'UE S / Ásia M', 'أوروبا S / آسيا M', 'EU S / एशिया M'),
'EU XL / Asien 2XL':('EU XL / Asien 2XL', 'EU XL / Asia 2XL', 'UE XL / Asie 2XL', 'UE XL / Asia 2XL', 'UE XL / Asia 2XL', 'EU XL / Azië 2XL', 'UE XL / Azja 2XL', 'UE XL / Ásia 2XL', 'أوروبا XL / آسيا 2XL', 'EU XL / एशिया 2XL'),
'EU XS / Asien S':('EU XS / Asien S', 'EU XS / Asia S', 'UE XS / Asie S', 'UE XS / Asia S', 'UE XS / Asia S', 'EU XS / Azië S', 'UE XS / Azja S', 'UE XS / Ásia S', 'أوروبا XS / آسيا S', 'EU XS / एशिया S'),
'EU size 2XL (Asian Size 3XL)':('EU size 2XL (Asian Size 3XL)', 'EU size 2XL (Asian size 3XL)', 'Taille UE 2XL (taille asiatique 3XL)', 'Talla UE 2XL (talla asiática 3XL)', 'Taglia UE 2XL (taglia asiatica 3XL)', 'EU-maat 2XL (Aziatische maat 3XL)', 'Rozmiar UE 2XL (rozmiar azjatycki 3XL)', 'Tamanho UE 2XL (tamanho asiático 3XL)', 'مقاس أوروبي 2XL (مقاس آسيوي 3XL)', 'EU आकार 2XL (एशियाई आकार 3XL)'),
'EU size XL (Asian Size 2XL)':('EU size XL (Asian Size 2XL)', 'EU size XL (Asian size 2XL)', 'Taille UE XL (taille asiatique 2XL)', 'Talla UE XL (talla asiática 2XL)', 'Taglia UE XL (taglia asiatica 2XL)', 'EU-maat XL (Aziatische maat 2XL)', 'Rozmiar UE XL (rozmiar azjatycki 2XL)', 'Tamanho UE XL (tamanho asiático 2XL)', 'مقاس أوروبي XL (مقاس آسيوي 2XL)', 'EU आकार XL (एशियाई आकार 2XL)'),
'Rot / Bügelschloss':('Rot / Bügelschloss', 'Red / U-lock', 'Rouge / Antivol U', 'Rojo / Candado U', 'Rosso / Lucchetto U', 'Rood / Beugelslot', 'Czerwony / Zapięcie U', 'Vermelho / Cadeado U', 'أحمر / قفل U', 'लाल / U-लॉक'),
'Rot / Bügelschloss+1.2 M Stahlkabel':('Rot / Bügelschloss+1.2 M Stahlkabel', 'Red / U-lock + 1.2 m steel cable', 'Rouge / Antivol U + câble acier 1,2 m', 'Rojo / Candado U + cable de acero 1,2 m', 'Rosso / Lucchetto U + cavo in acciaio 1,2 m', 'Rood / Beugelslot + staalkabel 1,2 m', 'Czerwony / Zapięcie U + linka stalowa 1,2 m', 'Vermelho / Cadeado U + cabo de aço 1,2 m', 'أحمر / قفل U + كابل فولاذي 1.2 m', 'लाल / U-लॉक + 1.2 m स्टील केबल'),
'Schwarz / Bügelschloss':('Schwarz / Bügelschloss', 'Black / U-lock', 'Noir / Antivol U', 'Negro / Candado U', 'Nero / Lucchetto U', 'Zwart / Beugelslot', 'Czarny / Zapięcie U', 'Preto / Cadeado U', 'أسود / قفل U', 'काला / U-लॉक'),
'Schwarz / Bügelschloss+1.2 M Stahlkabel':('Schwarz / Bügelschloss+1.2 M Stahlkabel', 'Black / U-lock + 1.2 m steel cable', 'Noir / Antivol U + câble acier 1,2 m', 'Negro / Candado U + cable de acero 1,2 m', 'Nero / Lucchetto U + cavo in acciaio 1,2 m', 'Zwart / Beugelslot + staalkabel 1,2 m', 'Czarny / Zapięcie U + linka stalowa 1,2 m', 'Preto / Cadeado U + cabo de aço 1,2 m', 'أسود / قفل U + كابل فولاذي 1.2 m', 'काला / U-लॉक + 1.2 m स्टील केबल'),
'Blau-Schwarz / 1 Stück':('Blau-Schwarz / 1 Stück', 'Blue-Black / 1 piece', 'Bleu-Noir / 1 pièce', 'Azul-Negro / 1 unidad', 'Blu-Nero / 1 pezzo', 'Blauw-Zwart / 1 stuk', 'Niebieski-Czarny / 1 sztuka', 'Azul-Preto / 1 unidade', 'أزرق-أسود / قطعة واحدة', 'नीला-काला / 1 पीस'),
'Grün-Weiß / 1 Paar':('Grün-Weiß / 1 Paar', 'Green-White / 1 pair', 'Vert-Blanc / 1 paire', 'Verde-Blanco / 1 par', 'Verde-Bianco / 1 paio', 'Groen-Wit / 1 paar', 'Zielony-Biały / 1 para', 'Verde-Branco / 1 par', 'أخضر-أبيض / زوج واحد', 'हरा-सफेद / 1 जोड़ी'),
'Grün-Weiß / 1 Stück':('Grün-Weiß / 1 Stück', 'Green-White / 1 piece', 'Vert-Blanc / 1 pièce', 'Verde-Blanco / 1 unidad', 'Verde-Bianco / 1 pezzo', 'Groen-Wit / 1 stuk', 'Zielony-Biały / 1 sztuka', 'Verde-Branco / 1 unidade', 'أخضر-أبيض / قطعة واحدة', 'हरा-सफेद / 1 पीस'),
'Silber-Schwarz - Stil2 / 1 Paar':('Silber-Schwarz - Stil2 / 1 Paar', 'Silver-Black - Style 2 / 1 pair', 'Argent-Noir - Style 2 / 1 paire', 'Plata-Negro - Estilo 2 / 1 par', 'Argento-Nero - Stile 2 / 1 paio', 'Zilver-Zwart - Stijl 2 / 1 paar', 'Srebrny-Czarny - Styl 2 / 1 para', 'Prateado-Preto - Estilo 2 / 1 par', 'فضي-أسود - النمط 2 / زوج واحد', 'सिल्वर-काला - स्टाइल 2 / 1 जोड़ी'),
'Silber-Schwarz - Stil2 / 1 Stück':('Silber-Schwarz - Stil2 / 1 Stück', 'Silver-Black - Style 2 / 1 piece', 'Argent-Noir - Style 2 / 1 pièce', 'Plata-Negro - Estilo 2 / 1 unidad', 'Argento-Nero - Stile 2 / 1 pezzo', 'Zilver-Zwart - Stijl 2 / 1 stuk', 'Srebrny-Czarny - Styl 2 / 1 sztuka', 'Prateado-Preto - Estilo 2 / 1 unidade', 'فضي-أسود - النمط 2 / قطعة واحدة', 'सिल्वर-काला - स्टाइल 2 / 1 पीस'),
'Silber-Schwarz / 1 Paar':('Silber-Schwarz / 1 Paar', 'Silver-Black / 1 pair', 'Argent-Noir / 1 paire', 'Plata-Negro / 1 par', 'Argento-Nero / 1 paio', 'Zilver-Zwart / 1 paar', 'Srebrny-Czarny / 1 para', 'Prateado-Preto / 1 par', 'فضي-أسود / زوج واحد', 'सिल्वर-काला / 1 जोड़ी'),
'Silber-Schwarz / 1 Stück':('Silber-Schwarz / 1 Stück', 'Silver-Black / 1 piece', 'Argent-Noir / 1 pièce', 'Plata-Negro / 1 unidad', 'Argento-Nero / 1 pezzo', 'Zilver-Zwart / 1 stuk', 'Srebrny-Czarny / 1 sztuka', 'Prateado-Preto / 1 unidade', 'فضي-أسود / قطعة واحدة', 'सिल्वर-काला / 1 पीस'),
}
CARD_LABEL_MATCHES={
"ROCKBROS Notizblock Haftnotizen: Kreativ und praktisch für deinen Alltag":("stationery",""),
"ROCKBROS kurzsichtige Fassungen - 0089JS-Modell":("cycling-optical","0089JS"),
"ROCKBROS kurzsichtige Fassungen - SP65JJ-Modell":("cycling-optical","SP65JJ"),
"Qunature Skisocken Kinder Thermosocken 1 Paar Winter - Schwarz / 33-36":("ski-socks","Schwarz"),
"Qunature Skisocken Kinder Thermosocken 1 Paar Winter - Weiß / 33-36":("ski-socks","Weiß"),
"Helmpolster Silikon Helm Innenfutter - Orange":("helmet-liner","Orange"),
"Helmpolster Silikon Helm Innenfutter - Blau":("helmet-liner","Blau"),
"ROCKBROS Halbe Sturmhaube für Ski Radfahren Herren Damen Atmungsaktiv - Grau":("half-mask",""),
"Fahrradgriffe MTB Lenkergriffe Fahrrad Griffe mit Barends aus Silikon Komfort - Blau":("mtb-grips",""),
"ROCKBROS Classic Brass Fahrradklingel Mini Fahrradglocken 1-2 Ringtone - ein Ton-Silber":("brass-bell",""),
'Aero Fahrradcomputer Halterung mit Schnellverschluss Leichtbau Lenkerverlängerungshalterung - Rosa':('batch-aero-computer', 'Rosa'),
'Aerodynamische und Windabweisende Sportbrille - Blau-Grau':('batch-aero-glasses', 'Blau-Grau'),
'Aerodynamische und Windabweisende Sportbrille - Blau-Weiß':('batch-aero-glasses', 'Blau-Weiß'),
'Aerodynamische und Windabweisende Sportbrille - Gold':('batch-aero-glasses', 'Gold'),
'Aerodynamische und Windabweisende Sportbrille - Grau-Selbsttönend':('batch-aero-glasses', 'Grau-Selbsttönend'),
'Aerodynamische und Windabweisende Sportbrille - Hell Transparent-Selbsttönend':('batch-aero-glasses', 'Hell Transparent-Selbsttönend'),
'Aerodynamische und Windabweisende Sportbrille - Rot-Selbsttönend':('batch-aero-glasses', 'Rot-Selbsttönend'),
'Aerodynamische und Windabweisende Sportbrille - Violett':('batch-aero-glasses', 'Violett'),
'Anti-Beschlag Sonnenbrille Selbsttönend UV400 Schutz - Gelb-Weiß':('batch-anti-fog', 'Gelb-Weiß'),
'Anti-Beschlag Sonnenbrille Selbsttönend UV400 Schutz - Schwarz':('batch-anti-fog', 'Schwarz'),
'Anti-Beschlag Sonnenbrille Selbsttönend UV400 Schutz - Weiß':('batch-anti-fog', 'Weiß'),
'Anti-Beschlag Sonnenbrille Selbsttönend – SHOWDOW Serie - Schwarz (Antibeschlag-Glas)':('batch-showdow', 'Schwarz (Antibeschlag-Glas)'),
'Anti-Beschlag Sonnenbrille Selbsttönend – SHOWDOW Serie - Weiß (Antibeschlag-Glas)':('batch-showdow', 'Weiß (Antibeschlag-Glas)'),
'Austauschbares Visier für ROCKBROS TT-16 Fahrradhelm':('batch-visor', ''),
'Beinlinge Knieschutz Winter 1 Paar Knieschoner Fleece Winddicht - mit Polsterung':('batch-knee', 'mit Polsterung'),
'Beinlinge Knieschutz Winter 1 Paar Knieschoner Fleece Winddicht - ohne Polsterung':('batch-knee', 'ohne Polsterung'),
'Beintasche Motorrad Hüfttasche Oberschenkeltasche Wasserdicht':('batch-thighbag', ''),
'Bequemer Fahrradsattel Weicher Sattel mit Doppel-Federung':('batch-saddle-spring', ''),
'Bikepacking Feedbag Lenkertasche 0,7 L Schwarz-Grün':('batch-feedbag', ''),
'Bollerwagen Faltbar Compact - Goldbraun':('batch-wagon', 'Goldbraun'),
'Bollerwagen Faltbar Compact - Schwarz':('batch-wagon', 'Schwarz'),
'Bügelschloss Fahrradschloss Hohe Sicherheit Schlösser Wasserdicht':('batch-ulock', ''),
'CO2 Fahrradpumpe Minipumpe für Presta & Schrader Ventile - mit Barometer':('batch-co2', 'mit Barometer'),
'CO2 Fahrradpumpe Minipumpe für Presta & Schrader Ventile - ohne Barometer':('batch-co2', 'ohne Barometer'),
'Doppelseitige Mütze für Kinder Weich Elastisch Winddicht 48-54cm - Blau':('batch-kid-hat', 'Blau'),
'Doppelseitige Mütze für Kinder Weich Elastisch Winddicht 48-54cm - Braun':('batch-kid-hat', 'Braun'),
'Doppelseitige Mütze für Kinder Weich Elastisch Winddicht 48-54cm - Gelb':('batch-kid-hat', 'Gelb'),
'Doppelseitige Mütze für Kinder Weich Elastisch Winddicht 48-54cm - Rosa':('batch-kid-hat', 'Rosa'),
'Dynamische Radbrille mit UV400-Sonnenfilter - Grau':('batch-dynamic-glasses', 'Grau'),
'Dynamische Radbrille mit UV400-Sonnenfilter - Schwarz':('batch-dynamic-glasses', 'Schwarz'),
'E-Scooter Schloss mit 59,5 cm Stahlkette, Fahrradschloss für Roller & Fahrrad':('batch-scooter-lock', ''),
'Elastic Interface® Halbfinger Fahrradhandschuhe - Grün / L':('batch-fingerless', 'Grün / L'),
'Elastic Interface® Halbfinger Fahrradhandschuhe - Grün / M':('batch-fingerless', 'Grün / M'),
'Elastic Interface® Halbfinger Fahrradhandschuhe - Grün / S':('batch-fingerless', 'Grün / S'),
'Elastic Interface® Halbfinger Fahrradhandschuhe - Schwarz / M':('batch-fingerless', 'Schwarz / M'),
'Elastic Interface® Halbfinger Fahrradhandschuhe - Schwarz / S':('batch-fingerless', 'Schwarz / S'),
'Elastic Interface® Halbfinger Fahrradhandschuhe - Weiß / S':('batch-fingerless', 'Weiß / S'),
'Ergonomischer Fahrradsattel Weich & Atmungsaktiv':('batch-ergosaddle', ''),
'Fahrrad Aufblasbarer Sattelbezug Gepolstert mit Überzug - Grau / L':('batch-inflated-cover', 'Grau / L'),
'Fahrrad Aufblasbarer Sattelbezug Gepolstert mit Überzug - Grau / S':('batch-inflated-cover', 'Grau / S'),
'Fahrrad Aufblasbarer Sattelbezug Gepolstert mit Überzug - Schwarz / L':('batch-inflated-cover', 'Schwarz / L'),
'Fahrrad Aufblasbarer Sattelbezug Gepolstert mit Überzug - Schwarz / S':('batch-inflated-cover', 'Schwarz / S'),
'Fahrrad Drehmomentschlüssel Set 2-24 Nm, Multifunktionales Reparaturwerkzeug':('batch-torque', ''),
'Fahrrad Fingerabdruck Faltschloss USB-Aufladung':('batch-finger-lock', ''),
'Fahrrad Flaschenhalter Aluminium 27g für Trinkflaschen bis 75mm - Schwarz':('batch-bottle-aluminum', 'Schwarz'),
'Fahrrad Flaschenhalter Aluminium 27g für Trinkflaschen bis 75mm - Weiß':('batch-bottle-aluminum', 'Weiß'),
'Fahrrad Flaschenhalter aus PC+ABS':('batch-bottle-pc', ''),
'Fahrrad Flaschenhalter Nahtlos Einstellbar Halterung':('batch-bottle-adjust', ''),
'Action-Kamera Saugnapfhalterung Auto Saugnapfhalter mit Pumpe und Magic Arm Autohalterung':('batch-action-camera', ''),
'Fahrrad Handyhalterung Magnetische, 4,7–6,9 Zoll Smartphones, Lenkerhalterung 22,2–31,8 mm - Schwarz':('batch-second-magnet-phone', 'Schwarz'),
'Fahrrad Handyhalterung Magnetische, 4,7–6,9 Zoll Smartphones, Lenkerhalterung 22,2–31,8 mm - Schwarz-Orange':('batch-second-magnet-phone', 'Schwarz-Orange'),
'Fahrrad Kappe Sommer Fahrradmütze - Orange-Schwarz':('batch-second-summer-cap', 'Orange-Schwarz'),
'Fahrrad Kappe Sommer Fahrradmütze - Orange-Weiß':('batch-second-summer-cap', 'Orange-Weiß'),
'Fahrrad Kappe Sommer Fahrradmütze - Schwarz-Weiß':('batch-second-summer-cap', 'Schwarz-Weiß'),
'Fahrrad Kappe Sommer Fahrradmütze - Weiß':('batch-second-summer-cap', 'Weiß'),
'Fahrrad Lenkergriffe Doppelverschluss für 22,2mm Lenke - Blau':('batch-second-lock-grips', 'Blau'),
'Fahrrad Lenkergriffe Doppelverschluss für 22,2mm Lenke - Grün':('batch-second-lock-grips', 'Grün'),
'Fahrrad Lenkergriffe Doppelverschluss für 22,2mm Lenke - Orange':('batch-second-lock-grips', 'Orange'),
'Fahrrad Lenkergriffe Doppelverschluss für 22,2mm Lenke - Rot':('batch-second-lock-grips', 'Rot'),
'Fahrrad Lenkertasche 1.2L für Trinkflaschen Ø10 cm - Blau':('batch-second-bottle-bag12', 'Blau'),
'Fahrrad Lenkertasche 1.2L für Trinkflaschen Ø10 cm - Braun':('batch-second-bottle-bag12', 'Braun'),
'Fahrrad Lenkertasche 1.2L für Trinkflaschen Ø10 cm - Grün':('batch-second-bottle-bag12', 'Grün'),
'Fahrrad Lenkertasche 1.2L für Trinkflaschen Ø10 cm - Schwarz':('batch-second-bottle-bag12', 'Schwarz'),
'Fahrrad Lenkertasche 1.2L für Trinkflaschen Ø10 cm - Weiß':('batch-second-bottle-bag12', 'Weiß'),
'Fahrrad Lenkertasche Mini 1L für Trinkflaschen Ø9 cm - Blau':('batch-second-bottle-bag10', 'Blau'),
'Fahrrad Lenkertasche Mini 1L für Trinkflaschen Ø9 cm - Rot':('batch-second-bottle-bag10', 'Rot'),
'Fahrrad Lenkertasche Mini 1L für Trinkflaschen Ø9 cm - Schwarz':('batch-second-bottle-bag10', 'Schwarz'),
'Fahrrad Minipumpe Alu Rahmenpumpe 100PSI Luftpumpe mit Ventile':('batch-second-mini-pump', ''),
'Fahrrad Montageständer Fahrradhalter für 24–29 Zoll':('batch-second-repair-stand', ''),
'Fahrrad Multifunktionswerkzeug 20-in-1 Multitools Faltbare Reparatur Werkzeug Set aus Edelstahl':('batch-second-multitool20', ''),
'Fahrrad Multifunktionswerkzeug 8 in 1 Reparaturset':('batch-second-multitool8', ''),
'Fahrrad Pedale 9/16 für MTB/BMX/Rennrad 4 Sealed Bearings - Blau':('batch-second-pedals', 'Blau'),
'Fahrrad Pedale 9/16 für MTB/BMX/Rennrad 4 Sealed Bearings - Rot':('batch-second-pedals', 'Rot'),
'Fahrrad Pedale 9/16 für MTB/BMX/Rennrad 4 Sealed Bearings - Schwarz':('batch-second-pedals', 'Schwarz'),
'Fahrrad Satteltasche Tragbare Satteltasche 0,8L - Blau':('batch-second-saddle-small', 'Blau'),
'Fahrrad Satteltasche Tragbare Satteltasche 0,8L - Rot':('batch-second-saddle-small', 'Rot'),
'Fahrrad Satteltasche Tragbare Satteltasche 0,8L - Schwarz':('batch-second-saddle-small', 'Schwarz'),
'Fahrrad Satteltaschen Hard Shell Reflektierend 0,4 L mit Halterung - Gelb':('batch-second-hard-shell', 'Gelb'),
'Fahrrad Satteltaschen Hard Shell Reflektierend 0,4 L mit Halterung - Grün':('batch-second-hard-shell', 'Grün'),
'Fahrrad Satteltaschen Hard Shell Reflektierend 0,4 L mit Halterung - Hellgrau':('batch-second-hard-shell', 'Hellgrau'),
'Fahrrad Satteltaschen Hard Shell Reflektierend 0,4 L mit Halterung - Rosa':('batch-second-hard-shell', 'Rosa'),
'Fahrrad Satteltaschen Hard Shell Reflektierend 0,4 L mit Halterung - Schwarz':('batch-second-hard-shell', 'Schwarz'),
'Fahrrad Satteltaschen Hard Shell Reflektierend 0,4 L mit Halterung - Violett':('batch-second-hard-shell', 'Violett'),
'Fahrrad Satteltaschen Hard Shell Reflektierend 0,4 L mit Halterung - Weiße Graffiti':('batch-second-hard-shell', 'Weiße Graffiti'),
'Fahrrad Satteltaschen mit Drehverschluss System, Wasserabweisend und Reißfeste - Schwarz':('batch-second-twist-saddle', 'Schwarz'),
'Fahrrad Satteltaschen mit Drehverschluss System, Wasserabweisend und Reißfeste - Schwarze Karomuster':('batch-second-twist-saddle', 'Schwarze Karomuster'),
'Fahrrad Trinkflasche 670ML Drückbare - Grün':('batch-second-bottle670', 'Grün'),
'Fahrrad Trinkflasche 670ML Drückbare - Lila':('batch-second-bottle670', 'Lila'),
'Fahrrad Trinkflasche 670ML Drückbare - Orange':('batch-second-bottle670', 'Orange'),
'Fahrrad Trinkflasche 670ML Drückbare - Rosa':('batch-second-bottle670', 'Rosa'),
'Fahrrad Trinkflasche 670ML Drückbare - Schwarz':('batch-second-bottle670', 'Schwarz'),
'Fahrrad Werkzeugtasche EVA 0,73L, für Reparaturset & Zubehör':('batch-second-toolbag', ''),
'Fahrrad Zahlenschloss 5-Stelligem Code Kabelschloss':('batch-second-code-lock', ''),
'Fahrrad-Stabilisator-Gurte Hosenband für Brompton Fahrrad - Blau':('batch-second-brompton-strap', 'Blau'),
'Fahrrad-Stabilisator-Gurte Hosenband für Brompton Fahrrad - Grün':('batch-second-brompton-strap', 'Grün'),
'Fahrrad-Stabilisator-Gurte Hosenband für Brompton Fahrrad - Rot':('batch-second-brompton-strap', 'Rot'),
'Fahrrad-Trinkflaschenhalter aus Aluminiumlegierung – Leicht & Stabil - Blau':('batch-second-alloy-cage', 'Blau'),
'Fahrrad-Trinkflaschenhalter aus Aluminiumlegierung – Leicht & Stabil - Blau*2':('batch-second-alloy-cage', 'Blau*2'),
'Fahrrad-Trinkflaschenhalter aus Aluminiumlegierung – Leicht & Stabil - Rot':('batch-second-alloy-cage', 'Rot'),
'Fahrrad-Trinkflaschenhalter aus Aluminiumlegierung – Leicht & Stabil - Schwarz':('batch-second-alloy-cage', 'Schwarz'),
'Fahrrad-Trinkflaschenhalter aus Aluminiumlegierung – Leicht & Stabil - Schwarz*2':('batch-second-alloy-cage', 'Schwarz*2'),
'Fahrradbrille Polarisierte Sonnenbrille UV400 SP204 - Blau':('batch-second-polar-sp204', 'Blau'),
'Fahrradbrille Polarisierte Sonnenbrille UV400 SP204 - Grün':('batch-second-polar-sp204', 'Grün'),
'Fahrradbrille Polarisierte Sportbrille UV400 - Grün':('batch-second-polar-sport', 'Grün'),
'Fahrradbrille Polarisierte Sportbrille UV400 - Schwarz':('batch-second-polar-sport', 'Schwarz'),
'Fahrradgriffe rutschfeste Eva Schwamm Fahrrad Lenkergriffe mit Aluminium 22MM - Blau':('batch-second-grips-eva', 'Blau'),
'Fahrradgriffe rutschfeste Eva Schwamm Fahrrad Lenkergriffe mit Aluminium 22MM - Rot':('batch-second-grips-eva', 'Rot'),
'Fahrradgriffe rutschfeste Eva Schwamm Fahrrad Lenkergriffe mit Aluminium 22MM - Schwarz':('batch-second-grips-eva', 'Schwarz'),
'Fahrradhandschuhe Herbst und Winter Vollfinger-Handschuhe Elastische Anti-Rutsch - 2XL':('batch-second-winter-gloves', '2XL'),
'Fahrradhandschuhe Herbst und Winter Vollfinger-Handschuhe Elastische Anti-Rutsch - L':('batch-second-winter-gloves', 'L'),
'Fahrradhandschuhe Herbst und Winter Vollfinger-Handschuhe Elastische Anti-Rutsch - M':('batch-second-winter-gloves', 'M'),
'Fahrradhandschuhe Herbst und Winter Vollfinger-Handschuhe Elastische Anti-Rutsch - XL':('batch-second-winter-gloves', 'XL'),
'Fahrradhandschuhe Herren, Sommer Radhandschuhe Halbfinger - M/L':('batch-second-mens-summer', 'M/L'),
'Fahrradhandschuhe Herren, Sommer Radhandschuhe Halbfinger - XL/XXL':('batch-second-mens-summer', 'XL/XXL'),
'Fahrradhandschuhe Sommer Fingerlose, rutschfest & Atmungsaktiv, Sporthandschuhe - Blau / 2XL':('batch-second-summer-fingerless', 'Blau / 2XL'),
'Fahrradhandschuhe Sommer Fingerlose, rutschfest & Atmungsaktiv, Sporthandschuhe - Schwarz / XL':('batch-second-summer-fingerless', 'Schwarz / XL'),
'Fahrradhandschuhe Sommer, rutschfest und Atmungsaktiv - Grau / 2XL':('batch-second-summer-gloves', 'Grau / 2XL'),
'Fahrradhandschuhe Sommer, rutschfest und Atmungsaktiv - Grau / M':('batch-second-summer-gloves', 'Grau / M'),
'Fahrradhandschuhe Sommer, rutschfest und Atmungsaktiv - Grau / XL':('batch-second-summer-gloves', 'Grau / XL'),
'Fahrradhandschuhe Sommer, rutschfest und Atmungsaktiv - Grün / 2XL':('batch-second-summer-gloves', 'Grün / 2XL'),
'Fahrradhandschuhe Sommer, rutschfest und Atmungsaktiv - Grün / M':('batch-second-summer-gloves', 'Grün / M'),
'Fahrradhandschuhe Sommer, rutschfest und Atmungsaktiv - Grün / S':('batch-second-summer-gloves', 'Grün / S'),
'Fahrradhandschuhe Sommer, rutschfest und Atmungsaktiv - Grün / XL':('batch-second-summer-gloves', 'Grün / XL'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Beige / 2XL':('batch-second-touch-gloves', 'Beige / 2XL'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Beige / L':('batch-second-touch-gloves', 'Beige / L'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Beige / M':('batch-second-touch-gloves', 'Beige / M'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Beige / S':('batch-second-touch-gloves', 'Beige / S'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Beige / XL':('batch-second-touch-gloves', 'Beige / XL'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Grün / 2XL':('batch-second-touch-gloves', 'Grün / 2XL'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Grün / L':('batch-second-touch-gloves', 'Grün / L'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Grün / M':('batch-second-touch-gloves', 'Grün / M'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Grün / S':('batch-second-touch-gloves', 'Grün / S'),
'Fahrradhandschuhe Warme Winddicht Handschuhe mit Touchfunktion - Grün / XL':('batch-third-touch-warm-cont', 'Grün / XL'),
'Fahrradhandschuhe Winter Thinsulate Warme Handschuhe Touchscreen - L':('batch-third-thinsulate', 'L'),
'Fahrradhandschuhe Winter Thinsulate Warme Handschuhe Touchscreen - S':('batch-third-thinsulate', 'S'),
'Fahrradhandschuhe Winter Thinsulate Warme Handschuhe Touchscreen - XL':('batch-third-thinsulate', 'XL'),
'Fahrradhandschuhe Winter Thinsulate Warme Handschuhe Touchscreen - XXL':('batch-third-thinsulate', 'XXL'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Blau / 2XL':('batch-third-touch-padded', 'Blau / 2XL'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Blau / L':('batch-third-touch-padded', 'Blau / L'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Blau / M':('batch-third-touch-padded', 'Blau / M'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Blau / XL':('batch-third-touch-padded', 'Blau / XL'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Grün / 2XL':('batch-third-touch-padded', 'Grün / 2XL'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Grün / L':('batch-third-touch-padded', 'Grün / L'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Grün / M':('batch-third-touch-padded', 'Grün / M'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Grün / XL':('batch-third-touch-padded', 'Grün / XL'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Schwarz / 2XL':('batch-third-touch-padded', 'Schwarz / 2XL'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Schwarz / M':('batch-third-touch-padded', 'Schwarz / M'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Schwarz / XL':('batch-third-touch-padded', 'Schwarz / XL'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Weiß / 2XL':('batch-third-touch-padded', 'Weiß / 2XL'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Weiß / L':('batch-third-touch-padded', 'Weiß / L'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Weiß / M':('batch-third-touch-padded', 'Weiß / M'),
'Fahrradhandschuhe – Stoßdämpfend & Atmungsaktiv, Touchscreen-kompatibel - Weiß / XL':('batch-third-touch-padded', 'Weiß / XL'),
'Fahrradhandschuhe, Radhandschuhe mit Touchscreen an Allen Fingern - Schwarz / 2XL':('batch-third-touch-all', 'Schwarz / 2XL'),
'Fahrradhandschuhe, Radhandschuhe mit Touchscreen an Allen Fingern - Schwarz / L':('batch-third-touch-all', 'Schwarz / L'),
'Fahrradhandschuhe, Radhandschuhe mit Touchscreen an Allen Fingern - Schwarz / M':('batch-third-touch-all', 'Schwarz / M'),
'Fahrradhandschuhe, Radhandschuhe mit Touchscreen an Allen Fingern - Schwarz / S':('batch-third-touch-all', 'Schwarz / S'),
'Fahrradhandschuhe, Radhandschuhe mit Touchscreen an Allen Fingern - Weiß / M':('batch-third-touch-all', 'Weiß / M'),
'Fahrradhandschuhe, Radhandschuhe mit Touchscreen an Allen Fingern - Weiß / XL':('batch-third-touch-all', 'Weiß / XL'),
'Fahrradhose für Damen Kurz Trägerhosen Atmungsaktive - L':('batch-third-women-bib', 'L'),
'Fahrradhose Kurz Gepolstert Herren - 2XL':('batch-third-men-short', '2XL'),
'Fahrradhose Kurz Herren, Gepolstert 3D Schnitt Radlerhose - Braun / L':('batch-third-men-short3d', 'Braun / L'),
'Fahrradhose Kurz Herren, Gepolstert 3D Schnitt Radlerhose - Braun / M':('batch-third-men-short3d', 'Braun / M'),
'Fahrradhose Kurz Herren, Gepolstert 3D Schnitt Radlerhose - Braun / S':('batch-third-men-short3d', 'Braun / S'),
'Fahrradhose Kurz Herren, Gepolstert 3D Schnitt Radlerhose - Braun / XL':('batch-third-men-short3d', 'Braun / XL'),
'Fahrradhose Lang Gepolstert Nahtlos Schnelltrocknend Herren - 2XL':('batch-third-men-long', '2XL'),
'Fahrradhose Lang Gepolstert Nahtlos Schnelltrocknend Herren - L':('batch-third-men-long', 'L'),
'Fahrradhose Lang Gepolstert Nahtlos Schnelltrocknend Herren - M':('batch-third-men-long', 'M'),
'Fahrradhose Lang Gepolstert Nahtlos Schnelltrocknend Herren - S':('batch-third-men-long', 'S'),
'Fahrradhose Lange Radlerhose Gepolstert Atmungsaktiv Damen - 2XL':('batch-third-women-long', '2XL'),
'Fahrradhose Lange Radlerhose Gepolstert Atmungsaktiv Damen - L':('batch-third-women-long', 'L'),
'Fahrradhose Lange Radlerhose Gepolstert Atmungsaktiv Damen - XL':('batch-third-women-long', 'XL'),
'Fahrradhose mit 3D-Polster Atmungsaktiv Elastisch Reflektierend - 2XL':('batch-third-pants-3d', '2XL'),
'Fahrradhose mit 3D-Polster Atmungsaktiv Elastisch Reflektierend - 4XL':('batch-third-pants-3d', '4XL'),
'Fahrradhose mit 3D-Polster Atmungsaktiv Elastisch Reflektierend - S':('batch-third-pants-3d', 'S'),
'Fahrradhose mit Sitzpolster Herren - Blau / 2XL':('batch-third-men-seat', 'Blau / 2XL'),
'Fahrradhose mit Sitzpolster Herren - Blau / 3XL':('batch-third-men-seat', 'Blau / 3XL'),
'Fahrradhose mit Sitzpolster Herren - Blau / L':('batch-third-men-seat', 'Blau / L'),
'Fahrradhose mit Sitzpolster Herren - Blau / M':('batch-third-men-seat', 'Blau / M'),
'Fahrradhose mit Sitzpolster Herren - Blau / S':('batch-third-men-seat', 'Blau / S'),
'Fahrradhose mit Sitzpolster Herren - Blau / XS':('batch-third-men-seat', 'Blau / XS'),
'Fahrradhose mit Sitzpolster Herren - Grau / 2XL':('batch-third-men-seat', 'Grau / 2XL'),
'Fahrradhose mit Sitzpolster Herren - Grau / 3XL':('batch-third-men-seat', 'Grau / 3XL'),
'Fahrradhose mit Sitzpolster Herren - Grau / M':('batch-third-men-seat', 'Grau / M'),
'Fahrradhose mit Sitzpolster Herren - Grau / S':('batch-third-men-seat', 'Grau / S'),
'Fahrradhose mit Sitzpolster Herren - Grau / XL':('batch-third-men-seat', 'Grau / XL'),
'Fahrradhose mit Sitzpolster Herren - Grau / XS':('batch-third-men-seat', 'Grau / XS'),
'Fahrradhose mit Sitzpolster Herren - Olivgrün / 2XL':('batch-third-men-seat', 'Olivgrün / 2XL'),
'Fahrradhose mit Sitzpolster Herren - Olivgrün / 3XL':('batch-third-men-seat', 'Olivgrün / 3XL'),
'Fahrradhose mit Sitzpolster Herren - Olivgrün / M':('batch-third-men-seat', 'Olivgrün / M'),
'Fahrradhose mit Sitzpolster Herren - Olivgrün / XL':('batch-third-men-seat', 'Olivgrün / XL'),
'Fahrradhose mit Sitzpolster Herren - Olivgrün / XS':('batch-third-men-seat', 'Olivgrün / XS'),
'Fahrradhose mit Sitzpolster Herren - Schwarz / 3XL':('batch-third-men-seat', 'Schwarz / 3XL'),
'Fahrradhose mit Sitzpolster Herren - Schwarz / L':('batch-third-men-seat', 'Schwarz / L'),
'Fahrradhose mit Sitzpolster Herren - Schwarz / S':('batch-third-men-seat', 'Schwarz / S'),
'Fahrradhose mit Sitzpolster Herren - Schwarz / XL':('batch-third-men-seat', 'Schwarz / XL'),
'Fahrradjacke Herren Warm Winddicht Wasserabweisend Mit Fleece Reflektierend - 2XL':('batch-third-fleece-jacket', '2XL'),
'Fahrradjacke Herren Warm Winddicht Wasserabweisend Mit Fleece Reflektierend - 3XL':('batch-third-fleece-jacket', '3XL'),
'Fahrradjacke Herren Warm Winddicht Wasserabweisend Mit Fleece Reflektierend - 4XL':('batch-third-fleece-jacket', '4XL'),
'Fahrradjacke Herren Warm Winddicht Wasserabweisend Mit Fleece Reflektierend - XL':('batch-third-fleece-jacket', 'XL'),
'Fahrradjacke mit Reflexelementen Atmungsaktiv & Praktisch Herren - Grau / 2XL':('batch-third-reflect-jacket', 'Grau / 2XL'),
'Fahrradjacke mit Reflexelementen Atmungsaktiv & Praktisch Herren - Grün / 2XL':('batch-third-reflect-jacket', 'Grün / 2XL'),
'Fahrradjacke wasserdicht atmungsaktiv - Winddicht & Reflektierend Herren - 2XL':('batch-third-rain-jacket', '2XL'),
'Fahrradjacke wasserdicht atmungsaktiv - Winddicht & Reflektierend Herren - 3XL':('batch-third-rain-jacket', '3XL'),
'Fahrradjacke wasserdicht atmungsaktiv - Winddicht & Reflektierend Herren - 4XL':('batch-third-rain-jacket', '4XL'),
'Fahrradjacke wasserdicht atmungsaktiv - Winddicht & Reflektierend Herren - M':('batch-third-rain-jacket', 'M'),
'Fahrradkappe trocknend Outdoor Sport Caps UV Schutz Kappe - Schwarz':('batch-third-dry-cap', 'Schwarz'),
'Fahrradkappe trocknend Outdoor Sport Caps UV Schutz Kappe - Weiß':('batch-third-dry-cap', 'Weiß'),
'Fahrradkappe Winter Warme Mütze Radsport-Kappen':('batch-third-winter-cap', ''),
'Fahrradklingel 360-Grad-Drehung für 22-34mm Lenker - Blau':('batch-third-bell360', 'Blau'),
'Fahrradklingel 360-Grad-Drehung für 22-34mm Lenker - Gelb':('batch-third-bell360', 'Gelb'),
'Fahrradklingel 360-Grad-Drehung für 22-34mm Lenker - Rosa':('batch-third-bell360', 'Rosa'),
'Fahrradklingel 360-Grad-Drehung für 22-34mm Lenker - Schwarz':('batch-third-bell360', 'Schwarz'),
'Fahrradklingel Mini 90dB - Kupferlegierung & Universalkompatibel - Gelb':('batch-third-bell-mini', 'Gelb'),
'Fahrradklingel Mini 90dB - Kupferlegierung & Universalkompatibel - Schwarz':('batch-third-bell-mini', 'Schwarz'),
'Fahrradklingel Mini 90dB - Kupferlegierung & Universalkompatibel - Silber':('batch-third-bell-mini', 'Silber'),
'Fahrradklingel Mini 90dB - Kupferlegierung & Universalkompatibel - Titan':('batch-third-bell-mini', 'Titan'),
'Fahrradkorb Hinten für Gepäckträger, mit ausziehbarem Deckel':('batch-third-rear-basket', ''),
'Fahrradlicht-Halterung für Vordergabel, für Falträder, Brompton Fahrradzubehör':('batch-third-brompton-light', ''),
'Fahrradpedale Faltbar Klapppedale 9/16"':('batch-third-fold-pedal', ''),
'Fahrradpedale Nylon MTB Pedale rutschfest Verschleißfest 9/16’’ Pedale - black':('batch-third-nylon-pedal', 'black'),
'Fahrradpedale Nylon MTB Pedale rutschfest Verschleißfest 9/16’’ Pedale - blue':('batch-third-nylon-pedal', 'blue'),
'Fahrradpedale Nylon MTB Pedale rutschfest Verschleißfest 9/16’’ Pedale - yellow':('batch-third-nylon-pedal', 'yellow'),
'Fahrradpedale rutschfest– Aluminium Plattformpedale mit Reflektoren, abgedichtetem Kugellager, Anti-Rutsch-Pins, 9/16" Achse - Blau':('batch-third-aluminum-pedal', 'Blau'),
'Fahrradpedale rutschfest– Aluminium Plattformpedale mit Reflektoren, abgedichtetem Kugellager, Anti-Rutsch-Pins, 9/16" Achse - Rot':('batch-third-aluminum-pedal', 'Rot'),
'Fahrradpedale rutschfest– Aluminium Plattformpedale mit Reflektoren, abgedichtetem Kugellager, Anti-Rutsch-Pins, 9/16" Achse - Schwarz':('batch-third-aluminum-pedal', 'Schwarz'),
'Fahrradpedale rutschfest– Aluminium Plattformpedale mit Reflektoren, abgedichtetem Kugellager, Anti-Rutsch-Pins, 9/16" Achse - Silber':('batch-third-aluminum-pedal', 'Silber'),
'Fahrradpedale rutschfest– Aluminium Plattformpedale mit Reflektoren, abgedichtetem Kugellager, Anti-Rutsch-Pins, 9/16" Achse - Titan':('batch-third-aluminum-pedal', 'Titan'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Schwarz / 39':('batch-fourth-nr3-shoes', 'Schwarz / 39'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Schwarz / 40':('batch-fourth-nr3-shoes', 'Schwarz / 40'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Schwarz / 41':('batch-fourth-nr3-shoes', 'Schwarz / 41'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Schwarz / 42':('batch-fourth-nr3-shoes', 'Schwarz / 42'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Schwarz / 43':('batch-fourth-nr3-shoes', 'Schwarz / 43'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Schwarz / 44':('batch-fourth-nr3-shoes', 'Schwarz / 44'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Schwarz / 45':('batch-fourth-nr3-shoes', 'Schwarz / 45'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Weiß / 41':('batch-fourth-nr3-shoes', 'Weiß / 41'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Weiß / 42':('batch-fourth-nr3-shoes', 'Weiß / 42'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Weiß / 43':('batch-fourth-nr3-shoes', 'Weiß / 43'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Weiß / 44':('batch-fourth-nr3-shoes', 'Weiß / 44'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Weiß / 45':('batch-fourth-nr3-shoes', 'Weiß / 45'),
'Fahrradschuhe SPD-SL & Look KEO kompatibel - NR3 Serie - Weiß / 46':('batch-fourth-nr3-shoes', 'Weiß / 46'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Schwarz-Gold / L (43-46)':('batch-fourth-compression-socks', 'Schwarz-Gold / L (43-46)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Schwarz-Gold / M (39-42)':('batch-fourth-compression-socks', 'Schwarz-Gold / M (39-42)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Schwarz-Gold / S (36-38)':('batch-fourth-compression-socks', 'Schwarz-Gold / S (36-38)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Schwarz-Silber / L (43-46)':('batch-fourth-compression-socks', 'Schwarz-Silber / L (43-46)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Schwarz-Silber / M (39-42)':('batch-fourth-compression-socks', 'Schwarz-Silber / M (39-42)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Schwarz-Silber / S (36-38)':('batch-fourth-compression-socks', 'Schwarz-Silber / S (36-38)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Weiß-Gold / M (39-42)':('batch-fourth-compression-socks', 'Weiß-Gold / M (39-42)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Weiß-Gold / S (36-38)':('batch-fourth-compression-socks', 'Weiß-Gold / S (36-38)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Weiß-Gold Gitter / L (43-46)':('batch-fourth-compression-socks', 'Weiß-Gold Gitter / L (43-46)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Weiß-Gold Gitter / M (39-42)':('batch-fourth-compression-socks', 'Weiß-Gold Gitter / M (39-42)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Weiß-Gold Gitter / S (36-38)':('batch-fourth-compression-socks', 'Weiß-Gold Gitter / S (36-38)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Weiß-Silber / L (43-46)':('batch-fourth-compression-socks', 'Weiß-Silber / L (43-46)'),
'Fahrradsocken Atmungsaktive Kompressionssocken - Weiß-Silber / M (39-42)':('batch-fourth-compression-socks', 'Weiß-Silber / M (39-42)'),
'Fahrradsocken Reflektierendes Logo Zweipaarpackung - Schwarz / L':('batch-fourth-two-socks', 'Schwarz / L'),
'Fahrradsocken Reflektierendes Logo Zweipaarpackung - Schwarz / M':('batch-fourth-two-socks', 'Schwarz / M'),
'Fahrradsocken Reflektierendes Logo Zweipaarpackung - Schwarz / S':('batch-fourth-two-socks', 'Schwarz / S'),
'Fahrradsocken Reflektierendes Logo Zweipaarpackung - Weiß / L':('batch-fourth-two-socks', 'Weiß / L'),
'Fahrradsocken Reflektierendes Logo Zweipaarpackung - Weiß / M':('batch-fourth-two-socks', 'Weiß / M'),
'Fahrradsocken Reflektierendes Logo Zweipaarpackung - Weiß / S':('batch-fourth-two-socks', 'Weiß / S'),
'Fahrradspiegel HD Sicherer Fahrrad Rückspiegel für Lenke - Links':('batch-fourth-mirror-hd', 'Links'),
'Fahrradspiegel HD Sicherer Fahrrad Rückspiegel für Lenke - Rechts':('batch-fourth-mirror-hd', 'Rechts'),
'Fahrradspiegel Rückspiegel 360 ° Verstellbarer für Lenker 21-26mm - Link':('batch-fourth-mirror-21', 'Link'),
'Fahrradspiegel Rückspiegel 360 ° Verstellbarer für Lenker 21-26mm - Link+Recht':('batch-fourth-mirror-21', 'Link+Recht'),
'Fahrradspiegel Rückspiegel 360 ° Verstellbarer für Lenker 21-26mm - Recht':('batch-fourth-mirror-21', 'Recht'),
'Fahrradspiegel Rückspiegel 360°Drehbar Klappbar für Lenker 20–23mm - Links':('batch-fourth-mirror-20', 'Links'),
'Fahrradspiegel Rückspiegel 360°Drehbar Klappbar für Lenker 20–23mm - Links+Rechts':('batch-fourth-mirror-20', 'Links+Rechts'),
'Fahrradspiegel Rückspiegel 360°Drehbar Klappbar für Lenker 20–23mm - Rechts':('batch-fourth-mirror-20', 'Rechts'),
'Fahrradständer für Falträder Seitenständer für Brompton 16 Zoll - Rot':('batch-fourth-brompton-stand', 'Rot'),
'Fahrradständer für Falträder Seitenständer für Brompton 16 Zoll - Schwarz':('batch-fourth-brompton-stand', 'Schwarz'),
'Fahrradständer für Falträder Seitenständer für Brompton 16 Zoll - Titan':('batch-fourth-brompton-stand', 'Titan'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Grün / 2XL':('batch-fourth-men-jersey-short', 'Grün / 2XL'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Grün / S':('batch-fourth-men-jersey-short', 'Grün / S'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Olivgrün / 2XL':('batch-fourth-men-jersey-short', 'Olivgrün / 2XL'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Olivgrün / L':('batch-fourth-men-jersey-short', 'Olivgrün / L'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Olivgrün / M':('batch-fourth-men-jersey-short', 'Olivgrün / M'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Olivgrün / S':('batch-fourth-men-jersey-short', 'Olivgrün / S'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Olivgrün / XL':('batch-fourth-men-jersey-short', 'Olivgrün / XL'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Rot / L':('batch-fourth-men-jersey-short', 'Rot / L'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Rot / M':('batch-fourth-men-jersey-short', 'Rot / M'),
'Fahrradtrikot Kurzarm Herren Atmungsaktives und Schnelltrocknend Jersey Reflektierende - Rot / S':('batch-fourth-men-jersey-short', 'Rot / S'),
'Fahrradtrikot Radtrikot Langarm Herren Winter Warm Fleece Schnelltrocknendes Atmungsaktiv - 2XL':('batch-fourth-winter-jersey', '2XL'),
'Fahrradtrikot Radtrikot Langarm Herren Winter Warm Fleece Schnelltrocknendes Atmungsaktiv - 3XL':('batch-fourth-winter-jersey', '3XL'),
'Fahrradtrikot Radtrikot Langarm Herren Winter Warm Fleece Schnelltrocknendes Atmungsaktiv - 4XL':('batch-fourth-winter-jersey', '4XL'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Braun / L':('batch-fourth-men-jersey-long', 'Braun / L'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Braun / M':('batch-fourth-men-jersey-long', 'Braun / M'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Braun / S':('batch-fourth-men-jersey-long', 'Braun / S'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Braun / XL':('batch-fourth-men-jersey-long', 'Braun / XL'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Grau / L':('batch-fourth-men-jersey-long', 'Grau / L'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Grau / M':('batch-fourth-men-jersey-long', 'Grau / M'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Grau / S':('batch-fourth-men-jersey-long', 'Grau / S'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Grau / XL':('batch-fourth-men-jersey-long', 'Grau / XL'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Grün / L':('batch-fourth-men-jersey-long', 'Grün / L'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Grün / M':('batch-fourth-men-jersey-long', 'Grün / M'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Grün / S':('batch-fourth-men-jersey-long', 'Grün / S'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Grün / XL':('batch-fourth-men-jersey-long', 'Grün / XL'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Weiß / L':('batch-fourth-men-jersey-long', 'Weiß / L'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Weiß / M':('batch-fourth-men-jersey-long', 'Weiß / M'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Weiß / S':('batch-fourth-men-jersey-long', 'Weiß / S'),
'Fahrradtrikot Radtrikot Langarm Herren, Atmungsaktiv und Schnelltrocknend, Elastisches - Weiß / XL':('batch-fourth-men-jersey-long', 'Weiß / XL'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Grün / 2XL':('batch-fourth-vest', 'Grün / 2XL'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Grün / L':('batch-fourth-vest', 'Grün / L'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Grün / M':('batch-fourth-vest', 'Grün / M'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Grün / S':('batch-fourth-vest', 'Grün / S'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Grün / XL':('batch-fourth-vest', 'Grün / XL'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Schwarz / 2XL':('batch-fourth-vest', 'Schwarz / 2XL'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Schwarz / L':('batch-fourth-vest', 'Schwarz / L'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Schwarz / S':('batch-fourth-vest', 'Schwarz / S'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Schwarz / XL':('batch-fourth-vest', 'Schwarz / XL'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Weiß / 2XL':('batch-fourth-vest', 'Weiß / 2XL'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Weiß / L':('batch-fourth-vest', 'Weiß / L'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Weiß / M':('batch-fourth-vest', 'Weiß / M'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Weiß / S':('batch-fourth-vest', 'Weiß / S'),
'Fahrradweste Winddicht Leicht Atmungsaktiv Schnelltrocknend, Faltbar Radweste - Weiß / XL':('batch-fourth-vest', 'Weiß / XL'),
'Fahrradüberschuhe Reflektierend Wasserdicht mit Klettverschluss - Grün / S (36-39)':('batch-fourth-overshoes', 'Grün / S (36-39)'),
'Fahrradüberschuhe Reflektierend Wasserdicht mit Klettverschluss - Schwarz / L (44-46)':('batch-fourth-overshoes', 'Schwarz / L (44-46)'),
'Fahrradüberschuhe Reflektierend Wasserdicht mit Klettverschluss - Schwarz / S (36-39)':('batch-fourth-overshoes', 'Schwarz / S (36-39)'),
'Faltbare Campingbox - 26L mit Deckel':('batch-fourth-camp-box', '26L mit Deckel'),
'Faltbare Campingbox - 60L mit Deckel':('batch-fourth-camp-box', '60L mit Deckel'),
'Faltbare Campingbox - 60L ohne Deckel':('batch-fourth-camp-box', '60L ohne Deckel'),
'Faltbare Fahrrad Trinkflasche, Leicht BPA-frei - Blau':('batch-fourth-fold-bottle', 'Blau'),
'Faltbare Fahrrad Trinkflasche, Leicht BPA-frei - Weiß':('batch-fourth-fold-bottle', 'Weiß'),
'Faltschloss Fahrrad 65cm Fahrradschloss mit Halterung':('batch-fourth-fold-lock', ''),
'Federleichte Polarisierte Fahrradbrille (UV400) - Blau-Rot':('batch-fourth-polar-light', 'Blau-Rot'),
'Federleichte Polarisierte Fahrradbrille (UV400) - Blau-Weiß':('batch-fourth-polar-light', 'Blau-Weiß'),
'Federleichte Polarisierte Fahrradbrille (UV400) - Gelb-Schwarz':('batch-fourth-polar-light', 'Gelb-Schwarz'),
'Federleichte Polarisierte Fahrradbrille (UV400) - Grau':('batch-fourth-polar-light', 'Grau'),
'Federleichte Polarisierte Fahrradbrille (UV400) - Rot-Schwarz':('batch-fourth-polar-light', 'Rot-Schwarz'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Beige / M':('review13-14-graphene', 'Beige / M'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Beige / S':('review13-14-graphene', 'Beige / S'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Beige / XS':('review13-14-graphene', 'Beige / XS'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Braun / L':('review13-14-graphene', 'Braun / L'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Braun / M':('review13-14-graphene', 'Braun / M'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Braun / S':('review13-14-graphene', 'Braun / S'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Braun / XL':('review13-14-graphene', 'Braun / XL'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Schwarz / L':('review13-14-graphene', 'Schwarz / L'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Schwarz / M':('review13-14-graphene', 'Schwarz / M'),
'Graphene Winter-Fahrradhandschuhe von 5°C bis 15°C - Schwarz / XL':('review13-14-graphene', 'Schwarz / XL'),
'Halbfinger Fahrradhandschuhe Atmungsaktiv Stoßdämpfung Sommer S372 - S':('review13-14-s372', 'S'),
'Halbfinger Fahrradhandschuhe Atmungsaktiv Stoßdämpfung Sommer S372 - XL':('review13-14-s372', 'XL'),
'Halbfinger Fahrradhandschuhe Atmungsaktiv Stoßdämpfung Sommer S372 - XS':('review13-14-s372', 'XS'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Blau / 2XL':('review13-14-poron', 'Blau / 2XL'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Blau / L':('review13-14-poron', 'Blau / L'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Blau / M':('review13-14-poron', 'Blau / M'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Blau / S':('review13-14-poron', 'Blau / S'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Blau / XL':('review13-14-poron', 'Blau / XL'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Grün / 2XL':('review13-14-poron', 'Grün / 2XL'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Grün / S':('review13-14-poron', 'Grün / S'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Schwarz / 2XL':('review13-14-poron', 'Schwarz / 2XL'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Schwarz / S':('review13-14-poron', 'Schwarz / S'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Weiß / 2XL':('review13-14-poron', 'Weiß / 2XL'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Weiß / M':('review13-14-poron', 'Weiß / M'),
'Halbfinger Fahrradhandschuhe mit PORON XRD Polster - Weiß / S':('review13-14-poron', 'Weiß / S'),
'Halbfinger-Fahrradhandschuhe Atmungsaktiv Rutschfest Sommer - Blau / M':('review13-14-short-finger', 'Blau / M'),
'Halbfinger-Fahrradhandschuhe Atmungsaktiv Rutschfest Sommer - Blau / S':('review13-14-short-finger', 'Blau / S'),
'Halbfinger-Fahrradhandschuhe Atmungsaktiv Rutschfest Sommer - Lila / L':('review13-14-short-finger', 'Lila / L'),
'Halbfinger-Fahrradhandschuhe Atmungsaktiv Rutschfest Sommer - Lila / M':('review13-14-short-finger', 'Lila / M'),
'Halbfinger-Fahrradhandschuhe Atmungsaktiv Rutschfest Sommer - Lila / S':('review13-14-short-finger', 'Lila / S'),
'Halbfinger-Fahrradhandschuhe Atmungsaktiv Rutschfest Sommer - Lila / XL':('review13-14-short-finger', 'Lila / XL'),
'Halbfinger-Fahrradhandschuhe Sommer Elastisch & Atmungsaktiv, Anti-Rutsch- und Dämpfungspolster - Grün / L':('review13-14-short-padded', 'Grün / L'),
'Halbfinger-Fahrradhandschuhe Sommer Elastisch & Atmungsaktiv, Anti-Rutsch- und Dämpfungspolster - Grün / M':('review13-14-short-padded', 'Grün / M'),
'Halbfinger-Fahrradhandschuhe Sommer Elastisch & Atmungsaktiv, Anti-Rutsch- und Dämpfungspolster - Grün / XL':('review13-14-short-padded', 'Grün / XL'),
'Halbfinger-Fahrradhandschuhe Sommer Elastisch & Atmungsaktiv, Anti-Rutsch- und Dämpfungspolster - Schwarz / L':('review13-14-short-padded', 'Schwarz / L'),
'Halbfinger-Fahrradhandschuhe Sommer Elastisch & Atmungsaktiv, Anti-Rutsch- und Dämpfungspolster - Schwarz / M':('review13-14-short-padded', 'Schwarz / M'),
'Halbfinger-Fahrradhandschuhe Sommer Elastisch & Atmungsaktiv, Anti-Rutsch- und Dämpfungspolster - Schwarz / XL':('review13-14-short-padded', 'Schwarz / XL'),
'Halbfinger-Fahrradhandschuhe Sommer Elastisch & Atmungsaktiv, Anti-Rutsch- und Dämpfungspolster - Weiß / L':('review13-14-short-padded', 'Weiß / L'),
'Halbfinger-Fahrradhandschuhe Sommer Elastisch & Atmungsaktiv, Anti-Rutsch- und Dämpfungspolster - Weiß / XL':('review13-14-short-padded', 'Weiß / XL'),
'Handschuhe Fahrrad Sommer - Grün / 2XL':('review13-14-summer-gloves2', 'Grün / 2XL'),
'Handschuhe Fahrrad Sommer - Grün / L':('review13-14-summer-gloves2', 'Grün / L'),
'Handschuhe Fahrrad Sommer - Grün / M':('review13-14-summer-gloves2', 'Grün / M'),
'Handschuhe Fahrrad Sommer - Grün / S':('review13-14-summer-gloves2', 'Grün / S'),
'Handschuhe Fahrrad Sommer - Grün / XL':('review13-14-summer-gloves2', 'Grün / XL'),
'Handschuhe Fahrrad Sommer - Schwarz / L':('review13-14-summer-gloves2', 'Schwarz / L'),
'Handschuhe Fahrrad Sommer - Schwarz / M':('review13-14-summer-gloves2', 'Schwarz / M'),
'Handschuhe Fahrrad Sommer - Schwarz / S':('review13-14-summer-gloves2', 'Schwarz / S'),
'Handschuhe Fahrrad Touchscreen Fahrradhandschuhe Anti-Stoß - L':('review13-14-touch-shock2', 'L'),
'Handschuhe Fahrrad Touchscreen Fahrradhandschuhe Anti-Stoß - XXL':('review13-14-touch-shock2', 'XXL'),
'Herbst Fahrradhandschuhe Touchscreen-fähig - L':('review13-14-autumn-touch', 'L'),
'Herbst Fahrradhandschuhe Touchscreen-fähig - M':('review13-14-autumn-touch', 'M'),
'Herbst Fahrradhandschuhe Touchscreen-fähig - S':('review13-14-autumn-touch', 'S'),
'Herren Fahrradtrikot Kurzarm – Atmungsaktiv, Reflektierend - Schwarz / 2XL':('review15-16-reflect-menjersey', 'Schwarz / 2XL'),
'Herren Fahrradtrikot Kurzarm – Atmungsaktiv, Reflektierend - Schwarz / 3XL':('review15-16-reflect-menjersey', 'Schwarz / 3XL'),
'Herren Fahrradtrikot Kurzarm – Atmungsaktiv, Reflektierend - Schwarz / L':('review15-16-reflect-menjersey', 'Schwarz / L'),
'Herren Fahrradtrikot Kurzarm – Atmungsaktiv, Reflektierend - Schwarz / M':('review15-16-reflect-menjersey', 'Schwarz / M'),
'Herren Fahrradtrikot Kurzarm – Atmungsaktiv, Reflektierend - Schwarz / XL':('review15-16-reflect-menjersey', 'Schwarz / XL'),
'Herren Fahrradtrikot Kurzarm – Atmungsaktiv, Reflektierend - Weiß / 3XL':('review15-16-reflect-menjersey', 'Weiß / 3XL'),
'Herren Fahrradtrikot Kurzarm – Atmungsaktiv, Reflektierend - Weiß / M':('review15-16-reflect-menjersey', 'Weiß / M'),
'Herren Kurzarm Fahrradtrikot Schnelltrocken Atmungsaktiv Sommer - Schwarz / 3XL':('review15-16-quickdry-men', 'Schwarz / 3XL'),
'Herren Kurzarm Fahrradtrikot Schnelltrocken Atmungsaktiv Sommer - Schwarz / M':('review15-16-quickdry-men', 'Schwarz / M'),
'Herren Kurzarm Fahrradtrikot Schnelltrocken Atmungsaktiv Sommer - Schwarz / S':('review15-16-quickdry-men', 'Schwarz / S'),
'Herren Kurzarm Fahrradtrikot Schnelltrocken Atmungsaktiv Sommer - Weiß / 3XL':('review15-16-quickdry-men', 'Weiß / 3XL'),
'Herren Kurzarm Fahrradtrikot Schnelltrocken Atmungsaktiv Sommer - Weiß / S':('review15-16-quickdry-men', 'Weiß / S'),
'Herren Kurzarm Hochleistungs-Radtrikot Jersey für MTB & Rennrad - Schwarz / L':('review15-16-road-mtb-men', 'Schwarz / L'),
'Herren Kurzarm Hochleistungs-Radtrikot Jersey für MTB & Rennrad - Schwarz / M':('review15-16-road-mtb-men', 'Schwarz / M'),
'Herren Kurzarm Hochleistungs-Radtrikot Jersey für MTB & Rennrad - Schwarz / XL':('review15-16-road-mtb-men', 'Schwarz / XL'),
'Herren Kurzarm Hochleistungs-Radtrikot Jersey für MTB & Rennrad - Weiß / L':('review15-16-road-mtb-men', 'Weiß / L'),
'Herren Kurzarm Hochleistungs-Radtrikot Jersey für MTB & Rennrad - Weiß / M':('review15-16-road-mtb-men', 'Weiß / M'),
'Herren Kurzarm Hochleistungs-Radtrikot Jersey für MTB & Rennrad - Weiß / S':('review15-16-road-mtb-men', 'Weiß / S'),
'Herren Kurzarm Hochleistungs-Radtrikot Jersey für MTB & Rennrad - Weiß / XL':('review15-16-road-mtb-men', 'Weiß / XL'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Schwarz / 2XL':('review15-16-cut3d-men', 'Schwarz / 2XL'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Schwarz / 3XL':('review15-16-cut3d-men', 'Schwarz / 3XL'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Schwarz / L':('review15-16-cut3d-men', 'Schwarz / L'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Schwarz / M':('review15-16-cut3d-men', 'Schwarz / M'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Schwarz / S':('review15-16-cut3d-men', 'Schwarz / S'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Schwarz / XL':('review15-16-cut3d-men', 'Schwarz / XL'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Weiß / 3XL':('review15-16-cut3d-men', 'Weiß / 3XL'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Weiß / L':('review15-16-cut3d-men', 'Weiß / L'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Weiß / S':('review15-16-cut3d-men', 'Weiß / S'),
'Herren Langarm-Radtrikot Atmungsaktiv Reflektierend mit 3D-Schnitt - Weiß / XL':('review15-16-cut3d-men', 'Weiß / XL'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Khaki / 2XL':('review15-16-light-spring', 'Khaki / 2XL'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Khaki / 3XL':('review15-16-light-spring', 'Khaki / 3XL'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Khaki / 4XL':('review15-16-light-spring', 'Khaki / 4XL'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Khaki / L':('review15-16-light-spring', 'Khaki / L'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Khaki / M':('review15-16-light-spring', 'Khaki / M'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Khaki / XL':('review15-16-light-spring', 'Khaki / XL'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Schwarz / 2XL':('review15-16-light-spring', 'Schwarz / 2XL'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Schwarz / 3XL':('review15-16-light-spring', 'Schwarz / 3XL'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Schwarz / L':('review15-16-light-spring', 'Schwarz / L'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Schwarz / M':('review15-16-light-spring', 'Schwarz / M'),
'Herren Leichte Fahrradjacke Atmungsaktiv Frühling - Schwarz / XL':('review15-16-light-spring', 'Schwarz / XL'),
'Herren Radlerhose mit Träger Gepolstert, Fahrradhose Kurz, Atmungsaktive schnelltrocknende - Braungrau / M':('review15-16-mens-bib2', 'Braungrau / M'),
'Herren Radlerhose mit Träger Gepolstert, Fahrradhose Kurz, Atmungsaktive schnelltrocknende - Braungrau / S':('review15-16-mens-bib2', 'Braungrau / S'),
'Herren Radlerhose mit Träger Gepolstert, Fahrradhose Kurz, Atmungsaktive schnelltrocknende - Schwarz / M':('review15-16-mens-bib2', 'Schwarz / M'),
'Herren Radlerhose mit Träger Gepolstert, Fahrradhose Kurz, Atmungsaktive schnelltrocknende - Schwarz / S':('review15-16-mens-bib2', 'Schwarz / S'),
'Herren Radlerhose mit Träger Gepolstert, Fahrradhose Kurz, Atmungsaktive schnelltrocknende - Titangrau / S':('review15-16-mens-bib2', 'Titangrau / S'),
'Herren Radlerhose mit Träger Gepolstert, Fahrradhose Kurz, Atmungsaktive schnelltrocknende - Titangrau / XS':('review15-16-mens-bib2', 'Titangrau / XS'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Gelb / 2XL':('review15-16-road-quickdry', 'Gelb / 2XL'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Gelb / L':('review15-16-road-quickdry', 'Gelb / L'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Gelb / M':('review15-16-road-quickdry', 'Gelb / M'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Gelb / S':('review15-16-road-quickdry', 'Gelb / S'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Schwarz / 2XL':('review15-16-road-quickdry', 'Schwarz / 2XL'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Schwarz / L':('review15-16-road-quickdry', 'Schwarz / L'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Schwarz / S':('review15-16-road-quickdry', 'Schwarz / S'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Schwarz / XL':('review15-16-road-quickdry', 'Schwarz / XL'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Weiß / 2XL':('review15-16-road-quickdry', 'Weiß / 2XL'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Weiß / L':('review15-16-road-quickdry', 'Weiß / L'),
'Herren Radtrikot Kurzarm Fahrradtrikot Rennradtrikot Atmungsaktiv Schnell trocknend - Weiß / XL':('review15-16-road-quickdry', 'Weiß / XL'),
'Herren Radtrikot Kurzarm im Colorblock-Design - 2XL':('review15-16-colorblock', '2XL'),
'Herren Radtrikot Kurzarm im Colorblock-Design - L':('review15-16-colorblock', 'L'),
'Herren Radtrikot Kurzarm im Colorblock-Design - S':('review15-16-colorblock', 'S'),
'Herren Sport Shorts Fahrradhose - Magnetischer Taillengurt, 4-Taschen-Design - Grün / 2XL':('review15-16-shorts-magnet', 'Grün / 2XL'),
'Herren Sport Shorts Fahrradhose - Magnetischer Taillengurt, 4-Taschen-Design - Grün / 3XL':('review15-16-shorts-magnet', 'Grün / 3XL'),
'Herren Sport Shorts Fahrradhose - Magnetischer Taillengurt, 4-Taschen-Design - Grün / L':('review15-16-shorts-magnet', 'Grün / L'),
'Herren Sport Shorts Fahrradhose - Magnetischer Taillengurt, 4-Taschen-Design - Grün / M':('review15-16-shorts-magnet', 'Grün / M'),
'Herren Sport Shorts Fahrradhose - Magnetischer Taillengurt, 4-Taschen-Design - Grün / S':('review15-16-shorts-magnet', 'Grün / S'),
'Herren Sport Shorts Fahrradhose - Magnetischer Taillengurt, 4-Taschen-Design - Grün / XL':('review15-16-shorts-magnet', 'Grün / XL'),
'Herren Sport Shorts Fahrradhose - Magnetischer Taillengurt, 4-Taschen-Design - Schwarz / 2XL':('review15-16-shorts-magnet', 'Schwarz / 2XL'),
'Herren Sport Shorts Fahrradhose - Magnetischer Taillengurt, 4-Taschen-Design - Schwarz / S':('review15-16-shorts-magnet', 'Schwarz / S'),
'Kabelschloss Zahlenschloss Helmschloss 120cm Leicht - Blau':('review15-16-cable-lock120', 'Blau'),
'Kabelschloss Zahlenschloss Helmschloss 120cm Leicht - Olivgrün':('review15-16-cable-lock120', 'Olivgrün'),
'Kabelschloss Zahlenschloss Helmschloss 120cm Leicht - Orange':('review15-16-cable-lock120', 'Orange'),
'Kabelschloss Zahlenschloss Helmschloss 120cm Leicht - Schwarz':('review15-16-cable-lock120', 'Schwarz'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Blau / L':('review17-18-kids-gloves', 'Weiß - Blau / L'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Blau / M':('review17-18-kids-gloves', 'Weiß - Blau / M'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Blau / S':('review17-18-kids-gloves', 'Weiß - Blau / S'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Blau / XL':('review17-18-kids-gloves', 'Weiß - Blau / XL'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Braun / M':('review17-18-kids-gloves', 'Weiß - Braun / M'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Braun / XL':('review17-18-kids-gloves', 'Weiß - Braun / XL'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Dunkelblau / L':('review17-18-kids-gloves', 'Weiß - Dunkelblau / L'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Dunkelblau / M':('review17-18-kids-gloves', 'Weiß - Dunkelblau / M'),
'Kinder Halbfinger Fingerlose Fahrradhandschuhe - Weiß - Dunkelblau / XL':('review17-18-kids-gloves', 'Weiß - Dunkelblau / XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Grau / 3XL':('review17-18-shorts-men', 'Grau / 3XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Grau / 4XL':('review17-18-shorts-men', 'Grau / 4XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Grau / L':('review17-18-shorts-men', 'Grau / L'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Grau / M':('review17-18-shorts-men', 'Grau / M'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Grau / XL':('review17-18-shorts-men', 'Grau / XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Grau / XXL':('review17-18-shorts-men', 'Grau / XXL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Khaki / 4XL':('review17-18-shorts-men', 'Khaki / 4XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Khaki / L':('review17-18-shorts-men', 'Khaki / L'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Khaki / M':('review17-18-shorts-men', 'Khaki / M'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Khaki / XL':('review17-18-shorts-men', 'Khaki / XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Khaki / XXL':('review17-18-shorts-men', 'Khaki / XXL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Schwarz / 3XL':('review17-18-shorts-men', 'Schwarz / 3XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Schwarz / 4XL':('review17-18-shorts-men', 'Schwarz / 4XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Schwarz / L':('review17-18-shorts-men', 'Schwarz / L'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Schwarz / M':('review17-18-shorts-men', 'Schwarz / M'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Schwarz / XL':('review17-18-shorts-men', 'Schwarz / XL'),
'Kurze Atmungsaktive Radhose für Herren (Anti-Stoß) - Schwarz / XXL':('review17-18-shorts-men', 'Schwarz / XXL'),
'Lang Fahrradhose für Herren Thermo Radlerhose 3D gepolstert - 2XL':('review17-18-thermo-long', '2XL'),
'Lang Fahrradhose für Herren Thermo Radlerhose 3D gepolstert - M':('review17-18-thermo-long', 'M'),
'Lang Fahrradhose für Herren Thermo Radlerhose 3D gepolstert - XL':('review17-18-thermo-long', 'XL'),
'Lenkertasche Fahrradtasche mit Schultergurt 2,1L - Blau':('review17-18-barbag21', 'Blau'),
'Lenkertasche Fahrradtasche mit Schultergurt 2,1L - Grün':('review17-18-barbag21', 'Grün'),
'Lenkertasche Fahrradtasche mit Schultergurt 2,1L - Schwarz':('review17-18-barbag21', 'Schwarz'),
'Lenkertasche Fahrradtasche mit Schultergurt 2,1L - Weiß':('review17-18-barbag21', 'Weiß'),
'Lenkertasche Flaschentasche Trinkflaschenhalter Multifunktionales Design - Dunkelgrün':('review17-18-bottlebag', 'Dunkelgrün'),
'Lenkertasche Flaschentasche Trinkflaschenhalter Multifunktionales Design - Schwarz':('review17-18-bottlebag', 'Schwarz'),
'Lenkertasche Flaschentasche Trinkflaschenhalter Multifunktionales Design - Violett':('review17-18-bottlebag', 'Violett'),
'Lenkertasche Flaschentasche Trinkflaschenhalter Multifunktionales Design - Weiß':('review17-18-bottlebag', 'Weiß'),
'Lenkertasche für Klapprad/Brompton 1,8L - Grau':('review17-18-bromptonbag18', 'Grau'),
'Lenkertasche für Klapprad/Brompton 1,8L - Grün':('review17-18-bromptonbag18', 'Grün'),
'Lenkertasche Haustiertasche für Brompton/Klapprad 21 L - Grau':('review17-18-petbag21', 'Grau'),
'Lenkertasche Haustiertasche für Brompton/Klapprad 21 L - Orange':('review17-18-petbag21', 'Orange'),
'Lenkertasche Klein mit Schultergurt 2L/3,6L - SketchRide Series - Blau / 3.6L':('review19-20-f1', 'Blau / 3.6L'),
'Lenkertasche Klein mit Schultergurt 2L/3,6L - SketchRide Series - Rot / 2L':('review19-20-f1', 'Rot / 2L'),
'Lenkertasche Klein mit Schultergurt 2L/3,6L - SketchRide Series - Rot / 3.6L':('review19-20-f1', 'Rot / 3.6L'),
'Lenkertasche Klein mit Schultergurt 2L/3,6L - SketchRide Series - Schwarz / 2L':('review19-20-f1', 'Schwarz / 2L'),
'Lenkertasche Klein mit Schultergurt 2L/3,6L - SketchRide Series - Schwarz / 3.6L':('review19-20-f1', 'Schwarz / 3.6L'),
'Lenkertasche Leicht Kompakt 0,7L - SketchRide Series - Blau':('review19-20-f2', 'Blau'),
'Lenkertasche Leicht Kompakt 0,7L - SketchRide Series - Rot':('review19-20-f2', 'Rot'),
'Lenkertasche Leicht Kompakt 0,7L - SketchRide Series - Schwarz':('review19-20-f2', 'Schwarz'),
'Lenkertasche Wasserflaschentasche 1.5L für Trinkflaschen Ø7 cm - Blau':('review19-20-f3', 'Blau'),
'Lenkertasche Wasserflaschentasche 1.5L für Trinkflaschen Ø7 cm - Schwarz':('review19-20-f3', 'Schwarz'),
'Lenkertasche Wasserflaschentasche 1.5L für Trinkflaschen Ø7 cm - Weiß':('review19-20-f3', 'Weiß'),
'Magnetische Oberrohrtasche 100% Wasserdicht - Blau / L(0.9L)':('review19-20-f4', 'Blau / L(0.9L)'),
'Magnetische Oberrohrtasche 100% Wasserdicht - Blau / S(0.6L)':('review19-20-f4', 'Blau / S(0.6L)'),
'Magnetische Oberrohrtasche 100% Wasserdicht - Rot / L(0.9L)':('review19-20-f4', 'Rot / L(0.9L)'),
'Magnetische Oberrohrtasche 100% Wasserdicht - Rot / S(0.6L)':('review19-20-f4', 'Rot / S(0.6L)'),
'Magnetische Oberrohrtasche 100% Wasserdicht - Schwarz / L(0.9L)':('review19-20-f4', 'Schwarz / L(0.9L)'),
'Magnetische Oberrohrtasche 100% Wasserdicht - Schwarz / S(0.6L)':('review19-20-f4', 'Schwarz / S(0.6L)'),
'Motorrad Reisetasche 100 % wasserdicht 20L / 40L / 55L - Gelb / 20L':('review19-20-f5', 'Gelb / 20L'),
'Motorrad Reisetasche 100 % wasserdicht 20L / 40L / 55L - Gelb / 55L':('review19-20-f5', 'Gelb / 55L'),
'Motorrad Reisetasche 100 % wasserdicht 20L / 40L / 55L - Schwarz / 20L':('review19-20-f5', 'Schwarz / 20L'),
'Motorrad Reisetasche 100 % wasserdicht 20L / 40L / 55L - Schwarz / 40L':('review19-20-f5', 'Schwarz / 40L'),
'Motorrad Reisetasche 100 % wasserdicht 20L / 40L / 55L - Schwarz / 55L':('review19-20-f5', 'Schwarz / 55L'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Blau / 2XL':('review19-20-f6', 'Blau / 2XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Blau / 3XL':('review19-20-f6', 'Blau / 3XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Blau / 4XL':('review19-20-f6', 'Blau / 4XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Blau / M':('review19-20-f6', 'Blau / M'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Grau / 2XL':('review19-20-f6', 'Grau / 2XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Grau / 4XL':('review19-20-f6', 'Grau / 4XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Grau / L':('review19-20-f6', 'Grau / L'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Grau / M':('review19-20-f6', 'Grau / M'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Grau / XL':('review19-20-f6', 'Grau / XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Weiß / 2XL':('review19-20-f6', 'Weiß / 2XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Weiß / 3XL':('review19-20-f6', 'Weiß / 3XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Weiß / 4XL':('review19-20-f6', 'Weiß / 4XL'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Weiß / L':('review19-20-f6', 'Weiß / L'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Weiß / M':('review19-20-f6', 'Weiß / M'),
'Mountainbike Radtrikot Kurzarm Herren mit Magnet Brusttasche - Weiß / XL':('review19-20-f6', 'Weiß / XL'),
'MT200 27.5E MTB - Blau / L':('review19-20-f7', 'Blau / L'),
'MT200 27.5E MTB - Grün / L':('review19-20-f7', 'Grün / L'),
'MT200 27.5E MTB - Grün / M':('review19-20-f7', 'Grün / M'),
'MT200 27.5E MTB - Grün / S':('review19-20-f7', 'Grün / S'),
'MT200 27.5E MTB - Rot / L':('review19-20-f7', 'Rot / L'),
'MT200 27.5E MTB - Schwarz / L':('review19-20-f7', 'Schwarz / L'),
'MT200 27.5E MTB - Schwarz / S':('review19-20-f7', 'Schwarz / S'),
'MT400 29 Zoll MTB - Blau / L':('review19-20-f8', 'Blau / L'),
'MT400 29 Zoll MTB - Blau / S':('review19-20-f8', 'Blau / S'),
'MT400 29 Zoll MTB - Gelb / L':('review19-20-f8', 'Gelb / L'),
'MT400 29 Zoll MTB - Gelb / M':('review19-20-f8', 'Gelb / M'),
'MT400 29 Zoll MTB - Lila / L':('review19-20-f8', 'Lila / L'),
'MT400 29 Zoll MTB - Lila / M':('review19-20-f8', 'Lila / M'),
'MT400 29 Zoll MTB - Weiß / L':('review19-20-f8', 'Weiß / L'),
'MT400 29 Zoll MTB - Weiß / M':('review19-20-f8', 'Weiß / M'),
'MT400 29 Zoll MTB - Weiß / S':('review19-20-f8', 'Weiß / S'),
'Neon Gelb Jacke Regenjacke Leicht Wasserdicht 0-15° Herren/Damen - 2XL':('review19-20-f9', '2XL'),
'Neon Gelb Jacke Regenjacke Leicht Wasserdicht 0-15° Herren/Damen - 3XL':('review19-20-f9', '3XL'),
'Neon Gelb Jacke Regenjacke Leicht Wasserdicht 0-15° Herren/Damen - 4XL':('review19-20-f9', '4XL'),
'Neon Gelb Jacke Regenjacke Leicht Wasserdicht 0-15° Herren/Damen - L':('review19-20-f9', 'L'),
'Neon Gelb Jacke Regenjacke Leicht Wasserdicht 0-15° Herren/Damen - M':('review19-20-f9', 'M'),
'Neon Gelb Jacke Regenjacke Leicht Wasserdicht 0-15° Herren/Damen - S':('review19-20-f9', 'S'),
'Neon Gelb Jacke Regenjacke Leicht Wasserdicht 0-15° Herren/Damen - XL':('review19-20-f9', 'XL'),
'Oberrohrtasche 0,8L Leicht für Klapprad Falträder - Blau':('review19-20-f10', 'Blau'),
'Oberrohrtasche 0,8L Leicht für Klapprad Falträder - Braun':('review19-20-f10', 'Braun'),
'Oberrohrtasche 0,8L Leicht für Klapprad Falträder - Grün':('review19-20-f10', 'Grün'),
'Oberrohrtasche 0,8L Leicht für Klapprad Falträder - Schwarz':('review19-20-f10', 'Schwarz'),
'Oberrohrtasche 0,8L Leicht für Klapprad Falträder - Weiß':('review19-20-f10', 'Weiß'),
'Oberrohrtasche Rahmentasche 0,8L - SketchRide Series - Blau':('review21-22-f1', 'Blau'),
'Oberrohrtasche Rahmentasche 0,8L - SketchRide Series - Rot':('review21-22-f1', 'Rot'),
'Oberrohrtasche Rahmentasche 0,8L - SketchRide Series - Schwarz':('review21-22-f1', 'Schwarz'),
'Oberrohrtasche Rahmentasche mit Schultergurt - Blau':('review21-22-f2', 'Blau'),
'Oberrohrtasche Rahmentasche mit Schultergurt - Dunkelgrün':('review21-22-f2', 'Dunkelgrün'),
'Oberrohrtasche Rahmentasche mit Schultergurt - Lila':('review21-22-f2', 'Lila'),
'Oberrohrtasche Rahmentasche mit Schultergurt - Schwarz':('review21-22-f2', 'Schwarz'),
'Oberrohrtasche Rahmentasche mit Schultergurt - Weiß':('review21-22-f2', 'Weiß'),
'Pferdeschwanz Kappe UV-Schutz Sommer Unisex - Schwarz':('review21-22-f3', 'Schwarz'),
'Pferdeschwanz Kappe UV-Schutz Sommer Unisex - Violett':('review21-22-f3', 'Violett'),
'PGZ-RH 1.0 Rennrad - Mattschwarz / M':('review21-22-f4', 'Mattschwarz / M'),
'PGZ-RH 1.0 Rennrad - Rosa / M':('review21-22-f4', 'Rosa / M'),
'PGZ-RH 1.0 Rennrad - Rosa / S':('review21-22-f4', 'Rosa / S'),
'PGZ-RH 1.0 Rennrad - Schieferblau / XL':('review21-22-f4', 'Schieferblau / XL'),
'PGZ-RH 1.0 Rennrad - Schwarz-Weiß / L':('review21-22-f4', 'Schwarz-Weiß / L'),
'PGZ-RH 1.0 Rennrad - Türkisgrün / S':('review21-22-f4', 'Türkisgrün / S'),
'PGZ-RH 1.0 Rennrad - Weiß / XXL':('review21-22-f4', 'Weiß / XXL'),
'PGZ-RH 1.5 Rennrad - Mattschwarz / S / 28 Zähne':('review21-22-f5', 'Mattschwarz / S / 28 Zähne'),
'PGZ-RH 1.5 Rennrad - Rosa / M / 28 Zähne':('review21-22-f5', 'Rosa / M / 28 Zähne'),
'PGZ-RH 1.5 Rennrad - Rosa / S / 28 Zähne':('review21-22-f5', 'Rosa / S / 28 Zähne'),
'PGZ-RH 1.5 Rennrad - Schwarz-Weiß / XL / 28 Zähne':('review21-22-f5', 'Schwarz-Weiß / XL / 28 Zähne'),
'PGZ-RH 1.5 Rennrad - Schwarz-Weiß / XXL / 28 Zähne':('review21-22-f5', 'Schwarz-Weiß / XXL / 28 Zähne'),
'PGZ-RH 1.5 Rennrad - Türkisgrün / XXL / 28 Zähne':('review21-22-f5', 'Türkisgrün / XXL / 28 Zähne'),
'PGZ-RH 1.5 Rennrad - Weiß / XXL / 28 Zähne':('review21-22-f5', 'Weiß / XXL / 28 Zähne'),
'PGZ-RH 2.0 Rennrad - Mattschwarz / XL':('review21-22-f6', 'Mattschwarz / XL'),
'PGZ-RH 2.0 Rennrad - Mattschwarz / XXL':('review21-22-f6', 'Mattschwarz / XXL'),
'PGZ-RH 2.0 Rennrad - Türkisgrün / XL':('review21-22-f6', 'Türkisgrün / XL'),
'Polarisierte Fahrradbrille der Shadow Serie (UV400) - Blau':('review21-22-f7', 'Blau'),
'Polarisierte Fahrradbrille der Shadow Serie (UV400) - Blau-Weiß':('review21-22-f7', 'Blau-Weiß'),
'Polarisierte Fahrradbrille der Shadow Serie (UV400) - Grau':('review21-22-f7', 'Grau'),
'Polarisierte Fahrradbrille der Shadow Serie (UV400) - Lila-Schwarz':('review21-22-f7', 'Lila-Schwarz'),
'Polarisierte Fahrradbrille der Shadow Serie (UV400) - Lila-Weiß':('review21-22-f7', 'Lila-Weiß'),
'Polarisierte Fahrradbrille der Shadow Serie (UV400) - Rot':('review21-22-f7', 'Rot'),
'Polarisierte Fahrradbrille der Shadow Serie (UV400) - Schwarz':('review21-22-f7', 'Schwarz'),
'Polarisierte Fahrradbrille mit 4 Wechselgläsern - Blau':('review21-22-f8', 'Blau'),
'Polarisierte Fahrradbrille mit 4 Wechselgläsern - Schwarz':('review21-22-f8', 'Schwarz'),
'Polarisierte Fahrradbrille mit 4 Wechselgläsern - Weiß':('review21-22-f8', 'Weiß'),
'Polarisierte Fahrradbrille mit Verstellbaren Bügeln - Rosa':('review21-22-f9', 'Rosa'),
'Polarisierte Fahrradbrille mit Verstellbaren Bügeln - Schwarz':('review21-22-f9', 'Schwarz'),
'Polarisierte Fahrradbrille mit Verstellbaren Bügeln - Weiß':('review21-22-f9', 'Weiß'),
'Polarisierte Sport- und Fahrradbrille für Kinder - Blau-Weiß':('review21-22-f10', 'Blau-Weiß'),
'Polarisierte Sport- und Fahrradbrille für Kinder - Gelb-Schwarz':('review21-22-f10', 'Gelb-Schwarz'),
'Polarisierte Sport- und Fahrradbrille für Kinder - Rosa-Weiß':('review21-22-f10', 'Rosa-Weiß'),
'Polarisierte Sport- und Fahrradbrille für Kinder - Rot-Rosa':('review21-22-f10', 'Rot-Rosa'),
'Polarisierte Sport- und Fahrradbrille für Kinder - Transparent':('review21-22-f10', 'Transparent'),
'Polarisierte Sport-Sonnenbrille für den Outdoorsport - Grau':('review21-22-f11', 'Grau'),
'Polarisierte Sport-Sonnenbrille für den Outdoorsport - Weiß':('review21-22-f11', 'Weiß'),
'Polarisierte Sport-Sonnenbrille für den Outdoorsport - Weiß-Photochrom':('review21-22-f11', 'Weiß-Photochrom'),
'Polarisierte Sportsonnenbrille SP394 Ultralight & UV400 - Braun':('review21-22-f12', 'Braun'),
'Polarisierte Sportsonnenbrille SP394 Ultralight & UV400 - Dunkel-Schwarz':('review21-22-f12', 'Dunkel-Schwarz'),
'Polarisierte Sportsonnenbrille SP394 Ultralight & UV400 - Schwarz-Blau':('review21-22-f12', 'Schwarz-Blau'),
'Polarisierte Sportsonnenbrille SP394 Ultralight & UV400 - Weiß':('review21-22-f12', 'Weiß'),
'Polarisierte Ultraleichte Fahrradbrille in 4 Farben - Blau-Weiß':('review21-22-f13', 'Blau-Weiß'),
'Polarisierte Ultraleichte Fahrradbrille in 4 Farben - Schwarz':('review21-22-f13', 'Schwarz'),
'Polarisierte Ultraleichte Fahrradbrille in 4 Farben - Transparent Grau':('review21-22-f13', 'Transparent Grau'),
'Polarisierte Ultraleichte Fahrradbrille in 4 Farben - Transparent Grau-Rot':('review21-22-f13', 'Transparent Grau-Rot'),
'Polarisierte Unisex Fahrradbrille mit Wechsel-Nasenpads - Schwarz-Rot':('review21-22-f14', 'Schwarz-Rot'),
'Polarisierte Unisex Fahrradbrille mit Wechsel-Nasenpads - Silber-Blau':('review21-22-f14', 'Silber-Blau'),
'Polarisierte Unisex Fahrradbrille mit Wechsel-Nasenpads - Silber-Rosa':('review21-22-f14', 'Silber-Rosa'),
'Polarisierte Unisex Fahrradbrille mit Wechsel-Nasenpads - Weiß-Blau':('review21-22-f14', 'Weiß-Blau'),
'Qunature 25L Wanderrucksack atmungsaktiv - mit abnehmbarer Tasche & Seitenzugang - Grün':('review21-22-f15', 'Grün'),
'Qunature 25L Wanderrucksack atmungsaktiv - mit abnehmbarer Tasche & Seitenzugang - Khaki':('review21-22-f15', 'Khaki'),
'Qunature 3D Hüftpolster Crash-Pad Gepolsterte Shorts - EU size L (Asian Size XL)':('review21-22-f16', 'EU size L (Asian Size XL)'),
'Qunature 3D Hüftpolster Crash-Pad Gepolsterte Shorts - EU size M (Asian Size L)':('review21-22-f16', 'EU size M (Asian Size L)'),
'Qunature 3D Hüftpolster Crash-Pad Gepolsterte Shorts - EU size S (Asian Size M)':('review21-22-f16', 'EU size S (Asian Size M)'),
'Qunature 3D Hüftpolster Crash-Pad Gepolsterte Shorts - EU size XS (Asian Size S)':('review21-22-f16', 'EU size XS (Asian Size S)'),
'Qunature 3D Hüftpolster Protektorenhose mit EVA Crash Pad - EU size L (Asian Size XL)':('review21-22-f17', 'EU size L (Asian Size XL)'),
'Qunature 3D Hüftpolster Protektorenhose mit EVA Crash Pad - EU size M (Asian Size L)':('review21-22-f17', 'EU size M (Asian Size L)'),
'Qunature 3D Hüftpolster Protektorenhose mit EVA Crash Pad - EU size S (Asian Size M)':('review21-22-f17', 'EU size S (Asian Size M)'),
'Qunature 3D Hüftpolster Protektorenhose mit EVA Crash Pad - EU size XS (Asian Size S)':('review21-22-f17', 'EU size XS (Asian Size S)'),
'Qunature Camping Box Faltbar Organizer - 30 L':('review23-24-f2', '30 L'),
'Qunature Camping Box Faltbar Organizer - 55 L':('review23-24-f2', '55 L'),
'Qunature Fahrrad Lenkerhalter - Khaki':('review23-24-f3', 'Khaki'),
'Qunature Fahrrad Lenkerhalter - Schwarz':('review23-24-f3', 'Schwarz'),
'Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung - Khaki / L':('review23-24-f4', 'Khaki / L'),
'Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung - Khaki / M':('review23-24-f4', 'Khaki / M'),
'Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung - Khaki / S':('review23-24-f4', 'Khaki / S'),
'Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung - Schwarz / L':('review23-24-f4', 'Schwarz / L'),
'Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung - Schwarz / M':('review23-24-f4', 'Schwarz / M'),
'Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung - Schwarz / S':('review23-24-f4', 'Schwarz / S'),
'Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung - Weiß / L':('review23-24-f4', 'Weiß / L'),
'Qunature Fahrrad Rahmentasche Fahrradtasche wasserdichte mit Außentasche und Trinksystemöffnung - Weiß / M':('review23-24-f4', 'Weiß / M'),
'Qunature Faltbare Isoliertasche - 16 L':('review23-24-f5', '16 L'),
'Qunature Faltbare Isoliertasche - 35 L':('review23-24-f5', '35 L'),
'Qunature Faltbare Isoliertasche - 42 L':('review23-24-f5', '42 L'),
'Qunature Faltbare Trinkflasche aus Silikon - Blau':('review23-24-f6', 'Blau'),
'Qunature Faltbare Trinkflasche aus Silikon - Grün':('review23-24-f6', 'Grün'),
'Qunature Faltbare Trinkflasche aus Silikon - Rosa':('review23-24-f6', 'Rosa'),
'Qunature Faltbare Trinkflasche aus Silikon - Schwarz':('review23-24-f6', 'Schwarz'),
'Qunature Faltbarer Campingstuhl - Khaki':('review23-24-f7', 'Khaki'),
'Qunature Faltbarer Campingstuhl - Olivgrün':('review23-24-f7', 'Olivgrün'),
'Qunature Faltbarer Campingstuhl - Schwarz':('review23-24-f7', 'Schwarz'),
'Qunature Faltbarer Sonnenhut - Bernsteinfarben':('review23-24-f8', 'Bernsteinfarben'),
'Qunature Faltbarer Sonnenhut - Grau':('review23-24-f8', 'Grau'),
'Qunature Faltbarer Sonnenhut - Olivgrün':('review23-24-f8', 'Olivgrün'),
'Qunature Faltbarer Sonnenhut - Schwarz':('review23-24-f8', 'Schwarz'),
'Qunature Jungen Skisocken Kinder Thermosocken - Grau / 25-28':('review23-24-f9', 'Grau / 25-28'),
'Qunature Jungen Skisocken Kinder Thermosocken - Grau / 29-32':('review23-24-f9', 'Grau / 29-32'),
'Qunature Jungen Skisocken Kinder Thermosocken - Rosa Grün / 25-28':('review23-24-f9', 'Rosa Grün / 25-28'),
'Qunature Jungen Skisocken Kinder Thermosocken - Rosa Grün / 29-32':('review23-24-f9', 'Rosa Grün / 29-32'),
'Qunature Jungen Skisocken Kinder Thermosocken - Rosa Lila / 25-28':('review23-24-f9', 'Rosa Lila / 25-28'),
'Qunature Kinderrucksack 8L mit Hirsch-Design Wasserdicht 6-10 Jahre - Grün':('review23-24-f10', 'Grün'),
'Qunature Kinderrucksack 8L mit Hirsch-Design Wasserdicht 6-10 Jahre - Orange':('review23-24-f10', 'Orange'),
'Qunature Leichter Outdoor Rucksack - Grün':('review23-24-f11', 'Grün'),
'Qunature Leichter Outdoor Rucksack - Khaki':('review23-24-f11', 'Khaki'),
'Qunature Leichter Outdoor Rucksack - Schwarz':('review23-24-f11', 'Schwarz'),
'Qunature Lenkertasche 6L/12L Wasserdicht & Leicht - Khaki / 12L':('review23-24-f12', 'Khaki / 12L'),
'Qunature Lenkertasche 6L/12L Wasserdicht & Leicht - Khaki / 6L':('review23-24-f12', 'Khaki / 6L'),
'Qunature Lenkertasche 6L/12L Wasserdicht & Leicht - Schwarz / 12L':('review23-24-f12', 'Schwarz / 12L'),
'Qunature Lenkertasche 6L/12L Wasserdicht & Leicht - Schwarz / 6L':('review23-24-f12', 'Schwarz / 6L'),
'Qunature Lenkertasche 6L/12L Wasserdicht & Leicht - Weiß / 12L':('review23-24-f12', 'Weiß / 12L'),
'Qunature Lenkertasche 6L/12L Wasserdicht & Leicht - Weiß / 6L':('review23-24-f12', 'Weiß / 6L'),
'Qunature Mini Elektrische Luftpumpe, Tragbare Ultraleichte 45g Pump mit USB Schnellladung 5 Luftdüse - Grün':('review23-24-f13', 'Grün'),
'Qunature Mini Elektrische Luftpumpe, Tragbare Ultraleichte 45g Pump mit USB Schnellladung 5 Luftdüse - Orange':('review23-24-f13', 'Orange'),
'Qunature Mini Luftpumpe Elektrisch - Blau':('review23-24-f14', 'Blau'),
'Qunature Mini Luftpumpe Elektrisch - Orange':('review23-24-f14', 'Orange'),
'Qunature Mini Luftpumpe Elektrisch - Weiß':('review23-24-f14', 'Weiß'),
'Qunature Skihandschuhe wasserdicht - Weiß / Asian Size L(EU size M)':('review23-24-f15', 'Weiß / Asian Size L(EU size M)'),
'Qunature Skihandschuhe wasserdicht - Weiß / Asian Size M(EU size S)':('review23-24-f15', 'Weiß / Asian Size M(EU size S)'),
'Qunature Skihandschuhe wasserdicht - Weiß / Asian Size S(EU size XS)':('review23-24-f15', 'Weiß / Asian Size S(EU size XS)'),
'Qunature Skihandschuhe wasserdicht - Weiß / Asian Size XL(EU size L)':('review23-24-f15', 'Weiß / Asian Size XL(EU size L)'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Grau / 25-28':('review23-24-f16', 'Grau / 25-28'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Grau / 29-32':('review23-24-f16', 'Grau / 29-32'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Grau / 33-36':('review23-24-f16', 'Grau / 33-36'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Schieferblau / 25-28':('review23-24-f16', 'Schieferblau / 25-28'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Schieferblau / 29-32':('review23-24-f16', 'Schieferblau / 29-32'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Schieferblau / 33-36':('review23-24-f16', 'Schieferblau / 33-36'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Schwarz / 25-28':('review23-24-f16', 'Schwarz / 25-28'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Schwarz / 29-32':('review23-24-f16', 'Schwarz / 29-32'),
'Qunature Skisocken Kinder Thermosocken 1 Paar für Winter-Sports aus Merinowolle - Schwarz / 33-36':('review23-24-f16', 'Schwarz / 33-36'),
'Qunature Sturmhaube Herbst Winter Balaclava für Outdoorsports Unisex - Grau / L':('review23-24-f17', 'Grau / L'),
'Qunature Sturmhaube Herbst Winter Balaclava für Outdoorsports Unisex - Grau / M':('review23-24-f17', 'Grau / M'),
'Qunature Sturmhaube Herbst Winter Balaclava für Outdoorsports Unisex - Grün / L':('review23-24-f17', 'Grün / L'),
'Qunature Sturmhaube Herbst Winter Balaclava für Outdoorsports Unisex - Grün / M':('review23-24-f17', 'Grün / M'),
'Qunature Sturmhaube Herbst Winter Balaclava für Outdoorsports Unisex - Schwarz / L':('review23-24-f17', 'Schwarz / L'),
'Qunature Sturmhaube Herbst Winter Balaclava für Outdoorsports Unisex - Schwarz / M':('review23-24-f17', 'Schwarz / M'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - Grau / L':('review23-24-f18', 'Grau / L'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - Grau / M':('review23-24-f18', 'Grau / M'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - Grün / L':('review23-24-f18', 'Grün / L'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - Grün / M':('review23-24-f18', 'Grün / M'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - Rosa / L':('review23-24-f18', 'Rosa / L'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - Rosa / M':('review23-24-f18', 'Rosa / M'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - Schwarz / L':('review23-24-f18', 'Schwarz / L'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - Schwarz / M':('review23-24-f18', 'Schwarz / M'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - White / L':('review23-24-f18', 'White / L'),
'Qunature Sturmhaube Winter Warme Balaclava Thermo Winddichte Sturmmaske Skimaske - White / M':('review23-24-f18', 'White / M'),
'Qunature Thermotasche für Trinkflaschen - Khaki':('review25-26-f2', 'Khaki'),
'Qunature Thermotasche für Trinkflaschen - Schwarz':('review25-26-f2', 'Schwarz'),
'Qunature Top Tube Bag - Khaki':('review25-26-f3', 'Khaki'),
'Qunature Top Tube Bag - Schwarz':('review25-26-f3', 'Schwarz'),
'Qunature Trekkingrucksack 35L Wasserdicht Outdoor Rucksack - Khaki':('review25-26-f4', 'Khaki'),
'Qunature Trekkingrucksack 35L Wasserdicht Outdoor Rucksack - Schwarz':('review25-26-f4', 'Schwarz'),
'Qunature Trekkingstöcke Aluminium EVA Griff - Grün':('review25-26-f5', 'Grün'),
'Qunature Trekkingstöcke Aluminium EVA Griff - Schwarz':('review25-26-f5', 'Schwarz'),
'Qunature Trekkingstöcke Faltbar EVA Anti-Rutsch-Griff - Braun / Ein Paar':('review25-26-f6', 'Braun / Ein Paar'),
'Qunature Trekkingstöcke Faltbar EVA Anti-Rutsch-Griff - Lila / Ein Paar':('review25-26-f6', 'Lila / Ein Paar'),
'Qunature Trekkingstöcke Faltbar EVA Anti-Rutsch-Griff - Lila / Ein Stück':('review25-26-f6', 'Lila / Ein Stück'),
'Qunature Universelle Outdoor-Spanngurte - Verlängerbar & Extrem Belastbar - Blau':('review25-26-f7', 'Blau'),
'Qunature Universelle Outdoor-Spanngurte - Verlängerbar & Extrem Belastbar - Grau':('review25-26-f7', 'Grau'),
'Qunature Universelle Outdoor-Spanngurte - Verlängerbar & Extrem Belastbar - Grün':('review25-26-f7', 'Grün'),
'Qunature Universelle Outdoor-Spanngurte - Verlängerbar & Extrem Belastbar - Rot':('review25-26-f7', 'Rot'),
'Qunature Wasserdichte Bikepacking Kompressionstasche - Khaki / 12L':('review25-26-f8', 'Khaki / 12L'),
'Qunature Wasserdichte Bikepacking Kompressionstasche - Khaki / 3 L':('review25-26-f8', 'Khaki / 3 L'),
'Qunature Wasserdichte Bikepacking Kompressionstasche - Khaki / 6 L':('review25-26-f8', 'Khaki / 6 L'),
'Qunature Wasserdichte Bikepacking Kompressionstasche - Schwarz / 12L':('review25-26-f8', 'Schwarz / 12L'),
'Qunature Wasserdichte Bikepacking Kompressionstasche - Schwarz / 3 L':('review25-26-f8', 'Schwarz / 3 L'),
'Qunature Wasserdichte Bikepacking Kompressionstasche - Schwarz / 6 L':('review25-26-f8', 'Schwarz / 6 L'),
'Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex - Blau / XL / 1 Paar':('review25-26-f9', 'Blau / XL / 1 Paar'),
'Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex - Braun / L / 1 Paar':('review25-26-f9', 'Braun / L / 1 Paar'),
'Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex - Braun / S / 1 Paar':('review25-26-f9', 'Braun / S / 1 Paar'),
'Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex - Braun / XL / 1 Paar':('review25-26-f9', 'Braun / XL / 1 Paar'),
'Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex - Schwarz / L / 1 Paar':('review25-26-f9', 'Schwarz / L / 1 Paar'),
'Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex - Schwarz / M / 1 Paar':('review25-26-f9', 'Schwarz / M / 1 Paar'),
'Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex - Schwarz / S / 1 Paar':('review25-26-f9', 'Schwarz / S / 1 Paar'),
'Qunature Wasserdichte Fahrradsocken Atmungsaktiv Unisex - Schwarz / XL / 1 Paar':('review25-26-f9', 'Schwarz / XL / 1 Paar'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Grau / EU size L (Asian Size XL)':('review25-26-f10', 'Grau / EU size L (Asian Size XL)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Grau / EU size M (Asian Size L)':('review25-26-f10', 'Grau / EU size M (Asian Size L)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Grau / EU size XS (Asian Size S)':('review25-26-f10', 'Grau / EU size XS (Asian Size S)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Grau / EU size XXS (Asian Size XS)':('review25-26-f10', 'Grau / EU size XXS (Asian Size XS)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Rosa / EU size L (Asian Size XL)':('review25-26-f10', 'Rosa / EU size L (Asian Size XL)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Rosa / EU size M (Asian Size L)':('review25-26-f10', 'Rosa / EU size M (Asian Size L)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Schwarz / EU size M (Asian Size L)':('review25-26-f10', 'Schwarz / EU size M (Asian Size L)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Schwarz / EU size S (Asian Size M)':('review25-26-f10', 'Schwarz / EU size S (Asian Size M)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Weiß / EU size L (Asian Size XL)':('review25-26-f10', 'Weiß / EU size L (Asian Size XL)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Weiß / EU size M (Asian Size L)':('review25-26-f10', 'Weiß / EU size M (Asian Size L)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Weiß / EU size S (Asian Size M)':('review25-26-f10', 'Weiß / EU size S (Asian Size M)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Weiß / EU size XS (Asian Size S)':('review25-26-f10', 'Weiß / EU size XS (Asian Size S)'),
'Qunature Wasserdichte Skihandschuhe XS-XL - Weiß / EU size XXS (Asian Size XS)':('review25-26-f10', 'Weiß / EU size XXS (Asian Size XS)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Beige / EU size M (Asian Size L)':('review25-26-f11', 'Beige / EU size M (Asian Size L)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Beige / EU size S (Asian Size M)':('review25-26-f11', 'Beige / EU size S (Asian Size M)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Beige / EU size XS (Asian Size S)':('review25-26-f11', 'Beige / EU size XS (Asian Size S)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Dunkelgrau / EU size M (Asian Size L)':('review25-26-f11', 'Dunkelgrau / EU size M (Asian Size L)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Dunkelgrau / EU size S (Asian Size M)':('review25-26-f11', 'Dunkelgrau / EU size S (Asian Size M)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Dunkelgrau / EU size XS (Asian Size S)':('review25-26-f11', 'Dunkelgrau / EU size XS (Asian Size S)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Hellgrün / EU size M (Asian Size L)':('review25-26-f11', 'Hellgrün / EU size M (Asian Size L)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Hellgrün / EU size S (Asian Size M)':('review25-26-f11', 'Hellgrün / EU size S (Asian Size M)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Hellgrün / EU size XS (Asian Size S)':('review25-26-f11', 'Hellgrün / EU size XS (Asian Size S)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Lila / EU size M (Asian Size L)':('review25-26-f11', 'Lila / EU size M (Asian Size L)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Lila / EU size S (Asian Size M)':('review25-26-f11', 'Lila / EU size S (Asian Size M)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Lila / EU size XS (Asian Size S)':('review25-26-f11', 'Lila / EU size XS (Asian Size S)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Schwarz / EU size M (Asian Size L)':('review25-26-f11', 'Schwarz / EU size M (Asian Size L)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Schwarz / EU size S (Asian Size M)':('review25-26-f11', 'Schwarz / EU size S (Asian Size M)'),
'Qunature Winddichte Fleece Sturmhaube Balaclava Skimaske Warm - Schwarz / EU size XS (Asian Size S)':('review25-26-f11', 'Schwarz / EU size XS (Asian Size S)'),
'Qunature Winddichte Winterhandschuhe Ski/Fahrrad - Grün / EU size L (Asian Size XL)':('review25-26-f12', 'Grün / EU size L (Asian Size XL)'),
'Qunature Winddichte Winterhandschuhe Ski/Fahrrad - Grün / EU size S (Asian Size M)':('review25-26-f12', 'Grün / EU size S (Asian Size M)'),
'Qunature Winddichte Winterhandschuhe Ski/Fahrrad - Grün / EU size XS (Asian Size S)':('review25-26-f12', 'Grün / EU size XS (Asian Size S)'),
'Qunature Winddichte Winterhandschuhe Ski/Fahrrad - Grün / EU size XXS (Asian Size XS)':('review25-26-f12', 'Grün / EU size XXS (Asian Size XS)'),
'Qunature Winddichte Winterhandschuhe Ski/Fahrrad - Rosa / EU size L (Asian Size XL)':('review25-26-f12', 'Rosa / EU size L (Asian Size XL)'),
'Qunature Winddichte Winterhandschuhe Ski/Fahrrad - Rosa / EU size M (Asian Size L)':('review25-26-f12', 'Rosa / EU size M (Asian Size L)'),
'Qunature Winddichte Winterhandschuhe Ski/Fahrrad - Rosa / EU size S (Asian Size M)':('review25-26-f12', 'Rosa / EU size S (Asian Size M)'),
'Qunature Winddichte Winterhandschuhe Ski/Fahrrad - Schwarz / EU size XS (Asian Size S)':('review25-26-f12', 'Schwarz / EU size XS (Asian Size S)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Beige / EU size L (Asian Size XL)':('review25-26-f13', 'Beige / EU size L (Asian Size XL)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Beige / EU size S (Asian Size M)':('review25-26-f13', 'Beige / EU size S (Asian Size M)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Beige / EU size XS (Asian Size S)':('review25-26-f13', 'Beige / EU size XS (Asian Size S)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Beige / EU size XXS (Asian Size XS)':('review25-26-f13', 'Beige / EU size XXS (Asian Size XS)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Schwarz / EU size S (Asian Size M)':('review25-26-f13', 'Schwarz / EU size S (Asian Size M)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Schwarz / EU size XS (Asian Size S)':('review25-26-f13', 'Schwarz / EU size XS (Asian Size S)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Schwarz / EU size XXS (Asian Size XS)':('review25-26-f13', 'Schwarz / EU size XXS (Asian Size XS)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Weiß / EU size L (Asian Size XL)':('review25-26-f13', 'Weiß / EU size L (Asian Size XL)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Weiß / EU size M (Asian Size L)':('review25-26-f13', 'Weiß / EU size M (Asian Size L)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Weiß / EU size S (Asian Size M)':('review25-26-f13', 'Weiß / EU size S (Asian Size M)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Weiß / EU size XS (Asian Size S)':('review25-26-f13', 'Weiß / EU size XS (Asian Size S)'),
'Qunature Winter Skihandschuhe für Herren & Damen - Weiß / EU size XXS (Asian Size XS)':('review25-26-f13', 'Weiß / EU size XXS (Asian Size XS)'),
'Qunature Winter Sturmhaube & Halswärmer - Grau / L: 50-58 cm':('review27-28-f2', 'Grau / L: 50-58 cm'),
'Qunature Winter Sturmhaube & Halswärmer - Grau / M: 40-48 cm':('review27-28-f2', 'Grau / M: 40-48 cm'),
'Qunature Winter Sturmhaube & Halswärmer - Militärgrün / L: 50-58 cm':('review27-28-f2', 'Militärgrün / L: 50-58 cm'),
'Qunature Winter Sturmhaube & Halswärmer - Militärgrün / M: 40-48 cm':('review27-28-f2', 'Militärgrün / M: 40-48 cm'),
'Qunature Winter Sturmhaube & Halswärmer - Schwarz / L: 50-58 cm':('review27-28-f2', 'Schwarz / L: 50-58 cm'),
'Qunature Winter Sturmhaube & Halswärmer - Schwarz / M: 40-48 cm':('review27-28-f2', 'Schwarz / M: 40-48 cm'),
'Radhose Herren Kurz Gepolstert mit TräGer, Fahrradhose Kurz Mit Reflektoren Sommer - 2XL':('review27-28-f3', '2XL'),
'Radhose Herren Kurz Gepolstert mit TräGer, Fahrradhose Kurz Mit Reflektoren Sommer - L':('review27-28-f3', 'L'),
'Radhose Herren Kurz Gepolstert mit TräGer, Fahrradhose Kurz Mit Reflektoren Sommer - S':('review27-28-f3', 'S'),
'Radlerhose Herren Gepolstert, Fahrradhose Kurz, Bib Shorts mit Träger, Radsport Trägerhosen - 2XL':('review27-28-f4', '2XL'),
'Radlerhose Herren Gepolstert, Fahrradhose Kurz, Bib Shorts mit Träger, Radsport Trägerhosen - L':('review27-28-f4', 'L'),
'Radlerhose Herren Gepolstert, Fahrradhose Kurz, Bib Shorts mit Träger, Radsport Trägerhosen - S':('review27-28-f4', 'S'),
'Radlerhose Herren Gepolsterte Fahrradhose mit Sitzpolster 4D - 3XL':('review27-28-f5', '3XL'),
'Radlerhose Herren Gepolsterte Fahrradhose mit Sitzpolster 4D - L':('review27-28-f5', 'L'),
'Radlerhose Herren Gepolsterte Fahrradhose mit Sitzpolster 4D - M':('review27-28-f5', 'M'),
'Radlerhose Herren Gepolsterte Fahrradhose mit Sitzpolster 4D - XL':('review27-28-f5', 'XL'),
'Radtrikot Fahrradtrikot Langarm Herren - Grau / 2XL':('review27-28-f6', 'Grau / 2XL'),
'Radtrikot Fahrradtrikot Langarm Herren - Grau / L':('review27-28-f6', 'Grau / L'),
'Radtrikot Fahrradtrikot Langarm Herren - Grau / XL':('review27-28-f6', 'Grau / XL'),
'Radtrikot Fahrradtrikot Langarm Herren - Grün / 2XL':('review27-28-f6', 'Grün / 2XL'),
'Radtrikot Fahrradtrikot Langarm Herren - Grün / 4XL':('review27-28-f6', 'Grün / 4XL'),
'Radtrikot Fahrradtrikot Langarm Herren - Grün / L':('review27-28-f6', 'Grün / L'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Dunkelblau / 2XL':('review27-28-f7', 'Dunkelblau / 2XL'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Dunkelblau / M':('review27-28-f7', 'Dunkelblau / M'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Dunkelblau / S':('review27-28-f7', 'Dunkelblau / S'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Dunkelblau / XL':('review27-28-f7', 'Dunkelblau / XL'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Khaki / 2XL':('review27-28-f7', 'Khaki / 2XL'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Khaki / L':('review27-28-f7', 'Khaki / L'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Khaki / S':('review27-28-f7', 'Khaki / S'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Khaki / XL':('review27-28-f7', 'Khaki / XL'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Olivgrün / L':('review27-28-f7', 'Olivgrün / L'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Olivgrün / M':('review27-28-f7', 'Olivgrün / M'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Olivgrün / S':('review27-28-f7', 'Olivgrün / S'),
'Radtrikot Kurzarm Herren, Atmungsaktives schnelltrocknendes Rennrad Trikot - Olivgrün / XL':('review27-28-f7', 'Olivgrün / XL'),
'Rahmentasche Fahrrad Dreieckstasche 0.8L–1.4L - Blau / 0.8L':('review27-28-f8', 'Blau / 0.8L'),
'Rahmentasche Fahrrad Dreieckstasche 0.8L–1.4L - Blau / 1.4L':('review27-28-f8', 'Blau / 1.4L'),
'Rahmentasche Fahrrad Dreieckstasche 0.8L–1.4L - Rot / 0.8L':('review27-28-f8', 'Rot / 0.8L'),
'Rahmentasche Fahrrad Dreieckstasche 0.8L–1.4L - Rot / 1.4L':('review27-28-f8', 'Rot / 1.4L'),
'Rahmentasche Fahrrad Dreieckstasche 0.8L–1.4L - Schwarz / 0.8L':('review27-28-f8', 'Schwarz / 0.8L'),
'Rahmentasche Fahrrad Dreieckstasche 0.8L–1.4L - Schwarz / 1.4L':('review27-28-f8', 'Schwarz / 1.4L'),
'Rahmentasche mit Klettbandverschluss 1,9L - SketchRide Series - Blau':('review27-28-f9', 'Blau'),
'Rahmentasche mit Klettbandverschluss 1,9L - SketchRide Series - Rot':('review27-28-f9', 'Rot'),
'Rahmentasche mit Klettbandverschluss 1,9L - SketchRide Series - Schwarz':('review27-28-f9', 'Schwarz'),
'Rennrad Fahrradklingel 100dB für gebogene Lenker 22,2mm - Link':('review27-28-f10', 'Link'),
'Rennrad Fahrradklingel 100dB für gebogene Lenker 22,2mm - Link+Recht':('review27-28-f10', 'Link+Recht'),
'Rennrad Fahrradklingel 100dB für gebogene Lenker 22,2mm - Recht':('review27-28-f10', 'Recht'),
'Rennrad Fahrradklingel für gebogene Lenker 27-30 mm - Link':('review27-28-f11', 'Link'),
'Rennrad Fahrradklingel für gebogene Lenker 27-30 mm - Recht':('review27-28-f11', 'Recht'),
'Rennrad Fahrradklingel für gebogene Lenker 27-30 mm - Set (Link+Recht)':('review27-28-f11', 'Set (Link+Recht)'),
'Rennrad Fahrradschuhe – Carbonsohle T500 Kompatibel mit SPD-SL/Look KEO - Weiß / 41':('review27-28-f12', 'Weiß / 41'),
'Rennrad Fahrradschuhe – Carbonsohle T500 Kompatibel mit SPD-SL/Look KEO - Weiß / 42':('review27-28-f12', 'Weiß / 42'),
'Rennrad Fahrradschuhe – Carbonsohle T500 Kompatibel mit SPD-SL/Look KEO - Weiß / 43':('review27-28-f12', 'Weiß / 43'),
'Rennrad Fahrradschuhe – Carbonsohle T500 Kompatibel mit SPD-SL/Look KEO - Weiß / 44':('review27-28-f12', 'Weiß / 44'),
'Rennrad Fahrradschuhe – Carbonsohle T500 Kompatibel mit SPD-SL/Look KEO - Weiß / 45':('review27-28-f12', 'Weiß / 45'),
'Rennrad Fahrradschuhe – Carbonsohle T500 Kompatibel mit SPD-SL/Look KEO - Weiß / 46':('review27-28-f12', 'Weiß / 46'),
'Rennrad Socken, Atmungsaktive Fahrrad Socken mit Verstärkter Ferse & Rutschfestem Schaft 2 Paar - Schwarz / L':('review27-28-f13', 'Schwarz / L'),
'Rennrad Socken, Atmungsaktive Fahrrad Socken mit Verstärkter Ferse & Rutschfestem Schaft 2 Paar - Schwarz / M':('review27-28-f13', 'Schwarz / M'),
'Rennrad Socken, Atmungsaktive Fahrrad Socken mit Verstärkter Ferse & Rutschfestem Schaft 2 Paar - Schwarz / S':('review27-28-f13', 'Schwarz / S'),
'Rennrad Socken, Atmungsaktive Fahrrad Socken mit Verstärkter Ferse & Rutschfestem Schaft 2 Paar - Weiß / L':('review27-28-f13', 'Weiß / L'),
'Rennrad Socken, Atmungsaktive Fahrrad Socken mit Verstärkter Ferse & Rutschfestem Schaft 2 Paar - Weiß / M':('review27-28-f13', 'Weiß / M'),
'Rennrad Socken, Atmungsaktive Fahrrad Socken mit Verstärkter Ferse & Rutschfestem Schaft 2 Paar - Weiß / S':('review27-28-f13', 'Weiß / S'),
'RND - SHIMANO TIAGRA R4700 Rennrad - Braun / M(700C*440)':('review27-28-f14', 'Braun / M(700C*440)'),
'RND - SHIMANO TIAGRA R4700 Rennrad - Farbverlauf in Grün / L(700C*473)':('review27-28-f14', 'Farbverlauf in Grün / L(700C*473)'),
'RND - SHIMANO TIAGRA R4700 Rennrad - Farbverlauf in Grün / M(700C*440)':('review27-28-f14', 'Farbverlauf in Grün / M(700C*440)'),
'RND - SHIMANO TIAGRA R4700 Rennrad - Grau / L(700C*473)':('review27-28-f14', 'Grau / L(700C*473)'),
'RND - SHIMANO TIAGRA R4700 Rennrad - Grau / M(700C*440)':('review27-28-f14', 'Grau / M(700C*440)'),
'RND - SHIMANO TIAGRA R4700 Rennrad - Weiß / M(700C*440)':('review27-28-f14', 'Weiß / M(700C*440)'),
'ROAD TO SKY 100 % Wasserdicht Oberrohrtasche 1 L - Orange':('review27-28-f15', 'Orange'),
'ROAD TO SKY 100 % Wasserdicht Oberrohrtasche 1 L - Rot':('review27-28-f15', 'Rot'),
'ROAD TO SKY 100 % Wasserdicht Oberrohrtasche 1 L - Schwarz':('review27-28-f15', 'Schwarz'),
'ROAD TO SKY 100 % Wasserdicht Rahmentasche 1,7 L - Blau':('review27-28-f16', 'Blau'),
'ROAD TO SKY 100 % Wasserdicht Rahmentasche 1,7 L - Orange':('review27-28-f16', 'Orange'),
'ROAD TO SKY Damen Fahrradhose schnell trocknend Radlerhose 4D Sitzpolster - Asian Size 2XL (EU size XL)':('review29-30-f1', 'Asian Size 2XL (EU size XL)'),
'ROAD TO SKY Damen Fahrradhose schnell trocknend Radlerhose 4D Sitzpolster - Asian Size XL (EU size L)':('review29-30-f1', 'Asian Size XL (EU size L)'),
'ROAD TO SKY Damen Fahrradhose schnell trocknend Radlerhose 4D Sitzpolster - Asian Size XS (EU size XXS)':('review29-30-f1', 'Asian Size XS (EU size XXS)'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Dunkelbraun / 2XL':('review29-30-f2', 'Dunkelbraun / 2XL'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Dunkelbraun / L':('review29-30-f2', 'Dunkelbraun / L'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Dunkelbraun / M':('review29-30-f2', 'Dunkelbraun / M'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Dunkelbraun / S':('review29-30-f2', 'Dunkelbraun / S'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Dunkelbraun / XL':('review29-30-f2', 'Dunkelbraun / XL'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Dunkelbraun / XS':('review29-30-f2', 'Dunkelbraun / XS'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Dunkelbraun / XXS':('review29-30-f2', 'Dunkelbraun / XXS'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Erdgrau / 2XL':('review29-30-f2', 'Erdgrau / 2XL'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Erdgrau / L':('review29-30-f2', 'Erdgrau / L'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Erdgrau / XL':('review29-30-f2', 'Erdgrau / XL'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Erdgrau / XXS':('review29-30-f2', 'Erdgrau / XXS'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Pink-Orange / M':('review29-30-f2', 'Pink-Orange / M'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Pink-Orange / S':('review29-30-f2', 'Pink-Orange / S'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Pink-Orange / XS':('review29-30-f2', 'Pink-Orange / XS'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Weiß / 2XL':('review29-30-f2', 'Weiß / 2XL'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Weiß / L':('review29-30-f2', 'Weiß / L'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Weiß / M':('review29-30-f2', 'Weiß / M'),
'ROAD TO SKY Damen Kurzarm Fahrradtrikot Fahrrad Jersey für MTB & Rennrad - Weiß / XXS':('review29-30-f2', 'Weiß / XXS'),
'ROAD TO SKY Damen Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Lila / Asian Size S (EU size XS)':('review29-30-f3', 'Lila / Asian Size S (EU size XS)'),
'ROAD TO SKY Damen Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Lila / Asian Size XL (EU size L)':('review29-30-f3', 'Lila / Asian Size XL (EU size L)'),
'ROAD TO SKY Damen Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Lila / XS':('review29-30-f3', 'Lila / XS'),
'ROAD TO SKY Damen Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size S (EU size XS)':('review29-30-f3', 'Marineblau / Asian Size S (EU size XS)'),
'ROAD TO SKY Damen Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / XS':('review29-30-f3', 'Marineblau / XS'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Braun / Asian Size 2XL':('review29-30-f4', 'Braun / Asian Size 2XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Braun / Asian Size 3XL':('review29-30-f4', 'Braun / Asian Size 3XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Braun / Asian Size L':('review29-30-f4', 'Braun / Asian Size L'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Braun / Asian Size M':('review29-30-f4', 'Braun / Asian Size M'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Braun / Asian Size S':('review29-30-f4', 'Braun / Asian Size S'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Braun / Asian Size XL':('review29-30-f4', 'Braun / Asian Size XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Braun / Asian Size XS':('review29-30-f4', 'Braun / Asian Size XS'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Hellbraun / Asian Size 2XL':('review29-30-f4', 'Hellbraun / Asian Size 2XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Hellbraun / Asian Size 3XL':('review29-30-f4', 'Hellbraun / Asian Size 3XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Lila / Asian Size 2XL (EU size XL)':('review29-30-f4', 'Lila / Asian Size 2XL (EU size XL)'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Lila / Asian Size S (EU size XS)':('review29-30-f4', 'Lila / Asian Size S (EU size XS)'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size 2XL (EU size XL)':('review29-30-f4', 'Marineblau / Asian Size 2XL (EU size XL)'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size L (EU size M)':('review29-30-f4', 'Marineblau / Asian Size L (EU size M)'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size M (EU size S)':('review29-30-f4', 'Marineblau / Asian Size M (EU size S)'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size S (EU size XS)':('review29-30-f4', 'Marineblau / Asian Size S (EU size XS)'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size XL (EU size L)':('review29-30-f4', 'Marineblau / Asian Size XL (EU size L)'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / XS':('review29-30-f4', 'Marineblau / XS'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Rosa / Asian Size 2XL':('review29-30-f4', 'Rosa / Asian Size 2XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Rosa / Asian Size 3XL':('review29-30-f4', 'Rosa / Asian Size 3XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Rosa / Asian Size L':('review29-30-f4', 'Rosa / Asian Size L'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Rosa / Asian Size M':('review29-30-f4', 'Rosa / Asian Size M'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Rosa / Asian Size S':('review29-30-f4', 'Rosa / Asian Size S'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Rosa / Asian Size XL':('review29-30-f4', 'Rosa / Asian Size XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Rosa / Asian Size XS':('review29-30-f4', 'Rosa / Asian Size XS'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Weiß / Asian Size 2XL':('review29-30-f4', 'Weiß / Asian Size 2XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Weiß / Asian Size 3XL':('review29-30-f4', 'Weiß / Asian Size 3XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Weiß / Asian Size XL':('review29-30-f4', 'Weiß / Asian Size XL'),
'ROAD TO SKY Damen Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Weiß / Asian Size XS':('review29-30-f4', 'Weiß / Asian Size XS'),
'Road to Sky Damen Ultra-Leichtweste | ROCKBROS - Blau / Asian Size L (EU size M)':('review29-30-f5', 'Blau / Asian Size L (EU size M)'),
'Road to Sky Damen Ultra-Leichtweste | ROCKBROS - Blau / Asian Size XS (EU size XXS)':('review29-30-f5', 'Blau / Asian Size XS (EU size XXS)'),
'Road To Sky Fahrrad Handschuhe Frühling Sommer - Blau / L':('review29-30-f6', 'Blau / L'),
'Road To Sky Fahrrad Handschuhe Frühling Sommer - Blau / M':('review29-30-f6', 'Blau / M'),
'Road To Sky Fahrrad Handschuhe Frühling Sommer - Grün / XL':('review29-30-f6', 'Grün / XL'),
'ROAD TO SKY Fahrradhandschuhe Atmungsaktiv mit Touchscreen Sommer/Frühling - Blau / L':('review29-30-f7', 'Blau / L'),
'ROAD TO SKY Fahrradhandschuhe Atmungsaktiv mit Touchscreen Sommer/Frühling - Blau / M':('review29-30-f7', 'Blau / M'),
'ROAD TO SKY Fahrradhandschuhe Atmungsaktiv mit Touchscreen Sommer/Frühling - Grün / L':('review29-30-f7', 'Grün / L'),
'ROAD TO SKY Fahrradhandschuhe Atmungsaktiv mit Touchscreen Sommer/Frühling - Grün / M':('review29-30-f7', 'Grün / M'),
'ROAD TO SKY Fahrradhandschuhe Atmungsaktiv mit Touchscreen Sommer/Frühling - Schwarz / M':('review29-30-f7', 'Schwarz / M'),
'ROAD TO SKY Fahrradhandschuhe Atmungsaktiv mit Touchscreen Sommer/Frühling - Weiß / XL':('review29-30-f7', 'Weiß / XL'),
'ROAD TO SKY Fahrradhandschuhe Halbfinger - TLS005 - M':('review29-30-f8', 'M'),
'ROAD TO SKY Fahrradhandschuhe Halbfinger - TLS005 - XL':('review29-30-f8', 'XL'),
'ROAD TO SKY Fahrradhandschuhe Halbfinger SBR Polsterung atmungsaktiv rutschfest - Weiß / M':('review29-30-f9', 'Weiß / M'),
'ROAD TO SKY Fahrradhandschuhe Halbfinger SBR Polsterung atmungsaktiv rutschfest - Weiß / XL':('review29-30-f9', 'Weiß / XL'),
'ROAD TO SKY Fahrradhandschuhe mit Touchscreen Atmungsaktiv Herren/Damen - Blau / M':('review29-30-f10', 'Blau / M'),
'ROAD TO SKY Fahrradhandschuhe mit Touchscreen Atmungsaktiv Herren/Damen - Grün / L':('review29-30-f10', 'Grün / L'),
'ROAD TO SKY Fahrradhandschuhe mit Touchscreen Atmungsaktiv Herren/Damen - Schwarz / L':('review29-30-f10', 'Schwarz / L'),
'ROAD TO SKY Fahrradhandschuhe mit Touchscreen Atmungsaktiv Herren/Damen - Schwarz / M':('review29-30-f10', 'Schwarz / M'),
'ROAD TO SKY Fahrradhandschuhe mit Touchscreen Atmungsaktiv Herren/Damen - Weiß / L':('review29-30-f10', 'Weiß / L'),
'ROAD TO SKY Fahrradhandschuhe mit Touchscreen Atmungsaktiv Herren/Damen - Weiß / M':('review29-30-f10', 'Weiß / M'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Gelb / L':('review29-30-f11', 'Gelb / L'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Gelb / M':('review29-30-f11', 'Gelb / M'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Gelb / XL':('review29-30-f11', 'Gelb / XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Grau / 3XL':('review29-30-f11', 'Grau / 3XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Grau / 4XL':('review29-30-f11', 'Grau / 4XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Grau / L':('review29-30-f11', 'Grau / L'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Grün / 2XL':('review29-30-f11', 'Grün / 2XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Grün / 4XL':('review29-30-f11', 'Grün / 4XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Grün / M':('review29-30-f11', 'Grün / M'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Grün / XL':('review29-30-f11', 'Grün / XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Orange / 2XL':('review29-30-f11', 'Orange / 2XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Orange / 4XL':('review29-30-f11', 'Orange / 4XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Orange / L':('review31-f1', 'Orange / L'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Orange / M':('review31-f1', 'Orange / M'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Schwarz / 3XL':('review31-f1', 'Schwarz / 3XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Schwarz / 4XL':('review31-f1', 'Schwarz / 4XL'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Schwarz / L':('review31-f1', 'Schwarz / L'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Schwarz / M':('review31-f1', 'Schwarz / M'),
'ROAD TO SKY Fahrradjacke Winddicht Atmungsaktiv für MTB & Rennrad - Schwarz / XL':('review31-f1', 'Schwarz / XL'),
'Road to Sky Fahrradsocken Schnelltrocknende Atmungsaktive - Schwarz / L（44-47）':('review31-f2', 'Schwarz / L（44-47）'),
'Road to Sky Fahrradsocken Schnelltrocknende Atmungsaktive - Schwarz / M（41-44）':('review31-f2', 'Schwarz / M（41-44）'),
'Road to Sky Fahrradsocken Schnelltrocknende Atmungsaktive - Schwarz / S（37-41）':('review31-f2', 'Schwarz / S（37-41）'),
'Road to Sky Fahrradsocken Schnelltrocknende Atmungsaktive - Weiß / L（44-47）':('review31-f2', 'Weiß / L（44-47）'),
'Road to Sky Fahrradsocken Schnelltrocknende Atmungsaktive - Weiß / M（41-44）':('review31-f2', 'Weiß / M（41-44）'),
'Road to Sky Fahrradsocken Schnelltrocknende Atmungsaktive - Weiß / S（37-41）':('review31-f2', 'Weiß / S（37-41）'),
'ROAD TO SKY Gepäckträgertasche Komprimierbar - Grau':('review31-f3', 'Grau'),
'ROAD TO SKY Gepäckträgertasche Komprimierbar - Schwarz':('review31-f3', 'Schwarz'),
'ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke - Armeegrün / EU S / Asien M':('review31-f4', 'Armeegrün / EU S / Asien M'),
'ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke - Khaki / EU L / Asien XL':('review31-f4', 'Khaki / EU L / Asien XL'),
'ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke - Khaki / EU M / Asien L':('review31-f4', 'Khaki / EU M / Asien L'),
'ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke - Khaki / EU S / Asien M':('review31-f4', 'Khaki / EU S / Asien M'),
'ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke - Khaki / EU XL / Asien 2XL':('review31-f4', 'Khaki / EU XL / Asien 2XL'),
'ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke - Orange / EU L / Asien XL':('review31-f4', 'Orange / EU L / Asien XL'),
'ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke - Orange / EU S / Asien M':('review31-f4', 'Orange / EU S / Asien M'),
'ROAD TO SKY Herren Fahrrad Ärmellos Weste Winddichte Fahrradjacke - Schwarz / EU XS / Asien S':('review31-f4', 'Schwarz / EU XS / Asien S'),
'ROAD TO SKY Herren Fahrradhose atmungsaktive Radlerhose mit 4D Sitzpolster - Asian Size M (EU size S)':('review31-f5', 'Asian Size M (EU size S)'),
'ROAD TO SKY Herren Fahrradhose atmungsaktive Radlerhose mit 4D Sitzpolster - Asian Size S (EU size XS)':('review31-f5', 'Asian Size S (EU size XS)'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Grün / EU L / Asien XL':('review31-f6', 'Grün / EU L / Asien XL'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Grün / EU M / Asien L':('review31-f6', 'Grün / EU M / Asien L'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Grün / EU S / Asien M':('review31-f6', 'Grün / EU S / Asien M'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Grün / EU XL / Asien 2XL':('review31-f6', 'Grün / EU XL / Asien 2XL'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Grün / EU XS / Asien S':('review31-f6', 'Grün / EU XS / Asien S'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Schwarz / EU L / Asien XL':('review31-f6', 'Schwarz / EU L / Asien XL'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Schwarz / EU S / Asien M':('review31-f6', 'Schwarz / EU S / Asien M'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Schwarz / EU XL / Asien 2XL':('review31-f6', 'Schwarz / EU XL / Asien 2XL'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Weiß / EU M / Asien L':('review31-f6', 'Weiß / EU M / Asien L'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Weiß / EU S / Asien M':('review31-f6', 'Weiß / EU S / Asien M'),
'ROAD TO SKY Herren Fahrradjacke Ärmellose Weste Laufweste Atmungsaktiv - Weiß / EU XL / Asien 2XL':('review31-f6', 'Weiß / EU XL / Asien 2XL'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Armeegrün / Asian Size 4XL (EU size 3XL)':('review31-f7', 'Armeegrün / Asian Size 4XL (EU size 3XL)'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Armeegrün / Asian Size S (EU size XS)':('review31-f7', 'Armeegrün / Asian Size S (EU size XS)'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size 2XL (EU size XL)':('review31-f7', 'Marineblau / Asian Size 2XL (EU size XL)'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size 3XL (EU size 2XL)':('review31-f7', 'Marineblau / Asian Size 3XL (EU size 2XL)'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size 4XL (EU size 3XL)':('review31-f7', 'Marineblau / Asian Size 4XL (EU size 3XL)'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size M (EU size S)':('review31-f7', 'Marineblau / Asian Size M (EU size S)'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size S (EU size XS)':('review31-f7', 'Marineblau / Asian Size S (EU size XS)'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Jersey für MTB & Rennrad - Blau / L':('review31-f8', 'Blau / L'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Jersey für MTB & Rennrad - Blau / S':('review31-f8', 'Blau / S'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Jersey für MTB & Rennrad - Gelb / S':('review31-f8', 'Gelb / S'),
'ROAD TO SKY Herren Kurzarm-Radtrikot Jersey für MTB & Rennrad - Gelb / XL':('review31-f8', 'Gelb / XL'),
'ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Armeegrün / Asian Size 2XL (EU size XL)':('review31-f9', 'Armeegrün / Asian Size 2XL (EU size XL)'),
'ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Armeegrün / Asian Size 3XL (EU size 2XL)':('review31-f9', 'Armeegrün / Asian Size 3XL (EU size 2XL)'),
'ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Armeegrün / Asian Size 4XL (EU size 3XL)':('review31-f9', 'Armeegrün / Asian Size 4XL (EU size 3XL)'),
'ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Armeegrün / Asian Size S (EU size XS)':('review31-f9', 'Armeegrün / Asian Size S (EU size XS)'),
'ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size 2XL (EU size XL)':('review31-f9', 'Marineblau / Asian Size 2XL (EU size XL)'),
'ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size 3XL (EU size 2XL)':('review31-f9', 'Marineblau / Asian Size 3XL (EU size 2XL)'),
'ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size 4XL (EU size 3XL)':('review31-f9', 'Marineblau / Asian Size 4XL (EU size 3XL)'),
'ROAD TO SKY Herren Langarm-Radtrikot Fahrrad Jersey für MTB & Rennrad - Marineblau / Asian Size XL (EU size L)':('review31-f9', 'Marineblau / Asian Size XL (EU size L)'),
'ROAD TO SKY Herren Langarm-Radtrikot Jersey für MTB & Rennrad - L':('review31-f10', 'L'),
'ROAD TO SKY Herren Langarm-Radtrikot Jersey für MTB & Rennrad - M':('review31-f10', 'M'),
'ROAD TO SKY Herren Langarm-Radtrikot Jersey für MTB & Rennrad - S':('review31-f10', 'S'),
'ROAD TO SKY Herren Langarm-Radtrikot Jersey für MTB & Rennrad - XL':('review31-f10', 'XL'),
'ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen - Grau / L':('review31-f11', 'Grau / L'),
'ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen - Grau / M':('review31-f11', 'Grau / M'),
'ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen - Grau / XL':('review31-f11', 'Grau / XL'),
'ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen - Grün / L':('review31-f11', 'Grün / L'),
'ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen - Grün / M':('review31-f11', 'Grün / M'),
'ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen - Grün / S':('review31-f11', 'Grün / S'),
'ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen - Grün / XL':('review31-f11', 'Grün / XL'),
'ROAD TO SKY Herren Radtrikot Kurzarm mit Taschen - Rotbraun / S':('review31-f11', 'Rotbraun / S'),
'ROAD TO SKY Herren Träger-Radhose gepolstert, Fahrradhose Kurz mit Reflektoren im Sommer - 3XL':('review31-f12', '3XL'),
'ROAD TO SKY Herren Träger-Radhose gepolstert, Fahrradhose Kurz mit Reflektoren im Sommer - S':('review31-f12', 'S'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Braun / Asian Size 2XL (EU size XL)':('review31-f13', 'Braun / Asian Size 2XL (EU size XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Braun / Asian Size 3XL (EU size 2XL)':('review31-f13', 'Braun / Asian Size 3XL (EU size 2XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Braun / Asian Size 4XL (EU size 3XL)':('review31-f13', 'Braun / Asian Size 4XL (EU size 3XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Braun / Asian Size L (EU size M)':('review31-f13', 'Braun / Asian Size L (EU size M)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Braun / Asian Size M (EU size S)':('review31-f13', 'Braun / Asian Size M (EU size S)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Braun / Asian Size S (EU size XS)':('review31-f13', 'Braun / Asian Size S (EU size XS)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Braun / Asian Size XL (EU size L)':('review31-f13', 'Braun / Asian Size XL (EU size L)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Grün / Asian Size 3XL (EU size 2XL)':('review31-f13', 'Grün / Asian Size 3XL (EU size 2XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Grün / Asian Size 4XL (EU size 3XL)':('review31-f13', 'Grün / Asian Size 4XL (EU size 3XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Grün / Asian Size S (EU size XS)':('review31-f13', 'Grün / Asian Size S (EU size XS)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Orange / Asian Size 2XL (EU size XL)':('review31-f13', 'Orange / Asian Size 2XL (EU size XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Orange / Asian Size 3XL (EU size 2XL)':('review31-f13', 'Orange / Asian Size 3XL (EU size 2XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Orange / Asian Size L (EU size M)':('review31-f13', 'Orange / Asian Size L (EU size M)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Orange / Asian Size M (EU size S)':('review31-f13', 'Orange / Asian Size M (EU size S)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Orange / Asian Size S (EU size XS)':('review31-f13', 'Orange / Asian Size S (EU size XS)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Orange / Asian Size XL (EU size L)':('review31-f13', 'Orange / Asian Size XL (EU size L)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Schwarz / Asian Size 3XL (EU size 2XL)':('review31-f13', 'Schwarz / Asian Size 3XL (EU size 2XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Schwarz / Asian Size 4XL (EU size 3XL)':('review31-f13', 'Schwarz / Asian Size 4XL (EU size 3XL)'),
'Road to Sky Herren Ultra-Leichtweste | ROCKBROS - Schwarz / Asian Size S (EU size XS)':('review31-f13', 'Schwarz / Asian Size S (EU size XS)'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Braun / 2XL':('review31-f14', 'Braun / 2XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Braun / 3XL':('review31-f14', 'Braun / 3XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Braun / L':('review31-f14', 'Braun / L'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Braun / M':('review31-f14', 'Braun / M'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Braun / S':('review33-f1', 'Braun / S'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Braun / XL':('review33-f1', 'Braun / XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Erdgrau / 3XL':('review33-f1', 'Erdgrau / 3XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Erdgrau / L':('review33-f1', 'Erdgrau / L'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Erdgrau / M':('review33-f1', 'Erdgrau / M'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Erdgrau / S':('review33-f1', 'Erdgrau / S'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Erdgrau/Braun - Erdgrau / XL':('review33-f1', 'Erdgrau / XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Blau / EU 3XL /Asien 4XL':('review33-f2', 'Blau / EU 3XL /Asien 4XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Blau / EU L /Asien XL':('review33-f2', 'Blau / EU L /Asien XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Blau / EU M /Asien L':('review33-f2', 'Blau / EU M /Asien L'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Blau / EU S /Asien M':('review33-f2', 'Blau / EU S /Asien M'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Blau / EU XL /Asien 2XL':('review33-f2', 'Blau / EU XL /Asien 2XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Gelb / EU 2XL /Asien 3XL':('review33-f2', 'Gelb / EU 2XL /Asien 3XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Gelb / EU 3XL /Asien 4XL':('review33-f2', 'Gelb / EU 3XL /Asien 4XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Gelb / EU L /Asien XL':('review33-f2', 'Gelb / EU L /Asien XL'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Gelb / EU M /Asien L':('review33-f2', 'Gelb / EU M /Asien L'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Gelb / EU S /Asien M':('review33-f2', 'Gelb / EU S /Asien M'),
'ROAD TO SKY Langarm-Radtrikot Herren Jersey Gelb/Blau - Gelb / EU XL /Asien 2XL':('review33-f2', 'Gelb / EU XL /Asien 2XL'),
'ROAD TO SKY Magnetische Oberrohrtasche 100 % Wasserdicht - 0.6L':('review33-f3', '0.6L'),
'ROAD TO SKY Magnetische Oberrohrtasche 100 % Wasserdicht - 0.9L':('review33-f3', '0.9L'),
'ROAD TO SKY Photochrome Fahrradbrille UV400 Schutz Verstellbare Nasenpads - Rosa':('review33-f4', 'Rosa'),
'ROAD TO SKY Photochrome Fahrradbrille UV400 Schutz Verstellbare Nasenpads - Weiß':('review33-f4', 'Weiß'),
'ROAD TO SKY Reflektierende 30120043 Fahrrad 2L Dreieckstasche - Armeegrün':('review33-f5', 'Armeegrün'),
'ROAD TO SKY Reflektierende 30120043 Fahrrad 2L Dreieckstasche - Schwarz':('review33-f5', 'Schwarz'),
'ROAD TO SKY Reflektierende 30120043 Fahrrad 2L Dreieckstasche - Weiß':('review33-f5', 'Weiß'),
'ROAD TO SKY Reflektierende Wasserabweisende Fahrrad Oberrohrtasche - Armeegrün':('review33-f6', 'Armeegrün'),
'ROAD TO SKY Reflektierende Wasserabweisende Fahrrad Oberrohrtasche - Leinengrau':('review33-f6', 'Leinengrau'),
'ROAD TO SKY Reflektierende Wasserabweisende Fahrrad Oberrohrtasche - Orange':('review33-f6', 'Orange'),
'ROAD TO SKY Reflektierende Wasserabweisende Fahrrad Oberrohrtasche - Schwarz':('review33-f6', 'Schwarz'),
'ROAD TO SKY Reflektierende Wasserabweisende Fahrrad Oberrohrtasche - Weiß':('review33-f6', 'Weiß'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Blau / L':('review33-f7', 'Blau / L'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Blau / M':('review33-f7', 'Blau / M'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Blau / S':('review33-f7', 'Blau / S'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Grün / M':('review33-f7', 'Grün / M'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Grün / S':('review33-f7', 'Grün / S'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Schwarz / L':('review33-f7', 'Schwarz / L'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Schwarz / M':('review33-f7', 'Schwarz / M'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Schwarz / S':('review33-f7', 'Schwarz / S'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Violett / L':('review33-f7', 'Violett / L'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Violett / M':('review33-f7', 'Violett / M'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Violett / S':('review33-f7', 'Violett / S'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Weiß / L':('review33-f7', 'Weiß / L'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Weiß / M':('review33-f7', 'Weiß / M'),
'ROAD TO SKY Sportsocken Baumwolle Atmungsaktive Laufsocken für MTB & Rennrad - Weiß / S':('review33-f7', 'Weiß / S'),
'ROAD TO SKY wasserabweisend reflektierende Fahrradlenkertasche - Schwarz':('review33-f8', 'Schwarz'),
'ROAD TO SKY wasserabweisend reflektierende Fahrradlenkertasche - Weiß':('review33-f8', 'Weiß'),
'ROAD TO SKY wasserabweisend Reflektierende Zylindrische Lenkertasche - Armeegrün':('review33-f9', 'Armeegrün'),
'ROAD TO SKY wasserabweisend Reflektierende Zylindrische Lenkertasche - Leinengrau':('review33-f9', 'Leinengrau'),
'ROAD TO SKY wasserabweisend Reflektierende Zylindrische Lenkertasche - Orange':('review33-f9', 'Orange'),
'ROAD TO SKY wasserabweisend Reflektierende Zylindrische Lenkertasche - Schwarz':('review33-f9', 'Schwarz'),
'ROAD TO SKY wasserabweisend Reflektierende Zylindrische Lenkertasche - Weiß':('review33-f9', 'Weiß'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Grau / 2XL':('review33-f10', 'Grau / 2XL'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Grau / L':('review33-f10', 'Grau / L'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Grau / M':('review33-f10', 'Grau / M'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Grau / S':('review33-f10', 'Grau / S'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Grau / XL':('review33-f10', 'Grau / XL'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Grau / XS':('review33-f10', 'Grau / XS'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Schwarz / 2XL':('review33-f10', 'Schwarz / 2XL'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Schwarz / L':('review33-f10', 'Schwarz / L'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Schwarz / M':('review33-f10', 'Schwarz / M'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Schwarz / S':('review33-f10', 'Schwarz / S'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Schwarz / XL':('review33-f10', 'Schwarz / XL'),
'ROAD TO SKY Ärmelloses Merino Fahrrad Unterhemd, Wärmendes Funktionsshirt aus Merinowolle - Schwarz / XS':('review33-f10', 'Schwarz / XS'),
'Road-to-Sky Herren-Radlerhose mit Trägern - Asian Size 2XL (EU size XL)':('review33-f11', 'Asian Size 2XL (EU size XL)'),
'Road-to-Sky Herren-Radlerhose mit Trägern - Asian Size 3XL (EU size 2XL)':('review33-f11', 'Asian Size 3XL (EU size 2XL)'),
'Road-to-Sky Herren-Radlerhose mit Trägern - Asian Size 4XL (EU size 3XL)':('review33-f11', 'Asian Size 4XL (EU size 3XL)'),
'Road-to-Sky Herren-Radlerhose mit Trägern - Asian Size M (EU size S)':('review33-f11', 'Asian Size M (EU size S)'),
'Road-to-Sky Herren-Radlerhose mit Trägern - Asian Size S (EU size XS)':('review33-f11', 'Asian Size S (EU size XS)'),
'Road-to-Sky Herren-Radlerhose mit Trägern - Asian Size XL (EU size L)':('review33-f11', 'Asian Size XL (EU size L)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Grün / Asian Size M (EU size S)':('review33-f12', 'Grün / Asian Size M (EU size S)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Grün / Asian Size S (EU size XS)':('review33-f12', 'Grün / Asian Size S (EU size XS)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Grün / Asian Size XS (EU size XXS)':('review33-f12', 'Grün / Asian Size XS (EU size XXS)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Orange / Asian Size M (EU size S)':('review33-f12', 'Orange / Asian Size M (EU size S)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Orange / Asian Size S (EU size XS)':('review33-f12', 'Orange / Asian Size S (EU size XS)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Orange / Asian Size XS (EU size XXS)':('review33-f12', 'Orange / Asian Size XS (EU size XXS)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Schwarz / Asian Size 2XL (EU size XL)':('review33-f12', 'Schwarz / Asian Size 2XL (EU size XL)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Schwarz / Asian Size S (EU size XS)':('review33-f12', 'Schwarz / Asian Size S (EU size XS)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Schwarz / Asian Size XL (EU size L)':('review33-f12', 'Schwarz / Asian Size XL (EU size L)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Schwarz / Asian Size XS (EU size XXS)':('review33-f12', 'Schwarz / Asian Size XS (EU size XXS)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Weiß / Asian Size M (EU size S)':('review33-f12', 'Weiß / Asian Size M (EU size S)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Weiß / Asian Size S (EU size XS)':('review33-f12', 'Weiß / Asian Size S (EU size XS)'),
'Road-to-Sky Radsport-Baselayer Kurzarm – Atmungsaktives Funktionsshirt - Weiß / Asian Size XS (EU size XXS)':('review33-f12', 'Weiß / Asian Size XS (EU size XXS)'),
'ROCKBROS 100 % wasserdichte Transporttaschen mit Netztasche 27L - Gelb / 1 Paar':('review33-f13', 'Gelb / 1 Paar'),
'ROCKBROS 100 % wasserdichte Transporttaschen mit Netztasche 27L - Schwarz / 1 Paar':('review33-f13', 'Schwarz / 1 Paar'),
'ROCKBROS 100dB Versteckte Fahrradklingel Regenfest und Rostfrei - Blau':('review33-f14', 'Blau'),
'ROCKBROS 100dB Versteckte Fahrradklingel Regenfest und Rostfrei - Schwarz':('review33-f14', 'Schwarz'),
'ROCKBROS 100dB Versteckte Fahrradklingel Regenfest und Rostfrei - Transparent':('review33-f14', 'Transparent'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Paar / Blau Lila':('review33-f15', '1 Paar / Blau Lila'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Paar / Rot Gelb':('review33-f15', '1 Paar / Rot Gelb'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Paar / Schwarz':('review35-f1', '1 Paar / Schwarz'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Paar / Schwarz Blau':('review35-f1', '1 Paar / Schwarz Blau'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Paar / Schwarz Rot':('review35-f1', '1 Paar / Schwarz Rot'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Stück / Blau Lila':('review35-f1', '1 Stück / Blau Lila'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Stück / Rot Gelb':('review35-f1', '1 Stück / Rot Gelb'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Stück / Schwarz':('review35-f1', '1 Stück / Schwarz'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Stück / Schwarz Blau':('review35-f1', '1 Stück / Schwarz Blau'),
'ROCKBROS 35g Leicht PC Fahrrad Flaschenhalter - 1 Stück / Schwarz Rot':('review35-f1', '1 Stück / Schwarz Rot'),
'ROCKBROS Alu Universal Flaschenhalter Adapter für Fahrrad und Motorrad - 1 Paar':('review35-f2', '1 Paar'),
'ROCKBROS Alu Universal Flaschenhalter Adapter für Fahrrad und Motorrad - 1 Stück':('review35-f2', '1 Stück'),
'ROCKBROS Aluminium Platform Pedale 9/16 Zoll für MTB E-Bike Stadtrad - Blau':('review35-f3', 'Blau'),
'ROCKBROS Aluminium Platform Pedale 9/16 Zoll für MTB E-Bike Stadtrad - Rot':('review35-f3', 'Rot'),
'ROCKBROS Aluminium Platform Pedale 9/16 Zoll für MTB E-Bike Stadtrad - Schwarz':('review35-f3', 'Schwarz'),
'ROCKBROS Aluminium Platform Pedale 9/16 Zoll für MTB E-Bike Stadtrad - Ti':('review35-f3', 'Ti'),
'ROCKBROS Aluminium Platform Pedale 9/16 Zoll für MTB E-Bike Stadtrad - Violett':('review35-f3', 'Violett'),
'ROCKBROS Armlinge Arm Sleeve Sonnenschutz Kühles Gefühl Schnell Trocknend - Rosa / L':('review35-f4', 'Rosa / L'),
'ROCKBROS Armlinge Arm Sleeve Sonnenschutz Kühles Gefühl Schnell Trocknend - Rosa / XL':('review35-f4', 'Rosa / XL'),
'ROCKBROS Armlinge Arm Sleeve Sonnenschutz Kühles Gefühl Schnell Trocknend - Schwarz / L':('review35-f4', 'Schwarz / L'),
'ROCKBROS Armlinge Arm Sleeve Sonnenschutz Kühles Gefühl Schnell Trocknend - Schwarz / S':('review35-f4', 'Schwarz / S'),
'ROCKBROS Armlinge Arm Sleeve Sonnenschutz Kühles Gefühl Schnell Trocknend - Schwarz / XL':('review35-f4', 'Schwarz / XL'),
'ROCKBROS Armlinge Arm Sleeve Sonnenschutz Kühles Gefühl Schnell Trocknend - Weiß / L':('review35-f4', 'Weiß / L'),
'ROCKBROS Armlinge Winter Armwärmer für Radsport Wandern Laufen Outdoor - 3XL':('review35-f5', '3XL'),
'ROCKBROS Armlinge Winter Armwärmer für Radsport Wandern Laufen Outdoor - XL':('review35-f5', 'XL'),
'ROCKBROS Balaclava Winter Skimaske Warm Sturmmaske Unisex Einheitsgröße - Grau':('review35-f6', 'Grau'),
'ROCKBROS Balaclava Winter Skimaske Warm Sturmmaske Unisex Einheitsgröße - Schwarz':('review35-f6', 'Schwarz'),
'ROCKBROS Balaclava Winter Thermal Fahrrad Vollgesichtsmaske Sturmmaske - Schwarz Grau':('review35-f7', 'Schwarz Grau'),
'ROCKBROS Balaclava Winter Thermal Fahrrad Vollgesichtsmaske Sturmmaske - Schwarz Orange':('review35-f7', 'Schwarz Orange'),
'ROCKBROS Beheizbare Fahrradjacke mit Typ-C-Anschluss - Weiß / L':('review35-f8', 'Weiß / L'),
'ROCKBROS Beheizbare Fahrradjacke mit Typ-C-Anschluss - Weiß / M':('review35-f8', 'Weiß / M'),
'ROCKBROS Beheizbare Fahrradjacke mit Typ-C-Anschluss - Weiß / S':('review35-f8', 'Weiß / S'),
'ROCKBROS Classic Brass Fahrradklingel Mini Fahrradglocken 1-2 Ringtone - ein Ton-Schwarz':('review35-f9', 'ein Ton-Schwarz'),
'ROCKBROS Classic Brass Fahrradklingel Mini Fahrradglocken 1-2 Ringtone - zwei Töne-Golden':('review35-f9', 'zwei Töne-Golden'),
'ROCKBROS Classic Brass Fahrradklingel Mini Fahrradglocken 1-2 Ringtone - zwei Töne-Silber':('review35-f9', 'zwei Töne-Silber'),
'ROCKBROS Dachträger Adapter - 12*100 MM':('review35-f10', '12*100 MM'),
'ROCKBROS Dachträger Adapter - 15*100 MM':('review35-f10', '15*100 MM'),
'ROCKBROS Dachträger Adapter - 15*110 MM':('review35-f10', '15*110 MM'),
'ROCKBROS Dachträger Adapter - 20*110 MM':('review35-f10', '20*110 MM'),
'ROCKBROS Dachträger Adapter - 9*100 MM':('review35-f10', '9*100 MM'),
'ROCKBROS Damen Radunterhose Atmungsaktive 4D Gepolsterte Radlerhose Elastisch - EU L / Asien XL':('review35-f11', 'EU L / Asien XL'),
'ROCKBROS Damen Radunterhose Atmungsaktive 4D Gepolsterte Radlerhose Elastisch - EU M / Asien L':('review35-f11', 'EU M / Asien L'),
'ROCKBROS Damen Radunterhose Atmungsaktive 4D Gepolsterte Radlerhose Elastisch - EU S / Asien M':('review35-f11', 'EU S / Asien M'),
'ROCKBROS Damen Radunterhose Atmungsaktive 4D Gepolsterte Radlerhose Elastisch - EU XL / Asien 2XL':('review35-f11', 'EU XL / Asien 2XL'),
'ROCKBROS Damen Radunterhose Atmungsaktive 4D Gepolsterte Radlerhose Elastisch - EU XS / Asien S':('review35-f11', 'EU XS / Asien S'),
'ROCKBROS Damen Radunterhose mit 3D Gepolsterte Radlerhose Atmungsaktiv - EU L / Asien XL':('review35-f12', 'EU L / Asien XL'),
'ROCKBROS Damen Radunterhose mit 3D Gepolsterte Radlerhose Atmungsaktiv - EU M / Asien L':('review35-f12', 'EU M / Asien L'),
'ROCKBROS Damen Radunterhose mit 3D Gepolsterte Radlerhose Atmungsaktiv - EU S / Asien M':('review35-f12', 'EU S / Asien M'),
'ROCKBROS Damen Radunterhose mit 3D Gepolsterte Radlerhose Atmungsaktiv - EU XS / Asien S':('review35-f12', 'EU XS / Asien S'),
'ROCKBROS Elektrische Beheizte Weste mit 3 Temperaturstufen für Herren/Damen - EU size 2XL (Asian Size 3XL)':('review35-f13', 'EU size 2XL (Asian Size 3XL)'),
'ROCKBROS Elektrische Beheizte Weste mit 3 Temperaturstufen für Herren/Damen - EU size L (Asian Size XL)':('review35-f13', 'EU size L (Asian Size XL)'),
'ROCKBROS Elektrische Beheizte Weste mit 3 Temperaturstufen für Herren/Damen - EU size M (Asian Size L)':('review35-f13', 'EU size M (Asian Size L)'),
'ROCKBROS Elektrische Beheizte Weste mit 3 Temperaturstufen für Herren/Damen - EU size S (Asian Size M)':('review35-f13', 'EU size S (Asian Size M)'),
'ROCKBROS Elektrische Beheizte Weste mit 3 Temperaturstufen für Herren/Damen - EU size XL (Asian Size 2XL)':('review35-f13', 'EU size XL (Asian Size 2XL)'),
'ROCKBROS Erwachsene Profi-Sporthandschuhe Atmungsaktiv Elastisch - L':('review35-f14', 'L'),
'ROCKBROS Erwachsene Profi-Sporthandschuhe Atmungsaktiv Elastisch - S':('review35-f14', 'S'),
'ROCKBROS Erwachsene Profi-Sporthandschuhe Atmungsaktiv Elastisch - XL':('review35-f14', 'XL'),
'ROCKBROS Fahrrad Beinlinge Warm Rutschfeste Winter Knieschützer Herren Damen - L':('review35-f15', 'L'),
'ROCKBROS Fahrrad Beinlinge Warm Rutschfeste Winter Knieschützer Herren Damen - M':('review35-f15', 'M'),
'ROCKBROS Fahrrad Beinlinge Warm Rutschfeste Winter Knieschützer Herren Damen - S':('review35-f15', 'S'),
'ROCKBROS Fahrrad Beinlinge Warm Rutschfeste Winter Knieschützer Herren Damen - XL':('review35-f15', 'XL'),
'ROCKBROS Fahrrad Bügelschloss für Fahrräder & Motorräder aus legiertem - Rot / Bügelschloss':('review35-f16', 'Rot / Bügelschloss'),
'ROCKBROS Fahrrad Bügelschloss für Fahrräder & Motorräder aus legiertem - Rot / Bügelschloss+1.2 M Stahlkabel':('review35-f16', 'Rot / Bügelschloss+1.2 M Stahlkabel'),
'ROCKBROS Fahrrad Bügelschloss für Fahrräder & Motorräder aus legiertem - Schwarz / Bügelschloss':('review35-f16', 'Schwarz / Bügelschloss'),
'ROCKBROS Fahrrad Bügelschloss für Fahrräder & Motorräder aus legiertem - Schwarz / Bügelschloss+1.2 M Stahlkabel':('review35-f16', 'Schwarz / Bügelschloss+1.2 M Stahlkabel'),
'ROCKBROS Fahrrad Flaschenhalter Getränkehalter Robust aus Alu Leicht 8 Farbe - Blau-Schwarz / 1 Stück':('review35-f17', 'Blau-Schwarz / 1 Stück'),
'ROCKBROS Fahrrad Flaschenhalter Getränkehalter Robust aus Alu Leicht 8 Farbe - Grün-Weiß / 1 Paar':('review35-f17', 'Grün-Weiß / 1 Paar'),
'ROCKBROS Fahrrad Flaschenhalter Getränkehalter Robust aus Alu Leicht 8 Farbe - Grün-Weiß / 1 Stück':('review35-f17', 'Grün-Weiß / 1 Stück'),
'ROCKBROS Fahrrad Flaschenhalter Getränkehalter Robust aus Alu Leicht 8 Farbe - Silber-Schwarz - Stil2 / 1 Paar':('review35-f17', 'Silber-Schwarz - Stil2 / 1 Paar'),
'ROCKBROS Fahrrad Flaschenhalter Getränkehalter Robust aus Alu Leicht 8 Farbe - Silber-Schwarz - Stil2 / 1 Stück':('review35-f17', 'Silber-Schwarz - Stil2 / 1 Stück'),
'ROCKBROS Fahrrad Flaschenhalter Getränkehalter Robust aus Alu Leicht 8 Farbe - Silber-Schwarz / 1 Paar':('review35-f17', 'Silber-Schwarz / 1 Paar'),
'ROCKBROS Fahrrad Flaschenhalter Getränkehalter Robust aus Alu Leicht 8 Farbe - Silber-Schwarz / 1 Stück':('review35-f17', 'Silber-Schwarz / 1 Stück'),
}

def localized_card_label(original,lang):
    if lang not in CARD_LABEL_LANGS or original not in CARD_LABEL_MATCHES:return ""
    family,variant=CARD_LABEL_MATCHES[original]
    i=CARD_LABEL_LANGS.index(lang)
    return CARD_LABEL_FAMILIES[family][i].format(v=CARD_LABEL_VARIANTS[variant][i] if variant in CARD_LABEL_VARIANTS else variant)

def localized_product_title(original,lang):
    editorial=localized_card_label(original,lang) if lang!="de" else ""
    if editorial:return editorial
    if lang not in TITLE_LANGS or original not in TITLE_MATCHES:return original
    family,variant=TITLE_MATCHES[original];idx=TITLE_LANGS.index(lang)
    return TITLE_FAMILIES[family][idx].format(v=TITLE_VARIANTS[variant][idx] if variant in TITLE_VARIANTS else variant)

def short_data_stamp(value):
    # Keep source timestamp visible, compact and explicitly UTC when provided.
    import re
    m=re.fullmatch(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})(?::\d{2}(?:\.\d+)?)?(?:\+00:00|Z)",str(value))
    return m.group(1)+" "+m.group(2)+" UTC" if m else str(value)

def localized_shelf(lang, data):
    ui=STORE_I18N[lang]
    shop=SHOPPING_I18N[lang]
    controls=CONTROL_I18N[lang]
    groups=(data or {}).get("groups",[])
    products=(data or {}).get("products",[])
    total=(data or {}).get("home_total",0)
    safe=lambda v:escape(str(v),quote=True)
    cards=[]
    for row in groups:
        key=row["key"]
        label=LOCAL_GROUPS[lang][key]
        art=""
        if row.get("crop"):
            art='<span class="department-photo" role="img" aria-label="'+safe(ui["art"]+" · "+label)+'" style="background-position:'+safe(row["crop"])+'"></span>'
        cards.append('<a class="department-card" href="'+safe(row["href"])+'" data-group="'+safe(key)+'">'+art+'<span class="department-name">'+safe(label)+'</span><small><bdi>'+str(row["count"])+'</bdi> '+safe(ui["count"])+'</small></a>')
    block='<section class="local-offers" id="produkte" aria-labelledby="products-title"><div class="local-catalog-head"><h2 id="products-title">'+safe(ui["offers"])+'</h2><span class="local-count"><bdi>'+str(total)+'</bdi> '+safe(ui["count"])+'</span></div>'
    if groups:
        block+='<div class="local-categories" id="kategorien"><h3>'+safe(ui["categories"])+'</h3>'
        if any(row.get("crop") for row in groups): block+='<p class="category-photo-notice">'+safe(ui["art"])+'</p>'
        block+='<div class="department-grid">'+''.join(cards)+'</div></div>'
    block+='<p><a class="shop-primary" href="/produkte?buy=1">'+safe(shop["active_cta"])+' →</a></p><p>'+safe(controls["catalog_search_note"])+' <a href="/produkte?buy=0">'+safe(controls["preview_link"])+'</a></p>'
    if not products:
        return block+'<p>'+safe(ui["empty"])+'</p></section>'
    options='<option value="all">'+safe(controls["all_categories"])+'</option>'+''.join('<option value="'+safe(k)+'">'+safe(LOCAL_GROUPS[lang][k])+'</option>' for k in sorted({r["category"] for r in products}))
    markets='<option value="all">'+safe(controls["all_markets"])+'</option>'+''.join('<option value="'+safe(k)+'">'+safe(k)+'</option>' for k in sorted({r["market"] for r in products}))
    sort=''.join('<option value="'+key+'">'+safe(controls[label])+'</option>' for key,label in (("default","recommended"),("price-asc","price_asc"),("price-desc","price_desc"),("name","name")))
    items=[]
    for row in products:
        original=row["title"]; title=row.get("verified_titles",{}).get(lang,localized_product_title(original,lang))
        title_note=('<small class="source-title-note">'+safe(SHIP_CARD_I18N[lang]["original"])+'</small>') if lang!="de" and title==original else ""
        image=('<img src="'+safe(row["image"])+'" alt="'+safe(title)+'" width="640" height="640" loading="lazy" decoding="async" referrerpolicy="no-referrer">' if row.get("image") else '<div class="no-photo">'+safe(ui["image_missing"])+'</div>')
        items.append('<article class="local-product" data-market="'+safe(row["market"])+'" data-category="'+safe(row["category"])+'" data-price="'+str(row["price_cents"])+'" data-name="'+safe(title)+'" data-original="'+safe(original)+'" data-id="'+safe(row["path"])+'">'
            +'<div class="local-product-photo">'+image+'</div><span class="product-category">'+safe(LOCAL_GROUPS[lang][row["category"]])+'</span><div class="local-card-heading"><h4><a href="'+safe(row["path"])+'" title="'+safe(SHIP_CARD_I18N[lang]["original"]+": "+original)+'"><bdi>'+safe(title)+'</bdi></a></h4>'+title_note+'</div><small class="market">'+safe(ui["merchant"])+': <bdi>'+safe(row["shop"])+'</bdi><br>'+safe(ui["market"])+': <bdi>'+safe(row["market"])+'</bdi></small><small>'+safe(SHIP_CARD_I18N[lang]["price"])+'</small><strong class="product-price"><bdi>'+safe(localized_price(row["price_cents"],lang))+'</bdi></strong>'
            +'<small>'+safe(controls["checked"])+': <bdi>'+safe(short_data_stamp(row["stamp"]))+'</bdi></small>'+compact_shipping_html(row["shipping_quote"],lang)
            +'<a class="product-details" href="'+safe(row["path"])+'">'+safe(ui["details"])+' →</a><div class="local-card-actions"><button type="button" class="save-product" aria-pressed="false">♡ '+safe(controls["save"])+'</button><label><input type="checkbox" class="compare-check"> '+safe(controls["compare"])+'</label></div><a class="local-buy" href="'+safe(row["path"])+'">'+safe(controls["buy"])+' →</a></article>')
    block+='<div class="local-samples"><h3>'+safe(ui["samples"])+'</h3><p class="local-source-note">'+safe(ui["source_note"])+'</p>'
    block+='<div class="local-catalog-controls"><label>'+safe(shop["search_label"])+'<input type="search" id="product-search" autocomplete="off" placeholder="'+safe(shop["placeholder"])+'"></label><label>'+safe(ui["categories"])+'<select id="product-category">'+options+'</select></label><label>'+safe(ui["market"])+'<select id="product-market">'+markets+'</select></label><label>'+safe(controls["sort"])+'<select id="product-sort">'+sort+'</select></label></div>'
    block+='<button type="button" id="saved-products" aria-pressed="false">♡ '+safe(controls["favorites"])+'</button><p id="catalog-status" role="status" aria-live="polite"></p><div class="local-product-grid" id="product-grid">'+''.join(items)+'</div><div id="compare-result" role="region" aria-label="'+safe(controls["compare_title"])+'"></div></div></section>'
    # Labels are compiled local strings, never arbitrary feed content in JS.
    block+='<script>const localLabels='+json.dumps(controls,ensure_ascii=False)+',localStore='+json.dumps(ui,ensure_ascii=False)+';</script><script>'+LOCAL_CATALOG_SCRIPT+'</script>'
    return block

LOCAL_CATALOG_SCRIPT="""(function(){const g=document.getElementById('product-grid'),q=document.getElementById('product-search'),c=document.getElementById('product-category'),s=document.getElementById('product-sort'),m=document.getElementById('product-market'),status=document.getElementById('catalog-status'),saved=document.getElementById('saved-products');if(!g)return;
const cards=Array.from(g.children),favorites=new Set(),locale=document.documentElement.lang;let onlySaved=false;
function update(){const term=q.value.trim().toLocaleLowerCase(locale);let count=0;const sorted=cards.slice();if(s.value==='price-asc')sorted.sort((a,b)=>Number(a.dataset.price)-Number(b.dataset.price));if(s.value==='price-desc')sorted.sort((a,b)=>Number(b.dataset.price)-Number(a.dataset.price));if(s.value==='name')sorted.sort((a,b)=>a.dataset.name.localeCompare(b.dataset.name,locale));
sorted.forEach(a=>{const show=(!onlySaved||favorites.has(a.dataset.id))&&(c.value==='all'||a.dataset.category===c.value)&&(m.value==='all'||a.dataset.market===m.value)&&(a.textContent+" "+a.dataset.original).toLocaleLowerCase(locale).includes(term);a.hidden=!show;if(show)count++;g.appendChild(a)});status.textContent=count+' '+localLabels.of_count+' '+cards.length+' '+localStore.count;}
function compare(){const out=document.getElementById('compare-result');out.replaceChildren();const chosen=cards.filter(a=>a.querySelector('.compare-check').checked);if(!chosen.length)return;const h=document.createElement('h3');h.textContent=localLabels.compare_title;out.append(h);const note=document.createElement('p');note.textContent=localLabels.compare_note;out.append(note);chosen.forEach(a=>{const item=document.createElement('p');item.textContent=a.dataset.name+' · '+a.querySelector('.product-price').textContent+' · '+a.querySelector('.market').textContent;out.append(item)})}
cards.forEach(a=>{const btn=a.querySelector('.save-product');btn.addEventListener('click',()=>{const id=a.dataset.id;if(favorites.has(id))favorites.delete(id);else favorites.add(id);const yes=favorites.has(id);btn.setAttribute('aria-pressed',String(yes));btn.textContent=yes?'♥ '+localLabels.saved:'♡ '+localLabels.save;update()});a.querySelector('.compare-check').addEventListener('change',compare);const img=a.querySelector('img');if(img)img.addEventListener('error',()=>{const f=document.createElement('div');f.className='no-photo';f.textContent=localStore.image_missing;img.replaceWith(f)})});
saved.addEventListener('click',()=>{onlySaved=!onlySaved;saved.setAttribute('aria-pressed',String(onlySaved));update()});q.addEventListener('input',update);c.addEventListener('change',update);s.addEventListener('change',update);m.addEventListener('change',update);update()})();"""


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
for(const x of document.querySelectorAll('#prices [data-market]'))x.textContent=names?.of(x.dataset.market)||x.dataset.market;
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

def render(lang, url, *, buyable=False, storefront=None):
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
    ui=STORE_I18N[lang]
    active_shelf=""
    header_search=""
    category_nav=""
    if buyable:
        poster_meta=f'<meta property="og:image" content="{base}ratgeber/hero-shopping.webp">'
        hero_art='<figure class="hero-illustration"><img src="/ratgeber/hero-shopping.webp" width="1672" height="941" loading="eager" fetchpriority="high" decoding="async" alt="'+escape(ui["hero_art"],quote=True)+'"></figure>'
        # Preserve existing localized headings, search and merchant disclosure.
        shopping_hero=shopping_hero.replace('<span class="kicker">','<div class="hero-copy"><span class="kicker">',1).replace('</section>','</div>'+hero_art+'</section>',1)
        # Same full-catalog search at the top header, above the primary category nav.
        search_at=shopping_hero.index('<form class="shop-search"')
        search_end=shopping_hero.index('</form>',search_at)+len('</form>')
        shopping_hero=shopping_hero[:search_at]+shopping_hero[search_end:]
        header_search=('<form class="local-header-search" method="get" action="/produkte"><input type="hidden" name="buy" value="1"><input type="search" name="q" maxlength="160" aria-label="'+escape(shop["search_label"],quote=True)+'" placeholder="'+escape(shop["placeholder"],quote=True)+'"><button type="submit">'+escape(shop["search_button"])+'</button></form>')
        category_nav='<nav class="local-department-nav" aria-label="'+escape(ui["categories"],quote=True)+'"><a href="/produkte?buy=1">'+escape(shop["active_cta"])+'</a>'
        category_nav+=''.join('<a href="'+escape(row["href"],quote=True)+'">'+escape(LOCAL_GROUPS[lang][row["key"]])+'</a>' for row in (storefront or {}).get("groups",[]))+'</nav>'
        active_shelf=localized_shelf(lang,storefront)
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
    tools_html=(f'<div class="{tool_class}" id="tools"><div><span class="kicker">{escape(shop["tools"])}</span><h2>{title}</h2><p>{labels["intro"]}</p><p>{labels["demo"]}</p></div>{poster_html}</div><div class="jump">{jump}</div><noscript>{labels["js"]}</noscript>{content}')
    language=('<details class="local-language"><summary>'+escape(ui["languages"])+' · '+escape(LANGS[lang])+'</summary><nav aria-label="'+escape(ui["languages"],quote=True)+'">'+nav+'</nav></details>' if buyable else '<nav>'+nav+'</nav>')
    if buyable:
        tools_html='<details class="local-resources"><summary>'+escape(shop["tools"])+'</summary>'+tools_html+'</details>'
        script+=";function reveal(){let node=document.getElementById(location.hash.slice(1));if(!node)return;for(let p=node.parentElement;p;p=p.parentElement){if(p.tagName==='DETAILS')p.open=true}}window.addEventListener('hashchange',reveal);reveal();"
    active_css=ACTIVE_STORE_CSS+SHOP_BACKDROP_CSS+PRODUCT_CARD_PHOTO_CSS if buyable else ""
    home_label=ui["search_home"] if buyable else labels["other"]
    home_href="/" if buyable else "/#produkte"
    rendered=f"""<!doctype html><html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{shopping_title} | AC GlobalShop</title>
<meta name="description" content="{shopping_intro} {shop_notice}"><meta name="robots" content="index,follow">
<link rel="canonical" href="{base}{lang}">{alternates}<link rel="alternate" hreflang="x-default" href="{base}en">
<meta property="og:title" content="{shopping_title}"><meta property="og:url" content="{base}{lang}">
{poster_meta}<style>{CSS}{active_css}</style></head>
<body><header><div><a class="logo" href="/"><span>AC</span> Global<b>Shop</b></a>{header_search}{language}</div>{category_nav}</header>
<main>{shopping_hero}{active_shelf}{tools_html}</main>
<footer><a href="{home_href}" hreflang="de">{home_label} →</a><p>© AC GlobalShop{(" · "+labels["demo"]) if not buyable else ""}</p></footer>
<script>{script}</script></body></html>"""
    if lang!="de":
        import re
        rendered=re.sub(r'href="(/produkte\?[^"]+)"',lambda match:'href="'+match.group(1)+'&amp;lang='+lang+'"',rendered)
        rendered=rendered.replace('method="get" action="/produkte">','method="get" action="/produkte"><input type="hidden" name="lang" value="'+lang+'">')
        rendered=re.sub(r'href="(/product/[a-f0-9]{24}(?:\?[^"]*)?)"',lambda m:'href="'+m.group(1)+('&amp;' if '?' in m.group(1) else '?')+'lang='+lang+'"',rendered)
    return rendered.encode()


# Exact ROCKBROS foldable 500 ml variant 35210027001; manufacturer data verified 2026-12-25.
DETAIL_BOTTLE_GUIDE={
  "de": {
    "heading": "Passt eine faltbare 500-ml-Flasche zu meiner Tour?",
    "points": [
      "Für einen kurzen Lauf oder eine Wanderetappe sparen 500 ml Platz; für längere Abschnitte plane Nachfüllstellen oder eine zweite Flasche ein.",
      "Laut Hersteller wiegt das Modell 60 g und lässt sich leer zusammenfalten. Prüfe, ob die gefüllte Flasche in deine Tasche passt.",
      "Zum Trinken den Silikonauslauf öffnen; nach dem Trinken schließen und vor dem Verstauen auf Dichtheit prüfen.",
      "Die vom Hersteller empfohlene Temperatur liegt bei 0–50 °C. Reinige und trockne die Flasche nach der Nutzung; nicht für heiße Getränke einplanen."
    ],
    "note": "35210027001 · Herstellerangaben: ROCKBROS, Stand 25.12.2026. Eigene redaktionelle Kaufhilfe, kein Produkttest."
  },
  "en": {
    "heading": "Is a 500 ml soft flask right for my outing?",
    "points": [
      "For a short run or hiking leg, 500 ml saves space; for longer stretches, plan refill stops or a second bottle.",
      "The maker lists a weight of 60 g and a collapsible empty body. Check that the filled flask fits your pocket.",
      "Open the silicone spout to drink, close it afterwards and check for leaks before packing.",
      "The maker recommends 0–50 °C. Clean and dry the flask after use; do not plan to carry hot drinks."
    ],
    "note": "35210027001 · Manufacturer information: ROCKBROS, checked 25 Dec 2026. Original editorial buying advice, not a product test."
  },
  "fr": {
    "heading": "Une gourde souple de 500 ml convient-elle à ma sortie ?",
    "points": [
      "Pour une course courte ou une étape de randonnée, 500 ml prennent peu de place ; prévoyez des points de remplissage ou une seconde gourde pour une sortie plus longue.",
      "Le fabricant indique 60 g et un corps pliable à vide. Vérifiez que la gourde pleine rentre dans votre poche.",
      "Ouvrez l'embout en silicone pour boire, refermez-le et vérifiez l'étanchéité avant de ranger la gourde.",
      "La température recommandée par le fabricant est de 0 à 50 °C. Nettoyez et séchez la gourde après usage ; ne prévoyez pas de boissons chaudes."
    ],
    "note": "35210027001 · Informations du fabricant : ROCKBROS, vérifiées le 25/12/2026. Conseils rédactionnels originaux, sans essai du produit."
  },
  "es": {
    "heading": "¿Me conviene una botella flexible de 500 ml?",
    "points": [
      "Para una carrera corta o una etapa de senderismo, 500 ml ocupan poco espacio; para tramos largos, prevé puntos de recarga u otra botella.",
      "El fabricante indica 60 g y un cuerpo plegable cuando está vacío. Comprueba que quepa llena en tu bolsillo.",
      "Abre la boquilla de silicona para beber, ciérrala después y comprueba que no haya fugas antes de guardarla.",
      "El fabricante recomienda una temperatura de 0–50 °C. Limpia y seca la botella tras usarla; no la destines a bebidas calientes."
    ],
    "note": "35210027001 · Información del fabricante: ROCKBROS, verificada el 25/12/2026. Orientación editorial propia, no una prueba del producto."
  },
  "it": {
    "heading": "Una borraccia morbida da 500 ml è adatta alla mia uscita?",
    "points": [
      "Per una corsa breve o una tappa a piedi, 500 ml occupano poco spazio; per tragitti più lunghi, prevedi rifornimenti o una seconda borraccia.",
      "Il produttore indica un peso di 60 g e un corpo pieghevole da vuoto. Verifica che entri nella tasca quando è piena.",
      "Apri il beccuccio in silicone per bere, richiudilo e verifica eventuali perdite prima di riporla.",
      "Il produttore raccomanda 0–50 °C. Lava e asciuga la borraccia dopo l'uso; non prevedere bevande calde."
    ],
    "note": "35210027001 · Informazioni del produttore: ROCKBROS, verificate il 25/12/2026. Guida editoriale originale, non una prova del prodotto."
  },
  "nl": {
    "heading": "Past een opvouwbare fles van 500 ml bij mijn tocht?",
    "points": [
      "Voor een korte loop of wandeltraject neemt 500 ml weinig ruimte in; plan voor langere trajecten bijvulpunten of een tweede fles.",
      "De fabrikant vermeldt 60 g en een lege fles die opvouwbaar is. Controleer of de gevulde fles in je zak past.",
      "Open het siliconen mondstuk om te drinken, sluit het daarna en controleer op lekkage voordat je de fles opbergt.",
      "De fabrikant adviseert 0–50 °C. Reinig en droog de fles na gebruik; gebruik haar niet voor warme dranken."
    ],
    "note": "35210027001 · Fabrikantinformatie: ROCKBROS, gecontroleerd op 25-12-2026. Eigen redactioneel koopadvies, geen producttest."
  },
  "pl": {
    "heading": "Czy składana butelka 500 ml pasuje do mojej trasy?",
    "points": [
      "Na krótki bieg lub odcinek wędrówki 500 ml zajmuje niewiele miejsca; na dłuższy odcinek zaplanuj uzupełnianie wody lub drugą butelkę.",
      "Producent podaje masę 60 g i możliwość złożenia pustej butelki. Sprawdź, czy pełna mieści się w kieszeni.",
      "Otwórz silikonowy ustnik do picia, zamknij go i sprawdź szczelność przed schowaniem.",
      "Zalecany przez producenta zakres to 0–50°C. Po użyciu umyj i wysusz butelkę; nie planuj gorących napojów."
    ],
    "note": "35210027001 · Dane producenta: ROCKBROS, sprawdzone 25.12.2026. Własna porada redakcyjna, nie test produktu."
  },
  "pt": {
    "heading": "Uma garrafa flexível de 500 ml serve para o meu percurso?",
    "points": [
      "Para uma corrida curta ou uma etapa de caminhada, 500 ml poupam espaço; para percursos mais longos, planeia locais de reabastecimento ou uma segunda garrafa.",
      "O fabricante indica 60 g e um corpo dobrável quando vazio. Confirma se a garrafa cheia cabe no bolso.",
      "Abre o bocal de silicone para beber, fecha-o depois e verifica se há fugas antes de guardar.",
      "O fabricante recomenda 0–50 °C. Lava e seca a garrafa após a utilização; não a uses para bebidas quentes."
    ],
    "note": "35210027001 · Informação do fabricante: ROCKBROS, verificada em 25/12/2026. Orientação editorial própria, não é um teste do produto."
  },
  "ar": {
    "heading": "هل تناسبني قارورة مرنة بسعة 500 مل؟",
    "points": [
      "توفر سعة 500 مل المساحة في الجري القصير أو مرحلة من المشي. للمسافات الأطول، خطط لنقاط التعبئة أو قارورة إضافية.",
      "وفق الشركة المصنعة، يبلغ وزنها 60 غراماً ويمكن طيها فارغة. تحقق من ملاءمة القارورة الممتلئة لجيبك.",
      "افتح فوهة السيليكون للشرب ثم أغلقها وتحقق من عدم التسرب قبل وضعها في الحقيبة.",
      "توصي الشركة المصنعة بدرجة حرارة من 0 إلى 50 مئوية. نظف القارورة وجففها بعد الاستعمال، ولا تخصصها للمشروبات الساخنة."
    ],
    "note": "35210027001 · معلومات الشركة المصنّعة ROCKBROS، تحقّقنا منها في 25/12/2026. إرشادات تحريرية أصلية وليست اختباراً للمنتج."
  },
  "hi": {
    "heading": "क्या 500 मिलीलीटर की मुड़ने वाली बोतल मेरी यात्रा के लिए सही है?",
    "points": [
      "छोटी दौड़ या पैदल यात्रा के एक चरण में 500 मिलीलीटर से जगह बचती है; लंबे रास्ते के लिए पानी भरने की जगह या दूसरी बोतल की योजना बनाएं।",
      "निर्माता के अनुसार वजन 60 ग्राम है और खाली बोतल मुड़ जाती है। जांचें कि भरी बोतल आपकी जेब में आती है।",
      "पीने के लिए सिलिकॉन टोंटी खोलें, बाद में बंद करें और रखने से पहले रिसाव की जांच करें।",
      "निर्माता 0–50 °C तापमान की सलाह देता है। इस्तेमाल के बाद बोतल साफ और सूखी करें; गर्म पेय के लिए इसका उपयोग न करें।"
    ],
    "note": "35210027001 · निर्माता ROCKBROS की जानकारी, 25/12/2026 को जाँची गई। मूल संपादकीय खरीद मार्गदर्शन; उत्पाद का परीक्षण नहीं।"
  }
}


# Exact, supplier-verified foldable 500 ml bottle, reference 35210027001.
DETAIL_BOTTLE_TITLES={
  "de": "ROCKBROS Trinkflasche Faltbare Wasserflasche 500ml für Laufen Wandern Radfahren",
  "en": "ROCKBROS 500 ml foldable drinking bottle for running, hiking and cycling",
  "fr": "ROCKBROS gourde pliable 500 ml pour la course, la randonnée et le vélo",
  "es": "ROCKBROS botella de agua plegable de 500 ml para correr, senderismo y ciclismo",
  "it": "ROCKBROS borraccia pieghevole da 500 ml per corsa, escursionismo e ciclismo",
  "nl": "ROCKBROS opvouwbare drinkfles van 500 ml voor hardlopen, wandelen en fietsen",
  "pl": "ROCKBROS składana butelka na wodę 500 ml do biegania, turystyki pieszej i jazdy na rowerze",
  "pt": "ROCKBROS garrafa de água dobrável de 500 ml para corrida, caminhada e ciclismo",
  "ar": "ROCKBROS قارورة ماء قابلة للطي سعة 500 مل للجري والمشي لمسافات طويلة وركوب الدراجات",
  "hi": "ROCKBROS दौड़ने, पैदल यात्रा और साइकिल चलाने के लिए 500 मिलीलीटर की मोड़ने योग्य पानी की बोतल"
}


# Independent original editorial buyer guidance; verified ROCKBROS DCBT69TBK, 25.12.2026.
DETAIL_BOTTLE_750_GUIDE={
  "de": {
    "heading": "Ist eine 750-ml-Flasche die richtige Wahl für dein Fahrrad?",
    "points": [
      "750 ml entsprechen 0,75 Litern. Plane bei längeren Etappen mögliche Nachfüllstellen ein; die passende Wassermenge hängt von deiner Tour und den Bedingungen ab.",
      "Der Händler gibt etwa 7,3 cm Durchmesser und 24,5 cm Höhe an. Miss den Flaschenhalter und den freien Platz im Rahmen, auch zum Herausnehmen der Flasche.",
      "Prüfe den festen Sitz der gefüllten Flasche vor der Fahrt. Schließe den Verschluss vollständig und kontrolliere ihn mit Wasser, bevor du die Flasche in einer Tasche transportierst.",
      "Spüle Flasche und Verschluss nach der Benutzung mit Wasser und etwas mildem Spülmittel, spüle sie gründlich aus und lasse sie offen trocknen. Ob eine Reinigung in der Spülmaschine zulässig ist, ist nicht bestätigt."
    ],
    "note": "DCBT69TBK · Herstellerangaben: ROCKBROS, Stand 25.12.2026. Eigene redaktionelle Kaufhilfe, kein Produkttest."
  },
  "en": {
    "heading": "Is a 750 ml bottle right for your bike?",
    "points": [
      "A 750 ml capacity is three quarters of a litre. Plan refill stops for longer rides; the amount of water you need depends on the route and conditions.",
      "The retailer lists a diameter of about 7.3 cm and a height of about 24.5 cm. Measure your cage and available frame space, including room to remove the bottle.",
      "Check that the filled bottle sits securely before riding. Close the cap fully and check it with water before carrying the bottle inside a bag.",
      "After use, wash the bottle and cap with water and mild dish soap, rinse thoroughly and leave them open to dry. Dishwasher suitability has not been confirmed."
    ],
    "note": "DCBT69TBK · Manufacturer information: ROCKBROS, checked 25 Dec 2026. Original editorial buying advice, not a product test."
  },
  "fr": {
    "heading": "Une gourde de 750 ml convient-elle à votre vélo ?",
    "points": [
      "750 ml correspondent à trois quarts de litre. Prévoyez des points de remplissage pour les longues sorties ; vos besoins en eau dépendent du parcours et des conditions.",
      "Le vendeur indique environ 7,3 cm de diamètre et 24,5 cm de hauteur. Mesurez le porte-bidon et l’espace disponible dans le cadre, y compris pour retirer la gourde.",
      "Vérifiez que la gourde pleine tient bien avant de partir. Fermez complètement le bouchon et contrôlez-le avec de l’eau avant de ranger la gourde dans un sac.",
      "Après usage, lavez la gourde et le bouchon à l’eau avec un peu de liquide vaisselle doux, rincez soigneusement et laissez sécher ouverts. La compatibilité avec le lave-vaisselle n’est pas confirmée."
    ],
    "note": "DCBT69TBK · Informations du fabricant : ROCKBROS, vérifiées le 25/12/2026. Conseils rédactionnels originaux, sans essai du produit."
  },
  "es": {
    "heading": "¿Es adecuada una botella de 750 ml para tu bicicleta?",
    "points": [
      "750 ml equivalen a tres cuartos de litro. Prevé puntos de recarga para rutas largas; tus necesidades de agua dependen del recorrido y las condiciones.",
      "El vendedor indica un diámetro aproximado de 7,3 cm y una altura de 24,5 cm. Mide el portabidón y el espacio del cuadro, incluido el espacio para sacar la botella.",
      "Comprueba que la botella llena quede bien sujeta antes de pedalear. Cierra completamente el tapón y compruébalo con agua antes de guardar la botella en una bolsa.",
      "Después del uso, lava la botella y el tapón con agua y jabón suave para vajilla, aclara bien y déjalos secar abiertos. No se ha confirmado que sean aptos para el lavavajillas."
    ],
    "note": "DCBT69TBK · Información del fabricante: ROCKBROS, verificada el 25/12/2026. Orientación editorial propia, no una prueba del producto."
  },
  "it": {
    "heading": "Una borraccia da 750 ml è adatta alla tua bicicletta?",
    "points": [
      "750 ml equivalgono a tre quarti di litro. Prevedi punti di rifornimento per i percorsi lunghi; la quantità d’acqua necessaria dipende dal percorso e dalle condizioni.",
      "Il venditore indica un diametro di circa 7,3 cm e un’altezza di 24,5 cm. Misura il portaborraccia e lo spazio libero nel telaio, anche per estrarre la borraccia.",
      "Prima di partire, verifica che la borraccia piena sia ben ferma. Chiudi completamente il tappo e controllalo con acqua prima di riporre la borraccia in una borsa.",
      "Dopo l’uso lava borraccia e tappo con acqua e un detergente delicato per piatti, risciacqua bene e lascia asciugare aperti. La compatibilità con la lavastoviglie non è stata confermata."
    ],
    "note": "DCBT69TBK · Informazioni del produttore: ROCKBROS, verificate il 25/12/2026. Guida editoriale originale, non una prova del prodotto."
  },
  "nl": {
    "heading": "Past een drinkfles van 750 ml bij je fiets?",
    "points": [
      "750 ml is driekwart liter. Plan bij langere ritten bijvulpunten; hoeveel water je nodig hebt, hangt af van de route en de omstandigheden.",
      "De verkoper vermeldt een diameter van ongeveer 7,3 cm en een hoogte van 24,5 cm. Meet de bidonhouder en de vrije ruimte in het frame, ook om de fles uit te nemen.",
      "Controleer voor vertrek of de gevulde fles stevig zit. Sluit de dop volledig en controleer hem met water voordat je de fles in een tas stopt.",
      "Was de fles en dop na gebruik met water en mild afwasmiddel, spoel goed na en laat ze open drogen. Geschiktheid voor de vaatwasser is niet bevestigd."
    ],
    "note": "DCBT69TBK · Fabrikantinformatie: ROCKBROS, gecontroleerd op 25-12-2026. Eigen redactioneel koopadvies, geen producttest."
  },
  "pl": {
    "heading": "Czy bidon o pojemności 750 ml pasuje do Twojego roweru?",
    "points": [
      "750 ml to trzy czwarte litra. Na dłuższych trasach zaplanuj miejsca uzupełnienia wody; potrzebna ilość zależy od trasy i warunków.",
      "Sprzedawca podaje średnicę około 7,3 cm i wysokość około 24,5 cm. Zmierz koszyk na bidon i wolne miejsce w ramie, uwzględniając wyjmowanie bidonu.",
      "Przed jazdą sprawdź, czy napełniony bidon jest stabilnie osadzony. Dokładnie zamknij nakrętkę i sprawdź ją z wodą przed umieszczeniem bidonu w torbie.",
      "Po użyciu umyj bidon i nakrętkę wodą z łagodnym płynem do naczyń, dokładnie wypłucz i pozostaw otwarte do wyschnięcia. Nie potwierdzono możliwości mycia w zmywarce."
    ],
    "note": "DCBT69TBK · Dane producenta: ROCKBROS, sprawdzone 25.12.2026. Własna porada redakcyjna, nie test produktu."
  },
  "pt": {
    "heading": "Uma garrafa de 750 ml é adequada para a tua bicicleta?",
    "points": [
      "750 ml correspondem a três quartos de litro. Planeia locais de abastecimento em percursos longos; a quantidade de água necessária depende do percurso e das condições.",
      "O vendedor indica cerca de 7,3 cm de diâmetro e 24,5 cm de altura. Mede o suporte da garrafa e o espaço livre no quadro, incluindo o espaço para retirar a garrafa.",
      "Antes de pedalar, verifica se a garrafa cheia está bem presa. Fecha completamente a tampa e verifica-a com água antes de guardar a garrafa numa bolsa.",
      "Depois de usar, lava a garrafa e a tampa com água e detergente suave para loiça, enxagua bem e deixa secar abertas. A compatibilidade com a máquina de lavar loiça não foi confirmada."
    ],
    "note": "DCBT69TBK · Informação do fabricante: ROCKBROS, verificada em 25/12/2026. Orientação editorial própria, não é um teste do produto."
  },
  "ar": {
    "heading": "هل قارورة سعة 750 مل مناسبة لدراجتك؟",
    "points": [
      "سعة 750 مل تعادل ثلاثة أرباع لتر. خطط لنقاط إعادة التعبئة في الجولات الطويلة؛ فكمية الماء التي تحتاجها تعتمد على المسار والظروف.",
      "يذكر التاجر قطراً يبلغ نحو 7.3 سم وارتفاعاً نحو 24.5 سم. قِس حامل القارورة والمساحة المتاحة في هيكل الدراجة، بما في ذلك مساحة إخراج القارورة.",
      "تأكد من ثبات القارورة الممتلئة قبل الانطلاق. أغلق الغطاء بإحكام وافحصه بالماء قبل وضع القارورة داخل حقيبة.",
      "بعد الاستعمال، اغسل القارورة والغطاء بالماء وقليل من سائل غسل الأطباق اللطيف، واشطفهما جيداً واتركهما مفتوحين ليجفا. لم يُؤكد ملاءمتهما لغسالة الأطباق."
    ],
    "note": "DCBT69TBK · معلومات الشركة المصنّعة ROCKBROS، تحقّقنا منها في 25/12/2026. إرشادات تحريرية أصلية وليست اختباراً للمنتج."
  },
  "hi": {
    "heading": "क्या 750 मिलीलीटर की बोतल आपकी साइकिल के लिए उपयुक्त है?",
    "points": [
      "750 मिलीलीटर तीन चौथाई लीटर होता है। लंबी यात्राओं में पानी दोबारा भरने की जगहों की योजना बनाएं; आवश्यक मात्रा मार्ग और परिस्थितियों पर निर्भर करती है।",
      "विक्रेता लगभग 7.3 सेमी व्यास और 24.5 सेमी ऊंचाई बताता है। बोतल के होल्डर और फ्रेम में उपलब्ध जगह को मापें, जिसमें बोतल निकालने की जगह भी शामिल हो।",
      "चलने से पहले जांचें कि भरी हुई बोतल मजबूती से बैठी है। ढक्कन पूरी तरह बंद करें और बैग में रखने से पहले पानी से जांच लें।",
      "इस्तेमाल के बाद बोतल और ढक्कन को पानी और हल्के बर्तन धोने वाले साबुन से धोएं, अच्छी तरह खंगालें और खुला छोड़कर सुखाएं। डिशवॉशर में धोने की उपयुक्तता की पुष्टि नहीं हुई है।"
    ],
    "note": "DCBT69TBK · निर्माता ROCKBROS की जानकारी, 25/12/2026 को जाँची गई। मूल संपादकीय खरीद मार्गदर्शन; उत्पाद का परीक्षण नहीं।"
  }
}

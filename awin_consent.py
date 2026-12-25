"""Site-wide voluntary Awin preference; no network activity and no implicit consent."""
from html import escape
import re

COPY = {
    "de": ("Werbung · Bei qualifizierten Käufen können wir eine Provision erhalten.", "Deine Privatsphäre", "Mit deiner Einwilligung kann Awin über optionale Tracking-Cookies Klick und Kauf zuordnen. Die Angebote sind auch ohne Tracking erreichbar. Du kannst deine Wahl jederzeit ändern.", "Awin-Tracking erlauben", "Ohne Awin-Tracking fortfahren", "Datenschutz- und Cookie-Einstellungen", "Datenschutz", "Awin-Datenschutz", "Deine Wahl konnte nicht gespeichert werden. Tracking bleibt aus."),
    "en": ("Advertising · We may earn a commission on qualifying purchases.", "Your privacy", "With your consent, Awin may use optional tracking cookies to associate a click with a purchase. You can view offers without tracking and change your choice at any time.", "Allow Awin tracking", "Continue without Awin tracking", "Privacy and cookie settings", "Privacy", "Awin privacy", "Your choice could not be saved. Tracking stays off."),
    "fr": ("Publicité · Nous pouvons recevoir une commission sur les achats éligibles.", "Votre confidentialité", "Avec votre consentement, Awin peut utiliser des cookies de suivi facultatifs pour associer un clic à un achat. Les offres restent accessibles sans suivi. Vous pouvez modifier votre choix à tout moment.", "Autoriser le suivi Awin", "Continuer sans suivi Awin", "Paramètres de confidentialité et de cookies", "Confidentialité", "Confidentialité Awin", "Votre choix n’a pas pu être enregistré. Le suivi reste désactivé."),
    "es": ("Publicidad · Podemos recibir una comisión por compras que cumplan los requisitos.", "Tu privacidad", "Con tu consentimiento, Awin puede usar cookies de seguimiento opcionales para vincular un clic con una compra. Puedes acceder a las ofertas sin seguimiento y cambiar tu elección en cualquier momento.", "Permitir seguimiento de Awin", "Continuar sin seguimiento de Awin", "Configuración de privacidad y cookies", "Privacidad", "Privacidad de Awin", "No se pudo guardar tu elección. El seguimiento sigue desactivado."),
    "it": ("Pubblicità · Possiamo ricevere una commissione sugli acquisti idonei.", "La tua privacy", "Con il tuo consenso, Awin può utilizzare cookie di tracciamento facoltativi per associare un clic a un acquisto. Le offerte sono accessibili anche senza tracciamento. Puoi cambiare scelta in qualsiasi momento.", "Consenti tracciamento Awin", "Continua senza tracciamento Awin", "Impostazioni privacy e cookie", "Privacy", "Privacy Awin", "Impossibile salvare la scelta. Il tracciamento resta disattivato."),
    "nl": ("Advertentie · We kunnen commissie ontvangen bij in aanmerking komende aankopen.", "Je privacy", "Met je toestemming kan Awin optionele trackingcookies gebruiken om een klik aan een aankoop te koppelen. Aanbiedingen blijven zonder tracking toegankelijk. Je kunt je keuze altijd wijzigen.", "Awin-tracking toestaan", "Doorgaan zonder Awin-tracking", "Privacy- en cookie-instellingen", "Privacy", "Awin-privacy", "Je keuze kon niet worden opgeslagen. Tracking blijft uitgeschakeld."),
    "pl": ("Reklama · Możemy otrzymać prowizję za kwalifikujące się zakupy.", "Twoja prywatność", "Za Twoją zgodą Awin może użyć opcjonalnych plików cookie do powiązania kliknięcia z zakupem. Oferty są dostępne także bez śledzenia. Możesz w każdej chwili zmienić wybór.", "Zezwól na śledzenie Awin", "Kontynuuj bez śledzenia Awin", "Ustawienia prywatności i plików cookie", "Prywatność", "Prywatność Awin", "Nie udało się zapisać wyboru. Śledzenie pozostaje wyłączone."),
    "pt": ("Publicidade · Podemos receber uma comissão em compras elegíveis.", "A sua privacidade", "Com o seu consentimento, a Awin pode utilizar cookies de seguimento opcionais para associar um clique a uma compra. As ofertas estão acessíveis sem seguimento e pode alterar a sua escolha a qualquer momento.", "Permitir seguimento da Awin", "Continuar sem seguimento da Awin", "Definições de privacidade e cookies", "Privacidade", "Privacidade da Awin", "Não foi possível guardar a escolha. O seguimento permanece desativado."),
    "ar": ("إعلان · قد نحصل على عمولة عند عمليات الشراء المؤهلة.", "خصوصيتك", "بموافقتك يمكن لـ Awin استعمال ملفات تعريف الارتباط الاختيارية للتتبع لربط النقرة بعملية الشراء. يمكنك فتح العروض دون تتبع وتغيير اختيارك في أي وقت.", "السماح بتتبع Awin", "المتابعة دون تتبع Awin", "إعدادات الخصوصية وملفات الارتباط", "الخصوصية", "خصوصية Awin", "تعذر حفظ اختيارك. يبقى التتبع معطلاً."),
    "hi": ("विज्ञापन · योग्य खरीद पर हमें कमीशन मिल सकता है।", "आपकी गोपनीयता", "आपकी सहमति से Awin वैकल्पिक ट्रैकिंग कुकी का उपयोग करके क्लिक को खरीदारी से जोड़ सकता है। आप बिना ट्रैकिंग के ऑफ़र देख सकते हैं और किसी भी समय अपना चुनाव बदल सकते हैं।", "Awin ट्रैकिंग की अनुमति दें", "Awin ट्रैकिंग के बिना जारी रखें", "गोपनीयता और कुकी सेटिंग", "गोपनीयता", "Awin की गोपनीयता", "आपका चुनाव सहेजा नहीं जा सका। ट्रैकिंग बंद रहेगी।"),
}

# Only writes the preference itself; neither acceptance nor decline requests Awin.
# The static anchor always starts with cons=0. Reconcile on tab focus, history
# restoration, storage changes and actual activation. Expired/corrupt values fail closed.
SCRIPT = r"""<script>(function(){
"use strict";
const key="ac-awin-preference-v1", version=1, ttl=30*24*60*60*1000;
const panel=document.getElementById("ac-awin-panel"), settings=document.getElementById("ac-awin-settings");
const accept=document.getElementById("ac-awin-accept"), decline=document.getElementById("ac-awin-decline");
const notice=document.getElementById("ac-awin-notice");
if(!panel||!settings||!accept||!decline||!notice)return;
let manual=false,suppressed=false,timer;
const now=()=>Date.now();
function read(){
  if(suppressed)return null;
  try{
    const raw=localStorage.getItem(key);if(raw===null)return null;
    const v=JSON.parse(raw),t=now();
    if(!v||v.version!==version||typeof v.choice!=="boolean"||!Number.isFinite(v.chosenAt)||!Number.isFinite(v.expiresAt)||v.chosenAt>t||v.expiresAt!==v.chosenAt+ttl||v.expiresAt<=t){localStorage.removeItem(key);return null}
    return v;
  }catch(e){return null}
}
function updateLinks(v){
  document.querySelectorAll("a[data-ac-awin-offer]").forEach(a=>{
    const enabled=v&&v.choice===true;
    a.setAttribute("href",enabled?a.dataset.optInUrl:a.dataset.optOutUrl);
  });
}
function refresh(){
  const v=read();updateLinks(v);panel.hidden=!!v&&!manual;settings.hidden=false;
  settings.setAttribute("aria-expanded",String(!panel.hidden));
  clearTimeout(timer);
  if(v)timer=setTimeout(refresh,Math.max(1,Math.min(86400000,v.expiresAt-now()+1)));
}
function setChoice(choice){
  let saved=false;const t=now();
  suppressed=false;
  try{if(choice===false)localStorage.removeItem(key);localStorage.setItem(key,JSON.stringify({version,choice,chosenAt:t,expiresAt:t+ttl}));const v=read();saved=!!v&&v.choice===choice}catch(e){}
  if(!saved){suppressed=true;try{localStorage.removeItem(key)}catch(e){}}
  manual=!saved;notice.hidden=saved;refresh();
  if(saved){const target=document.querySelector("a[data-ac-awin-offer]");if(target)target.focus({preventScroll:true});else settings.focus({preventScroll:true})}
}
accept.addEventListener("click",()=>setChoice(true));
decline.addEventListener("click",()=>setChoice(false));
settings.addEventListener("click",()=>{manual=true;notice.hidden=true;refresh();panel.scrollIntoView({block:"nearest"});accept.focus({preventScroll:true})});
window.addEventListener("storage",e=>{if(e.key===key||e.key===null){manual=false;refresh()}});
window.addEventListener("pageshow",refresh);window.addEventListener("focus",refresh);
["pointerdown","click","auxclick","contextmenu","keydown"].forEach(name=>document.addEventListener(name,e=>{
  if(e.target instanceof Element&&e.target.closest("a[data-ac-awin-offer]"))updateLinks(read());
},true));
refresh();
})();</script>"""

STYLE = r"""<style>
.ac-awin-panel,.ac-awin-footer{font:inherit;line-height:1.4;box-sizing:border-box;color:#14243a;min-width:0}
.ac-awin-panel{max-width:1100px;margin:10px auto;padding:10px 14px;border:1px solid #b6c9da;border-radius:12px;background:#fff;box-shadow:0 4px 14px #193a5810;overflow-wrap:anywhere;text-align:start}
.ac-awin-panel h2{font-size:1rem;margin:0 0 4px;font-weight:750;color:#14243a}
.ac-awin-panel p{font-size:.875rem;color:#41566b;margin:0 0 6px}
.ac-awin-panel .ac-awin-choices{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;max-width:600px;grid-auto-rows:1fr}
.ac-awin-panel button{min-width:0;min-height:44px;font:inherit;font-size:.875rem;font-weight:700;line-height:1.25;overflow-wrap:anywhere;border-radius:8px;padding:6px 8px;border:1px solid #193a58;background:#193a58;color:white;cursor:pointer}
.ac-awin-panel button:hover{background:#244b6e;color:white}
.ac-awin-panel button:focus-visible,.ac-awin-footer button:focus-visible{outline:3px solid #ed8b49;outline-offset:3px}
.ac-awin-panel a{color:#193a58;text-decoration:underline;display:inline-flex;align-items:center;min-height:24px;box-sizing:border-box;padding:3px 0;font-size:.82rem}
.ac-awin-panel .ac-awin-links{display:flex;gap:6px 12px;flex-wrap:wrap;margin:3px 0 0}
.ac-awin-footer{max-width:1100px;margin:10px auto;padding:8px 16px;font-size:.92rem;text-align:start}
.ac-awin-footer button{background:transparent;border:1px solid #9bafc1;color:#193a58;padding:9px 14px;min-height:44px;border-radius:8px;font:inherit;cursor:pointer;text-decoration:underline}
.ac-awin-panel[hidden],.ac-awin-footer button[hidden],#ac-awin-notice[hidden]{display:none!important}
@media(max-width:720px){.ac-awin-panel{margin:8px 10px;padding:10px}.ac-awin-panel .ac-awin-choices{max-width:none}}
@media(max-width:319px){.ac-awin-panel .ac-awin-choices{grid-template-columns:1fr}}
</style>"""

def decorate(body,lang="de"):
    if b'id="ac-awin-panel"' in body:return body
    lang=lang if lang in COPY else "de"
    disclosure,title,info,yes,no,settings,privacy,awin,notice=map(escape,COPY[lang])
    direction="rtl" if lang=="ar" else "ltr"
    # The repeated full-width disclosure strip is unnecessary: eligible offer
    # cards and the actual partner link retain their nearby commercial disclosure.
    panel=('<section id="ac-awin-panel" class="ac-awin-panel" lang="'+lang+'" dir="'+direction+'" aria-labelledby="ac-awin-title" hidden>'
           '<h2 id="ac-awin-title">'+title+'</h2><p id="ac-awin-info">'+info+'</p>'
           '<div class="ac-awin-choices" role="group" aria-labelledby="ac-awin-title">'
           '<button id="ac-awin-accept" type="button" aria-describedby="ac-awin-info">'+yes+'</button>'
           '<button id="ac-awin-decline" type="button" aria-describedby="ac-awin-info">'+no+'</button></div>'
           '<p id="ac-awin-notice" role="status" hidden>'+notice+'</p>'
           '<div class="ac-awin-links"><a href="/datenschutz">'+privacy+'</a>'
           '<a href="https://www.awin.com/de/datenschutzerklarung" rel="noopener noreferrer" target="_blank">'+awin+'</a></div></section>').encode()
    footer=('<div class="ac-awin-footer" lang="'+lang+'" dir="'+direction+'"><button id="ac-awin-settings" type="button" aria-controls="ac-awin-panel" aria-expanded="false" hidden>'+settings+'</button></div>').encode()+SCRIPT.encode()
    match=re.search(br'<body(?:\s[^>]*)?>',body,re.I)
    if not match or b'</body>' not in body or b'</head>' not in body:return body
    body=body[:match.end()]+panel+body[match.end():]
    return body.replace(b'</head>',STYLE.encode()+b'</head>',1).replace(b'</body>',footer+b'</body>',1)


OLD_NOTICE = 'Vor einer Weiterleitung können Sie freiwillig und ausdrücklich in das Awin-Cookie-Tracking einwilligen (§ 25 Abs. 1 TDDDG). Mit der Auswahl „Ich stimme Awin-Tracking zu – zum Händler“ wird Awin für diese Weiterleitung das Einwilligungssignal cons=1 übermittelt. Alternativ können Sie den gleichen Händler ohne Awin-Cookie-Tracking über „Ohne Awin-Tracking – zum Händler“ (cons=0) aufrufen. Laut Awin werden in diesem Fall kein Awin-Tracking-Cookie und keine Klick-Kennung an den Händler übermittelt. Die Wahl gilt für den jeweiligen Weiterleitungsvorgang. Für künftige Weiterleitungen können Sie jederzeit ohne Nachteil die Variante ohne Tracking auswählen und bereits gespeicherte Cookies in Ihrem Browser löschen.'
NEW_NOTICE = 'Vor einer Weiterleitung können Sie freiwillig und ausdrücklich in das Awin-Cookie-Tracking einwilligen (§ 25 Abs. 1 TDDDG). Bei ausdrücklicher Wahl von „Awin-Tracking erlauben“ übermitteln die Angebotslinks bei einem anschließenden Besuch des Händlers das Einwilligungssignal cons=1. Ohne Einwilligung oder bei „Ohne Awin-Tracking fortfahren“ wird cons=0 verwendet; derselbe Händler bleibt erreichbar. Laut Awin werden in diesem Fall kein Awin-Tracking-Cookie und keine Klick-Kennung an den Händler übermittelt. Ihre ausdrückliche Datenschutzwahl, ihr Zeitpunkt, die Version der Auswahl und ihr Ablauf werden bis zu 30 Tage ausschließlich im lokalen Speicher Ihres Browsers (Local Storage, Schlüssel ac-awin-preference-v1) zur Umsetzung Ihrer Wahl gespeichert, nicht an AC GlobalShop gesendet. Ohne gültige gespeicherte Wahl bleibt Tracking deaktiviert; wenn der Browser diese Speicherung verhindert, bleibt Tracking ebenfalls deaktiviert. Über die auf den öffentlichen Seiten verfügbaren „Datenschutz- und Cookie-Einstellungen“ können Sie Ihre Wahl jederzeit für künftige Weiterleitungen ändern oder widerrufen. Bereits gespeicherte Cookies können Sie zusätzlich in Ihrem Browser löschen.'

def update_privacy_notice(text):
    if OLD_NOTICE in text:
        return text.replace(OLD_NOTICE,NEW_NOTICE)
    if NEW_NOTICE in text:
        return text
    return text+"\n\n"+NEW_NOTICE

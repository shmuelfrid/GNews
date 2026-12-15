"""Build the interactive specimen page:  python3 specimen.py   ->  specimen/index.html (+ fonts)"""
import json, os, shutil, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from engine import corpus, charset as C, build

FONTS = [("ashrei", "Ashrei", "The familiar one", "A traditional siddur-style serif, rebuilt for screens."),
         ("neimot", "Neimot", "The clear one", "A clean, open sans for small sizes and dark mode."),
         ("shalva", "Shalva", "The warm one", "A soft reed-pen book hand for long sessions."),
         ("rina", "Rina", "The everyday one", "Noto Sans Hebrew's familiar shapes, refined: softer, more open, clearer nekudos.")]
PEREKS = [1, 23, 121, 130, 150]
TAAM_LABEL = {
    "etnahta": "Etnachta", "segolta": "Segolta", "shalshelet": "Shalshelet", "zaqefqatan": "Zakef katan",
    "zaqefgadol": "Zakef gadol", "tipha": "Tipcha", "revia": "Revia", "zarqa": "Tzinnorit", "pashta": "Pashta",
    "yetiv": "Yetiv", "tevir": "Tevir", "gereshaccent": "Geresh", "gereshmuqdam": "Geresh mukdam",
    "gershayimaccent": "Gershayim", "qarneypara": "Karnei para", "telishagedola": "Telisha gedola",
    "pazer": "Pazer", "atnahhafukh": "Atnach hafuch", "munah": "Munach", "mahpakh": "Mahpach",
    "merkha": "Mercha", "merkhakefula": "Mercha kefula", "darga": "Darga", "qadma": "Kadma",
    "telishaqetana": "Telisha ketana", "yerahbenyomo": "Galgal", "ole": "Oleh", "iluy": "Iluy",
    "dehi": "Dechi", "zinor": "Tzinnor", "masoracircle": "Masora circle", "meteg": "Meteg / Silluk",
    "rafe": "Rafe", "upperdot": "Upper dot", "lowerdot": "Lower dot"}
VOWELS = [("sheva", "Sheva"), ("hatafsegol", "Chataf segol"), ("hatafpatah", "Chataf patach"),
          ("hatafqamats", "Chataf kamatz"), ("hiriq", "Chirik"), ("tsere", "Tzere"), ("segol", "Segol"),
          ("patah", "Patach"), ("qamats", "Kamatz"), ("qamatsqatan", "Kamatz katan"), ("holam", "Cholam"),
          ("qubuts", "Kubutz"), ("dagesh", "Dagesh")]
MK = {n: chr(cp) for n, cp, _ in C.MARKS}
LETTERS = [chr(cp) for _, cp in C.LETTERS]


def main():
    out = os.path.join(ROOT, "specimen")
    os.makedirs(out, exist_ok=True)
    from engine import weight as W
    for base, *_ in FONTS:
        for w in W.WEIGHTS:
            fid = W.font_id(base, w)
            if "--nobuild" not in sys.argv:
                build.build_if_stale(fid)
            shutil.copy(os.path.join(ROOT, "dist", f"{fid}.woff2"), os.path.join(out, f"{fid}.woff2"))
    ch = corpus.load()
    uc = corpus.unique_clusters(ch)
    clusters = sorted(uc, key=lambda c: (c[0], len(c), c))
    data = dict(
        pereks={str(p): ch[p - 1] for p in PEREKS},
        clusters=clusters,
        letters=LETTERS,
        vowels=[[MK[n], lab] for n, lab in VOWELS],
        taamim=[[MK[n], TAAM_LABEL[n], "%04X" % cp, k] for n, cp, k in C.MARKS if n in TAAM_LABEL],
        fonts=[list(f) for f in FONTS],
        weights=[[w, n] for w, n in W.WEIGHTS.items()],
        stats=dict(words=len(corpus.words(ch)), clusters=len(uc)),
    )
    faces = "".join(f'@font-face{{font-family:"{fam}";font-weight:{w};src:url("{W.font_id(fid, w)}.woff2") format("woff2");font-display:block}}'
                    for fid, fam, *_ in FONTS for w in W.WEIGHTS)
    page = TEMPLATE.replace("/*FACES*/", faces).replace("/*DATA*/", json.dumps(data, ensure_ascii=False))
    open(os.path.join(out, "index.html"), "w", encoding="utf8").write(page)
    print(os.path.join(out, "index.html"), len(page) // 1024, "KB;", len(clusters), "clusters")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tehillim reading fonts</title>
<meta name="claude:search" content="A type specimen for four original Hebrew fonts made for reading Tehillim on a phone: Ashrei, Neimot, Shalva and Rina. Switch between the fonts, change the size, turn the cantillation marks on or off, and read five chapters of Psalms. Below the reader are charts of every letter with every vowel point, every cantillation mark, punctuation, and every letter and mark combination that occurs in Psalms.">
<style>
/*FACES*/
:root{
  /* layout: sticky control bar, a phone-width reading column first, reference charts below */
  --paper:#f4f6f5; --surface:#ffffff; --ink:#151a1e; --muted:#5d6871; --line:#d9dfe1; --accent:#1c5d78; --accent-ink:#ffffff;
  --ui:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  --heb:"Ashrei","Neimot","Shalva",serif; --size:22px; --lh:1.95; --wt:400;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --paper:#0f1316; --surface:#171c20; --ink:#e7eaec; --muted:#98a3ab; --line:#2a3238; --accent:#7cc0dc; --accent-ink:#0f1316; color-scheme:dark}}
:root[data-theme="dark"]{
  --paper:#0f1316; --surface:#171c20; --ink:#e7eaec; --muted:#98a3ab; --line:#2a3238; --accent:#7cc0dc; --accent-ink:#0f1316; color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 var(--ui)}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px 80px}
header{padding:28px 0 8px}
h1{font:650 26px/1.2 var(--ui);margin:0 0 6px;text-wrap:balance}
h2{font:650 18px/1.3 var(--ui);margin:44px 0 4px;text-wrap:balance}
p.lead,p.note{color:var(--muted);margin:0 0 14px;max-width:65ch}
.heb{font-family:var(--heb);font-weight:var(--wt);direction:rtl;unicode-bidi:isolate}
.wf .row{display:flex;align-items:baseline;gap:16px;border-top:1px solid var(--line);padding:4px 0}
.wf small{width:120px;flex:none;color:var(--muted);font-size:12px}
.wf .row div{font-family:var(--heb);direction:rtl;font-size:32px;line-height:1.9}
.bar{position:sticky;top:0;z-index:5;background:var(--paper);border-bottom:1px solid var(--line);padding:10px 0;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--surface)}
.seg button{font:600 14px var(--ui);padding:8px 14px;border:0;background:none;color:var(--ink);cursor:pointer}
.seg button+button{border-left:1px solid var(--line)}
.seg button[aria-pressed="true"]{background:var(--accent);color:var(--accent-ink)}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
label.ctl{display:inline-flex;gap:8px;align-items:center;color:var(--muted);font-size:13px}
input[type=range]{width:120px;accent-color:var(--accent)}
.fontcard{margin:14px 0 0;color:var(--muted)}
.fontcard b{color:var(--ink)}
.reader{display:grid;grid-template-columns:minmax(0,420px) minmax(0,1fr);gap:28px;align-items:start;margin-top:18px}
@media (max-width:820px){.reader{grid-template-columns:minmax(0,1fr)}}
.phone{background:var(--surface);border:1px solid var(--line);border-radius:22px;padding:22px 20px;min-width:0}
.phone h3{font-family:var(--heb);direction:rtl;text-align:center;font-weight:var(--wt);font-size:calc(var(--size)*1.1);margin:4px 0 6px;color:var(--muted)}
.pasuk{font-size:var(--size);line-height:var(--lh);text-align:justify;margin:0 0 18px}
.pasuk .n{font-size:.6em;color:var(--muted);margin-inline-end:.15em}
.side{min-width:0;display:grid;gap:18px}
.trio .row{border-top:1px solid var(--line);padding:10px 0}
.trio .row small{display:block;color:var(--muted);font:600 12px var(--ui)}
.trio .row div{font-size:30px;line-height:1.9;direction:rtl}
.abc{font-size:44px;line-height:1.6;word-spacing:.12em}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--surface)}
table{border-collapse:collapse}
table.grid td{font-family:var(--heb);font-weight:var(--wt);font-size:34px;line-height:1.9;padding:0 12px;text-align:center;border-top:1px solid var(--line);white-space:nowrap}
table.grid th{font:600 11px var(--ui);color:var(--muted);padding:8px 8px;white-space:nowrap;text-align:center}
table.grid td.lab{font:600 12px var(--ui);color:var(--muted);text-align:left;padding:0 12px}
.special{font-size:40px;line-height:2.1}
.cl{display:flex;flex-wrap:wrap;gap:0;direction:rtl;max-height:520px;overflow-y:auto;padding:8px}
.cl span{font-family:var(--heb);font-weight:var(--wt);font-size:30px;line-height:2;min-width:46px;text-align:center;padding:0 5px}
.cl span.sep{font:600 12px var(--ui);color:var(--accent);min-width:0;flex-basis:100%;text-align:right;padding:8px 6px 0;line-height:1.4}
footer{margin-top:40px;color:var(--muted);font-size:13px;max-width:65ch}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>Four fonts for reading Tehillim on a screen</h1>
  <p class="lead">Ashrei, Neimot, Shalva and Rina are original Hebrew typefaces with full nikud and taamim. Each comes in eight weights. Pick a font, a weight and a size, then read. Everything on this page follows your choice.</p>
</header>
<div class="bar">
  <div class="seg" id="fontseg" role="group" aria-label="Font"></div>
  <label class="ctl" for="size">Size <input id="size" type="range" min="14" max="34" value="22"><span id="sizev">22px</span></label>
  <label class="ctl" for="wt">Weight <input id="wt" type="range" min="200" max="900" step="100" value="400"><span id="wtv">Regular</span></label>
  <label class="ctl" for="lh">Line spacing <input id="lh" type="range" min="150" max="240" value="195"></label>
  <div class="seg" role="group" aria-label="Cantillation marks"><button id="t1" aria-pressed="true">With taamim</button><button id="t0" aria-pressed="false">Nikud only</button></div>
</div>
<p class="fontcard" id="fontcard"></p>

<section class="reader">
  <div class="phone" id="phone"></div>
  <div class="side">
    <div>
      <h2 style="margin-top:0">The four side by side</h2>
      <div class="trio" id="trio"></div>
    </div>
    <div>
      <h2 style="margin-top:0">All eight weights</h2>
      <div class="wf" id="wf"></div>
    </div>
    <div>
      <h2 style="margin-top:0">Alef-beis</h2>
      <div class="heb abc" id="abc"></div>
    </div>
  </div>
</section>

<h2>Every letter with every vowel</h2>
<p class="note">All 27 letters, including the five final forms, with each nikud and with a dagesh.</p>
<div class="scroll"><table class="grid" id="nikud"></table></div>

<h2>Dots, combined marks and special cases</h2>
<p class="note">Shin and sin, cholam on vav, marks inside final chaf, patach genuvah, kamatz katan, two and three marks on one letter.</p>
<div class="heb special" id="special"></div>

<h2>Every cantillation mark</h2>
<p class="note">Each taam alone, then on five letters with a kamatz and with a cholam.</p>
<div class="scroll"><table class="grid" id="taamim"></table></div>

<h2>Punctuation and numerals</h2>
<div class="heb special" id="punct"></div>

<h2 id="clh">Every combination in Tehillim</h2>
<p class="note" id="clnote"></p>
<div class="scroll"><div class="cl" id="clusters"></div></div>

<footer>
  <p>Text of Tehillim: Miqra according to the Masorah (CC BY-SA), via Sefaria. Latin letters are not part of these fonts and fall back to your device font.</p>
</footer>
</div>
<script>
const D = /*DATA*/;
const $ = id => document.getElementById(id);
const TAAMIM = /[֑-֯]/g;
let font = 0, taamim = true;
const hebNum = n => { let o=''; const t=[[100,'ק'],[90,'צ'],[80,'פ'],[70,'ע'],[60,'ס'],[50,'נ'],[40,'מ'],[30,'ל'],[20,'כ'],[10,'י']];
  for (const [v,s] of t) while (n>=v && n!==15 && n!==16){o+=s;n-=v}
  if(n===15) return o+'טו'; if(n===16) return o+'טז'; return o+(n?'אבגדהוזחט'[n-1]:''); };
const T = s => taamim ? s : s.replace(TAAMIM,'');
function el(tag, cls, text){ const e=document.createElement(tag); if(cls) e.className=cls; if(text!=null) e.textContent=text; return e; }

function renderFontBar(){
  const seg=$('fontseg'); seg.textContent='';
  D.fonts.forEach((f,i)=>{ const b=el('button',null,f[1]); b.setAttribute('aria-pressed', i===font); b.onclick=()=>{font=i;apply()}; seg.appendChild(b); });
  const f=D.fonts[font]; const c=$('fontcard'); c.textContent='';
  c.appendChild(el('b',null,f[1]+' · '+f[2]+'. ')); c.appendChild(document.createTextNode(f[3]));
}
function renderPhone(){
  const p=$('phone'); p.textContent='';
  for (const k of Object.keys(D.pereks)){
    p.appendChild(el('h3',null,'תהלים '+hebNum(+k)));
    const d=el('p','pasuk heb');
    D.pereks[k].forEach((v,i)=>{ d.appendChild(el('span','n',hebNum(i+1))); d.appendChild(document.createTextNode(' '+T(v)+' ')); });
    p.appendChild(d);
  }
}
function renderWeights(){
  const t=$('wf'); t.textContent=''; const line=T(D.pereks['121'][0]).split(' ').slice(0,3).join(' ');
  D.weights.forEach(w=>{ const r=el('div','row'); r.appendChild(el('small',null,w[0]+' '+w[1])); const d=el('div',null,line); d.style.fontWeight=w[0]; r.appendChild(d); t.appendChild(r); });
}
function renderTrio(){
  const t=$('trio'); t.textContent=''; const line=T(D.pereks['23'][0]+' '+D.pereks['23'][1]);
  D.fonts.forEach(f=>{ const r=el('div','row'); r.appendChild(el('small',null,f[1]+' · '+f[2])); const d=el('div',null,line); d.style.fontFamily='"'+f[1]+'"'; d.style.fontWeight='var(--wt)'; r.appendChild(d); t.appendChild(r); });
}
function renderStatic(){
  $('abc').textContent=D.letters.join(' ');
  const nk=$('nikud'); nk.textContent=''; let tr=el('tr'); tr.appendChild(el('th'));
  D.vowels.forEach(v=>tr.appendChild(el('th',null,v[1]))); nk.appendChild(tr);
  D.letters.forEach(l=>{ tr=el('tr'); tr.appendChild(el('td',null,l)); D.vowels.forEach(v=>tr.appendChild(el('td',null,l+v[0]))); nk.appendChild(tr); });
  $('special').textContent='שׁ שׂ שּׁ שּׂ שֹׁ שֹׂ שָׁ שִׂ · וֹ וּ וֺ · כָּ ךָ ךְ ךּ · לֹ לָ֗ לֵ֑ · יִ יּ הּ · רוּחַ נֹחַ גָּבֹהַּ יוֹדֵעַ · כׇּל חׇכְמָה · יְרוּשָׁלִַם · מֹשֶׁה עֹשֶׂה שֹׁמֵר · לֹא רֹאשׁ · מִצְוֺת · וַֽיְהִ֥י אַ֥שְֽׁרֵי רְשָׁ֫עִ֥ים לֵ֝צִ֗ים חַ֭טָּאִים הָלַךְ֮ בַּעֲצַ֢ת עֹ֘שֵׂ֤ה ר֝֗וּחַ';
  const tm=$('taamim'); tm.textContent=''; const car=['ב','ל','ו','שׁ','ק'];
  tr=el('tr'); ['Name','Alone'].concat(car.flatMap(c=>[c+' + kamatz',c+' + cholam'])).forEach(h=>tr.appendChild(el('th',null,h))); tm.appendChild(tr);
  D.taamim.forEach(t=>{ tr=el('tr'); tr.appendChild(el('td','lab',t[1]+'  U+'+t[2])); tr.appendChild(el('td',null,'◌'+t[0]));
    car.forEach(c=>{ tr.appendChild(el('td',null,c+'ָ'+t[0])); tr.appendChild(el('td',null,c+'ֹ'+t[0])); }); tm.appendChild(tr); });
  $('punct').textContent='אָמַר: ״שָׁלוֹם״, (כֵּן) [לֹא] א־ב ג׳ ד״ה? הַלְלוּ! ׀ ׃ ׆ … – — 0123456789 ₪';
  $('clnote').textContent='All '+D.stats.clusters.toLocaleString()+' different letter-and-mark combinations found in the book, grouped by letter. Each font was tested on these and on all '+D.stats.words.toLocaleString()+' different words for marks that touch a letter or each other.';
  const cl=$('clusters'); cl.textContent=''; let cur=''; const frag=document.createDocumentFragment();
  D.clusters.forEach(c=>{ if(c[0]!==cur){cur=c[0]; frag.appendChild(el('span','sep',cur));} frag.appendChild(el('span',null,c)); }); cl.appendChild(frag);
}
function apply(){
  document.documentElement.style.setProperty('--heb','"'+D.fonts[font][1]+'",serif');
  renderFontBar(); renderPhone(); renderTrio(); renderWeights();
  $('t1').setAttribute('aria-pressed',taamim); $('t0').setAttribute('aria-pressed',!taamim);
}
$('wt').oninput=e=>{document.documentElement.style.setProperty('--wt',e.target.value); $('wtv').textContent=D.weights.find(w=>w[0]==e.target.value)[1]};
$('size').oninput=e=>{document.documentElement.style.setProperty('--size',e.target.value+'px'); $('sizev').textContent=e.target.value+'px'};
$('lh').oninput=e=>document.documentElement.style.setProperty('--lh',e.target.value/100);
$('t1').onclick=()=>{taamim=true;apply()}; $('t0').onclick=()=>{taamim=false;apply()};
renderStatic(); apply();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()

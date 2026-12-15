"""Font design sheet for feedback: the four fonts, nikud only (no taamim), as a printable PDF.

  python3 design_sheet.py        -> feedback/Tehillim-fonts-design-sheet.pdf
"""
import os, re, json, subprocess
from engine import corpus, weight as W
from engine import charset as C
from engine.proof import heb_num

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "feedback")
FONTS = [("ashrei", "Ashrei", "The familiar one",
          "A traditional siddur-style serif, redrawn for screens: thick roofs, lighter stems, small wedge serifs."),
         ("neimot", "Neimot", "The clear one",
          "A clean, open sans with even strokes. Built for small phone sizes and dark mode."),
         ("shalva", "Shalva", "The warm one",
          "A soft hand written with a broad reed pen. Calm and bookish, for long reading sessions."),
         ("rina", "Rina", "The everyday one",
          "Modelled on Noto Sans Hebrew, the font most phones already show, refined: softer corners, more open shapes, clearer nekudos.")]

NIKUD_ONLY = re.compile("[֑-ֽ֯׀ׅׄ]")   # taamim, meteg, paseq, upper/lower dots


def clean(s):
    return re.sub(r"\s+", " ", NIKUD_ONLY.sub("", s)).strip()


def pasuk_html(verses):
    return " ".join(f'<span class="n">{heb_num(i + 1)}</span>{clean(v)}' for i, v in enumerate(verses))


VOWELS = [("ְ", "sheva"), ("ֱ", "chataf segol"), ("ֲ", "chataf patach"), ("ֳ", "chataf kamatz"),
          ("ִ", "chirik"), ("ֵ", "tsere"), ("ֶ", "segol"), ("ַ", "patach"), ("ָ", "kamatz"),
          ("ֹ", "cholam"), ("ֻ", "kubutz"), ("ּ", "dagesh"), ("ָּ", "dagesh + kamatz")]
LETTERS = [chr(cp) for _, cp in C.LETTERS]
SPECIAL = [("שׁ שׂ", "shin / sin"), ("שֹׁ שֹׂ", "cholam with shin / sin"), ("שָּׁ", "dagesh + shin dot"),
           ("וֹ וּ", "cholam male / shuruk"), ("ךְ ךָ", "final chaf"), ("לֹא", "cholam on lamed"),
           ("רוּחַ", "patach gnuva"), ("גָּבֹהַּ", "mapik"), ("יְרוּשָׁלִַם", "Yerushalayim"),
           ("מֹשֶׁה", "cholam before shin"), ("כׇּל", "kamatz katan"), ("פְּ", "pe + sheva")]


def faces():
    css = ""
    for fid, fam, *_ in FONTS:
        for w in W.WEIGHTS:
            css += (f'@font-face{{font-family:"{fam}";font-weight:{w};'
                    f'src:url("file://{ROOT}/dist/{W.font_id(fid, w)}.ttf")}}')
    return css


def page(body, cls=""):
    return f'<section class="page {cls}">{body}</section>'


def build():
    ch = corpus.load()
    ps23, ps121, ps130, ps1 = ch[22], ch[120], ch[129], ch[0]
    pages = []

    # 1 cover
    rows = "".join(
        f'<div class="cover-font"><div class="heb big" style="font-family:{fam}">{clean("אַשְׁרֵי הָאִישׁ אֲשֶׁר לֹא הָלַךְ")}</div>'
        f'<div class="meta"><b>{fam}</b> · {tag}<br><span>{desc}</span></div></div>'
        for fid, fam, tag, desc in FONTS)
    pairs = "&emsp;·&emsp;".join(("ב כ", "ד ר", "ה ח ת", "ו ז ן", "ס ם"))
    strip = "".join(
        f'<div class="strip"><b>{fam}</b><span class="heb" style="font-family:{fam}">'
        + "".join(f'<i style="font-weight:{w}">שָׁלוֹם</i>' for w in W.WEIGHTS) + '</span></div>'
        for _, fam, *_ in FONTS)
    pages.append(page(f'''
      <div class="kicker">Design sheet · for feedback</div>
      <h1>Four Hebrew fonts for reading Tehillim on a phone</h1>
      <p class="lead">Four original typefaces with full nekudos, designed so pointed text is easy and comfortable
      to read on a screen. Everything in this sheet is shown <b>with nekudos only</b> (no trop), the way most people
      say Tehillim. All four fonts also support the full set of taamim.</p>
      {rows}
      <div class="ask"><b>What we would love to hear</b>
      <ol><li>Which font would you most like to daven or say Tehillim from, and why?</li>
      <li>Is any letter hard to tell apart from another?<div class="heb pairs">{pairs}</div></li>
      <li>Are the nekudos easy to see and clearly under the right letter?</li>
      <li>Does anything feel odd, too heavy, too light or too crowded?</li></ol></div>
      <div class="label" style="margin-top:14pt">Each font comes in eight weights, from ExtraLight to Black</div>{strip}
    ''', "cover"))

    # 2 same text, four fonts, phone size
    cols = "".join(
        f'<div class="col"><div class="label"><b>{fam}</b> · {tag}</div>'
        f'<p class="heb read" style="font-family:{fam}"><span class="ph">תהלים כג</span>{pasuk_html(ps23)}</p></div>'
        for fid, fam, tag, _ in FONTS)
    pages.append(page(f'''
      <h2>Side by side: Tehillim 23</h2>
      <p class="sub">Same text and size in each font, about as large as it would appear on a phone.</p>
      <div class="cols">{cols}</div>''', "landscape-ish"))

    # 3-5 one page per font: alef-beis, reading sample, letters with every vowel
    for fid, fam, tag, desc in FONTS:
        finals = "ךםןףץ"
        abc = " ".join(l for l in LETTERS if l not in finals) + "<br>" + " ".join(finals)
        head = "".join(f"<th>{lab}</th>" for _, lab in VOWELS)
        body = "".join("<tr>" + "".join(f"<td>{l}{v}</td>" for v, _ in VOWELS) + "</tr>" for l in LETTERS)
        special = "".join(f'<div class="tile"><div class="heb" style="font-family:{fam}">{t}</div><small>{lab}</small></div>' for t, lab in SPECIAL)
        pages.append(page(f'''
          <div class="kicker">{tag}</div><h2>{fam}</h2><p class="sub">{desc}</p>
          <div class="heb abc" style="font-family:{fam}">{abc}</div>
          <div class="two">
            <p class="heb read sm" style="font-family:{fam}"><span class="ph">תהלים קל</span>{pasuk_html(ps130)}</p>
            <p class="heb read sm" style="font-family:{fam}"><span class="ph">תהלים קכא</span>{pasuk_html(ps121)}</p>
          </div>
          <div class="label" style="margin-top:12pt">Special cases</div><div class="tiles">{special}</div>''', "font"))
        pages.append(page(f'''
          <h2>{fam}: every letter with every vowel</h2>
          <table class="grid" style="font-family:{fam}"><tr>{head}</tr>{body}</table>''', "gridpage"))

    # weights: one page per font
    for fid, fam, tag, _ in FONTS:
        rows = "".join(
            f'<div class="wblock"><div class="wname">{w}<br><b>{n}</b></div>'
            f'<div class="heb wbig" style="font-family:{fam};font-weight:{w}">{clean("שִׁיר לַמַּעֲלוֹת")}</div>'
            f'<p class="heb wtext" style="font-family:{fam};font-weight:{w}">{pasuk_html(ps121[:2])}</p></div>'
            for w, n in W.WEIGHTS.items())
        pages.append(page(f'''<div class="kicker">{tag}</div><h2>{fam}: eight weights</h2>
          <p class="sub">The same words in every weight, large and at reading size (Tehillim 121:1–2).</p>{rows}''', "weights"))

    # sizes
    srows = ""
    for fid, fam, *_ in FONTS:
        srows += f'<div class="wfam"><b>{fam}</b></div>' + "".join(
            f'<div class="srow"><span>{pt} pt</span><span class="heb" style="font-family:{fam};font-size:{pt}pt">{clean(ps1[0])}</span></div>'
            for pt in (9, 11, 14))
    pages.append(page(f'''<h2>Small sizes</h2>
      <p class="sub">Tehillim 1:1 at small print sizes. The smallest is a stress test: are the nekudos still clear?</p>
      {srows}''', "sizes"))

    # feedback form
    fn = "".join(f'<tr><td><b>{fam}</b></td><td class="box"></td><td class="box"></td><td class="box wide"></td></tr>'
                 for _, fam, *_ in FONTS)
    pages.append(page(f'''<h2>Your feedback</h2>
      <table class="form"><tr><th></th><th>Easy to read<br><small>1 to 5</small></th><th>Pleasant to look at<br><small>1 to 5</small></th><th>Comments</th></tr>{fn}</table>
      <div class="lines"><b>Which one would you choose for a Tehillim app?</b><div class="line"></div>
      <b>Anything that confused you or looked wrong?</b><div class="line"></div><div class="line"></div>
      <b>Anything else?</b><div class="line"></div><div class="line"></div></div>
      <p class="foot">Text: Tehillim from Miqra according to the Masorah (CC BY-SA). Font names are working titles.</p>''', "form"))

    html = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><title>Tehillim fonts: design sheet</title><style>
{faces()}
@page {{ size: Letter; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: Inter, sans-serif; color: #1b1f24; -webkit-print-color-adjust: exact; }}
.page {{ width: 8.5in; height: 11in; padding: 0.7in 0.75in; page-break-after: always; position: relative; overflow: hidden; }}
.kicker {{ font-size: 10pt; letter-spacing: .08em; text-transform: uppercase; color: #1f6075; font-weight: 600; }}
h1 {{ font-family: "Inter Display", Inter; font-size: 30pt; line-height: 1.12; margin: 8pt 0 12pt; font-weight: 600; }}
h2 {{ font-family: "Inter Display", Inter; font-size: 20pt; margin: 0 0 4pt; font-weight: 600; }}
.lead {{ font-size: 11.5pt; line-height: 1.55; color: #3d4650; max-width: 6.4in; }}
.sub {{ font-size: 10pt; color: #5b6570; margin: 0 0 14pt; }}
.label {{ font-size: 9pt; color: #5b6570; margin-bottom: 4pt; }}
.heb {{ direction: rtl; unicode-bidi: isolate; }}
.cover-font {{ display: flex; align-items: center; gap: 18pt; border-top: 1px solid #e3e7ea; padding: 5pt 0; }}
.cover-font .big {{ font-size: 23pt; line-height: 1.55; flex: 1; text-align: right; }}
.cover-font .meta {{ width: 2.5in; font-size: 10pt; line-height: 1.45; order: -1; }}
.cover-font .meta span {{ color: #5b6570; }}
.ask {{ margin-top: 16pt; background: #f2f6f7; border-radius: 10pt; padding: 12pt 16pt; font-size: 10pt; line-height: 1.5; }}
.pairs {{ font-family: Neimot; font-size: 13pt; text-align: left; direction: rtl; display: inline-block; margin: 2pt 0; }}
.strip {{ display: flex; align-items: baseline; gap: 12pt; border-top: 1px solid #eef1f3; font-size: 9pt; }}
.strip b {{ width: 0.8in; }}
.strip .heb {{ flex: 1; display: flex; justify-content: space-between; font-size: 15pt; line-height: 1.55; }}
.strip i {{ font-style: normal; }}
.wblock {{ display: grid; grid-template-columns: 0.8in 2.15in 1fr; align-items: center; gap: 12pt; border-top: 1px solid #eef1f3; padding: 7pt 0; }}
.wname {{ font-size: 8pt; color: #5b6570; line-height: 1.3; }}
.wname b {{ color: #1b1f24; font-weight: 600; }}
.wbig {{ font-size: 23pt; line-height: 1.6; text-align: right; white-space: nowrap; }}
.wtext {{ font-size: 11.5pt; line-height: 1.8; margin: 0; text-align: justify; }}
.wtext .n {{ font-size: .6em; color: #8a939c; margin-inline-end: .25em; }}
.ask ol {{ margin: 6pt 0 0; padding-left: 16pt; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 12pt; }}
.read {{ font-size: 15pt; line-height: 2.0; text-align: justify; margin: 0; }}
.read.sm {{ font-size: 14pt; line-height: 1.95; }}
.tiles {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 6pt; }}
.tile {{ border: 1px solid #e3e7ea; border-radius: 8pt; text-align: center; padding: 2pt 2pt 6pt; }}
.tile .heb {{ font-size: 24pt; line-height: 1.75; }}
.tile small {{ font-size: 7pt; color: #5b6570; }}
.read .n {{ font-size: .6em; color: #8a939c; margin-inline-end: .25em; }}
.read .ph {{ display: block; text-align: center; color: #5b6570; font-size: 1.1em; margin-bottom: 4pt; }}
.abc {{ font-size: 23pt; line-height: 1.6; white-space: nowrap; text-align: right; border-top: 1px solid #e3e7ea; border-bottom: 1px solid #e3e7ea; margin: 8pt 0 16pt; word-spacing: .05em; }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 22pt; }}
.special {{ font-size: 20pt; line-height: 2.0; text-align: right; }}
table.grid {{ border-collapse: collapse; width: 100%; direction: rtl; table-layout: fixed; }}
table.grid th {{ font: 600 7pt Inter; color: #5b6570; padding: 0 1pt 3pt; direction: ltr; vertical-align: bottom; }}
table.grid td {{ font-size: 15.5pt; line-height: 1.55; text-align: center; border-top: 1px solid #eef1f3; }}
.wfam {{ margin: 10pt 0 2pt; font-size: 11pt; }}
.wrow, .srow {{ display: flex; align-items: baseline; gap: 14pt; border-top: 1px solid #eef1f3; }}
.wrow span:first-child, .srow span:first-child {{ width: 1.1in; font-size: 8pt; color: #5b6570; }}
.wrow .heb {{ font-size: 15pt; line-height: 1.6; flex: 1; text-align: right; }}
.srow .heb {{ line-height: 2; flex: 1; text-align: right; }}
table.form {{ width: 100%; border-collapse: collapse; margin: 8pt 0 20pt; font-size: 10pt; }}
table.form th {{ text-align: left; font-weight: 600; padding: 6pt; }}
table.form td {{ border-top: 1px solid #d5dbe0; padding: 6pt; height: 0.7in; }}
table.form td.box {{ width: 1.1in; }}
.lines {{ font-size: 10.5pt; }}
.lines .line {{ border-bottom: 1px solid #c3cbd2; height: 0.42in; margin-bottom: 10pt; }}
.foot {{ position: absolute; bottom: 0.5in; left: 0.75in; right: 0.75in; font-size: 8pt; color: #8a939c; }}
</style></head><body>{"".join(pages)}</body></html>'''
    os.makedirs(OUT, exist_ok=True)
    hp = os.path.join(OUT, "design-sheet.html")
    open(hp, "w", encoding="utf8").write(html)
    pdf = os.path.join(OUT, "Tehillim-fonts-design-sheet.pdf")
    js = f'''const {{ chromium }} = require('playwright');
(async () => {{ const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{hp}'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  await p.pdf({{ path: '{pdf}', format: 'Letter', printBackground: true, preferCSSPageSize: true }});
  await b.close(); }})();'''
    subprocess.run(["node", "-e", js], check=True)
    print(pdf)


if __name__ == "__main__":
    build()

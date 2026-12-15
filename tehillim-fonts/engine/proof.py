"""Visual proofs.  Run from the tehillim-fonts directory:

  python3 -m engine.proof <font_id> glyphs [name ...]   outline proof (big, with guides + anchors; no font build)
  python3 -m engine.proof <font_id> letters             alphabet + confusable pairs + words at phone sizes
  python3 -m engine.proof <font_id> nikud               every letter x every vowel, dagesh, shin/sin, holam
  python3 -m engine.proof <font_id> taamim              every cantillation mark + multi-mark stacks
  python3 -m engine.proof <font_id> text [perek ...]    Tehillim as on a phone (light + dark, with/without taamim)
  python3 -m engine.proof <font_id> all                 everything above
  python3 -m engine.proof all compare                   the three fonts side by side (proofs/compare.png)

PNG files are written to proofs/<font_id>/<sheet>.png  (open them with the Read tool).
Options:  --scale S (glyphs zoom, default 0.26; use 0.6-1.0 to inspect joins)   --size N (px, for text)   --out path.png   --marks (include marks in `glyphs`)
"""
from __future__ import annotations
import os, sys, subprocess, html
from . import design as D, charset as C, corpus

ROOT = D.ROOT
HEB = {n: chr(cp) for n, cp in C.LETTERS}
MK = {n: chr(cp) for n, cp, _ in C.MARKS}


def shot(html_path, png, width=1200, dpr=2):
    subprocess.run(["node", os.path.join(ROOT, "engine", "shot.js"), html_path, png, str(width), str(dpr)],
                   check=True)
    return png


def _out(font_id, sheet, out=None):
    d = os.path.join(ROOT, "proofs", font_id)
    os.makedirs(d, exist_ok=True)
    return out or os.path.join(d, f"{sheet}.png")


# ------------------------------------------------------------------ outline proof
def glyph_proof(font_id, names=None, out=None, with_marks=False, scale=0.26):
    info, glyphs, kinds, style = D.load(font_id, with_marks=with_marks)
    if not names:
        names = [n for n in C.LETTER_NAMES if n in glyphs]
        names += [n for n, _ in C.HEB_PUNCT + C.PUNCT + C.DIGITS if n in glyphs]
        if with_marks:
            names += [n for n in C.MARK_NAMES if n in glyphs]
    top, bot = info["ascender"], info["descender"]
    cellh = top - bot
    cells = []
    for n in names:
        g = glyphs[n]
        ismark = kinds[n] == "mark"
        adv = g.adv if not ismark else 400
        ox = 60 if not ismark else 260
        cw = adv + 120
        guides = "".join(
            f'<line x1="0" x2="{cw}" y1="{-y}" y2="{-y}" stroke="{c}" stroke-width="2"/>'
            for y, c in ((0, "#e33"), (info["kav"], "#39c"), (info["below_y"], "#bbb"),
                         (info["above_y"], "#bbb"), (top, "#ddd"), (bot, "#ddd")))
        side = (f'<line x1="{ox}" x2="{ox}" y1="{-top}" y2="{-bot}" stroke="#9c9" stroke-width="2"/>'
                f'<line x1="{ox+adv}" x2="{ox+adv}" y1="{-top}" y2="{-bot}" stroke="#9c9" stroke-width="2"/>')
        anchors = ""
        if not ismark:
            for an, (x, y) in g.anchors.items():
                if an in ("below", "above", "dagesh", "holam", "shindot", "sindot") and (
                        an not in ("shindot", "sindot") or n == "shin"):
                    anchors += (f'<circle cx="{ox+x}" cy="{-y}" r="9" fill="none" stroke="#e0a" stroke-width="3"/>'
                                f'<text x="{ox+x+12}" y="{-y+8}" font-size="26" fill="#e0a">{an}</text>')
        else:
            anchors = f'<circle cx="{ox}" cy="0" r="9" fill="none" stroke="#e0a" stroke-width="3"/>'
        b = g.bounds
        label = f"{n}  adv {g.adv}" + (f"  x {b[0]:.0f}..{b[2]:.0f}  y {b[1]:.0f}..{b[3]:.0f}" if b else "")
        cells.append(
            f'<div class="c"><svg viewBox="0 {-top} {cw} {cellh}" width="{cw*scale:.0f}" height="{cellh*scale:.0f}">'
            f'{guides}{side}<path transform="translate({ox} 0) scale(1 -1)" d="{g.shape.svg_d()}" fill="#111" fill-opacity=".82"/>'
            f'{anchors}</svg><div class="l">{html.escape(label)}</div></div>')
    page = ('<meta charset="utf8"><style>body{font:12px sans-serif;margin:16px;background:#fff}'
            '.w{display:flex;flex-wrap:wrap;gap:10px}.c{border:1px solid #eee;padding:4px}.l{color:#555}</style>'
            f'<h3>{font_id} - outlines (red baseline, blue kav, grey mark zones, green side-bearings, pink anchors)</h3>'
            f'<div class="w">{"".join(cells)}</div>')
    path = _out(font_id, "glyphs", out)
    hp = path[:-4] + ".html"
    open(hp, "w", encoding="utf8").write(page)
    return shot(hp, path, width=1500, dpr=1)


# ------------------------------------------------------------------ font-based sheets
def _page(font_id, body, extra_css=""):
    from . import build
    build.build_if_stale(font_id)
    ttf = os.path.join(ROOT, "dist", f"{font_id}.ttf")
    return (f'<meta charset="utf8"><style>@font-face{{font-family:"F";src:url("file://{ttf}")}}'
            'body{margin:20px;background:#fff;color:#111;font-family:sans-serif}'
            '.h{font-family:"F";direction:rtl;text-align:right}'
            'h4{font:600 13px sans-serif;color:#888;margin:18px 0 6px;direction:ltr;text-align:left}'
            f'{extra_css}</style>{body}')


def _write(font_id, sheet, page, out=None, width=1200, dpr=2):
    path = _out(font_id, sheet, out)
    hp = path[:-4] + ".html"
    open(hp, "w", encoding="utf8").write(page)
    return shot(hp, path, width=width, dpr=dpr)


ALEFBET = "אבגדהוזחטיכךלמםנןסעפףצץקרשת"
CONFUSE = ["ב כ", "ד ר ך", "ה ח ת", "ו ז ן י", "ס ם", "ג נ", "ע צ", "ט מ", "ף ך ץ ן", "כ פ", "ש ט"]
WORDS = "אשרי האיש אשר לא הלך בעצת רשעים ובדרך חטאים לא עמד ובמושב לצים לא ישב כי אם בתורת יהוה חפצו ובתורתו יהגה יומם ולילה והיה כעץ שתול על פלגי מים אשר פריו יתן בעתו ועלהו לא יבול וכל אשר יעשה יצליח"


def letters_sheet(font_id, out=None):
    b = [f'<h4>alphabet 72px</h4><div class="h" style="font-size:72px;line-height:1.5">{" ".join(ALEFBET)}</div>']
    b.append('<h4>confusable groups 56px</h4><div class="h" style="font-size:56px;line-height:1.5">'
             + " &nbsp;·&nbsp; ".join(CONFUSE) + "</div>")
    for px in (32, 22, 18, 15, 12):
        b.append(f'<h4>{px}px</h4><div class="h" style="font-size:{px}px;line-height:1.6;max-width:{px*22}px;margin-left:auto">{WORDS}</div>')
    b.append('<h4>dark 20px</h4><div class="h" style="font-size:20px;line-height:1.6;background:#111;color:#eee;padding:14px;max-width:440px;margin-left:auto">'
             + WORDS + "</div>")
    b.append('<h4>punctuation / digits</h4><div class="h" style="font-size:40px;line-height:1.6">'
             'אמר: ״שלום״, (כן) [לא] א־ב ג׳ ד״ה? הלל! ׀ ׃ ׆ ... – — 0123456789 ₪</div>')
    return _write(font_id, "letters", _page(font_id, "".join(b)), out)


VOWELS = ["sheva", "hatafsegol", "hatafpatah", "hatafqamats", "hiriq", "tsere", "segol", "patah", "qamats",
          "qamatsqatan", "holam", "qubuts"]


def nikud_sheet(font_id, out=None):
    rows = []
    for name, ch in zip(C.LETTER_NAMES, [chr(cp) for _, cp in C.LETTERS]):
        cells = "".join(f"<td>{ch}{MK[v]}</td>" for v in VOWELS)
        cells += f"<td>{ch}ּ</td><td>{ch}ָּ</td><td>{ch}ַֽ</td><td>{ch}ָ֥</td><td>{ch}ֹ֗</td>"
        rows.append(f"<tr>{cells}</tr>")
    head = "".join(f"<th>{v}</th>" for v in VOWELS + ["dagesh", "dag+qamats", "patah+meteg", "qamats+merkha", "holam+revia"])
    b = [f'<h4>every letter x every vowel (48px)</h4><table class="h m"><tr>{head}</tr>{"".join(rows)}</table>']
    sp = ("שׁ שׂ שּׁ שּׂ שֹׁ שֹׂ שָׁ שִׂ  וֹ וּ וֺ  כָּ ךָ ךְ ךּ  לֹ לָ֗ לֵ֑  יִ יּ  הּ  "
          "רוּחַ נֹחַ גָּבֹהַּ יוֹדֵעַ  יְרוּשָׁלִַם  מֹשֶׁה עֹשֶׂה  לֹא רֹאשׁ  צִוָּה מִצְוֺת")
    b.append(f'<h4>special cases</h4><div class="h" style="font-size:54px;line-height:2">{sp}</div>')
    css = ".m{border-collapse:collapse;font-size:48px;line-height:1.9}.m td{padding:0 14px;border:1px solid #f0f0f0;text-align:center}.m th{font:10px sans-serif;color:#999}"
    return _write(font_id, "nikud", _page(font_id, "".join(b), css), out, width=1500)


def taamim_sheet(font_id, out=None):
    carriers = ["ב", "ל", "ו", "שׁ", "ק"]
    rows = []
    for n, cp, kind in C.MARKS:
        if not (0x0591 <= cp <= 0x05AF) and n not in ("meteg", "rafe", "upperdot", "lowerdot"):
            continue
        cells = "".join(f"<td>{c}ָ{chr(cp)}</td><td>{c}ֹ{chr(cp)}</td>" for c in carriers)
        rows.append(f'<tr><th>{n}<br>U+{cp:04X} {kind}</th><td>◌{chr(cp)}</td>{cells}</tr>')
    b = [f'<h4>every cantillation mark alone, with qamats, with holam (44px)</h4><table class="h m">{"".join(rows)}</table>']
    combos = ("רְשָׁ֫עִ֥ים חַ֭טָּאִים לֵ֝צִ֗ים הָלַךְ֮ בַּעֲצַ֢ת וַֽיְהִ֥י אַ֥שְֽׁרֵי עֹ֘שֵׂ֤ה שֹׁ֘מֵ֤ר לֹ֥א לָ֗מָּה "
              "קֹ֘דֶ֤שׁ יִֽרְאֵ֣י ר֝֗וּחַ כׇּל־ מִ֝֗י הַ֝לְל֗וּ וְ֝֗הוּא יְרוּשָׁלָֽ͏ִם")
    b.append(f'<h4>multi-mark words from Tehillim</h4><div class="h" style="font-size:54px;line-height:2.1">{combos}</div>')
    css = ".m{border-collapse:collapse;font-size:44px;line-height:2}.m td{padding:0 12px;border:1px solid #f0f0f0;text-align:center}.m th{font:10px sans-serif;color:#999;text-align:left}"
    return _write(font_id, "taamim", _page(font_id, "".join(b), css), out, width=1300)


def heb_num(n):
    out = ""
    for v, s in ((100, "ק"), (90, "צ"), (80, "פ"), (70, "ע"), (60, "ס"), (50, "נ"), (40, "מ"), (30, "ל"), (20, "כ"), (10, "י")):
        while n >= v:
            if n in (15, 16):
                break
            out += s
            n -= v
    if n == 15:
        return out + "טו"
    if n == 16:
        return out + "טז"
    return out + ("" if n == 0 else "אבגדהוזחט"[n - 1])


def text_sheet(font_id, pereks=(1, 23), size=22, out=None, taamim=True):
    ch = corpus.load()
    cols = []
    for dark in (False, True):
        for tm in ((True, False) if taamim else (False,)):
            body = ""
            for p in pereks:
                vs = ch[p - 1]
                body += f'<div class="t">תהילים {heb_num(p)}</div><p>'
                for i, v in enumerate(vs):
                    v = v if tm else corpus.strip_taamim(v)
                    body += f'<span class="n">{heb_num(i+1)}</span> {v} '
                body += "</p>"
            bg, fg = ("#121212", "#e8e6e1") if dark else ("#fbfaf7", "#1a1a1a")
            cols.append(f'<div class="ph h" style="background:{bg};color:{fg}">{body}</div>')
    css = (f".row{{display:flex;gap:14px;align-items:flex-start}}.ph{{width:390px;box-sizing:border-box;padding:22px 20px;"
           f"font-size:{size}px;line-height:{2.0 if taamim else 1.9};border-radius:18px;text-align:justify}}"
           ".t{font-size:1.15em;text-align:center;margin:6px 0 2px;opacity:.7}.n{font-size:.62em;opacity:.55}p{margin:0 0 14px}")
    page = _page(font_id, f'<div class="row">{"".join(cols)}</div>', css)
    return _write(font_id, "text", page, out, width=390 * len(cols) + 14 * len(cols) + 40)


def compare_sheet(out=None, fonts=("ashrei", "neimot", "shalva")):
    """all fonts side by side: python3 -m engine.proof all compare"""
    from . import build
    css, rows = "", ""
    line = "אַשְׁרֵי־הָאִ֗ישׁ אֲשֶׁ֤ר לֹ֥א הָלַךְ֮ בַּעֲצַ֢ת רְשָׁ֫עִ֥ים"
    ch = corpus.load()
    para = " ".join(ch[22])
    for f in fonts:
        if not os.path.exists(os.path.join(ROOT, "fonts", f, "design.py")):
            continue
        build.build_if_stale(f)
        css += f'@font-face{{font-family:"{f}";src:url("file://{ROOT}/dist/{f}.ttf")}}'
        rows += (f'<h4>{f}</h4><div style="font-family:{f};font-size:60px;direction:rtl;line-height:1.9">{line}</div>'
                 f'<div style="font-family:{f};font-size:44px;direction:rtl;line-height:1.5">{" ".join(ALEFBET)}</div>'
                 f'<div style="display:flex;gap:30px;direction:rtl"><div style="font-family:{f};font-size:20px;direction:rtl;line-height:1.95;width:390px;text-align:justify">{para}</div>'
                 f'<div style="font-family:{f};font-size:16px;direction:rtl;line-height:1.95;width:330px;text-align:justify">{corpus.strip_taamim(para)}</div></div>')
    page = f'<meta charset="utf8"><style>{css}body{{margin:20px}}h4{{font:600 13px sans-serif;color:#888;margin:18px 0 0}}</style>{rows}'
    path = out or os.path.join(ROOT, "proofs", "compare.png")
    hp = path[:-4] + ".html"
    open(hp, "w", encoding="utf8").write(page)
    return shot(hp, path, width=1300, dpr=2)


def weights_sheet(base, out=None, weights=None):
    """all weights of one family: python3 -m engine.proof <font_id> weights"""
    from . import build, weight as W
    weights = weights or list(W.WEIGHTS)
    line = "אַשְׁרֵי־הָאִ֗ישׁ אֲשֶׁ֤ר לֹ֥א הָלַךְ֮ בַּעֲצַ֢ת רְשָׁ֫עִ֥ים"
    small = corpus.load()[22][0]
    css, rows = "", ""
    for w in weights:
        fid = W.font_id(base, w)
        build.build_if_stale(fid)
        css += f'@font-face{{font-family:"w{w}";src:url("file://{ROOT}/dist/{fid}.ttf")}}'
        rows += (f'<div class="r"><div class="l">{w} {W.WEIGHTS[w]}</div>'
                 f'<div class="t" style="font-family:w{w};font-size:50px">{line}</div>'
                 f'<div class="t" style="font-family:w{w};font-size:18px;width:330px">{small}</div></div>')
    page = (f'<meta charset="utf8"><style>{css}body{{margin:20px;background:#fff;color:#111}}'
            '.r{display:flex;align-items:center;gap:26px;border-bottom:1px solid #eee;padding:6px 0}'
            '.l{font:600 13px sans-serif;color:#888;width:110px}.t{direction:rtl;line-height:1.9}</style>'
            f'<h3 style="font:600 16px sans-serif">{base}: 8 weights</h3>{rows}')
    path = out or os.path.join(ROOT, "proofs", base, "weights.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    hp = path[:-4] + ".html"
    open(hp, "w", encoding="utf8").write(page)
    return shot(hp, path, width=1500, dpr=2)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return
    font_id, sheet, rest = argv[0], argv[1], argv[2:]
    opts = {}
    args = []
    i = 0
    while i < len(rest):
        if rest[i] == "--size":
            opts["size"] = int(rest[i + 1]); i += 2
        elif rest[i] == "--out":
            opts["out"] = rest[i + 1]; i += 2
        elif rest[i] == "--scale":
            opts["scale"] = float(rest[i + 1]); i += 2
        elif rest[i] == "--marks":
            opts["marks"] = True; i += 1
        else:
            args.append(rest[i]); i += 1
    out = opts.get("out")
    res = []
    if sheet == "compare":
        print(compare_sheet(out))
        return
    if sheet == "weights":
        print(weights_sheet(font_id, out))
        return
    if sheet in ("glyphs",):
        res.append(glyph_proof(font_id, args or None, out, with_marks=opts.get("marks", False), scale=opts.get("scale", 0.26)))
    if sheet in ("letters", "all"):
        res.append(letters_sheet(font_id, out))
    if sheet in ("nikud", "all"):
        res.append(nikud_sheet(font_id, out))
    if sheet in ("taamim", "all"):
        res.append(taamim_sheet(font_id, out))
    if sheet in ("text", "all"):
        res.append(text_sheet(font_id, tuple(int(a) for a in args) or (1, 23), opts.get("size", 22), out))
    for r in res:
        print(r)


if __name__ == "__main__":
    main(sys.argv[1:])

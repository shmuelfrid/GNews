"""Compile a design into TTF + WOFF2."""
from __future__ import annotations
import os, sys, json
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.ttLib import TTFont
from . import design as D
from . import charset as C
from . import weight as W

ROOT = D.ROOT


def tt_glyph(shape):
    pen = TTGlyphPen(None)
    shape.clean().path.draw(Cu2QuPen(pen, max_err=0.6, reverse_direction=True))
    return pen.glyph()


def build(font_id, out_dir=None, quiet=False):
    info, glyphs, kinds, style = D.load(font_id)
    out_dir = out_dir or os.path.join(ROOT, "dist")
    os.makedirs(out_dir, exist_ok=True)
    cps = {cp: n for cp, n in D.codepoints().items() if n in glyphs}

    order = [".notdef", "space"] + [n for n in glyphs if n not in (".notdef", "space")]
    fb = FontBuilder(info["upm"], isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cps)
    tt = {n: tt_glyph(glyphs[n].shape) for n in order}
    fb.setupGlyf(tt)
    metrics = {}
    ymin, ymax = 0, 0
    for n in order:
        g = glyphs[n]
        b = g.bounds
        adv = 0 if kinds[n] == "mark" else g.adv
        metrics[n] = (adv, int(round(b[0])) if b else 0)
        if b:
            ymin, ymax = min(ymin, b[1]), max(ymax, b[3])
    fb.setupHorizontalMetrics(metrics)
    asc, desc = info["ascender"], info["descender"]
    fb.setupHorizontalHeader(ascent=asc, descent=desc, lineGap=0)
    fam, sty = info["family"], info["style"]
    ribbi = sty in ("Regular", "Bold")
    names = {"familyName": fam if ribbi else f"{fam} {sty}", "styleName": sty if ribbi else "Regular",
             "uniqueFontIdentifier": f"{fam}-{sty}-{info['version']}",
             "fullName": f"{fam} {sty}" if sty != "Regular" else fam,
             "psName": f"{fam.replace(' ', '')}-{sty}",
             "version": f"Version {info['version']}"}
    if not ribbi:
        names.update(typographicFamily=fam, typographicSubfamily=sty)
    fb.setupNameTable(names)
    fb.setupOS2(sTypoAscender=asc, sTypoDescender=desc, sTypoLineGap=0,
                usWinAscent=max(asc, int(ymax)), usWinDescent=max(-desc, int(-ymin)),
                version=4, fsSelection=(0x20 if sty == "Bold" else 0x40 if sty == "Regular" else 0) | 0x80, achVendID="THLM",
                sxHeight=info["kav"], sCapHeight=info["kav"],
                ulUnicodeRange1=(1 << 11) | 1, ulCodePageRange1=(1 << 5) | 1,
                usWeightClass=info.get("weight", 400))
    if sty == "Bold":
        fb.font["head"].macStyle = 1
    fb.setupPost(underlinePosition=-desc // -6, underlineThickness=50)

    from . import features as F
    fea = F.make_fea(info, glyphs, kinds, style)
    with open(os.path.join(out_dir, f"{font_id}.fea"), "w") as f:
        f.write(fea)
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    addOpenTypeFeaturesFromString(fb.font, fea)

    ttf = os.path.join(out_dir, f"{font_id}.ttf")
    fb.save(ttf)
    f = TTFont(ttf)
    f.flavor = "woff2"
    woff2 = os.path.join(out_dir, f"{font_id}.woff2")
    f.save(woff2)
    missing = [n for n in C.REQUIRED_DESIGN + C.OPTIONAL_DESIGN + C.MARK_NAMES if n not in glyphs]
    if not quiet:
        print(f"built {ttf} ({os.path.getsize(ttf)//1024} KB, {len(order)} glyphs)"
              + (f"; missing: {' '.join(missing)}" if missing else ""))
    return ttf


def build_if_stale(font_id):
    """rebuild only when the design / engine sources are newer than the compiled font"""
    import glob
    ttf = os.path.join(ROOT, "dist", f"{font_id}.ttf")
    srcs = glob.glob(os.path.join(ROOT, "engine", "*.py")) + [os.path.join(ROOT, "fonts", W.split_id(font_id)[0], "design.py")]
    if os.path.exists(ttf) and os.path.getmtime(ttf) >= max(os.path.getmtime(s) for s in srcs):
        return ttf
    return build(font_id, quiet=True)


if __name__ == "__main__":
    for fid in sys.argv[1:]:
        build(fid)

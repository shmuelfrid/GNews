"""Weights: derive the 8 weights of a family from its Regular drawing.

Every finished outline is grown (or shrunk) by an elliptical offset whose horizontal / vertical size
follows the font's own stem / roof weights, so a high-contrast design keeps its contrast at every
weight.  Letters are then rescaled vertically so baseline and kav stay put (bold roofs do not rise
above the line), and side-bearings are restored so word spacing stays even.  Marks change too, but
only about half as much: a black weight still needs crisp, separate nikud.

Font ids: "ashrei" is the Regular; "ashrei-700" is Ashrei Bold, and so on.
"""
from __future__ import annotations
import re
from .draw import Glyph, Pen, Shape, stroke

WEIGHTS = {200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium",
           600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
# stroke thickness relative to Regular
FACTOR = {200: 0.60, 300: 0.79, 400: 1.0, 500: 1.13, 600: 1.27, 700: 1.42, 800: 1.58, 900: 1.75}
MARK_SHARE = 0.45      # marks change by this share of a mark bar's own relative change


def split_id(font_id):
    m = re.fullmatch(r"(.+)-(\d{3})", font_id)
    if m and int(m.group(2)) in WEIGHTS:
        return m.group(1), int(m.group(2))
    return font_id, 400


def font_id(base, w):
    return base if w == 400 else f"{base}-{w}"


def offset(shape: Shape, dx: float, dy: float, join="round") -> Shape:
    """grow (dx, dy > 0) or shrink (< 0) a shape by dx horizontally and dy vertically on every side"""
    if shape.empty() or (abs(dx) < 0.5 and abs(dy) < 0.5):
        return shape
    import pathops
    ax, ay = max(0.5, abs(dx)), max(0.5, abs(dy))
    big = max(ax, ay)
    src = shape.clean().path
    q = src.transform(big / ax, 0, 0, big / ay, 0, 0)        # elliptical offset = circular offset in a stretched space
    band = pathops.Path()
    q.draw(band.getPen())
    band.stroke(2 * big, pathops.LineCap.BUTT_CAP,
                pathops.LineJoin.MITER_JOIN if join == "miter" else pathops.LineJoin.ROUND_JOIN, 4.0)
    band.convertConicsToQuads()
    band = band.transform(ax / big, 0, 0, ay / big, 0, 0)
    op = pathops.PathOp.UNION if dx + dy > 0 else pathops.PathOp.DIFFERENCE
    out = pathops.op(src, band, op, fix_winding=True)
    return Shape(out).clean()


def deltas(info, style, w):
    """per-side offsets: (letter dx, letter dy, mark d)"""
    f = FACTOR[w]
    v, h = info.get("stems", (70, 90))
    dx, dy0 = (f - 1) * v / 2, (f - 1) * h / 2
    k = info["kav"]
    th = h * (1 + (f - 1) * info.get("roof_share", 1.0))   # how much of the change the roofs take
    # vertical offset that, after squeezing the letter back to kav height, leaves roofs of weight th
    dy = k * (th - h) / (2 * (k - th))
    md = (f - 1) * style.get("bar", 50) / 2 * MARK_SHARE
    return dx, dy, md, dy0


def _fit_dot(g, dg, k, want, reach, step, inner=None):
    """nearest spot for dot `dg` inside letter g with the most clearance; returns (pos, margin).
    `inner`: a vowel that sits inside this letter (final kaf), to keep clear of as well"""
    db = dg.bounds
    body = g.shape | inner if inner is not None else g.shape
    ax, ay = g.anchors["dagesh"]
    x0, _, x1, _ = g.shape.bounds
    x0, x1 = min(x0, 6), max(x1, g.adv - 6)         # anywhere within the letter's own advance
    ok = lambda px, py: (px + db[0] >= x0 and px + db[2] <= x1
                         and py + db[1] >= 0.17 * k and py + db[3] <= 0.9 * k)
    cands = sorted(((ax + ix * step, ay + iy * step) for ix in range(-reach // step, reach // step + 1)
                    for iy in range(-reach // step, reach // step + 1)),
                   key=lambda t: (t[0] - ax) ** 2 + (t[1] - ay) ** 2)
    cands = [c for c in cands if ok(*c)] or [(ax, ay)]
    for margin in (want, want * 0.7, want * 0.45, want * 0.35, want * 0.25, 4, 0):
        grown = offset(body, margin, margin) if margin else body
        for px, py in cands:
            if (dg.move(px, py) & grown).empty():
                return (px, py), margin
    return (ax, ay), -1


def refit_dagesh(glyphs, kinds, info, want=34, reach=168, step=8, need=12):
    """move each letter's dagesh anchor to the nearest spot inside its counter with `want` units of
    clearance (or, failing that, the most clearance there is).  The dot must stay within the letter's
    own advance and well above the baseline, so it never meets the next letter or a vowel below.
    Letters that cannot give even `need` units get a smaller dot (dagesh.sm, swapped in by ccmp)."""
    dg = glyphs["dagesh"].shape
    k = info["kav"]
    tight = []
    inner = {}
    for n, g in glyphs.items():
        if kinds.get(n) != "base" or "dagesh" not in g.anchors or g.shape.empty():
            continue
        bx, by = g.anchors.get("below", (0, info["below_y"]))
        if by > info["below_y"] + 60 and "qamats" in glyphs:     # vowels sit inside this letter
            inner[n] = offset(glyphs["qamats"].shape.move(bx, by), 12, 12)
        pos, m = _fit_dot(g, dg, k, want, reach, step, inner.get(n))
        g.anchors["dagesh"] = (int(pos[0]), int(pos[1]))
        if m < need and n in _letters():
            tight.append(n)
    if tight:
        r = (dg.bounds[2] - dg.bounds[0]) * 0.11
        small = offset(dg, -r, -r)
        glyphs["dagesh.sm"] = Glyph(small, 0, {})
        kinds["dagesh.sm"] = "mark"
        for n in tight:
            pos, _ = _fit_dot(glyphs[n], small, k, want, reach, step, inner.get(n))
            glyphs[n].anchors["dagesh"] = (int(pos[0]), int(pos[1]))
        info["small_dagesh"] = tight


def _letters():
    from . import charset as C
    return set(C.LETTER_NAMES)


def apply(info, style, glyphs, kinds, w):
    if w == 400:
        return
    dx, dy, md, _ = deltas(info, style, w)
    join = info.get("weight_join", "round")
    k = info["kav"]
    s = k / (k + 2 * dy)
    for n, g in list(glyphs.items()):
        kind = kinds.get(n)
        if kind == "mark":
            d = min(md, 0) if n == "dagesh" else md       # the dagesh never grows: counters shrink
            glyphs[n] = Glyph(offset(g.shape, d, d, join), 0, g.anchors)
        elif kind in ("base", "punct") and n not in (".notdef", "dottedcircle") and not g.shape.empty():
            sh = offset(g.shape, dx, dy, join)
            gx = max(dx, 0)             # light weights keep their advance (a little more air suits them)
            sh = sh.move(0, dy).scale(1, s).move(gx, 0)
            anchors = {}
            for a, (x, y) in g.anchors.items():
                # anchors inside the letter (dagesh, raised vowels) follow the squeeze; mark zones stay
                inside = 0 < y < k and a not in ("below", "belowR")
                anchors[a] = (x + gx, (y + dy) * s if inside else y)
                if a in ("below", "belowR") and y > info["below_y"] + 60:   # raised below anchor (final kaf)
                    anchors[a] = (x + gx, (y + dy) * s)
            glyphs[n] = Glyph(sh, g.adv + 2 * gx, anchors)
    if "dagesh" in glyphs:
        refit_dagesh(glyphs, kinds, info)
    info["weight"] = w
    info["style"] = WEIGHTS[w]

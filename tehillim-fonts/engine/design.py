"""Load a font design module and complete it (default anchors, marks, specials, composites)."""
from __future__ import annotations
import importlib.util, os, sys
from .draw import Glyph, Shape, ellipse, rect, union
from . import charset as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INFO_DEFAULTS = dict(
    family="Untitled", style="Regular", upm=1000, version="1.000",
    kav=560,            # height of ordinary letters (top of the "roof")
    ascender=1000,      # line metrics: must clear lamed + taamim above
    descender=-480,     # line metrics: must clear final letters + nikud + taamim below
    space=250,
    # vertical zones for marks (attachment heights)
    below_y=-70,        # top edge of below marks (nikud & taamim below)
    dots_y=None,        # bottom edge of holam / shin dot / sin dot   (default kav + 60)
    rafe_y=None,        # bottom edge of rafe                          (default kav + 60)
    above_y=None,       # bottom edge of taamim above                  (default kav + 70)
    mark_gap=45,        # horizontal gap between two side-by-side marks
)


def load_module(font_id):
    from .weight import split_id
    font_id = split_id(font_id)[0]
    path = os.path.join(ROOT, "fonts", font_id, "design.py")
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    spec = importlib.util.spec_from_file_location(f"design_{font_id}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def get_info(mod):
    info = dict(INFO_DEFAULTS)
    info.update(getattr(mod, "INFO", {}))
    for k, d in (("dots_y", 60), ("rafe_y", 60), ("above_y", 70)):
        if info[k] is None:
            info[k] = info["kav"] + d
    return info


def default_anchors(name, g, info):
    b = g.bounds or (0, 0, g.adv, info["kav"])
    x0, y0, x1, y1 = b
    cx = (x0 + x1) / 2
    a = {
        "below": (cx, info["below_y"]),
        "above": (cx, info["above_y"]),
        "holam": (x0 + 30, info["dots_y"]),
        "rafe": (cx, info["rafe_y"]),
        "belowR": (max(x1 - 20, cx + info["kav"] * 0.34), info["below_y"]),
        "aboveL": (x0 + 20, info["above_y"]),
        "aboveR": (x1 - 20, info["above_y"]),
        "dagesh": (cx, info["kav"] / 2),
        "shindot": (x1 - 30, info["dots_y"]),
        "sindot": (x0 + 30, info["dots_y"]),
    }
    a["holamhaser"] = a["holam"]
    return {k: (int(round(x)), int(round(y))) for k, (x, y) in a.items()}


def dotted_circle(info, style):
    import math
    kav = info["kav"]
    r = kav * 0.36
    cx, cy = r + 60, kav / 2
    dr = max(10, style.get("dot", 34) * 0.42)
    s = Shape()
    for i in range(12):
        t = 2 * math.pi * i / 12
        s = s | ellipse(cx + r * math.cos(t), cy + r * math.sin(t), dr)
    g = Glyph(s, 2 * r + 120)
    return g


def load(font_id, with_marks=True):
    """Return (info, glyphs: dict[name -> Glyph], kinds: dict[name -> 'base'|'mark'|'punct'|'space'])."""
    mod = load_module(font_id)
    info = get_info(mod)
    designed = mod.build()
    style = dict(getattr(mod, "MARK_STYLE", {}))
    glyphs, kinds = {}, {}

    # letters
    for n in C.LETTER_NAMES:
        if n not in designed:
            continue
        g = designed[n]
        anchors = default_anchors(n, g, info)
        if n == "vav" and "holam" not in g.anchors:
            b = g.bounds
            anchors["holam"] = (int((b[0] + b[2]) / 2), info["dots_y"])
            anchors["holamhaser"] = (int(b[0] - 10), info["dots_y"])
        if "holam" in g.anchors and "holamhaser" not in g.anchors:
            if n == "vav":
                anchors["holamhaser"] = (int(g.bounds[0] - 10), info["dots_y"])
            else:
                anchors["holamhaser"] = g.anchors["holam"]
        anchors.update(g.anchors)
        glyphs[n] = Glyph(g.shape, g.adv, anchors)
        kinds[n] = "base"

    # marks
    if with_marks:
        from . import marks as M
        mk = M.make_marks(style, info)
        for n in C.MARK_NAMES:
            g = designed.get(n) or mk.get(n)
            if g is None:
                continue
            glyphs[n] = Glyph(g.shape, 0, g.anchors)
            kinds[n] = "mark"

    # punctuation, digits
    for n, _ in C.HEB_PUNCT + C.PUNCT + C.DIGITS:
        if n in designed:
            glyphs[n] = designed[n]
            kinds[n] = "punct"

    # weight (ids like "ashrei-700")
    from . import weight as WT
    WT.apply(info, style, glyphs, kinds, WT.split_id(font_id)[1])

    # specials
    sp = info["space"]
    for n, adv in (("space", sp), ("nbsp", sp), ("thinspace", sp * 0.45), ("hairspace", sp * 0.25),
                   ("zwnj", 0), ("zwj", 0), ("lrm", 0), ("rlm", 0), ("cgj", 0)):
        glyphs[n] = Glyph(Shape(), adv)
        kinds[n] = "space"
    dc = dotted_circle(info, style)
    glyphs["dottedcircle"] = Glyph(dc.shape, dc.adv, default_anchors("dottedcircle", dc, info))
    kinds["dottedcircle"] = "base"
    k = info["kav"]
    glyphs[".notdef"] = Glyph(rect(60, 0, 440, k) - rect(100, 40, 400, k - 40), 500)
    kinds[".notdef"] = "punct"

    # Yiddish digraphs
    for cp, parts in C.DIGRAPHS.items():
        if not all(p in glyphs for p in parts):
            continue
        name = "uni%04X" % cp
        # visual order: first logical letter is rightmost
        x = 0
        shape = Shape()
        for p in reversed(parts):
            shape = shape | glyphs[p].shape.move(x, 0)
            x += glyphs[p].adv - 25
        g = Glyph(shape, x + 25)
        glyphs[name] = Glyph(g.shape, g.adv, default_anchors(name, g, info))
        kinds[name] = "base"

    # precomposed presentation forms
    if with_marks:
        for cp, (base, mks) in C.PRESENTATION.items():
            if base == "yodyod_":
                base = "uni05F2"
            if base not in glyphs or not all(m in glyphs for m in mks):
                continue
            bg = glyphs[base]
            shape = bg.shape
            for m in mks:
                kind = C.MARK_KIND[m]
                ax, ay = bg.anchors.get(kind, bg.anchors["above"])
                shape = shape | glyphs[m].shape.move(ax, ay)
            name = "uni%04X" % cp
            glyphs[name] = Glyph(shape, bg.adv, dict(bg.anchors))
            kinds[name] = "base"

    return info, glyphs, kinds, style


def codepoints():
    cps = {}
    for n, cp in C.LETTERS + C.HEB_PUNCT + C.PUNCT + C.DIGITS + C.SPECIAL:
        cps[cp] = n
    for n, cp, _ in C.MARKS:
        cps[cp] = n
    for cp in list(C.DIGRAPHS) + list(C.PRESENTATION):
        cps[cp] = "uni%04X" % cp
    return cps

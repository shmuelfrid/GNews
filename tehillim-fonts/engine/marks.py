"""Shared parametric nikud & taamim library.

    make_marks(style: dict, info: dict) -> {mark_name: Glyph}

returns one glyph for EVERY name in `charset.MARKS` (20 nikud + 31 taamim).  A font styles the marks
with the `MARK_STYLE` dict of its design module; a design can still override single marks by
returning a glyph of that name from `build()`.

Origin convention (the positioning engine relies on it)
--------------------------------------------------------
* below / belowR marks HANG from the origin: top edge at y=0, bbox centred on x=0, everything y<=0.
* above / aboveL / aboveR / holam / holamhaser / shindot / sindot / rafe marks STAND on the origin:
  bottom edge at y=0, bbox centred on x=0, everything y>=0.
* dagesh is centred on the origin.
Advance widths are irrelevant (marks are zero-width).

STYLE KEYS  (all optional; lengths in font units, defaults derived from info["kav"], shown for kav=560)
------------------------------------------------------------------------------------------------------
Dots (nikud)
  dot          radius of a nikud dot                                              kav*0.062  (~35)
  dot_kind     'round' | 'square' | 'diamond'   shape of every nikud dot          'round'
  dagesh       radius of dagesh / mappiq / shuruq dot (a bit smaller: counters)   dot*0.90
  dagesh_kind  shape of the dagesh dot                                            = dot_kind
  gap_x        horizontal clear space between neighbouring dots (tsere, segol)    dot*0.72
  gap_y        vertical clear space between stacked dots (sheva, zaqef)           dot*0.72
Bars (patah / qamats / meteg / rafe)
  bar          thickness of the patah / qamats bar                                kav*0.075  (~42)
  bar_round    corner rounding of bars, 0 (sharp) .. 0.5 (fully round ends)       0.30
  vowel_w      width of patah and of the qamats bar                               kav*0.33   (~185)
  stem         thickness of the qamats stem                                       bar*0.92
  stem_len     length of the qamats stem below the bar                            bar*1.45
  qamats_kind  'T' (stem joined to the bar) | 'split' (small gap bar/stem,        'T'
               old-style "bar + drop")
  qq_kind      qamats qatan: 'bulb' (long stem ending in a round drop) |          'bulb'
               'long' (plain, clearly longer stem) | 'split' (stem detached from the bar)
  meteg_w      thickness of the meteg                                             bar*0.80
  meteg_h      height of the meteg                                                kav*0.23   (~129)
  rafe_w       width of the rafe bar                                              kav*0.29   (~162)
  rafe_h       thickness of the rafe bar                                          bar*0.62
Hataf vowels (sheva on the RIGHT, vowel on the LEFT as seen on the page - Unicode chart)
  hataf_scale  size of the dots / bar thickness inside a hataf relative to normal 0.86
  hataf_w      width of the patah / qamats bar inside a hataf                     vowel_w*0.60
  hataf_gap    clear space between the sheva and the vowel part                   dot*0.80
Taamim
  taam         stroke weight of the cantillation strokes (thick direction)        kav*0.060  (~34)
  taam_scale   overall size of all taamim (skeleton scale; weight unaffected).    1.0
               The inked size is independent of `taam`: heavier strokes get a
               slightly smaller skeleton, so depth/height stay ~170 at scale 1.0
  taam_contrast 0 = monoline (sans).  0.2-0.45 = modulated: strokes get thinner   0.0
               where the nib is edge-on: thin = taam*(1-contrast)
  taam_angle   nib rotation in degrees (counter-clockwise).  0 = vertical strokes 0
               thin, horizontal strokes thick (like square Hebrew letters);
               20..35 = broad-nib calligraphic stress.  Only matters if contrast>0
  taam_cap     'round' | 'butt' | 'square' stroke ends ('butt'/'square' are only  'round'
               clean when taam_contrast == 0)
  taam_join    'round' | 'miter' | 'bevel' corners of munah, mahpakh, darga ...   'round'
  taam_dot     radius of the dots of zaqef, segolta, tevir, upper/lower dot       dot*0.92
  taam_dot_kind shape of those dots                                               = dot_kind
  revia        "radius" of the revia (its diamond is ~2.4x this tall)             dot*1.30
  revia_kind   'diamond' | 'round' | 'square'   (diamond = unmistakable vs holam) 'diamond'
  ring         centre-line radius of the telisha circles          max(kav*0.062, ring_w*1.22) (~35)
  ring_w       stroke weight of telisha / qarney para / masora circles            taam*0.80

Orientation of every shape was verified against the Unicode Hebrew code chart shapes as rendered by
two independent reference fonts (GNU FreeSerif - full taamim; DejaVu Sans - nikud).  "Left/right"
below always mean as seen on the page.
"""
from __future__ import annotations
import math
from . import draw as _d
from .draw import Glyph, Shape, Pen, stroke, fill, rect, ellipse, dot, union, rpoly, smooth

__all__ = ["make_marks", "resolve_style", "STYLE_KEYS"]

STYLE_KEYS = [
    "dot", "dot_kind", "dagesh", "dagesh_kind", "gap_x", "gap_y",
    "bar", "bar_round", "vowel_w", "stem", "stem_len", "qamats_kind", "qq_kind",
    "meteg_w", "meteg_h", "rafe_w", "rafe_h",
    "hataf_scale", "hataf_w", "hataf_gap",
    "taam", "taam_scale", "taam_contrast", "taam_angle", "taam_cap", "taam_join",
    "taam_dot", "taam_dot_kind", "revia", "revia_kind", "ring", "ring_w",
]


def resolve_style(style: dict | None, info: dict | None) -> dict:
    """Fill in every style key (see module docstring) from `style` and info['kav']."""
    st = dict(style or {})
    kav = float((info or {}).get("kav", 560))
    unknown = [k for k in st if k not in STYLE_KEYS]
    if unknown:
        raise KeyError(f"unknown MARK_STYLE key(s) {unknown}; valid keys: {STYLE_KEYS}")

    def df(key, value):
        if st.get(key) is None:
            st[key] = value

    df("dot", kav * 0.062)
    df("dot_kind", "round")
    df("dagesh", st["dot"] * 0.90)
    df("dagesh_kind", st["dot_kind"])
    df("gap_x", st["dot"] * 0.72)
    df("gap_y", st["dot"] * 0.72)
    df("bar", kav * 0.075)
    df("bar_round", 0.30)
    df("vowel_w", kav * 0.33)
    df("stem", st["bar"] * 0.92)
    df("stem_len", st["bar"] * 1.75)
    df("qamats_kind", "T")
    df("qq_kind", "bulb")
    df("meteg_w", st["bar"] * 0.80)
    df("meteg_h", kav * 0.31)
    df("rafe_w", kav * 0.29)
    df("rafe_h", st["bar"] * 0.62)
    df("hataf_scale", 0.86)
    df("hataf_w", st["vowel_w"] * 0.60)
    df("hataf_gap", st["dot"] * 0.80)
    df("taam", kav * 0.060)
    df("taam_scale", 1.0)
    df("taam_contrast", 0.0)
    df("taam_angle", 0.0)
    df("taam_cap", "round")
    df("taam_join", "round")
    df("taam_dot", st["dot"] * 0.92)
    df("taam_dot_kind", st["dot_kind"])
    df("revia", st["dot"] * 1.75)
    df("revia_kind", "diamond")
    df("ring_w", st["taam"] * 0.80)
    df("ring", max(kav * 0.062, st["ring_w"] * 1.22))      # keeps the counter open in heavy styles
    return st


# ------------------------------------------------------------------ origin normalisation
def _hang(shape) -> Glyph:
    """top edge at y=0, bbox centred on x=0 (below marks)."""
    s = shape.clean()
    x0, y0, x1, y1 = s.bounds
    return Glyph(s.move(-(x0 + x1) / 2, -y1))


def _stand(shape) -> Glyph:
    """bottom edge at y=0, bbox centred on x=0 (above marks)."""
    s = shape.clean()
    x0, y0, x1, y1 = s.bounds
    return Glyph(s.move(-(x0 + x1) / 2, -y0))


def _centre(shape) -> Glyph:
    s = shape.clean()
    x0, y0, x1, y1 = s.bounds
    return Glyph(s.move(-(x0 + x1) / 2, -(y0 + y1) / 2))


# ------------------------------------------------------------------ the library
def make_marks(style, info):
    st = resolve_style(style, info)
    g = {}

    # ================================================================ NIKUD
    d, kind = st["dot"], st["dot_kind"]
    gx, gy = st["gap_x"], st["gap_y"]
    bar, br = st["bar"], max(0.0, min(0.5, st["bar_round"]))

    def hbar(x0, x1, top, th):
        return rect(x0, top - th, x1, top, r=th * br)

    def vbar(cx, top, bottom, w):
        return rect(cx - w / 2, bottom, cx + w / 2, top, r=w * br)

    # -- building blocks, all drawn hanging from y=0 and centred on x=0; k scales dots (hataf)
    def sheva_s(k=1.0):
        r = d * k
        return dot(0, -r, r, kind) | dot(0, -3 * r - gy * k, r, kind)

    def tsere_s(k=1.0):
        r, off = d * k, d * k + gx * k / 2
        return dot(-off, -r, r, kind) | dot(off, -r, r, kind)

    def segol_s(k=1.0):
        r = d * k
        drop = 2 * r + gy * k * 0.55            # two dots above, one below (inverted triangle)
        return tsere_s(k) | dot(0, -r - drop, r, kind)

    def patah_s(w, k=1.0):
        return hbar(-w / 2, w / 2, 0, bar * k)

    def qamats_s(w, k=1.0, form="T"):
        th, sw, sl = bar * k, st["stem"] * k, st["stem_len"] * k
        s = hbar(-w / 2, w / 2, 0, th)
        if form == "T":
            return s | rect(-sw / 2, -th - sl, sw / 2, -th / 2, r=sw * br)
        if form == "split":                      # bar, small gap, detached stem
            gap = max(th * 0.38, 12 * k)
            return s | rect(-sw / 2, -th - gap - sl * 0.95, sw / 2, -th - gap, r=sw * br)
        if form == "long":
            return s | rect(-sw / 2, -th - sl * 1.75, sw / 2, -th / 2, r=sw * br)
        if form == "bulb":                       # long stem ending in a round drop
            rb = max(sw * 0.86, d * 0.9 * k)
            bottom = -th - sl * 1.25
            return s | rect(-sw / 2, bottom, sw / 2, -th / 2) | ellipse(0, bottom - rb * 0.25, rb)
        raise ValueError(f"qamats form {form!r}")

    def hataf(vowel, k):
        """sheva on the RIGHT, vowel on the LEFT (as on the page)."""
        sh = sheva_s(k)
        vb, sb = vowel.bounds, sh.bounds
        sh = sh.move(-sb[0] + st["hataf_gap"] / 2, 0)
        vowel = vowel.move(-vb[2] - st["hataf_gap"] / 2, 0)
        return vowel | sh

    hk = st["hataf_scale"]
    g["sheva"] = _hang(sheva_s())
    g["hiriq"] = _hang(dot(0, -d, d, kind))
    g["tsere"] = _hang(tsere_s())
    g["segol"] = _hang(segol_s())
    g["patah"] = _hang(patah_s(st["vowel_w"]))
    g["qamats"] = _hang(qamats_s(st["vowel_w"], form=st["qamats_kind"]))
    qq = st["qq_kind"]
    if qq == "split" and st["qamats_kind"] == "split":
        qq = "bulb"                              # must stay distinguishable from the plain qamats
    g["qamatsqatan"] = _hang(qamats_s(st["vowel_w"], form=qq))
    g["hatafsegol"] = _hang(hataf(segol_s(hk * 0.93), hk))   # segol a touch smaller: keeps it compact
    g["hatafpatah"] = _hang(hataf(patah_s(st["hataf_w"], hk), hk))
    g["hatafqamats"] = _hang(hataf(qamats_s(st["hataf_w"], hk, form=st["qamats_kind"]), hk))
    # qubuts: three dots on a diagonal descending from upper-LEFT to lower-RIGHT
    # (slope 0.72: a little flatter than 45 degrees keeps the mark shallow under the letter)
    step = (2 * d + 0.5 * min(gx, gy)) / 1.26 * (1.2 if kind == "diamond" else 1.0)
    g["qubuts"] = _hang(union(*[dot(i * step, -i * step * 0.72, d, kind) for i in (-1, 0, 1)]))
    g["meteg"] = _hang(vbar(0, 0, -st["meteg_h"], st["meteg_w"]))
    g["holam"] = _stand(dot(0, d, d, kind))
    g["holamhaser"] = _stand(dot(0, d, d, kind))
    g["shindot"] = _stand(dot(0, d, d, kind))
    g["sindot"] = _stand(dot(0, d, d, kind))
    g["dagesh"] = _centre(dot(0, 0, st["dagesh"], st["dagesh_kind"]))
    g["rafe"] = _stand(hbar(-st["rafe_w"] / 2, st["rafe_w"] / 2, st["rafe_h"], st["rafe_h"]))

    # ================================================================ TAAMIM
    t = st["taam"]
    # skeletons below are drawn on a ~130-unit body.  A heavier stroke adds its own thickness to
    # every extent, so the skeleton shrinks a little as `taam` grows: the inked size (and therefore
    # the depth below / height above the letter) stays the same for light and heavy styles.
    kav = float((info or {}).get("kav", 560))
    S = st["taam_scale"] * max(0.9, 1.16 - (t - kav * 0.060) / 125.0)
    con = max(0.0, min(0.7, st["taam_contrast"]))
    ang = st["taam_angle"]
    cap, join = st["taam_cap"], st["taam_join"]
    td, tkind = st["taam_dot"], st["taam_dot_kind"]

    def pen(k=1.0):
        return Pen(t * k * (1 - con), t * k, ang)

    def sk(path, flip=False):
        """skeleton -> Path, scaled by taam_scale; flip mirrors left<->right BEFORE stroking so the
        nib keeps its angle (a mirrored accent is a different accent, not a mirrored pen)."""
        p = _d._as_path(path)
        return p.transform(-S if flip else S, 0, 0, S, 0, 0)

    def st_(path, flip=False, k=1.0, cap_=None, join_=None, closed=False):
        return stroke(sk(path, flip), pen(k), cap=cap_ or cap, join=join_ or join, closed=closed)

    def tdot(x, y, r=None, k_=None):
        return dot(x * S, y * S, r or td, k_ or tkind)

    # ---- single curved strokes ------------------------------------------------------------
    # tipha: starts at the top, descends and swings to the lower RIGHT  ( like  \  )
    # merkha: its mirror image, swings to the lower LEFT                ( like  /  )
    LOW = "M -30 0 C -30 -52 -8 -96 36 -116"

    def tipha_s():
        return st_(LOW)

    def merkha_s(dx=0):
        return st_(LOW, flip=True).move(dx * S, 0)

    # qadma / pashta: starts upper LEFT, arches over and comes down on the RIGHT   ( like  \  )
    # geresh: its mirror image - top leans to the RIGHT, foot on the LEFT          ( like  /  )
    HIGH = "M -36 112 C 2 100 30 58 32 0"

    def qadma_s():
        return st_(HIGH)

    def geresh_s(dx=0):
        return st_(HIGH, flip=True).move(dx * S, 0)

    # ---- angles ---------------------------------------------------------------------------
    # mahpakh / yetiv / ole: "<"  - the point is on the LEFT, the opening on the RIGHT
    def angle_s():
        return st_([(46, 46), (-44, 0), (46, -46)])

    # munah / iluy: a right angle - horizontal foot on the baseline side, upright on the RIGHT
    def munah_s():
        return st_([(-52, 0), (44, 0, 10), (44, 88)])

    # ---- etnahta family -------------------------------------------------------------------
    # etnahta: legs SPLAY outwards (a pointed-ish wishbone); yerah ben yomo is a ROUND, wider and
    # deeper bowl with only a stub of a stem - the two families must not be confused at 16 px
    cx_ = 0 if cap == "round" else t / 2 / S      # butt caps: keep the stems as long as round ones
    WISH = "M -54 0 C -44 30 -26 64 0 64 C 26 64 44 30 54 0"

    def etnahta_s():                              # wishbone: arch opening downward + stem on top
        return st_(WISH) | st_(f"M 0 64 L 0 {104 + cx_}")

    def yerah_s():                                # crescent opening upward + short stem below
        cup = "M -62 100 C -62 46 -36 16 0 16 C 36 16 62 46 62 100"
        return st_(cup) | st_(f"M 0 16 L 0 {-cx_}")

    # ---- circles --------------------------------------------------------------------------
    rr, rw = st["ring"], st["ring_w"]

    def ring_s(cx, cy, r, k=1.0):
        w = rw * k
        return stroke(ellipse(cx * S, cy * S, r, r).path, Pen(w * (1 - con), w, ang), closed=True)

    def telisha_s(flip=False, k=1.0, deg=238):
        """circle with a short tail; flip=False: tail to the lower LEFT (telisha gedola form)."""
        r = rr * k
        ry = 46 + r / S                           # ring centre height in skeleton units
        ring = ring_s(0, ry, r, k)
        # tail leaves the ring at `deg` (~240 degrees) and runs down-left to y=0
        ax, ay = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        x0, y0 = ax * r / S, ry + ay * r / S
        x1 = x0 + (0 - y0) * ax / ay
        tail = stroke(sk([(x0, y0), (x1, 0)], flip=flip), Pen(rw * k * (1 - con), rw * k, ang), cap=cap)
        return ring | tail

    # ------------------------------------------------------------------ below
    g["etnahta"] = _hang(etnahta_s())
    g["atnahhafukh"] = _hang(st_("M -54 104 C -44 74 -26 40 0 40 C 26 40 44 74 54 104")
                             | st_(f"M 0 40 L 0 {-cx_}"))
    g["yerahbenyomo"] = _hang(yerah_s())
    g["tipha"] = _hang(tipha_s())
    g["dehi"] = _hang(tipha_s())
    g["merkha"] = _hang(merkha_s())
    g["merkhakefula"] = _hang(merkha_s(0) | merkha_s(max(56, (t + 40) / S)))
    # tevir: merkha stroke with a dot at its upper LEFT, in the hollow of the curve
    mk_ = merkha_s()
    tv_r = td * 0.92
    top_x = 30 * S - t * (1 - con) / 2            # left edge of the stroke at its top
    g["tevir"] = _hang(mk_ | dot(top_x - tv_r - max(14, t * 0.42), -tv_r - 2, tv_r, tkind))
    g["munah"] = _hang(munah_s())
    g["mahpakh"] = _hang(angle_s())
    g["yetiv"] = _hang(angle_s())
    # darga: a "Z" / reversed-S step: top bar, diagonal from upper RIGHT to lower LEFT, bottom bar
    g["darga"] = _hang(st_([(-36, 96), (30, 96, 8), (-30, 0, 8), (40, 0)]))
    g["lowerdot"] = _hang(tdot(0, 0, td * 0.95))

    # ------------------------------------------------------------------ above
    g["qadma"] = _stand(qadma_s())
    g["pashta"] = _stand(qadma_s())
    g["gereshaccent"] = _stand(geresh_s())
    g["gereshmuqdam"] = _stand(geresh_s())
    g["gershayimaccent"] = _stand(geresh_s(0) | geresh_s(max(56, (t + 40) / S)))
    g["ole"] = _stand(angle_s())
    g["iluy"] = _stand(munah_s())
    g["revia"] = _stand(dot(0, 0, st["revia"], st["revia_kind"])).move(0, st["dot"] * 0.9)  # sits clearly above holam height
    g["upperdot"] = _stand(tdot(0, 0, td * 0.95))
    # zaqef qatan: two dots, one above the other
    zq = td * 2 + gy
    zaqef = dot(0, td, td, tkind) | dot(0, td + zq, td, tkind)
    g["zaqefqatan"] = _stand(zaqef)
    # zaqef gadol: the two dots with an upright bar on their LEFT
    zb = t * (1 - con * 0.5)
    zx = -td - max(gx * 0.9, 20) - zb / 2
    g["zaqefgadol"] = _stand(zaqef | rect(zx - zb / 2, 0, zx + zb / 2, 2 * td + zq, r=zb * br))
    # segolta: three dots, ONE above TWO (upright triangle - the reverse of segol)
    so = td + gx / 2
    g["segolta"] = _stand(dot(-so, td, td, tkind) | dot(so, td, td, tkind)
                          | dot(0, td + 2 * td + gy * 0.55, td, tkind))
    # shalshelet: upright zigzag (three teeth), slightly lighter stroke so it stays open
    zz = [(26, 130), (-26, 104), (26, 78), (-26, 52), (26, 26), (-19, 0)]
    g["shalshelet"] = _stand(st_(zz, k=0.84, join_="round" if join == "round" else "miter"))
    # zarqa / zinor: an S lying on its side - hump on the LEFT (end hooks down),
    # dip on the RIGHT (end hooks up); same shape, zinor is the postpositive one
    ZQ = "M -56 14 C -84 44 -54 96 -22 64 L 22 20 C 54 -12 84 40 56 70"
    g["zarqa"] = _stand(st_(ZQ, k=0.92))
    g["zinor"] = _stand(st_(ZQ, k=0.92))
    # pazer: tall upright on the LEFT, an arm leaving it low and turning up on the RIGHT ( like  μ )
    g["pazer"] = _stand(st_([(-34, 0), (-34, 118)]) | st_([(-34, 42), (36, 42, 30), (36, 118)]))
    # telisha gedola: circle with its tail to the lower LEFT;  telisha qetana: tail to the lower RIGHT
    g["telishagedola"] = _stand(telisha_s(False))
    g["telishaqetana"] = _stand(telisha_s(True))
    # qarney para ("cow's horns"): telisha qetana form on the left + telisha gedola form on the
    # right - the two tails converge downwards
    kq = 0.86
    off = rr * kq + rw * kq / 2 + max(9, rw * 0.35)
    g["qarneypara"] = _stand(telisha_s(True, kq, 256).move(-off, 0) | telisha_s(False, kq, 256).move(off, 0))
    g["masoracircle"] = _stand(ring_s(0, 0, rr * 0.95, 0.85))

    # ------------------------------------------------------------------ checks
    from . import charset as C
    missing = [n for n in C.MARK_NAMES if n not in g]
    if missing:
        raise RuntimeError(f"marks.py: missing marks {missing}")
    return g

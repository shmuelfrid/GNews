"""Ashrei - "the familiar one".

A contemporary text serif in the lineage of classic siddur / Tanakh typography, re-engineered for
phone screens: horizontals clearly heavier than verticals but with low contrast (V/H ~ 0.66), wide
open counters, small sturdy wedge spurs at the top-left of roofs and arm heads, softened corners.

System
------
* K   kav (letter height)            570
* H   horizontal weight (roofs/bases) 94
* V   vertical weight (stems)         62   (VN = 68 for the narrow one-stem letters)
* P   the main elliptical pen Pen(V, H); every roof->stem turn is stroked with it so the weight
      modulates the same way everywhere
* spur()  wedge at the left end of every roof;  flag() the small wedge head on free-standing arms
* soften() rounds every convex corner (r=7) and fillets every concave join (r=12): the gentle
      bracketing of metal type, sturdy on screen
"""
from engine.draw import *

INFO = dict(family="Ashrei", kav=570, ascender=1040, descender=-520, space=232,
            below_y=-72, mark_gap=44)
MARK_STYLE = dict(dot=39, bar=46)

K = 570
H = 102
V = 67
VN = 78
T = K - H / 2
B = H / 2
DESC = -218
ASC = K + 252
P = Pen(V, H)
PN = Pen(VN, H)
PD = Pen(76, 98)          # arms / diagonals

SF = 46    # side-bearing next to a flat stem
SR = 36    # next to a round side
SO = 28    # next to an open side / roof end / base end


# ----------------------------------------------------------------------------- helpers
def sk(pts, pen=P, cap="butt"):
    return stroke(pts, pen, cap=cap, join="round")


def _try(fn, radii):
    for r in radii:
        try:
            out = fn(r)
            if out.bounds:
                return out
        except Exception:
            continue
    return None


def soften(shape, rx=7, rc=12):
    """Round convex corners (radius rx) and fillet concave corners (radius rc)."""
    s = shape.clean()

    def close_(r):
        d = (s | stroke(s.path, 2 * r, closed=True)).clean()
        return (d - stroke(d.path, 2 * r, closed=True)).clean()

    def open_(r):
        e = (s - stroke(s.path, 2 * r, closed=True)).clean()
        return (e | stroke(e.path, 2 * r, closed=True)).clean()

    if rc:
        s = _try(close_, [rc, rc + 0.7, rc - 0.9, rc + 1.6, rc - 2.1]) or s
    if rx:
        s = _try(open_, [rx, rx + 0.6, rx - 0.7, rx + 1.3, rx - 1.6]) or s
    return s


def spur(x, top=K, h=H, rise=34, run=104, cut=38):
    """Wedge terminal for the left end of a roof whose left extreme is x (classic upward-pointing beak)."""
    return fill("M %g %g L %g %g Q %g %g %g %g L %g %g Z" % (
        x + cut, top - h, x, top + rise, x + run * 0.42, top + 3, x + run, top, x + run, top - h))


def flag(xl, top=K, ext=40, drop=88, rise=28):
    """Small wedge head to the left of an arm whose left edge is xl and whose top is `top`."""
    return fill("M %g %g L %g %g Q %g %g %g %g L %g %g Z" % (
        xl + 3, top - drop, xl - ext, top + rise, xl - 4, top + 3, xl + 44, top, xl + 44, top - drop))


def roof_stem(x0, xr, y0, r=85, pen=P, top=K, sp=True):
    """Roof from left extreme x0, turning down (corner radius r) into a stem whose RIGHT edge is xr, to y0."""
    xc = xr - pen.wx / 2
    t = top - pen.wy / 2
    s = sk([(x0 + 80, t), (xc, t, r), (xc, y0)], pen)
    if sp:
        s = s | spur(x0, top, pen.wy)
    return s


def clip(shape, y0=0, y1=K, x0=-500, x1=1500):
    return shape & rect(x0, y0, x1, y1)


def G(shape, lsb, rsb, soft=True, **anchors):
    return spaced(soften(shape) if soft else shape, lsb, rsb, anchors)


# ----------------------------------------------------------------------------- letters
def nose(x, y=322, reach=178):
    """The inner tongue of pe / final pe, hanging from the left end of the roof at x."""
    return sk([(x + V / 2, K - 10), (x + V / 2, y, 50), (x + reach, y)], Pen(V, 80))


def build():
    g = {}
    by = INFO["below_y"]

    # ---- resh family -------------------------------------------------------------
    g["resh"] = G(roof_stem(0, 428, 0, r=115), SO, SF, dagesh=(190, 250))

    xs = 468 - 46                                   # right edge of dalet's stem
    s = rect(80, K - H, 468, K) | spur(0) | rect(xs - V, 0, xs, K - 10)
    g["dalet"] = G(s, SO, SO + 2, dagesh=(185, 250), below=(250, by))

    s = roof_stem(0, 436, DESC, r=115)
    g["finalkaf"] = G(s, SO, SF, dagesh=(195, 330), below=(185, 255))

    s = roof_stem(0, 486, 0, r=78) | rect(58, 0, 58 + V, K - H - 112)
    g["he"] = G(s, SF - 8, SF, dagesh=(245, 230))

    s = roof_stem(0, 486, 0, r=78) | rect(36, 0, 36 + V, K - 10)
    g["het"] = G(s, SF - 8, SF, dagesh=(245, 230))

    xl = 142
    s = roof_stem(62, 514, 0, r=78) | rect(xl, 30, xl + V, K - 10)
    s = s | fill([(0, 0), (xl + V, 0), (xl + V, 70), (xl, 104), (64, H), (0, 66)])
    g["tav"] = G(s, SO, SF, dagesh=(315, 230))

    # ---- bet / kaf / pe ------------------------------------------------------------
    s = roof_stem(30, 428, 10, r=92) | fill([(0, 0), (480, 0), (470, H), (0, H)])
    g["bet"] = G(s, SO, SO, dagesh=(200, 285))

    xr = 452 - V / 2
    s = sk([(96, T), (xr, T, 200), (xr, B, 200), (8, B)]) | spur(12)
    g["kaf"] = G(s, SO, SR, dagesh=(205, 285))

    xr = 472 - V / 2
    s = sk([(130, T), (xr, T, 190), (xr, B, 190), (8, B)]) | spur(22, cut=22, run=130) | nose(44)
    g["pe"] = G(s, SO, SR, dagesh=(268, 205))

    s = roof_stem(40, 462, DESC, r=105, sp=False) | spur(18, cut=22, run=130) | nose(40)
    g["finalpe"] = G(s, SF - 8, SF, dagesh=(262, 205))

    # ---- narrow letters ------------------------------------------------------------
    s = roof_stem(0, 184, 0, r=52, pen=PN)
    g["vav"] = G(s, SO + 8, SF + 2, dagesh=(-52, 285))

    s = roof_stem(0, 184, DESC, r=52, pen=PN)
    g["finalnun"] = G(s, SO + 8, SF + 2, dagesh=(-52, 285))

    s = clip(stroke("M 80 %g L 110 %g Q 146 %g 146 470 Q 146 370 112 240" % (T, T, T), PN, cap="butt"), 292, K + 60) | spur(0, run=90)
    g["yod"] = G(s, SO + 8, SF, dagesh=(-52, 430))

    s = (spur(0, K + 2) | fill([(90, K - H + 2), (90, K + 2), (240, K + 2), (252, K - H + 2)]))
    s = s | rect(112, 0, 112 + VN, K - 20)
    g["zayin"] = G(s, SO + 4, SO + 2, dagesh=(0, 285))

    s = roof_stem(56, 262, 10, r=56, pen=PN) | fill([(0, 0), (274, 0), (270, H), (0, H)])
    g["nun"] = G(s, SO, SO + 4, dagesh=(70, 285))

    s = roof_stem(50, 256, 0, r=56, pen=PN)
    foot = clip(stroke("M 204 225 Q 150 60 20 -30", Pen(70, 84), cap="butt"), 0, 300)
    g["gimel"] = G(s | foot, SO, SF - 6, dagesh=(48, 310))

    # ---- lamed ---------------------------------------------------------------------
    xr = 458 - V / 2
    body = stroke("M 60 %g L 300 %g Q %g %g %g 400 Q %g 190 170 -30" % (T, T, xr, T, xr, xr), P, cap="butt")
    s = clip(body, 0, K) | rect(36, K - H, 36 + V + 2, ASC) | flag(36, ASC, ext=32, drop=74)
    g["lamed"] = G(s, SF - 8, SR, dagesh=(235, 300), above=(300, K + 70))

    # ---- mem / final mem / samekh / tet ----------------------------------------------
    xr = 532 - V / 2
    leg = clip(stroke("M 126 640 L 72 -30", Pen(78, 84), cap="butt"), 0, K)
    horn = flag(88, K, ext=44)
    roof = stroke("M 120 %g Q 160 %g 270 %g L 370 %g Q %g %g %g 400 L %g 20"
                  % (T - 85, T, T, T, xr, T, xr, xr), P, cap="butt")
    base = fill([(232, 0), (532, 0), (532, H), (240, H)])
    g["mem"] = G(leg | horn | roof | base, SO, SF, dagesh=(310, 280))

    s = roof_stem(0, 508, 10, r=85) | rect(36, 0, 36 + V, K - 10) | rect(36, 0, 508, H)
    g["finalmem"] = G(s, SF - 8, SF, dagesh=(272, 285))

    xr = 512 - V / 2
    xl = 30 + V / 2
    s = stroke("M 100 %g L 360 %g Q %g %g %g 370 Q %g %g 280 %g Q %g %g %g 300 L %g %g"
               % (T, T, xr, T, xr, xr, B, B, xl, B, xl, xl, K - 10), P, cap="butt") | spur(-8)
    g["samekh"] = G(s, SR, SR, dagesh=(272, 285))

    xl = 36 + V / 2
    xr = 536 - V / 2
    s = stroke("M %g %g L %g 230 Q %g %g 260 %g L 310 %g Q %g %g %g 230 L %g 390 Q %g %g 395 %g Q 300 %g 300 430 L 300 366"
               % (xl, K, xl, xl, B, B, B, xr, B, xr, xr, xr, T, T, T), P, cap="butt")
    g["tet"] = G(s | flag(36, K), SF - 8, SR, dagesh=(285, 215))

    # ---- ayin / tsadi --------------------------------------------------------------
    xr = 416
    right = clip(stroke("M %g %g L %g 300 Q %g 50 -30 16" % (xr, K, xr, xr), Pen(V + 2, H), cap="butt"), 0, K, x0=0)
    left = stroke("M 130 %g L 130 330 Q 130 190 290 120" % K, PD, cap="butt")
    s = right | left | flag(xr - 34, K) | flag(130 - 37, K)
    g["ayin"] = G(s, SO, SF - 8, dagesh=(268, 340))

    diag = clip(stroke("M 40 630 L 388 40", Pen(86, 100), cap="butt"), 40, K)
    arm = stroke("M 400 %g L 400 480 Q 400 380 262 330" % K, PD, cap="butt")
    base = fill([(0, 0), (446, 0), (438, H), (0, H)])
    s = diag | arm | base | flag(400 - 37, K) | flag(52, K, ext=44)
    g["tsadi"] = G(s, SO, SO + 2, dagesh=(130, 250))

    stem = stroke("M 84 %g L 84 500 Q 84 350 150 310 Q 206 275 206 180 L 206 %g" % (K, DESC), Pen(VN, 88), cap="butt")
    arm = stroke("M 396 %g L 396 470 Q 396 310 200 250" % K, PD, cap="butt")
    s = stem | arm | flag(396 - 37, K) | flag(84 - 36, K)
    g["finaltsadi"] = G(s, SO + 4, SF - 8, dagesh=(245, 450))

    # ---- qof -----------------------------------------------------------------------
    xr = 478 - V / 2
    top = stroke("M 80 %g L 310 %g Q %g %g %g 400 Q %g 205 250 150" % (T, T, xr, T, xr, xr), P, cap="butt") | spur(0)
    s = top | rect(42, DESC, 42 + V, K - H - 88)
    g["qof"] = G(s, SF - 8, SR, dagesh=(250, 300), below=(290, by))

    # ---- shin ----------------------------------------------------------------------
    xl = 40 + V / 2
    xr = 566 - V / 2
    u = stroke("M %g %g L %g %g L 280 %g Q %g %g %g 250 L %g %g"
               % (xl, K, xl, B, B, xr, B, xr, xr, K), P, cap="butt", join="miter")
    mid = stroke("M 326 %g L 326 400 Q 326 220 236 56" % K, Pen(64, 90), cap="butt")
    s = u | mid | flag(40, K) | flag(326 - 32, K) | flag(566 - V, K)
    g["shin"] = G(s, SF - 8, SF - 8, dagesh=(424, 255), shindot=(538, K + 60), sindot=(64, K + 60))

    # ---- alef ----------------------------------------------------------------------
    diag = clip(stroke("M 26 630 L 492 -40", Pen(96, 108), cap="butt"), 0, K)
    arm = stroke("M 456 %g L 456 440 Q 456 325 350 295" % K, PD, cap="butt")
    leg = stroke("M 250 345 Q 92 300 92 150 L 92 0", PD, cap="butt")
    foot = fill([(36, 0), (166, 0), (129, 50), (55, 50)])
    s = diag | arm | leg | foot | flag(456 - 37, K)
    g["alef"] = G(s, SO, SO, dagesh=(340, 140))

    # ---- punctuation ---------------------------------------------------------------
    g["maqaf"] = G(fill([(0, K - H + 8), (6, K), (250, K), (244, K - H + 8)]), 24, 24)
    g["paseq"] = G(rect(0, -40, 50, K + 40), 84, 84)
    d = 52
    g["sofpasuq"] = G(dot(0, 96, d, "diamond") | dot(0, K - 150, d, "diamond"), 62, 56, soft=False)
    gr = fill([(34, K + 30), (104, K + 30), (52, K - 170), (0, K - 170)])
    g["geresh"] = G(gr, 40, 40)
    g["gershayim"] = G(gr | gr.move(160, 0), 40, 40)
    s = roof_stem(56, 262, 10, r=56, pen=PN) | fill([(0, 0), (274, 0), (270, H), (0, H)])
    g["nunhafukha"] = G(s.flip_x(140), SO + 30, SO + 30)
    return g

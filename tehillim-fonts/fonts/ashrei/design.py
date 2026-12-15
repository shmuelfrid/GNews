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
MARK_STYLE = dict(dot=37, bar=44)

K = 570
H = 94
V = 62
VN = 68
T = K - H / 2
B = H / 2
DESC = -218
ASC = K + 252
P = Pen(V, H)
PN = Pen(VN, H)
PD = Pen(70, 92)          # arms / diagonals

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


def spur(x, top=K, h=H, rise=22, run=74, cut=24):
    """Wedge terminal for the left end of a roof whose left extreme is x. Joins a bar starting at x+run-10."""
    return fill([(x + cut, top - h), (x, top + rise), (x + run, top), (x + run, top - h)])


def flag(xl, top=K, ext=34, drop=78, rise=18):
    """Small wedge head to the left of an arm whose left edge is xl and whose top is `top`."""
    return fill([(xl + 3, top - drop), (xl - ext, top + rise), (xl + 34, top), (xl + 34, top - drop)])


def roof_stem(x0, xr, y0, r=85, pen=P, top=K, sp=True):
    """Roof from left extreme x0, turning down (corner radius r) into a stem whose RIGHT edge is xr, to y0."""
    xc = xr - pen.wx / 2
    t = top - pen.wy / 2
    s = sk([(x0 + 60, t), (xc, t, r), (xc, y0)], pen)
    if sp:
        s = s | spur(x0, top, pen.wy)
    return s


def clip(shape, y0=0, y1=K, x0=-500, x1=1500):
    return shape & rect(x0, y0, x1, y1)


def G(shape, lsb, rsb, soft=True, **anchors):
    return spaced(soften(shape) if soft else shape, lsb, rsb, anchors)


# ----------------------------------------------------------------------------- letters
def build():
    g = {}

    # ---- resh family -------------------------------------------------------------
    g["resh"] = G(roof_stem(0, 365, 0, r=100), SO, SF, dagesh=(165, 250))

    s = rect(60, K - H, 408, K) | spur(0) | rect(408 - 42 - V, 0, 408 - 42, K - 10)
    g["dalet"] = G(s, SO, SO + 4, dagesh=(165, 250))

    s = roof_stem(0, 372, DESC, r=100)
    g["finalkaf"] = G(s, SO, SF, dagesh=(160, 300), below=(150, 250))

    s = roof_stem(0, 425, 0, r=70) | rect(42, 0, 42 + V, K - H - 86)
    g["he"] = G(s, SF - 6, SF, dagesh=(215, 235))

    s = roof_stem(0, 425, 0, r=70) | rect(34, 0, 34 + V, K - 10)
    g["het"] = G(s, SF - 8, SF, dagesh=(215, 235))

    s = roof_stem(58, 448, 0, r=70) | rect(128, 30, 128 + V, K - 10)
    s = s | fill([(0, 0), (128 + V, 0), (128 + V, 60), (128, 96), (60, H - 4), (0, 62)])
    g["tav"] = G(s, SO, SF, dagesh=(275, 235))

    # ---- bet / kaf / pe ------------------------------------------------------------
    s = roof_stem(26, 372, 10, r=80) | fill([(0, 0), (418, 0), (410, H), (0, H)])
    g["bet"] = G(s, SO, SO, dagesh=(175, 285))

    s = sk([(72, T), (400 - V / 2, T, 175), (400 - V / 2, B, 175), (8, B)]) | spur(12)
    g["kaf"] = G(s, SO, SR, dagesh=(185, 285))

    nose = sk([(40 + V / 2, K - 10), (40 + V / 2, 318, 46), (205, 318)], Pen(V, 76))
    s = sk([(100, T), (415 - V / 2, T, 165), (415 - V / 2, B, 165), (8, B)]) | spur(40) | nose
    g["pe"] = G(s, SO, SR, dagesh=(232, 205))

    nose = sk([(40 + V / 2, K - 10), (40 + V / 2, 318, 46), (205, 318)], Pen(V, 76))
    s = roof_stem(40, 410, DESC, r=95) | nose
    g["finalpe"] = G(s, SF - 8, SF, dagesh=(225, 205))

    # ---- narrow letters ------------------------------------------------------------
    s = roof_stem(0, 158, 0, r=50, pen=PN)
    g["vav"] = G(s, SO + 8, SF + 2, dagesh=(-58, 285))

    s = roof_stem(0, 158, DESC, r=50, pen=PN)
    g["finalnun"] = G(s, SO + 8, SF + 2, dagesh=(-58, 285))

    s = sk([(60, T), (116, T, 46), (122, 420, 60), (96, 288)], Pen(VN, H)) | spur(0)
    g["yod"] = G(s, SO + 8, SF, dagesh=(-58, 420))

    s = fill([(24, K - H), (0, K + 20), (70, K + 4), (206, K + 4), (226, K - H + 26), (190, K - H)])
    s = s | rect(96, 0, 96 + VN, K - 20)
    g["zayin"] = G(s, SO + 4, SO + 4, dagesh=(-12, 285))

    s = roof_stem(52, 232, 10, r=50, pen=PN) | fill([(0, 0), (246, 0), (240, H), (0, H)])
    g["nun"] = G(s, SO, SO + 6, dagesh=(60, 285))

    s = roof_stem(40, 222, 0, r=50, pen=PN)
    foot = clip(stroke("M 175 215 Q 120 60 20 -20", Pen(66, 78), cap="butt"), 0, 300)
    s = s | foot
    g["gimel"] = G(s, SO, SF - 4, dagesh=(40, 300))

    # ---- lamed ---------------------------------------------------------------------
    body = stroke("M 60 %g L 250 %g Q 352 %g 352 400 Q 352 190 130 -30" % (T, T, T), P, cap="butt")
    s = clip(body, 0, K) | rect(34, K - H, 34 + V + 2, ASC) | flag(34, ASC, ext=30, drop=70)
    g["lamed"] = G(s, SF - 8, SR, dagesh=(190, 300), above=(250, K + 70))

    # ---- mem / final mem / samekh / tet ----------------------------------------------
    leg = clip(stroke("M 150 600 L 52 -30", Pen(66, 80), cap="butt"), 0, K - 6)
    horn = fill([(60, K - 78), (24, K + 22), (104, K - 4), (150, K - 70)])
    roof = stroke("M 96 %g Q 150 %g 240 %g L 330 %g Q %g %g %g 400 L %g 20"
                  % (T - 70, T, T, T, 470 - V / 2, T, 470 - V / 2, 470 - V / 2), P, cap="butt")
    base = fill([(208, 0), (470, 0), (470, H), (214, H)])
    s = leg | horn | roof | base
    g["mem"] = G(s, SO, SF, dagesh=(275, 280))

    s = roof_stem(0, 446, 10, r=75) | rect(34, 0, 34 + V, K - 10) | rect(34, 0, 446, H)
    g["finalmem"] = G(s, SF - 8, SF, dagesh=(240, 285))

    s = stroke("M 74 %g L 320 %g Q %g %g %g 370 Q %g %g 250 %g Q 66 %g 66 300 L 66 %g"
               % (T, T, 452 - V / 2, T, 452 - V / 2, 452 - V / 2, B, B, B, K - 10), P, cap="butt") | spur(22)
    g["samekh"] = G(s, SR, SR, dagesh=(245, 285))

    s = stroke("M %g %g L %g 220 Q %g %g 230 %g L 280 %g Q %g %g %g 220 L %g 400 Q %g %g 340 %g Q 262 %g 262 430 L 262 372"
               % (34 + V / 2, K - 4, 34 + V / 2, 34 + V / 2, B, B, B, 470 - V / 2, B, 470 - V / 2,
                  470 - V / 2, 470 - V / 2, T, T, T), P, cap="butt")
    s = s | flag(34, K)
    g["tet"] = G(s, SF - 6, SR, dagesh=(250, 215))

    # ---- ayin / tsadi --------------------------------------------------------------
    right = clip(stroke("M 356 %g L 356 300 Q 356 60 -20 20" % K, Pen(V + 2, H), cap="butt"), 0, K, x0=0)
    left = stroke("M 112 %g L 112 330 Q 112 215 210 150" % K, PD, cap="butt")
    s = right | left | flag(356 - 32, K) | flag(112 - 35, K)
    g["ayin"] = G(s, SO, SF - 6, dagesh=(225, 330))

    diag = clip(stroke("M 40 620 L 330 40", Pen(80, 96), cap="butt"), 40, K)
    arm = stroke("M 345 %g L 345 480 Q 345 380 222 330" % K, PD, cap="butt")
    base = fill([(0, 0), (384, 0), (378, H), (0, H)])
    s = diag | arm | base | flag(345 - 35, K) | fill([(20, K - 60), (10, K + 16), (120, K), (120, K - 60)])
    g["tsadi"] = G(s, SO, SO + 4, dagesh=(120, 250))

    stem = stroke("M 70 %g L 70 500 Q 70 330 200 300 L 200 %g" % (K, DESC), Pen(VN, 84), cap="butt")
    arm = stroke("M 352 %g L 352 470 Q 352 330 205 290" % K, PD, cap="butt")
    s = stem | arm | flag(352 - 35, K) | flag(70 - 34, K)
    g["finaltsadi"] = G(s, SO + 4, SF - 6, dagesh=(215, 440))

    # ---- qof -----------------------------------------------------------------------
    top = stroke("M 60 %g L 270 %g Q %g %g %g 400 Q %g 210 215 150" % (T, T, 418 - V / 2, T, 418 - V / 2, 418 - V / 2),
                 P, cap="butt") | spur(0)
    s = top | rect(40, DESC, 40 + V, K - H - 84)
    g["qof"] = G(s, SF - 8, SR, dagesh=(215, 300), below=(250, INFO["below_y"]))

    # ---- shin ----------------------------------------------------------------------
    u = stroke("M %g %g L %g %g L 250 %g Q %g %g %g 250 L %g %g"
               % (40 + V / 2, K, 40 + V / 2, B, B, 506 - V / 2, B, 506 - V / 2, 506 - V / 2, K), P, cap="butt", join="miter")
    mid = stroke("M 288 %g L 288 380 Q 288 250 170 130" % K, PD, cap="butt")
    s = u | mid | flag(40, K) | flag(288 - 35, K) | flag(506 - V, K)
    g["shin"] = G(s, SF - 8, SF - 6, dagesh=(378, 250), shindot=(480, K + 60), sindot=(60, K + 60))

    # ---- alef ----------------------------------------------------------------------
    diag = clip(stroke("M 30 620 L 418 -40", Pen(88, 104), cap="butt"), 0, K)
    arm = stroke("M 392 %g L 392 440 Q 392 330 300 300" % K, PD, cap="butt")
    leg = stroke("M 215 340 Q 82 300 82 150 L 82 0", PD, cap="butt")
    foot = fill([(30, 0), (150, 0), (117, 46), (47, 46)])
    s = diag | arm | leg | foot | flag(392 - 35, K)
    g["alef"] = G(s, SO, SO, dagesh=(300, 150))

    # ---- punctuation ---------------------------------------------------------------
    g["maqaf"] = G(fill([(0, K - H + 6), (4, K), (230, K), (226, K - H + 6)]), 26, 26)
    g["paseq"] = G(rect(0, -40, 46, K + 40), 80, 80)
    d = 50
    g["sofpasuq"] = G(dot(0, 92, d, "diamond") | dot(0, K - 150, d, "diamond"), 62, 56, soft=False)
    g["geresh"] = G(fill([(30, K + 30), (96, K + 30), (48, K - 170), (0, K - 170)]), 40, 40)
    g["gershayim"] = G(fill([(30, K + 30), (96, K + 30), (48, K - 170), (0, K - 170)])
                       | fill([(180, K + 30), (246, K + 30), (198, K - 170), (150, K - 170)]), 40, 40)
    s = roof_stem(52, 232, 10, r=50, pen=PN) | fill([(0, 0), (246, 0), (240, H), (0, H)])
    g["nunhafukha"] = G(s.flip_x(123), SO + 30, SO + 30)
    return g

"""Ashrei - "the familiar one".

A contemporary text serif in the lineage of classic siddur / Tanakh typography, re-engineered for
phone screens: horizontals clearly heavier than verticals but with low contrast (V/H ~ 0.65), wide
open counters, small sturdy wedge spurs at the top-left of roofs and arm heads, softened corners.

System
------
* K   kav (letter height)            570
* H   horizontal weight (roofs/bases) 98
* V   vertical weight (stems)         64   (VN = 72 for the narrow one-stem letters)
* P   the main elliptical pen Pen(V, H); every roof->stem turn is stroked with it so the weight
      modulates the same way everywhere
* PD  pen of free-standing arms (alef, ayin, tsadi ...)
* spur()  wedge at the left end of every roof
* flag()  bracketed wedge head on free-standing arms; full size on main arms, FLAG2 on secondary ones
* diag()  tapered diagonal with a slight entasis (alef, tsadi, mem leg) - never a ruler-straight bar
* soften() rounds every convex corner (r=7) and fillets every concave join (r=12): the gentle
      bracketing of metal type, sturdy on screen
* digits / general punctuation: lining figures of height FIG drawn with the pen DG
"""
from engine.draw import *

INFO = dict(family="Ashrei", kav=570, ascender=1040, descender=-520, space=232,
            below_y=-72, mark_gap=44)
MARK_STYLE = dict(dot=43, dagesh=38, bar=54, bar_round=0.22, vowel_w=196, meteg_w=46,
                  taam=46, taam_contrast=0.12, taam_dot=39)

K = 570
H = 98
V = 64
VN = 72
T = K - H / 2
B = H / 2
DESC = -218
ASC = K + 252
P = Pen(V, H)
PN = Pen(VN, H)
PD = Pen(70, 92)          # arms
FLAG2 = dict(ext=28, drop=70, rise=20)

SF = 46    # side-bearing next to a flat stem
SR = 36    # next to a round side
SO = 28    # next to an open side / roof end / base end
SB = 21    # left of a base that projects left (bet nun tsadi ayin)

FIG = 606                 # figure height
DG = Pen(78, 70)          # figures & latin punctuation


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


def flag(xl, top=K, ext=40, drop=88, rise=28, w=44):
    """Bracketed wedge head to the left of an arm whose left edge is xl and whose top is `top`."""
    return fill("M %g %g Q %g %g %g %g Q %g %g %g %g L %g %g Z" % (
        xl + 2, top - drop, xl + 1, top - drop * 0.28, xl - ext, top + rise,
        xl - 4, top + 3, xl + w, top, xl + w, top - drop))


def diag(xt, yt, xb, yb, wt, wb, bow=5):
    """Tapered diagonal: centre (xt,yt) -> (xb,yb), horizontal widths wt (top) and wb (bottom), cut
    flat at both ends; the edges carry a slight S (entasis) of `bow` units."""
    import math
    dx, dy = xb - xt, yb - yt
    d = math.hypot(dx, dy)
    nx, ny = -dy / d * bow, dx / d * bow

    def edge(ax, ay, bx, by):
        return "C %g %g %g %g %g %g" % (ax + (bx - ax) / 3 + nx, ay + (by - ay) / 3 + ny,
                                        ax + (bx - ax) * 2 / 3 - nx, ay + (by - ay) * 2 / 3 - ny, bx, by)

    return fill("M %g %g %s L %g %g %s Z" % (
        xt - wt / 2, yt, edge(xt - wt / 2, yt, xb - wb / 2, yb),
        xb + wb / 2, yb, edge(xb + wb / 2, yb, xt + wt / 2, yt)))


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
def nose(x, y=300, reach=150):
    """The inner tongue of pe / final pe: hangs from the left end of the roof at x, turns inward in a
    real curve and ends in a rounded, slightly rising tip."""
    xc = x + 30
    return stroke("M %g %g L %g %g Q %g %g %g %g L %g %g" % (
        xc, K - 10, xc, y + 78, xc, y, xc + 78, y, x + reach - 34, y + 6), Pen(60, 72), cap="round")


def letters(g):
    by = INFO["below_y"]

    # ---- resh family -------------------------------------------------------------
    g["resh"] = G(roof_stem(0, 428, 0, r=115), SO, SF, dagesh=(190, 250), above=(262, K + 70))

    xs = 422                                        # right edge of dalet's stem; roof overhangs 64
    s = rect(80, K - H, 486, K) | spur(0) | rect(xs - V, 0, xs, K - 10)
    g["dalet"] = G(s, SO, SO, dagesh=(185, 250), below=(262, by))

    s = roof_stem(0, 436, DESC, r=115)
    g["finalkaf"] = G(s, SO, SF, dagesh=(195, 330), below=(185, 255))

    s = roof_stem(0, 486, 0, r=78) | rect(58, 0, 58 + V, K - H - 114)
    g["he"] = G(s, SF - 2, SF, dagesh=(245, 230))

    s = roof_stem(0, 486, 0, r=78) | rect(36, 0, 36 + V, K - 10)
    g["het"] = G(s, SF - 2, SF, dagesh=(245, 230))

    xl = 132
    s = roof_stem(56, 486, 0, r=78) | rect(xl, 60, xl + V, K - 10)
    s = s | fill("M %g 0 L 22 0 L 30 60 Q 112 66 %g 170 L %g 170 Z" % (xl + V, xl, xl + V))
    g["tav"] = G(s, SO, SF, dagesh=(300, 230))

    # ---- bet / kaf / pe ------------------------------------------------------------
    s = roof_stem(30, 428, 10, r=92) | fill([(0, 0), (498, 0), (491, H), (0, H)])
    g["bet"] = G(s, SB, SO - 4, dagesh=(200, 285))

    xr = 452 - V / 2
    s = sk([(96, T), (xr, T, 200), (xr, B, 200), (8, B)]) | spur(12)
    g["kaf"] = G(s, SO, SR, dagesh=(205, 285))

    xr = 472 - V / 2
    s = sk([(130, T), (xr, T, 190), (xr, B, 190), (8, B)]) | spur(22, cut=22, run=130) | nose(44)
    g["pe"] = G(s, SO, SR, dagesh=(275, 190))

    s = roof_stem(40, 462, DESC, r=105, sp=False) | spur(18, cut=22, run=130) | nose(40)
    g["finalpe"] = G(s, SF - 6, SF, dagesh=(268, 185), below=(212, by))

    # ---- narrow letters ------------------------------------------------------------
    s = roof_stem(0, 184, 0, r=52, pen=PN)
    g["vav"] = G(s, SO + 10, SF + 2, dagesh=(24, 285))

    s = roof_stem(0, 184, DESC, r=52, pen=PN)
    g["finalnun"] = G(s, SO + 10, SF + 2, dagesh=(24, 285))

    s = clip(stroke("M 80 %g L 110 %g Q 146 %g 146 470 Q 146 370 112 240" % (T, T, T), PN, cap="butt"), 292, K + 60) | spur(0, run=90)
    g["yod"] = G(s, SO + 10, SF, dagesh=(8, 420))

    s = (spur(0, K + 2) | fill([(90, K - H + 2), (90, K + 2), (240, K + 2), (252, K - H + 2)]))
    s = s | rect(112, 0, 112 + VN, K - 20)
    g["zayin"] = G(s, SO + 4, SO + 2, dagesh=(44, 265))

    s = roof_stem(56, 262, 10, r=56, pen=PN) | fill([(0, 0), (274, 0), (270, H), (0, H)])
    g["nun"] = G(s, SB, SO + 4, dagesh=(74, 290))

    s = roof_stem(60, 270, 0, r=56, pen=PN)
    foot = clip(stroke("M 240 272 Q 140 146 -30 -22", Pen(70, 80), cap="butt"), -8, 300, x0=0)
    g["gimel"] = G(s | foot, SO - 4, SF - 6, dagesh=(60, 330))

    # ---- lamed ---------------------------------------------------------------------
    xr = 458 - V / 2
    body = stroke("M 60 %g L 300 %g Q %g %g %g 400 Q %g 190 170 -30" % (T, T, xr, T, xr, xr), P, cap="butt")
    s = clip(body, 0, K) | rect(36, K - H, 36 + V + 2, ASC) | flag(36, ASC, ext=32, drop=74)
    g["lamed"] = G(s, SF - 6, SR, dagesh=(235, 300), above=(300, K + 70), holam=(-26, K + 96))

    # ---- mem / final mem / samekh / tet ----------------------------------------------
    xr = 528 - V / 2
    leg = diag(118, K, 82, 0, 70, 74, bow=3)
    horn = flag(84, K, ext=38, drop=84)
    roof = stroke("M 112 %g Q 150 %g 262 %g L 366 %g Q %g %g %g 400 L %g 20"
                  % (T - 150, T - 6, T, T, xr, T, xr, xr), P, cap="butt")
    base = fill([(236, 0), (528, 0), (528, H), (243, H)])
    g["mem"] = G(leg | horn | roof | base, SO, SF, dagesh=(318, 280))

    s = roof_stem(0, 508, 10, r=85) | rect(36, 0, 36 + V, K - 10) | rect(36, 0, 508, H)
    g["finalmem"] = G(s, SF - 2, SF, dagesh=(272, 285))

    xr = 512 - V / 2
    xl = 30 + V / 2
    s = stroke("M 100 %g L 360 %g Q %g %g %g 370 Q %g %g 280 %g Q %g %g %g 300 L %g %g"
               % (T, T, xr, T, xr, xr, B, B, xl, B, xl, xl, K - 10), P, cap="butt") | spur(-8)
    g["samekh"] = G(s, SR, SR, dagesh=(272, 285))

    xl = 36 + V / 2
    xr = 512 - V / 2
    s = stroke("M %g %g L %g 230 Q %g %g 250 %g L 296 %g Q %g %g %g 230 L %g 390 Q %g %g 388 %g Q 296 %g 290 438"
               % (xl, K, xl, xl, B, B, B, xr, B, xr, xr, xr, T, T, T), P, cap="butt")
    curl = fill("M 258 442 L 322 436 Q 318 392 268 352 Q 246 346 240 366 Q 262 400 258 442 Z")
    g["tet"] = G(s | curl | flag(36, K), SF - 6, SR, dagesh=(280, 205))

    # ---- ayin / tsadi --------------------------------------------------------------
    xr = 416
    right = clip(stroke("M %g %g L %g 300 Q %g 62 -30 40" % (xr, K, xr, xr), Pen(V + 2, 80), cap="butt"), 0, K, x0=0)
    left = stroke("M 130 %g L 130 350 Q 130 225 286 172" % K, PD, cap="butt")
    s = right | left | flag(xr - 33, K, **FLAG2) | flag(130 - 35, K)
    g["ayin"] = G(s, SB, SF - 8, dagesh=(270, 365))

    dg = diag(92, K, 372, 50, 92, 104)
    arm = stroke("M 400 %g L 400 490 Q 400 395 258 348" % K, PD, cap="butt")
    base = fill([(0, 0), (446, 0), (439, H - 4), (0, H - 4)])
    s = dg | arm | base | flag(400 - 35, K, **FLAG2) | flag(48, K, ext=40, drop=80)
    g["tsadi"] = G(s, SB, SO, dagesh=(120, 255))

    stem = stroke("M 104 %g L 108 500 Q 116 330 160 240 Q 174 200 174 120 L 174 %g" % (K, DESC), Pen(VN, 88), cap="butt")
    arm = stroke("M 392 %g L 392 440 Q 392 300 180 236" % K, PD, cap="butt")
    s = stem | arm | flag(392 - 35, K, **FLAG2) | spur(22, K, 84, rise=30, run=90, cut=46)
    g["finaltsadi"] = G(s, SO, SF - 8, dagesh=(262, 420), below=(352, by))

    # ---- qof -----------------------------------------------------------------------
    xr = 478 - V / 2
    top = stroke("M 80 %g L 310 %g Q %g %g %g 400 Q %g 205 250 150" % (T, T, xr, T, xr, xr), P, cap="butt") | spur(0)
    s = top | rect(42, DESC, 42 + V, K - H - 90)
    g["qof"] = G(s, SF - 6, SR, dagesh=(250, 300), below=(338, by))

    # ---- shin ----------------------------------------------------------------------
    xr = 556 - V / 2
    u = stroke("M 90 %g L 116 150 Q 124 %g 210 %g L 286 %g Q %g %g %g 250 L %g %g"
               % (K, B, B, B, xr, B, xr, xr, K), P, cap="butt")
    mid = stroke("M 326 %g L 326 420 Q 322 230 276 76" % K, Pen(58, 84), cap="butt")
    s = u | mid | flag(60, K) | flag(326 - 29, K, **FLAG2) | flag(556 - V, K)
    g["shin"] = G(s, SF - 10, SF - 8, dagesh=(424, 255), shindot=(528, K + 60), sindot=(84, K + 60), belowR=(578, by))

    # ---- alef ----------------------------------------------------------------------
    dg = diag(76, K, 458, 0, 96, 110, bow=6) | fill([(28, K), (14, K + 26), (92, K), (40, K - 40)])
    arm = stroke("M 462 %g L 452 460 Q 440 338 290 318" % K, PD, cap="butt")
    leg = stroke("M 240 352 Q 98 312 98 160 L 98 0", PD, cap="butt")
    foot = fill([(98 - 35, 64), (98 - 51, 0), (98 + 51, 0), (98 + 35, 64)])
    s = dg | arm | leg | foot | flag(462 - 35, K)
    g["alef"] = G(s, SO, SO, dagesh=(214, 150))


def hebrew_punct(g):
    t = K - 14
    g["maqaf"] = G(fill([(0, t - 78), (6, t), (196, t), (190, t - 78)]), 36, 36)
    g["paseq"] = G(fill([(4, -20), (54, -20), (58, 60), (58, K - 70), (54, K + 10), (4, K + 10), (0, K - 70), (0, 60)]), 55, 55)
    d = 52
    g["sofpasuq"] = G(dot(0, 96, d, "diamond") | dot(0, K - 150, d, "diamond"), 62, 56, soft=False)
    gr = fill([(34, K + 30), (104, K + 30), (52, K - 170), (0, K - 170)])
    g["geresh"] = G(gr, 40, 40)
    g["gershayim"] = G(gr | gr.move(160, 0), 40, 40)
    s = roof_stem(56, 262, 10, r=56, pen=PN) | fill([(0, 0), (274, 0), (270, H), (0, H)])
    g["nunhafukha"] = G(s.flip_x(140), SO + 30, SO + 30)


# ----------------------------------------------------------------------------- latin punctuation
DOT = 50


def comma_(cx=0, cy=DOT):
    tail = fill("M %g %g C %g %g %g %g %g %g L %g %g C %g %g %g %g %g %g Z" % (
        cx + DOT, cy + 6, cx + DOT + 6, cy - 78, cx + 12, cy - 136, cx - 44, cy - 158,
        cx - 52, cy - 138, cx - 8, cy - 112, cx + 2, cy - 74, cx - 16, cy - 40))
    return ellipse(cx, cy, DOT) | tail


def punct(g):
    lo, hi = -130, 700
    pd = ellipse(0, DOT, DOT)
    g["period"] = G(pd, 52, 52, soft=False)
    g["comma"] = G(comma_(), 48, 52, soft=False)
    g["colon"] = G(pd | ellipse(0, 372, DOT), 58, 58, soft=False)
    g["semicolon"] = G(comma_() | ellipse(0, 372, DOT), 54, 58, soft=False)
    g["ellipsis"] = G(pd | pd.move(210, 0) | pd.move(420, 0), 56, 56, soft=False)
    g["exclam"] = G(pd | fill([(-40, FIG), (40, FIG), (22, 190), (-22, 190)]), 70, 70)
    q = stroke("M 34 462 Q 44 %g 176 %g Q 318 %g 318 456 Q 318 372 232 312 Q 176 272 176 186"
               % (FIG - 34, FIG - 34, FIG - 34), DG, cap="butt")
    g["question"] = G(q | pd.move(176, 0), 44, 48)

    par = stroke("M 176 %g Q 30 285 176 %g" % (hi + 10, lo - 10), Pen(70, 46), cap="butt")
    g["parenleft"] = G(par, 62, 28)
    g["parenright"] = G(par.flip_x(100), 28, 62)
    br = sk([(190, hi - 30), (64, hi - 30), (64, lo + 30), (190, lo + 30)], Pen(66, 60))
    g["bracketleft"] = G(br, 74, 28)
    g["bracketright"] = G(br.flip_x(100), 28, 74)
    bc = stroke("M 214 %g Q 132 %g 132 %g L 132 372 Q 132 285 44 285 Q 132 285 132 198 L 132 %g Q 132 %g 214 %g"
                % (hi - 28, hi - 28, hi - 110, lo + 110, lo + 28, lo + 28), Pen(62, 56), cap="butt")
    g["braceleft"] = G(bc, 40, 28)
    g["braceright"] = G(bc.flip_x(100), 28, 40)

    g["hyphen"] = G(rect(0, 212, 190, 284), 44, 44)
    g["endash"] = G(rect(0, 218, 350, 280), 44, 44)
    g["emdash"] = G(rect(0, 218, 640, 280), 40, 40)
    g["bar"] = G(rect(0, lo, 58, hi), 86, 86)
    g["slash"] = G(fill([(0, lo), (62, lo), (300, hi), (238, hi)]), 20, 20)
    g["plus"] = G(rect(0, 254, 340, 318) | rect(138, 116, 202, 456), 50, 50)
    g["equal"] = G(rect(0, 328, 340, 390) | rect(0, 180, 340, 242), 50, 50)
    bar_ = fill([(-22, -124), (22, -124), (15, 124), (-15, 124)])
    ast = bar_ | bar_.rotate(60) | bar_.rotate(-60)
    g["asterisk"] = G(ast.move(0, 470), 46, 46)

    tick = fill([(-36, FIG + 20), (36, FIG + 20), (20, FIG - 180), (-20, FIG - 180)])
    g["quotesingle"] = G(tick, 52, 52)
    g["quotedbl"] = G(tick | tick.move(150, 0), 52, 52)
    c9 = comma_(0, FIG - 40)
    c6 = c9.rotate(180, origin=(0, FIG - 100))
    g["quoteright"] = G(c9, 40, 44, soft=False)
    g["quoteleft"] = G(c6, 44, 40, soft=False)
    g["quotedblright"] = G(c9 | c9.move(166, 0), 40, 44, soft=False)
    g["quotedblleft"] = G(c6 | c6.move(166, 0), 44, 40, soft=False)
    g["quotedblbase"] = G(comma_() | comma_().move(166, 0), 40, 44, soft=False)

    ps = Pen(62, 68)
    a = sk([(31, 0), (31, FIG - 34, 76), (316, FIG - 34, 76), (316, 176)], ps)
    b = sk([(180, FIG - 176), (180, 34, 76), (465, 34, 76), (465, FIG)], ps)
    g["sheqel"] = G(a | b, 56, 56)


# ----------------------------------------------------------------------------- digits
def digits(g):
    t = FIG - DG.wy / 2
    b = DG.wy / 2
    W = 476                                         # tabular advance

    def D(shape, anchors=None):
        s = soften(shape)
        x0, _, x1, _ = s.bounds
        lsb = (W - (x1 - x0)) / 2
        return spaced(s, lsb, W - (x1 - x0) - lsb)

    def ring(cx, cy, rx, ry, pen=DG):
        return ellipse(cx, cy, rx, ry) - ellipse(cx, cy, rx - pen.wx, ry - pen.wy)

    g["zero"] = D(ring(200, FIG / 2, 200, FIG / 2 + 8))
    one = clip(stroke([(40, 452), (226, FIG + 6), (226, 0)], DG, cap="butt", join="miter"), 0, FIG, x0=40)
    g["one"] = D(one | rect(96, 0, 356, 60))
    two = stroke("M 40 444 Q 52 %g 196 %g Q 344 %g 344 436 Q 344 330 232 226 L 60 %g L 372 %g"
                 % (t, t, t, b + 6, b), DG, cap="butt", join="miter")
    g["two"] = D(clip(two, 0, FIG + 20))
    three = stroke("M 40 484 Q 76 %g 190 %g Q 334 %g 334 452 Q 334 336 170 330 Q 356 326 356 176 Q 356 %g 190 %g Q 62 %g 22 124"
                   % (t, t, t, b, b, b), DG, cap="butt")
    g["three"] = D(three)
    four = (fill([(214, FIG), (302, FIG), (302, FIG - 96), (78, 216), (0, 216), (0, 196)])
            | rect(0, 150, 404, 216) | rect(228, 0, 302, FIG))
    g["four"] = D(four)
    five = stroke("M 340 %g L 104 %g L 80 330 Q 140 376 210 376 Q 362 376 362 200 Q 362 %g 196 %g Q 70 %g 22 118"
                  % (t, t, b, b, b), DG, cap="butt", join="miter")
    g["five"] = D(five)
    six = ring(206, 196, 178, 204) | clip(stroke("M 368 %g Q 300 %g 240 %g Q 65 %g 65 196" % (FIG - 30, t, t, 560), DG, cap="butt"), 196, FIG + 20)
    g["six"] = D(six)
    g["seven"] = D(rect(0, FIG - DG.wy, 372, FIG) | fill([(288, FIG - 20), (372, FIG - 20), (372, FIG - 50), (178, 0), (94, 0)]))
    g["eight"] = D(ring(200, 448, 152, 162) | ring(200, 168, 180, 176))
    g["nine"] = D(six.rotate(180, origin=(206, FIG / 2)))


def build():
    g = {}
    letters(g)
    hebrew_punct(g)
    punct(g)
    digits(g)
    return g

"""Ashrei - "the traditional one".

A text serif in the lineage of finely printed Tehillim / siddur typography, engineered for phones:
real thick/thin contrast (stems ~55 % of the horizontals, never under 52 units), a pronounced wedge
"tag" at the left start of every roof, bracketed joins, waisted stems ending in a small flared foot,
heeled bases, tapered descenders, yod-like arms with real heads.

System
------
* K   kav (letter height)             570
* H   horizontal weight (roofs/bases) 106
* V   vertical weight (stems)          58   (VN = 64 for the narrow one-stem letters)
* P   main elliptical pen Pen(V, H): every roof->stem turn is stroked with it, so the weight
      modulates like a broad reed everywhere
* tag()    the wedge that starts every roof at the left (rises above the kav)
* flag()   bracketed wedge head of free-standing arms (alef, ayin, tsadi, shin, tet, lamed)
* stem()   waisted stem with a flared, slightly angled foot
* tail()   tapered descender with an oblique cut
* brk()    concave bracket fillet for hand-made joins
* diag()   tapered diagonal with slight entasis
* figures / general punctuation: lining figures of height FIG with vertical stress (DG) + serifs
"""
import math
from engine.draw import *

INFO = dict(family="Ashrei", kav=570, ascender=1040, descender=-470, space=236,
            below_y=-84, mark_gap=46,
            stems=(59, 112), weight_join="miter", roof_share=0.45)
MARK_STYLE = dict(dot=50, dot_kind="diamond", dagesh=47, bar=56, stem_len=100, meteg_h=176, bar_round=0.12, vowel_w=200,
                  meteg_w=50, taam=58, taam_scale=1.32, taam_contrast=0.12, taam_dot=44, taam_dot_kind="diamond")

K = 570
H = 112
V = 59
VN = 65
T = K - H / 2
B = H / 2
DESC = -222
ASC = K + 250
P = Pen(V, H)
PN = Pen(VN, H)
PD = Pen(64, 88)          # arms
RISE = 56                 # how far the tags rise above the kav

SF = 46    # side-bearing next to a flat stem
SR = 36    # next to a round side
SO = 28    # next to an open side / roof end / base end
SB = 20    # left of a base that projects left (bet nun tsadi ayin)

FIG = 606                 # figure height
DG = Pen(86, 52)          # figures & latin punctuation: vertical stress


# ----------------------------------------------------------------------------- helpers
def sk(pts, pen=P, cap="butt"):
    return stroke(pts, pen, cap=cap, join="round")


def F(fmt, *a):
    return fill(fmt % a)


def tag(x, top=K, h=H, rise=RISE, run=132, cut=30):
    """The wedge that begins a roof whose left extreme is x: an oblique left edge rising to a beak
    above the roof line, the top sweeping concavely back down into the roof."""
    return F("M %g %g L %g %g L %g %g Q %g %g %g %g L %g %g Z",
             x + cut, top - h, x, top + rise - 9, x + 9, top + rise,
             x + run * 0.36, top + 5, x + run, top, x + run, top - h)


def flag(xl, top=K, ext=50, drop=104, rise=40, w=64):
    """Bracketed wedge head to the left of an arm whose left edge is xl and whose top is `top`."""
    return F("M %g %g Q %g %g %g %g L %g %g Q %g %g %g %g L %g %g Z",
             xl + 2, top - drop, xl + 1, top - drop * 0.34, xl - ext, top + rise - 8,
             xl - ext + 8, top + rise, xl + 2, top + 4, xl + w, top, xl + w, top - drop)


def stem(xl, y0, y1, w=V, fl=14, fr=10, waist=3, fh=80, slant=5):
    """Waisted stem, left edge xl, from y1 (top) down to y0, ending in a flared, slightly angled foot."""
    xr = xl + w
    L = y1 - y0
    fh = min(fh, L * 0.45)
    return F("M %g %g C %g %g %g %g %g %g L %g %g C %g %g %g %g %g %g Z",
             xl, y1, xl + waist, y1 - L * 0.4, xl + waist, y0 + fh, xl - fl, y0,
             xr + fr, y0 + slant, xr - waist, y0 + fh, xr - waist, y1 - L * 0.4, xr, y1)


def tail(xl, y0, y1, w=V, end=38, cut=16):
    """Tapered descender: width w at y1 (top), drawn out to a fine oblique point (`end` wide) at y0;
    the taper happens in the lower half so the stem keeps its weight through the baseline zone."""
    xr = xl + w
    d = w - end
    L = y1 - y0
    return F("M %g %g C %g %g %g %g %g %g L %g %g C %g %g %g %g %g %g Z",
             xl, y1, xl, y0 + L * 0.5, xl + d * 0.25, y0 + L * 0.2, xl + d * 0.7, y0,
             xr - d * 0.3, y0 + cut, xr - d * 0.05, y0 + L * 0.2, xr, y0 + L * 0.5, xr, y1)


def dhead(x, top=K):
    """Wedge head for the top-left of a diagonal whose top-left corner is (x, top)."""
    return fill([(x + 30, top - 46), (x - 24, top + RISE - 18), (x - 15, top + RISE - 8), (x + 90, top)])


def brk(x, y, sx, sy):
    """Concave bracket in the corner (x, y); extends sx horizontally and sy vertically."""
    return F("M %g %g L %g %g Q %g %g %g %g Z", x, y, x + sx, y, x + sx * 0.12, y + sy * 0.12, x, y + sy)


def diag(xt, yt, xb, yb, wt, wb, bow=5):
    """Tapered diagonal: centre (xt,yt) -> (xb,yb), horizontal widths wt (top) and wb (bottom), cut
    flat at both ends; the edges carry a slight S (entasis) of `bow` units."""
    dx, dy = xb - xt, yb - yt
    d = math.hypot(dx, dy)
    nx, ny = -dy / d * bow, dx / d * bow

    def edge(ax, ay, bx, by):
        return "C %g %g %g %g %g %g" % (ax + (bx - ax) / 3 + nx, ay + (by - ay) / 3 + ny,
                                        ax + (bx - ax) * 2 / 3 - nx, ay + (by - ay) * 2 / 3 - ny, bx, by)

    return fill("M %g %g %s L %g %g %s Z" % (
        xt - wt / 2, yt, edge(xt - wt / 2, yt, xb - wb / 2, yb),
        xb + wb / 2, yb, edge(xb + wb / 2, yb, xt + wt / 2, yt)))


def rt(x0, xr, y0, r=85, pen=P, top=K, tg=True, end="foot"):
    """Roof from left extreme x0 turning down (radius r) into a stem whose RIGHT edge is xr, down to y0.
    end: 'foot' (flared stem) | 'tail' (tapered descender) | 'plain' (butt cut, for stems that run
    into a base)."""
    xc = xr - pen.wx / 2
    t = top - pen.wy / 2
    if end == "plain":
        s = sk([(x0 + 96, t), (xc, t, r), (xc, y0)], pen)
    else:
        ys = t - r - 24
        s = sk([(x0 + 96, t), (xc, t, r), (xc, ys)], pen)
        if end == "foot":
            s = s | stem(xr - pen.wx, y0, ys + 6, pen.wx)
        else:
            s = s | tail(xr - pen.wx, y0, ys + 6, pen.wx)
    if tg:
        s = s | tag(x0, top, pen.wy)
    return s


def base(x0, x1, h=H, heel=8, cut=16):
    """Base bar: oblique cut at the left (bottom longer), slanted heel end at the right."""
    return fill([(x0, 0), (x1, 0), (x1 - heel, h), (x0 + cut, h)])


def clip(shape, y0=0, y1=K, x0=-500, x1=1500):
    return shape & rect(x0, y0, x1, y1)


def G(shape, lsb, rsb, **anchors):
    return spaced(shape, lsb, rsb, anchors)


# ----------------------------------------------------------------------------- letters
def nose(x, y=292, reach=176):
    """Inner tongue of pe / final pe: a thin stem hanging from the left end of the roof that turns
    inward into a short, heavier shelf with a crisp oblique end."""
    xc = x + 28
    s = stroke("M %g %g L %g %g Q %g %g %g %g L %g %g" % (
        xc, K - 20, xc, y + 74, xc, y, xc + 74, y, x + reach - 8, y), Pen(56, 84), cap="butt")
    return s - fill([(x + reach - 26, y - 60), (x + reach + 20, y - 60), (x + reach + 20, y + 60)])


def letters(g):
    by = INFO["below_y"]

    # ---- resh family -------------------------------------------------------------
    g["resh"] = G(rt(0, 428, 0, r=112), SO, SF, dagesh=(190, 250), above=(262, K + 70))

    xs = 424                                        # right edge of dalet's stem; roof overhangs
    s = fill([(96, K - H), (96, K), (494, K), (484, K - H)]) | tag(0)
    s = s | stem(xs - V, 0, K - H + 4) | brk(xs - V, K - H, -40, -52) | brk(xs, K - H, 26, -30)
    g["dalet"] = G(s, SO, SO - 2, dagesh=(185, 250), below=(262, by))

    s = rt(0, 436, DESC, r=112, end="tail")
    g["finalkaf"] = G(s, SO, SF, dagesh=(195, 330), below=(185, 255))

    leg = F("M 54 0 L 124 4 C 114 70 114 200 114 %g L 58 %g C 58 200 62 70 46 0 Z", K - H - 112, K - H - 132)
    s = rt(0, 488, 0, r=76) | leg
    g["he"] = G(s, SF - 4, SF, dagesh=(250, 225))

    s = rt(0, 488, 0, r=76) | stem(36, 0, K - 30) | brk(36 + V, K - H, 34, -46)
    g["het"] = G(s, SF - 4, SF, dagesh=(250, 225))

    xl = 134
    s = rt(60, 490, 0, r=76) | rect(xl, 150, xl + V, K - 30) | brk(xl + V, K - H, 34, -46)
    s = s | F("M %g 0 L 14 0 L 22 58 Q 110 70 %g 200 L %g 200 Q %g 60 %g 0 Z", xl + V + 10, xl, xl + V, xl + V - 4, xl + V + 10)
    g["tav"] = G(s, SO, SF, dagesh=(305, 225))

    # ---- bet / kaf / pe ------------------------------------------------------------
    s = rt(30, 430, 20, r=90, end="plain") | base(0, 510, heel=10) | brk(430 - V, H, -34, 40)
    g["bet"] = G(s, SB, SO - 6, dagesh=(200, 288), holam=(72, K + 62))

    xr = 454 - V / 2
    s = sk([(108, T), (xr, T, 200), (xr, B, 200), (22, B)]) | tag(12) | fill([(22, 0), (4, 0), (22, H)])
    g["kaf"] = G(s, SO, SR, dagesh=(205, 288))

    xr = 476 - V / 2
    s = sk([(130, T), (xr, T, 188), (xr, B, 188), (22, B)]) | tag(18, cut=20) | nose(38) | fill([(22, 0), (4, 0), (22, H)])
    g["pe"] = G(s, SO, SR, dagesh=(285, 180))

    s = rt(18, 466, DESC, r=105, end="tail", tg=False) | tag(18, cut=20) | nose(38)
    g["finalpe"] = G(s, SF - 8, SF, dagesh=(280, 180), below=(215, by))

    # ---- narrow letters ------------------------------------------------------------
    s = rt(0, 180, 0, r=50, pen=PN)
    g["vav"] = G(s, SO + 8, SF + 2, dagesh=(20, 285), below=(134, by), belowR=(330, by), holam=(118, K + 60), holamhaser=(-10, K + 60))

    s = rt(0, 180, DESC, r=50, pen=PN, end="tail")
    g["finalnun"] = G(s, SO + 8, SF + 2, dagesh=(20, 285), below=(34, by))

    yod = F("M 30 %g L 0 %g L 9 %g Q 48 %g 112 %g C 160 %g 176 %g 176 %g C 176 %g 150 %g 96 %g "
            "L 84 %g C 112 %g 118 %g 112 %g Z",
            K - H, K + RISE - 9, K + RISE, K + 5, K, K, K - 34, K - 96, K - 180, K - 250, K - 290,
            K - 276, K - 230, K - 170, K - H)
    g["yod"] = G(yod, SO + 8, SF - 2, dagesh=(-4, 420))

    head = tag(0, K) | fill([(100, K - H), (100, K), (252, K), (266, K - H)])
    s = head | stem(118, 0, K - H + 4, VN) | brk(118, K - H, -30, -40) | brk(118 + VN, K - H, 30, -40)
    g["zayin"] = G(s, SO + 2, SO, dagesh=(40, 265), below=(150, by))

    s = rt(56, 262, 20, r=56, pen=PN, end="plain") | base(0, 284, heel=8) | brk(262 - VN, H, -30, 36)
    g["nun"] = G(s, SB, SO + 2, dagesh=(74, 292))

    s = rt(60, 272, 0, r=56, pen=PN)
    foot = F("M 212 262 Q 150 110 0 64 L 6 0 L 112 0 Q 176 56 214 170 Z")
    g["gimel"] = G(s | foot, SO - 4, SF - 6, dagesh=(64, 330))

    # ---- lamed ---------------------------------------------------------------------
    xr = 462 - V / 2
    body = stroke("M 70 %g L 300 %g Q %g %g %g 400 Q %g 190 150 -40" % (T, T, xr, T, xr, xr), P, cap="butt")
    asc = F("M 34 %g L 114 %g C 104 %g 92 %g 86 %g L 28 %g C 34 %g 40 %g 34 %g Z",
            K - H, K - H, K + 30, ASC - 110, ASC, ASC, ASC - 110, K + 30, K - H)
    s = clip(body, 0, K) | asc | flag(26, ASC, ext=50, drop=70, rise=38, w=60)
    g["lamed"] = G(s, SF - 4, SR, dagesh=(240, 300), above=(305, K + 70), holam=(-30, K + 96))

    # ---- mem / final mem / samekh / tet ----------------------------------------------
    xr = 536 - V / 2
    leg = F("M 93 %g L 155 %g C 146 330 132 150 142 4 L 54 0 C 74 150 84 330 93 %g Z", K - 20, K - 20, K - 20)
    horn = flag(93, K, ext=50, drop=110, rise=44, w=62)
    roof = stroke("M 120 %g Q 160 %g 270 %g L 372 %g Q %g %g %g 400 L %g 20"
                  % (T - 150, T - 4, T, T, xr, T, xr, xr), P, cap="butt")
    bs = base(250, 536, heel=0, cut=14) | brk(536 - V, H, -34, 40)
    g["mem"] = G(leg | horn | roof | bs, SO + 2, SF, dagesh=(330, 282))

    s = rt(0, 510, 20, r=82, end="plain") | rect(36, 20, 36 + V, K - 30) | rect(36, 0, 510, H)
    s = s | brk(36 + V, K - H, 34, -46) | brk(36 + V, H, 34, 40) | brk(510 - V, H, -34, 40)
    g["finalmem"] = G(s, SF - 4, SF, dagesh=(273, 288))

    xr = 516 - V / 2
    xl = 30 + V / 2
    s = stroke("M 110 %g L 360 %g Q %g %g %g 370 Q %g %g 284 %g Q %g %g %g 300 L %g %g"
               % (T, T, xr, T, xr, xr, B, B, xl, B, xl, xl, K - 30), P, cap="butt") | tag(0)
    g["samekh"] = G(s, SR, SR, dagesh=(273, 288))

    xl = 38 + V / 2
    xr = 520 - V / 2
    s = stroke("M %g %g L %g 230 Q %g %g 250 %g L 300 %g Q %g %g %g 230 L %g 390 Q %g %g 392 %g L 330 %g"
               % (xl, K - 20, xl, xl, B, B, B, xr, B, xr, xr, xr, T, T, T), P, cap="butt")
    curl = F("M 262 %g L 340 %g L 340 %g C 330 %g 320 400 288 362 C 262 350 250 372 264 %g C 272 %g 270 %g 262 %g Z",
             K - 8, K, K - H, K - H - 10, K - H - 10, K - 70, K - 30, K - 8)
    g["tet"] = G(s | curl | flag(38, K, w=V), SF - 6, SR, dagesh=(285, 205))

    # ---- ayin / tsadi --------------------------------------------------------------
    xr = 424
    right = clip(stroke("M %g %g L %g 300 Q %g 60 -40 44" % (xr, K - 10, xr, xr), Pen(V + 4, 88), cap="butt"), 0, K, x0=0)
    left = stroke("M 136 %g L 136 350 Q 136 222 330 160" % (K - 10), PD, cap="butt")
    s = right | left | flag(xr - 31, K, w=62) | flag(136 - 32, K)
    g["ayin"] = G(s, SB, SF - 10, dagesh=(278, 365), holam=(72, K + 62))

    dg = diag(96, K, 384, 50, 98, 112)
    arm = stroke("M 410 %g L 410 480 Q 410 392 236 342" % (K - 10), PD, cap="butt")
    s = dg | arm | base(0, 462, heel=10) | flag(410 - 32, K) | dhead(47)
    g["tsadi"] = G(s, SB, SO - 2, dagesh=(122, 250))

    xs = 96
    head = tag(0, K) | fill([(100, K - H), (100, K), (176, K), (xs + VN, K - H)])
    arm = stroke("M 396 %g L 396 470 Q 396 320 %g 262" % (K - 10, xs + VN - 10), PD, cap="butt")
    s = head | tail(xs, DESC, K - H + 4, VN) | brk(xs, K - H, -30, -40) | arm | flag(396 - 32, K)
    g["finaltsadi"] = G(s, SO + 2, SF - 10, dagesh=(275, 430), below=(330, by))

    # ---- qof -----------------------------------------------------------------------
    xr = 482 - V / 2
    top = stroke("M 96 %g L 310 %g Q %g %g %g 400 Q %g 210 250 150" % (T, T, xr, T, xr, xr), P, cap="butt") | tag(0)
    leg = tail(44, DESC, K - H - 110, V) | fill([(44, K - H - 112), (44, K - H - 96), (44 + V, K - H - 78), (44 + V, K - H - 112)])
    g["qof"] = G(top | leg, SF - 6, SR, dagesh=(255, 300), below=(340, by))

    # ---- shin ----------------------------------------------------------------------
    xl = 44 + V / 2
    xr = 580 - V / 2
    u = stroke("M %g %g L %g 190 Q %g %g 200 %g L 300 %g Q %g %g %g 270 L %g %g"
               % (xl, K - 10, xl, xl, B, B, B, xr, B, xr, xr, K - 10), P, cap="butt")
    mid = stroke("M 330 %g L 330 430 Q 326 240 268 90" % (K - 10), Pen(56, 84), cap="butt")
    s = u | mid | flag(44, K, w=V) | flag(330 - 28, K, ext=46, drop=96, w=56) | flag(580 - V, K, w=V)
    g["shin"] = G(s, SF - 6, SF - 8, dagesh=(440, 255), shindot=(534, K + 60), sindot=(70, K + 60), belowR=(600, by))

    # ---- alef ----------------------------------------------------------------------
    dg = diag(84, K, 452, 0, 104, 116, bow=6) | dhead(32)
    arm = stroke("M 462 %g L 462 462 Q 456 345 268 316" % (K - 10), PD, cap="butt")
    leg = stroke("M 236 356 Q 100 322 100 170 L 100 60", Pen(62, 84), cap="butt") | stem(69, 0, 110, 62, fl=18, fr=14, waist=0, fh=70)
    s = dg | arm | leg | flag(462 - 32, K)
    g["alef"] = G(s, SO, SO - 2, dagesh=(214, 150))


def hebrew_punct(g):
    t = K - 10
    g["maqaf"] = G(fill([(10, t - 84), (0, t + 14), (8, t + 18), (60, t), (200, t), (190, t - 84)]), 34, 34)
    g["paseq"] = G(F("M 0 %g L 40 %g L 40 -110 L 0 -110 Z", K + 90, K + 90), 130, 130)
    d = 52
    g["sofpasuq"] = G(dot(0, 96, d, "diamond") | dot(0, K - 150, d, "diamond"), 62, 56)
    gr = F("M 30 %g L 112 %g Q 84 %g 30 %g L 0 %g Q 40 %g 30 %g Z", K + 30, K + 30, K - 80, K - 170, K - 170, K - 60, K + 30)
    g["geresh"] = G(gr, 40, 40)
    g["gershayim"] = G(gr | gr.move(160, 0), 40, 40)
    s = rt(56, 262, 20, r=56, pen=PN, end="plain") | base(0, 284, heel=8) | brk(262 - VN, H, -30, 36)
    g["nunhafukha"] = G(s.flip_x(140), SO + 30, SO + 30)


# ----------------------------------------------------------------------------- latin punctuation
DOT = 50


def pdot(cx=0, cy=DOT + 6):
    return dot(cx, cy, DOT, "diamond")


def comma_(cx=0, cy=DOT + 6):
    tail_ = fill("M %g %g C %g %g %g %g %g %g L %g %g C %g %g %g %g %g %g Z" % (
        cx + DOT + 4, cy, cx + DOT + 8, cy - 84, cx + 12, cy - 142, cx - 46, cy - 164,
        cx - 54, cy - 144, cx - 8, cy - 116, cx + 4, cy - 76, cx - 16, cy - 40))
    return pdot(cx, cy) | tail_


def ball(cx, cy, r=45):
    return ellipse(cx, cy, r, r * 1.06)


def punct(g):
    lo, hi = -130, 700
    pd = pdot()
    g["period"] = G(pd, 48, 48)
    g["comma"] = G(comma_(), 44, 48)
    g["colon"] = G(pd | pdot(0, 372), 54, 54)
    g["semicolon"] = G(comma_() | pdot(0, 372), 50, 54)
    g["ellipsis"] = G(pd | pd.move(220, 0) | pd.move(440, 0), 52, 52)
    g["exclam"] = G(pd | F("M -46 %g L 46 %g Q 30 400 14 186 L -14 186 Q -30 400 -46 %g Z", FIG, FIG, FIG), 64, 64)
    q = stroke("M 44 452 Q 48 %g 180 %g Q 322 %g 322 452 Q 322 372 236 312 Q 180 272 180 186"
               % (FIG - 26, FIG - 26, FIG - 26), DG, cap="butt")
    g["question"] = G(q | ball(52, 446) | pd.move(180, 0), 40, 46)

    par = F("M 196 %g Q 20 285 196 %g L 218 %g Q 150 285 218 %g Z", hi, lo, lo, hi)
    g["parenleft"] = G(par, 64, 58)
    g["parenright"] = G(par.flip_x(100), 58, 64)
    br = rect(64, lo, 136, hi) | rect(64, hi - 40, 210, hi) | rect(64, lo, 210, lo + 40)
    g["bracketleft"] = G(br, 74, 26)
    g["bracketright"] = G(br.flip_x(100), 26, 74)
    bc = stroke("M 214 %g Q 132 %g 132 %g L 132 372 Q 132 285 44 285 Q 132 285 132 198 L 132 %g Q 132 %g 214 %g"
                % (hi - 24, hi - 24, hi - 110, lo + 110, lo + 24, lo + 24), Pen(70, 46), cap="butt")
    g["braceleft"] = G(bc, 40, 28)
    g["braceright"] = G(bc.flip_x(100), 28, 40)

    g["hyphen"] = G(fill([(0, 216), (8, 286), (196, 286), (188, 216)]), 42, 42)
    g["endash"] = G(rect(0, 224, 350, 280), 44, 44)
    g["emdash"] = G(rect(0, 224, 640, 280), 40, 40)
    g["bar"] = G(rect(0, lo, 56, hi), 86, 86)
    g["slash"] = G(fill([(0, lo), (58, lo), (300, hi), (242, hi)]), 20, 20)
    g["plus"] = G(rect(0, 258, 340, 314) | rect(142, 116, 198, 456), 50, 50)
    g["equal"] = G(rect(0, 330, 340, 386) | rect(0, 184, 340, 240), 50, 50)
    bar_ = F("M -26 -124 L 26 -124 Q 6 0 26 124 L -26 124 Q -6 0 -26 -124 Z")
    ast = bar_ | bar_.rotate(60) | bar_.rotate(-60)
    g["asterisk"] = G(ast.move(0, 470), 46, 46)

    tick = F("M -40 %g L 40 %g Q 26 %g 14 %g L -14 %g Q -26 %g -40 %g Z",
             FIG + 20, FIG + 20, FIG - 80, FIG - 180, FIG - 180, FIG - 80, FIG + 20)
    g["quotesingle"] = G(tick, 50, 50)
    g["quotedbl"] = G(tick | tick.move(150, 0), 50, 50)
    c9 = comma_(0, FIG - 40)
    c6 = c9.rotate(180, origin=(0, FIG - 100))
    g["quoteright"] = G(c9, 40, 44)
    g["quoteleft"] = G(c6, 44, 40)
    g["quotedblright"] = G(c9 | c9.move(170, 0), 40, 44)
    g["quotedblleft"] = G(c6 | c6.move(170, 0), 44, 40)
    g["quotedblbase"] = G(comma_() | comma_().move(170, 0), 40, 44)

    ps = Pen(58, 78)
    a = sk([(29, 0), (29, FIG - 39, 76), (316, FIG - 39, 76), (316, 176)], ps)
    b = sk([(180, FIG - 176), (180, 39, 76), (467, 39, 76), (467, FIG)], ps)
    g["sheqel"] = G(a | b, 56, 56)


# ----------------------------------------------------------------------------- digits
def digits(g):
    t = FIG - DG.wy / 2
    b = DG.wy / 2
    W = 484                                         # tabular advance
    SW = DG.wx                                      # stem

    def D(shape):
        s = shape.clean()
        x0, _, x1, _ = s.bounds
        lsb = (W - (x1 - x0)) / 2
        return spaced(s, lsb, W - (x1 - x0) - lsb)

    def ring(cx, cy, rx, ry, pen=DG):
        return ellipse(cx, cy, rx, ry) - ellipse(cx, cy, rx - pen.wx, ry - pen.wy)

    def slab(x0, x1, xs, h=40):
        """Foot serif under a stem whose left edge is xs."""
        return rect(x0, 0, x1, h) | brk(xs, h, -44, 44) | brk(xs + SW, h, 44, 44)

    g["zero"] = D(ring(200, FIG / 2, 200, FIG / 2 + 8))

    one = rect(170, 0, 170 + SW, FIG) | fill([(170 + SW, FIG), (188, FIG), (40, FIG - 112), (56, FIG - 146), (170, FIG - 84)])
    g["one"] = D(one | slab(70, 356, 170))

    two = stroke("M 48 446 Q 54 %g 200 %g Q 350 %g 350 440 Q 350 340 236 232 L 70 70" % (t, t, t), DG, cap="butt")
    two = clip(two, 0, FIG + 20) | ball(58, 440) | rect(36, 0, 384, 74) | fill([(36, 0), (36, 74), (120, 150), (150, 74)])
    two = two | fill([(344, 0), (384, 0), (384, 140), (366, 140), (344, 74)])
    g["two"] = D(two)

    three = stroke("M 52 470 Q 76 %g 194 %g Q 338 %g 338 456 Q 338 340 180 334 Q 362 330 362 178 Q 362 %g 190 %g Q 70 %g 36 130"
                   % (t, t, t, b, b, b), DG, cap="butt")
    g["three"] = D(three | ball(64, 462) | ball(50, 136))

    four = (fill([(258, FIG), (340, FIG), (62, 196), (0, 196)]) | rect(0, 150, 420, 200)
            | rect(254, 0, 254 + SW, FIG) | slab(170, 400, 254))
    g["four"] = D(four)

    five = stroke("M 112 336 Q 160 384 226 384 Q 370 384 370 204 Q 370 %g 200 %g Q 84 %g 40 124" % (b, b, b), DG, cap="butt")
    five = five | ball(54, 130) | rect(96, 326, 144, FIG) | rect(96, FIG - 74, 352, FIG)
    five = five | fill([(318, FIG - 74), (352, FIG - 74), (366, FIG + 8), (350, FIG + 8)])
    g["five"] = D(five)

    six = ring(206, 196, 182, 204) | clip(stroke("M 356 %g Q 300 %g 244 %g Q 67 %g 67 196" % (FIG - 40, t, t, 560), DG, cap="butt"), 196, FIG + 20)
    six = six | ball(344, FIG - 62, 42)
    g["six"] = D(six)

    seven = rect(14, FIG - 74, 384, FIG) | fill([(14, FIG), (14, FIG - 160), (32, FIG - 160), (62, FIG - 74)])
    seven = seven | F("M 300 %g L 384 %g Q 240 300 214 0 L 116 0 Q 150 300 300 %g Z", FIG - 60, FIG - 60, FIG - 60)
    g["seven"] = D(seven)

    g["eight"] = D(ring(200, 452, 154, 160) | ring(200, 172, 184, 180))
    g["nine"] = D(six.rotate(180, origin=(206, FIG / 2)))


def build():
    g = {}
    letters(g)
    hebrew_punct(g)
    punct(g)
    digits(g)
    return g

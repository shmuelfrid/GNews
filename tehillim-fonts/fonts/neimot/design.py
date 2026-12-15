"""Neimot - the clear one.  A humanist, nearly monoline sans for pointed Hebrew on phone screens.

System
------
* kav 560.  One elliptical pen: verticals V=80, horizontals H=88 (about 10 % heavier).
* Every stroke is drawn with flat (butt) ends and mitred joins; the finished outline is then
  "softened" (morphological opening with radius SOFT) so that every outer corner and terminal gets
  the same small radius - soft, never bubbly.  Inner joins stay crisp so counters stay open.
* Roof centre-line T, base centre-line B.  Structural corners use three radii:
  R_SQ (square-ish: he, het, tav, final mem), R_MD (medium), R_RD (round: resh, kaf, pe, samekh).
* Side-bearings: SB_F next to a flat stem, SB_R next to a round side, SB_O next to an open side.
"""
from engine.draw import *
from engine.draw import _as_path

INFO = dict(family="Neimot", kav=560, ascender=1040, descender=-500, space=250,
            below_y=-78, mark_gap=45)
MARK_STYLE = dict(dot=40, dot_kind="round", bar=46, bar_round=0.5, vowel_w=200,
                  taam=40, taam_scale=1.14, taam_contrast=0.0, taam_cap="round", taam_join="round")

K = 560
V, H = 80, 88
P = Pen(V, H)
T = K - H / 2           # roof centre-line
B = H / 2               # base centre-line
ASC = K + 255           # lamed
DESC = -225             # final letters, qof
SOFT = 13               # corner softening radius
R_SQ, R_MD, R_RD = 46, 80, 150
SB_F, SB_R, SB_O = 64, 50, 40
TOPCUT = 14             # slant of the tops of free arms (alef, ayin, shin, tsadi, tet)
CUT = 18                # slant of the left terminals of roofs and bases (pen-angle echo)


WX = 1.05               # horizontal expansion of every skeleton (wider counters, same stroke weight)


def S(sk, pen=P, cap="butt", join="miter"):
    return stroke(_as_path(sk).transform(WX, 0, 0, 1, 0, 0), pen, cap=cap, join=join)


def soften(shape, r=SOFT):
    """Round every convex corner by radius r (erode, then dilate)."""
    shape = shape.clean()
    inner = shape - stroke(shape.path, 2 * r, cap="butt", join="miter", closed=False)
    inner = inner.clean()
    if inner.empty():
        return shape
    return (inner | stroke(inner.path, 2 * r, cap="round", join="round")).clean()


def clip(shape, y0=0, y1=K, x0=-2000, x1=3000):
    return shape & rect(x0, y0, x1, y1)


def cut(shape, x, y0, y1, d=CUT):
    """Slant a left-facing horizontal terminal at x (band y0..y1): the top stays, the bottom is cut back by d."""
    return shape - fill([(x - 30, y0 - 1), (x + d, y0 - 1), (x, y1 + 1), (x - 30, y1 + 1)])


def top(shape, xc, d=TOPCUT, w=V, y=K):
    """Slant the top of a free-standing arm centred on xc: left corner stays at y, right drops by d."""
    return shape - fill([(xc - w / 2 - 1, y + 1), (xc - w / 2 - 1, y), (xc + w / 2 + 1, y - d), (xc + w / 2 + 1, y + 1)])


def G(parts, lsb, rsb, soft=SOFT, rc=(), bc=(), tc=(), **anchors):
    """rc: x positions of roof left ends to slant; bc: same for base-line strokes; tc: arm tops (centre x)."""
    s = parts if isinstance(parts, Shape) else union(*parts)
    rc, bc = [[x * WX for x in v] for v in (rc, bc)]
    anchors = {k: (v[0] * WX, v[1]) for k, v in anchors.items()}
    for x in tc:
        if isinstance(x, tuple):
            s = top(s, x[0] * WX, y=x[1])
        else:
            s = top(s, x * WX)
    for x in rc:
        s = cut(s, x, K - H, K)
    for x in bc:
        s = cut(s, x, 0, H)
    if soft:
        s = soften(s, soft)
    return spaced(s, lsb, rsb, anchors)


def build():
    g = {}

    # ---- alef: flat diagonal, arm meets it low, leg leaves it high (staggered joins, never an X)
    diag = clip(S([(0, 640), (500, -80)]))
    arm = S([(458, K), (458, 432, 70), (268, 262)])
    leg = S([(62, 0), (62, 200, 90), (196, 362)])
    g["alef"] = G([diag, arm, leg], SB_O + 2, SB_O + 2, tc=[458], dagesh=(200, 104),
                  holam=(40, K + 60), below=(262, -78))

    # ---- bet / kaf / pe / nun / gimel
    g["bet"] = G([S([(26, T), (370, T, 82), (370, B)]), S([(0, B), (478, B)])],
                 SB_O - 4, SB_O - 14, rc=[26], bc=[0], dagesh=(186, 280), below=(215, -78))
    g["kaf"] = G([S([(10, T), (396, T, 178), (396, B, 178), (10, B)])],
                 SB_O - 2, SB_R, rc=[10], bc=[10], dagesh=(182, 280))
    g["pe"] = G([S([(222, 286), (66, 286, 46), (66, T, 54), (418, T, 150), (418, B, 150), (8, B)])],
                SB_O - 2, SB_R, bc=[8], dagesh=(238, 164))
    g["nun"] = G([S([(30, T), (238, T, 62), (238, B), (0, B)])],
                 SB_O, SB_F - 4, rc=[30], bc=[0], dagesh=(88, 280), below=(130, -78))
    foot = clip(S([(240, 158), (-34, -40)]))
    g["gimel"] = G([S([(40, T), (228, T, 62), (228, 0)]), foot],
                   SB_O - 4, SB_F - 4, rc=[40], dagesh=(64, 310), below=(140, -78))

    # ---- dalet / resh / he / het / tav / final kaf
    g["dalet"] = G([S([(0, T), (470, T)]), S([(350, T), (350, 0)])],
                   SB_O - 6, SB_O - 14, soft=9, rc=[0], dagesh=(165, 250), below=(250, -78))
    g["resh"] = G([S([(0, T), (366, T, R_RD), (366, 0)])],
                  SB_O - 6, SB_F - 6, rc=[0], dagesh=(160, 250), below=(230, -78))
    g["he"] = G([S([(0, T), (420, T, R_MD), (420, 0)]), S([(58, 0), (58, 332)])],
                SB_F - 6, SB_F, rc=[0], dagesh=(240, 220))
    g["het"] = G([S([(48, 0), (48, T, R_SQ - 16), (420, T, R_MD), (420, 0)])],
                 SB_F, SB_F, dagesh=(234, 230))
    g["tav"] = G([S([(64, T), (436, T, R_MD), (436, 0)]), S([(146, T), (146, B, 52), (0, B)])],
                 SB_O, SB_F, rc=[64], bc=[0], dagesh=(290, 230), below=(250, -78))
    g["finalkaf"] = G([S([(0, T), (362, T, R_MD + 24), (362, DESC)])],
                      SB_O - 4, SB_F - 4, rc=[0], dagesh=(165, 372), below=(150, 215))

    # ---- vav / zayin / yod / final nun   (a touch heavier: narrow letters must not look thin)
    PN = Pen(V + 4, H)
    g["vav"] = G([S([(0, T), (112, T, 50), (112, 0)], PN)],
                 SB_O + 34, SB_F - 8, rc=[0], dagesh=(-14, 262), below=(104, -78),
                 holam=(96, K + 60), holamhaser=(-30, K + 60))
    zstem = clip(S("M 150 %d L 150 330 Q 150 150 128 -40" % T, PN))
    g["zayin"] = G([S([(0, T), (240, T)]), zstem],
                   SB_O + 12, SB_O + 2, rc=[0], dagesh=(22, 250), below=(138, -78),
                   holam=(40, K + 60))
    g["yod"] = G([S([(0, T), (114, T, 52), (114, 400, 70), (86, 258)], PN)],
                 SB_O + 26, SB_F - 14, rc=[0], dagesh=(-20, 392), below=(92, -78),
                 holam=(40, K + 60))
    g["finalnun"] = G([S([(0, T), (106, T, 48), (106, DESC)], PN)],
                      SB_O + 34, SB_F - 8, rc=[0], dagesh=(-18, 262))

    # ---- lamed
    g["lamed"] = G([clip(S([(54, ASC), (54, T), (404, T, 95), (404, 330, 150), (150, -40)]), 0, 2000)],
                   SB_F - 8, SB_R, tc=[(54, ASC)], dagesh=(220, 300), above=(285, K + 70),
                   holam=(150, K + 60))

    # ---- mem / final mem / samekh / tet
    lleg = clip(S([(86, 600), (62, -30)]), 0, K - 10)
    body = S([(78, 392), (240, T, 60), (470, T, 120), (470, B, 96), (226, B)])
    g["mem"] = G([lleg, body], SB_O + 8, SB_R + 6, bc=[226], tc=[(84, K - 10)], dagesh=(300, 250))
    g["finalmem"] = G([S(rpoly([(52, B), (52, T), (452, T, 100), (452, B)], closed=True)),
                       S([(6, T), (90, T)])],
                      SB_O + 10, SB_F - 4, rc=[6], dagesh=(252, 280))
    g["samekh"] = G([S(rpoly([(54, B, 172), (54, T, 40), (452, T, 96), (452, B, 172)], closed=True)),
                     S([(4, T), (90, T)])],
                    SB_O + 4, SB_R, rc=[4], dagesh=(253, 280))
    g["tet"] = G([S([(58, K), (58, B, 150), (466, B, 150), (466, T, 112), (264, T, 76), (264, 344)])],
                 SB_F - 8, SB_R, tc=[58], dagesh=(262, 190))

    # ---- ayin / tsadi / final tsadi
    g["ayin"] = G([S("M 410 560 L 410 300 C 410 132 306 %d 150 %d L 0 %d" % (B, B, B)),
                   S("M 126 560 L 126 340 C 126 222 186 150 300 86")],
                  SB_O, SB_F - 4, bc=[0], tc=[126, 410], dagesh=(268, 330))
    g["tsadi"] = G([clip(S([(26, 606), (70, 540), (392, B, 40), (0, B)])),
                    S([(402, K), (402, 432, 72), (222, 282)])],
                   SB_O, SB_F - 8, bc=[0], tc=[402], dagesh=(120, 190))
    g["finaltsadi"] = G([clip(S([(26, 616), (234, 290, 90), (234, DESC)]), DESC, K),
                         S([(408, K), (408, 444, 72), (234, 308)])],
                        SB_O + 6, SB_F - 4, tc=[408], dagesh=(244, 480), below=(96, -78))

    # ---- final pe / qof / shin
    g["finalpe"] = G([S([(222, 286), (66, 286, 46), (66, T, 54), (416, T, R_MD + 24), (416, DESC)])],
                     SB_F - 8, SB_F - 4, dagesh=(238, 150), below=(180, -78))
    g["qof"] = G([S([(0, T), (418, T, 118), (418, 280, 150), (222, 136)]),
                  S([(66, 338), (66, DESC)])],
                 SB_O, SB_R + 4, rc=[0], dagesh=(218, 320), below=(316, -78))
    g["shin"] = G([S("M 58 560 L 58 164 Q 58 %d 180 %d L 336 %d C 458 %d 522 152 522 340 L 522 560" % (B, B, B, B)),
                   S("M 300 560 L 300 390 Q 300 210 236 %d" % (B - 6))],
                  SB_F - 6, SB_F - 6, tc=[58, 300, 522], dagesh=(176, 310),
                  shindot=(540, K + 60), sindot=(40, K + 60), holam=(40, K + 60))

    # ---- Hebrew punctuation
    g["maqaf"] = G([S([(0, K - 34), (230, K - 34)], pen=Pen(V, 66))], 46, 46)
    g["paseq"] = G([S([(0, -10), (0, K + 20)], pen=Pen(50))], 104, 104, soft=10)
    g["sofpasuq"] = G(dot(0, 96, 50, "diamond") | dot(0, 400, 50, "diamond"), 74, 66, soft=0)
    nun = g["nun"].shape
    b = nun.bounds
    g["nunhafukha"] = spaced(nun.flip_x((b[0] + b[2]) / 2), SB_F, SB_O + 20)
    gr = clip(S([(72, K + 60), (10, K - 220)], pen=Pen(64)), K - 150, K + 10)
    g["geresh"] = G([gr], 52, 52, soft=10)
    g["gershayim"] = G([gr, gr.move(122, 0)], 52, 52, soft=10)

    build_punct(g)
    build_digits(g)
    return g


# ------------------------------------------------------------------ general punctuation
DH = 624                # digit height (a little taller than kav)
DT = DH - H / 2         # digit top centre-line
PT, PB = K + 120, -120  # top / bottom of parentheses, brackets, bar
RD = 52                 # radius of punctuation dots
PL = Pen(66)            # light pen for brackets, dashes, slash


def comma_s(x=0, y=RD):
    return ellipse(x, y, RD) | taper((x + 20, y - 6), (x - 26, y - 150), 62, 26)


def build_punct(g):
    R = lambda *a, **k: stroke(*a, **k)
    dt = ellipse(0, RD, RD)
    g["period"] = spaced(dt, 62, 62)
    g["comma"] = spaced(comma_s(), 56, 62)
    g["colon"] = spaced(dt | dt.move(0, 330), 70, 70)
    g["semicolon"] = spaced(comma_s() | dt.move(0, 330), 62, 70)
    g["ellipsis"] = spaced(dt | dt.move(230, 0) | dt.move(460, 0), 62, 62)
    g["exclam"] = spaced(dt | taper((0, DH - 42), (0, 196), 84, 58), 80, 80)
    q = R("M -150 470 C -150 560 -86 %d 0 %d C 92 %d 152 536 152 462 C 152 330 4 340 4 190" % (DT, DT, DT),
          Pen(V, H), cap="butt")
    g["question"] = spaced(soften(q) | ellipse(4, RD, RD), 50, 54)

    par = soften(R("M 150 %d C 30 %d -4 380 -4 %d C -4 180 30 %d 150 %d" % (PT, PT - 160, (PT + PB) / 2, PB + 160, PB),
                   Pen(72, 60), cap="butt"), 10)
    b = par.bounds
    g["parenleft"] = spaced(par, 70, 34)
    g["parenright"] = spaced(par.flip_x(0), 34, 70)
    br = soften(R([(150, PT - 33), (0, PT - 33), (0, PB + 33), (150, PB + 33)], PL, cap="butt", join="miter"), 10)
    g["bracketleft"] = spaced(br, 84, 36)
    g["bracketright"] = spaced(br.flip_x(0), 36, 84)
    m = (PT + PB) / 2
    bc = soften(R("M 170 %d C 96 %d 80 %d 80 %d L 80 %d C 80 %d 60 %d 0 %d C 60 %d 80 %d 80 %d L 80 %d C 80 %d 96 %d 170 %d"
                  % (PT - 31, PT - 31, PT - 60, PT - 130, m + 90, m + 30, m, m, m, m - 30, m - 90,
                     PB + 130, PB + 60, PB + 31, PB + 31), Pen(62), cap="butt", join="round"), 10)
    g["braceleft"] = spaced(bc, 56, 40)
    g["braceright"] = spaced(bc.flip_x(0), 40, 56)
    g["bar"] = spaced(soften(R([(0, PB), (0, PT)], PL, cap="butt"), 10), 100, 100)
    g["slash"] = spaced(soften(R([(0, PB + 20), (270, PT - 20)], PL, cap="butt"), 10), 30, 30)

    hy = 250
    for n, w, sb in (("hyphen", 210, 56), ("endash", 380, 50), ("emdash", 680, 40)):
        g[n] = spaced(soften(R([(0, hy), (w, hy)], Pen(66), cap="butt"), 12), sb, sb)
    g["plus"] = spaced(soften(R([(0, 280), (380, 280)], PL, cap="butt") | R([(190, 90), (190, 470)], PL, cap="butt"), 10), 60, 60)
    g["equal"] = spaced(soften(R([(0, 200), (380, 200)], PL, cap="butt") | R([(0, 366), (380, 366)], PL, cap="butt"), 10), 60, 60)
    ast = Shape()
    for a in (90, 210, 330):
        import math
        ast = ast | R([(0, 0), (118 * math.cos(math.radians(a)), 118 * math.sin(math.radians(a)))], Pen(54), cap="round")
    g["asterisk"] = spaced(ast.move(0, DH - 130), 50, 50)

    tick = taper((0, DH + 6), (0, DH - 150), 76, 48)
    g["quotesingle"] = spaced(tick, 60, 60)
    g["quotedbl"] = spaced(tick | tick.move(140, 0), 60, 60)
    c9 = comma_s(0, 0).scale(0.94)                       # raised comma ("9")
    c9 = c9.move(0, DH - 50 - c9.bounds[3] + 50)
    b = c9.bounds
    c6 = c9.rotate(180, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2))
    g["quoteright"] = spaced(c9, 50, 50)
    g["quoteleft"] = spaced(c6, 50, 50)
    g["quotedblright"] = spaced(c9 | c9.move(150, 0), 50, 50)
    g["quotedblleft"] = spaced(c6 | c6.move(150, 0), 50, 50)
    g["quotedblbase"] = spaced(comma_s() | comma_s(150), 56, 62)

    # sheqel: two interlocking arches
    sh = S([(0, 0), (0, T, 90), (290, T, 90), (290, 170)]) | S([(155, K - 170), (155, B, 90), (445, B, 90), (445, K)])
    g["sheqel"] = spaced(soften(sh), SB_F, SB_F)


# ------------------------------------------------------------------ digits (lining, tabular)
DADV = 530


def build_digits(g):
    b = B
    m = 326                                              # waist of 3 / 8
    d = {}
    d["zero"] = S(ellipse(200, DH / 2, 168, DH / 2 - H / 2).path)
    d["one"] = clip(S([(60, 452), (236, DT + 10), (236, 0)]), 0, DH)
    d["two"] = clip(S("M 44 452 C 44 540 110 %d 200 %d C 292 %d 352 536 352 452 C 352 330 170 200 70 %d" % (DT, DT, DT, b - 14)), 0, DH) \
        | S([(36, b), (372, b)])
    d["three"] = S("M 48 486 C 70 548 126 %d 198 %d C 286 %d 344 534 344 456 C 344 376 286 %d 176 %d" % (DT, DT, DT, m, m)) \
        | S("M 176 %d C 296 %d 364 270 364 186 C 364 100 296 %d 194 %d C 112 %d 52 84 30 150" % (m, m, b, b, b))
    d["four"] = clip(S([(300, DH + 30), (30, 176), (400, 176)]) | S([(300, 0), (300, DH)]), 0, DH, x1=300 * WX + V / 2)
    d["five"] = S([(346, DT), (96, DT), (78, 322)]) \
        | S("M 66 330 C 110 372 158 388 204 388 C 300 388 366 318 366 214 C 366 110 296 %d 196 %d C 114 %d 56 80 32 144" % (b, b, b))
    bowl = S(ellipse(202, 204, 162, 204 - b).path)
    d["six"] = bowl | S("M 334 548 C 300 %d 262 %d 222 %d C 112 %d 40 470 40 204" % (DT, DT, DT, DT))
    d["seven"] = clip(S([(30, DT), (372, DT), (150, -40)]), 0, DH)
    d["eight"] = S(ellipse(200, (DT + m) / 2, 136, (DT - m) / 2).path) | S(ellipse(200, (m + b) / 2, 166, (m - b) / 2).path)
    s6 = soften(d["six"])
    bb = s6.bounds
    d["nine"] = s6.rotate(180, ((bb[0] + bb[2]) / 2, DH / 2))
    for n, s in d.items():
        s = soften(s) if n != "nine" else s
        x0, _, x1, _ = s.bounds
        lsb = (DADV - (x1 - x0)) / 2
        if n == "one":
            lsb -= 24
        g[n] = spaced(s, lsb, DADV - (x1 - x0) - lsb)

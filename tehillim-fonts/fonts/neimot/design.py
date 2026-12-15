"""Neimot - the clear one.  A humanist, nearly monoline sans for pointed Hebrew on phone screens.

System
------
* kav 560.  One elliptical pen: verticals V=76, horizontals H=84 (about 10 % heavier).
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
MARK_STYLE = dict(dot=37, dot_kind="round", bar=44, bar_round=0.5, vowel_w=190,
                  taam=36, taam_contrast=0.0, taam_cap="round", taam_join="round")

K = 560
V, H = 76, 84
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


def top(shape, xc, d=TOPCUT, w=V):
    """Slant the top of a free-standing arm centred on xc: left corner stays at kav, right drops by d."""
    return shape - fill([(xc - w / 2 - 1, K + 1), (xc - w / 2 - 1, K), (xc + w / 2 + 1, K - d), (xc + w / 2 + 1, K + 1)])


def G(parts, lsb, rsb, soft=SOFT, rc=(), bc=(), tc=(), **anchors):
    """rc: x positions of roof left ends to slant; bc: same for base-line strokes; tc: arm tops (centre x)."""
    s = parts if isinstance(parts, Shape) else union(*parts)
    rc, bc, tc = [[x * WX for x in v] for v in (rc, bc, tc)]
    anchors = {k: (v[0] * WX, v[1]) for k, v in anchors.items()}
    for x in tc:
        s = top(s, x)
    for x in rc:
        s = cut(s, x, K - H, K)
    for x in bc:
        s = cut(s, x, 0, H)
    if soft:
        s = soften(s, soft)
    return spaced(s, lsb, rsb, anchors)


def build():
    g = {}

    # ---- alef
    diag = clip(S([(16, 640), (476, -80)]))
    arm = S([(436, K), (436, 424, 76), (318, 312)])
    leg = S([(68, 0), (68, 176, 86), (200, 322)])
    g["alef"] = G([diag, arm, leg], SB_O + 4, SB_O + 4, tc=[436], dagesh=(250, 280))

    # ---- bet / kaf / pe / nun / gimel
    g["bet"] = G([S([(26, T), (370, T, 105), (370, B)]), S([(0, B), (452, B)])],
                 SB_O + 4, SB_O - 4, rc=[26], bc=[0], dagesh=(190, 280))
    g["kaf"] = G([S([(10, T), (396, T, 178), (396, B, 178), (10, B)])],
                 SB_O + 6, SB_R, rc=[10], bc=[10], dagesh=(185, 280))
    g["pe"] = G([S([(206, 300), (66, 300, 46), (66, T, 54), (418, T, 150), (418, B, 150), (8, B)])],
                SB_O + 6, SB_R, bc=[8], dagesh=(250, 190))
    g["nun"] = G([S([(30, T), (238, T, 62), (238, B), (0, B)])],
                 SB_O, SB_F - 4, rc=[30], bc=[0], dagesh=(95, 280))
    foot = clip(S([(240, 215), (18, -30)]))
    g["gimel"] = G([S([(36, T), (228, T, 62), (228, 0)]), foot],
                   SB_O, SB_F - 4, rc=[36], dagesh=(80, 310))

    # ---- dalet / resh / he / het / tav / final kaf
    g["dalet"] = G([S([(0, T), (444, T)]), S([(348, T), (348, 0)])],
                   SB_O, SB_O - 6, rc=[0], dagesh=(165, 250), below=(240, -78))
    g["resh"] = G([S([(0, T), (380, T, R_RD), (380, 0)])],
                  SB_O, SB_F - 6, rc=[0], dagesh=(165, 250), below=(215, -78))
    g["he"] = G([S([(0, T), (420, T, R_MD), (420, 0)]), S([(58, 0), (58, 336)])],
                SB_F - 6, SB_F, rc=[0], dagesh=(240, 230))
    g["het"] = G([S([(48, 0), (48, T, R_SQ - 16), (420, T, R_MD), (420, 0)])],
                 SB_F, SB_F, dagesh=(234, 230))
    g["tav"] = G([S([(64, T), (436, T, R_MD), (436, 0)]), S([(146, T), (146, B, 52), (0, B)])],
                 SB_O, SB_F, rc=[64], bc=[0], dagesh=(290, 230))
    g["finalkaf"] = G([S([(0, T), (362, T, R_MD + 24), (362, DESC)])],
                      SB_O, SB_F - 4, rc=[0], dagesh=(170, 372), below=(150, 205))

    # ---- vav / zayin / yod / final nun
    g["vav"] = G([S([(0, T), (112, T, 50), (112, 0)])],
                 SB_O + 16, SB_F + 4, rc=[0], dagesh=(-58, 280))
    g["zayin"] = G([S([(0, T), (236, T)]), clip(S([(136, T), (128, -40)]))],
                   SB_O + 6, SB_O + 4, rc=[0], dagesh=(-40, 270))
    g["yod"] = G([S([(0, T), (114, T, 52), (114, 400, 70), (86, 258)])],
                 SB_O + 16, SB_F + 4, rc=[0], dagesh=(-58, 400))
    g["finalnun"] = G([S([(0, T), (106, T, 48), (106, DESC)])],
                      SB_O + 16, SB_F + 4, rc=[0], dagesh=(-58, 280))

    # ---- lamed
    g["lamed"] = G([clip(S([(54, ASC), (54, T), (404, T, 95), (404, 330, 150), (150, -40)]), 0, 2000)],
                   SB_F - 8, SB_R, dagesh=(220, 300), above=(275, K + 70))

    # ---- mem / final mem / samekh / tet
    lleg = clip(S([(92, 600), (58, -30)]))
    body = S([(80, 330), (262, T, 70), (470, T, 120), (470, B, 96), (226, B)])
    g["mem"] = G([lleg, body], SB_O + 8, SB_R + 6, bc=[226], dagesh=(300, 260))
    g["finalmem"] = G([S(rpoly([(52, B), (52, T), (452, T, 100), (452, B)], closed=True)),
                       S([(6, T), (90, T)])],
                      SB_O + 10, SB_F - 4, rc=[6], dagesh=(252, 280))
    g["samekh"] = G([S(rpoly([(54, B, 172), (54, T, 40), (452, T, 96), (452, B, 172)], closed=True)),
                     S([(4, T), (90, T)])],
                    SB_O + 4, SB_R, rc=[4], dagesh=(253, 280))
    g["tet"] = G([S([(58, K), (58, B, 150), (456, B, 150), (456, T, 112), (266, T, 72), (266, 388)])],
                 SB_F - 8, SB_R, tc=[58], dagesh=(258, 225))

    # ---- ayin / tsadi / final tsadi
    g["ayin"] = G([S("M 410 560 L 410 300 C 410 132 306 %d 150 %d L 0 %d" % (B, B, B)),
                   S("M 126 560 L 126 340 C 126 232 172 168 254 122")],
                  SB_O, SB_F - 4, bc=[0], tc=[126, 410], dagesh=(268, 330))
    g["tsadi"] = G([clip(S([(26, 606), (70, 540), (392, B, 40), (0, B)])),
                    S([(402, K), (402, 432, 72), (238, 296)])],
                   SB_O, SB_F - 8, bc=[0], tc=[402], dagesh=(130, 190))
    g["finaltsadi"] = G([clip(S([(26, 616), (234, 290, 90), (234, DESC)]), DESC, K),
                         S([(408, K), (408, 444, 72), (250, 322)])],
                        SB_O + 6, SB_F - 4, tc=[408], dagesh=(244, 480))

    # ---- final pe / qof / shin
    g["finalpe"] = G([S([(206, 300), (66, 300, 46), (66, T, 54), (416, T, R_MD + 24), (416, DESC)])],
                     SB_F - 8, SB_F - 4, dagesh=(244, 190))
    g["qof"] = G([S([(0, T), (418, T, 118), (418, 262, 150), (196, 100)]),
                  S([(66, 338), (66, DESC)])],
                 SB_O + 6, SB_R + 4, rc=[0], dagesh=(218, 300), below=(275, -78))
    g["shin"] = G([S("M 58 560 L 58 164 Q 58 %d 180 %d L 336 %d C 458 %d 522 152 522 340 L 522 560" % (B, B, B, B)),
                   S("M 292 560 L 292 400 Q 292 222 194 78")],
                  SB_F - 6, SB_F - 6, tc=[58, 292, 522], dagesh=(178, 300))

    # ---- punctuation
    g["maqaf"] = G([S([(0, T - 20), (200, T - 20)], pen=Pen(V, H - 8))], 36, 36)
    g["paseq"] = G([S([(0, -30), (0, 610)], pen=Pen(56))], 100, 100, soft=10)
    g["sofpasuq"] = G(dot(0, 96, 48, "diamond") | dot(0, 400, 48, "diamond"), 74, 66, soft=0)
    nun = g["nun"].shape
    b = nun.bounds
    g["nunhafukha"] = spaced(nun.flip_x((b[0] + b[2]) / 2), SB_F, SB_O + 20)
    gr = clip(S([(72, K + 60), (10, K - 220)], pen=Pen(62)), K - 150, K + 10)
    g["geresh"] = G([gr], 52, 52, soft=10)
    g["gershayim"] = G([gr, gr.move(122, 0)], 52, 52, soft=10)
    return g

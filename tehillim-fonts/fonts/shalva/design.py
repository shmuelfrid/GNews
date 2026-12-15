"""Shalva - "the warm one".

A soft, humane Hebrew book hand for long reading sessions on a phone.  Every stroke is written with
one rotated elliptical "reed" nib, so curves swell and thin the way a scribe's pen does, but the
structures are the plain traditional square ones and everything is kept perfectly regular.

System
------
* K    kav (letter height)                       565
* P    the reed nib: Pen(NX, NY, angle=NA).  The long axis leans to the right (70 deg), so
       horizontals are heavy (~95), stems lighter (~69), the alef/tsadi diagonals heavy, the
       arms that fall to the left light (never below NX).
* PL   a slightly lighter nib for inner strokes (tongues, middle arms, second arms)
* T/B  centre-lines of roof and base
* roofs start with a small rising entry stroke (ent()); stems stand on softly rounded flat feet
  (foot()), tails end in the natural slanted oval of the nib.
* corner vocabulary: RS (squarish: he het tav dalet-like), RR (round: resh, kaf family)
"""
import math
from engine.draw import *

INFO = dict(family="Shalva", kav=565, ascender=1050, descender=-530, space=236,
            below_y=-74, mark_gap=44)
MARK_STYLE = dict(dot=40, bar=46, bar_round=0.5, taam=40, taam_contrast=0.2, taam_angle=-20)

K = 565
NX, NY, NA = 63.0, 105.0, -20.0
P = Pen(NX, NY, NA)
PL = Pen(NX * 0.98, NY * 0.86, NA)


def _ext(pen):
    """half extents (x, y) of the rotated nib"""
    t = math.radians(pen.angle)
    a, b = pen.wx / 2, pen.wy / 2
    return (math.hypot(a * math.cos(t), b * math.sin(t)), math.hypot(a * math.sin(t), b * math.cos(t)))


HX, HY = _ext(P)            # ~34.6, ~47.3  -> stem 69, bar 95
LX, LY = _ext(PL)
T = K - HY                  # roof centre-line
B = HY                      # base centre-line
DESC = -222                 # bottom of descenders
ASC = K + 255               # top of lamed
RS = 62                     # squarish corner radius
RR = 135                    # round corner radius
FR = 20                     # foot corner rounding
ENT = 8                     # lift of the roof entry stroke
LEAN = 76                   # direction of the nib edge that cuts roof ends
TOPCUT = 16                 # slope of the cut on stem tops

SF = 52    # side-bearing beside a flat stem
SR = 39    # beside a round side
SO = 31    # beside an open side / roof end


# ----------------------------------------------------------------------------- helpers
def S(d, pen=P):
    return stroke(d, pen, cap="round", join="round")


def ent(x, y=None, run=80, lift=ENT):
    """start of a roof: a gentle entry stroke that begins a little high at x (SVG path prefix)"""
    y = T if y is None else y
    return f"M {x} {y + lift} Q {x + run * 0.45} {y} {x + run} {y} "


def cut(shape, x, y, ang=LEAN, half=70, depth=160):
    """slice a stroke end with the nib edge: removes what lies on the LEFT of the directed line through
    (x, y) with direction `ang` (76 -> removes the west side, 256 -> east, 16 -> above, 196 -> below)"""
    t = math.radians(ang)
    dx, dy = math.cos(t), math.sin(t)
    nx, ny = -dy, dx
    a = (x - dx * half, y - dy * half)
    b = (x + dx * half, y + dy * half)
    return shape - fill([a, b, (b[0] + nx * depth, b[1] + ny * depth), (a[0] + nx * depth, a[1] + ny * depth)])


def foot(x, y=0, h=150, hx=None, flare=4, r=FR):
    """softly rounded, very slightly flared flat stem end standing on y;
    the stem skeleton should end at (x, y+70)"""
    hx = HX if hx is None else hx
    return fill(rpoly([(x - hx - flare, y, r), (x + hx + flare, y, r), (x + hx, y + h), (x - hx, y + h)], closed=True))


def stem(d, x, y=0, pen=P):
    """stroke d (which ends at (x, y+70) going down) and put it on a foot"""
    return S(d, pen) | foot(x, y, hx=_ext(pen)[0])


def _try(fn, radii):
    for r in radii:
        try:
            out = fn(r)
            if out.bounds:
                return out
        except Exception:
            continue
    return None


def soften(shape, rx=13, rc=9):
    """round every convex corner (rx) and fillet every concave join (rc)"""
    s = shape.clean()

    def close_(r):
        d = (s | stroke(s.path, 2 * r, closed=True)).clean()
        return (d - stroke(d.path, 2 * r, closed=True)).clean()

    def open_(r):
        e = (s - stroke(s.path, 2 * r, closed=True)).clean()
        return (e | stroke(e.path, 2 * r, closed=True)).clean()

    if rc:
        s = _try(close_, [rc, rc + 0.7, rc - 0.9, rc + 1.6]) or s
    if rx:
        s = _try(open_, [rx, rx + 0.6, rx - 0.7, rx + 1.3]) or s
    return s


XS = 1.08                   # the alphabet is drawn on a narrow grid and widened: rounder, sturdier stems


def G(shape, lsb, rsb, soft=True, xs=None, **anchors):
    xs = XS if xs is None else xs
    shape = shape.scale(xs, 1)
    anchors = {k: (v[0] * xs, v[1]) for k, v in anchors.items()}
    return spaced(soften(shape) if soft else shape, lsb, rsb, anchors)


def roofL(shape, x, y=None):
    """nib cut at the left end of a roof/base whose skeleton starts at x"""
    return cut(shape, x, T + ENT / 2 if y is None else y)


# ----------------------------------------------------------------------------- letters
F = 70                       # skeleton end height above a foot
PT = Pen(NX * 0.96, NY * 0.68, NA)      # tongues of pe


def W(s, x, y=None):         # nib cut, west end of a roof (default) or of any bar at height y
    return cut(s, x, T + ENT / 2 if y is None else y)


def E(s, x, y=None):         # nib cut, east end
    return cut(s, x, T if y is None else y, ang=LEAN + 180)


def N(s, x, y):              # nib cut on top of a stem
    return cut(s, x, y, ang=TOPCUT, half=60)


def build():
    g = {}
    by = INFO["below_y"]

    # ---- alef
    diag = S(f"M 44 {T + 2} C 112 {T - 52} 300 150 398 {B}")
    arm = W(S(f"M 318 {T + 8} Q 388 {T + 10} 386 {T - 62} Q 380 372 296 322", PL), 318, T + 8)
    leg = S(f"M 178 322 Q 86 250 72 {F}", PL) | fill(rpoly([(14, 0, 18), (114, 0, 18), (72 + LX, 90), (72 - LX, 90)], closed=True))
    g["alef"] = G(diag | arm | leg, SO, SO, dagesh=(205, 118))

    # ---- bet
    s = W(S(ent(28) + f"L 255 {T} C 350 {T} 378 {T - 40} 378 {T - 140} L 378 {B}"), 28)
    s = s | W(S(f"M 0 {B} L 400 {B}"), 0, B) | rect(360, 0, 458, 2 * B, r=20)
    g["bet"] = G(s, SO, SO, dagesh=(205, 282))

    # ---- gimel
    s = W(stem(ent(22, run=60) + f"L 150 {T} Q 205 {T} 205 {T - 60} L 205 {F}", 205), 22)
    s = s | S(f"M 198 215 Q 150 95 36 {B - 2}", PL)
    g["gimel"] = G(s, SO, SF, dagesh=(95, 300))

    # ---- dalet
    s = E(W(S(ent(0) + f"L 425 {T}"), 0), 425) | stem(f"M 342 {T} L 342 {F}", 342)
    g["dalet"] = G(s, SO, SO, dagesh=(190, 270), below=(215, by))

    # ---- he
    s = W(stem(ent(0) + f"L 330 {T} Q 392 {T} 392 {T - RS} L 392 {F}", 392), 0)
    s = s | N(stem(f"M 52 320 L 52 {F}", 52), 52, 334)
    g["he"] = G(s, SF - 6, SF, dagesh=(220, 250))

    # ---- vav
    s = W(stem(ent(0, run=50) + f"L 60 {T} Q 105 {T} 105 {T - 50} L 105 {F}", 105), 0)
    g["vav"] = G(s, SO + 6, SF + 2, dagesh=(-25, 290), holam=(55, K + 60))

    # ---- zayin
    s = E(W(S(f"M 0 {T + ENT} Q 90 {T - 4} 205 {T + 2}"), 0), 205) | stem(f"M 114 {T} Q 102 300 104 {F}", 104)
    g["zayin"] = G(s, SO + 4, SO + 4, dagesh=(-5, 280))

    # ---- het
    s = stem(f"M 52 {F} L 52 {T - 56} Q 52 {T} 108 {T} L 330 {T} Q 392 {T} 392 {T - RS} L 392 {F}", 392) | foot(52)
    g["het"] = G(s, SF - 6, SF, dagesh=(222, 250))

    # ---- tet
    s = W(S(f"M 16 {T + 6} Q 62 {T + 6} 62 {T - 55} L 62 200 C 62 95 120 {B} 225 {B} L 270 {B} "
            f"C 385 {B} 440 130 440 250 L 440 370 C 440 470 395 {T} 325 {T} C 262 {T} 236 478 236 410"), 16, T + 6)
    g["tet"] = G(s, SR, SR, dagesh=(250, 215))

    # ---- yod
    s = W(S(ent(0, run=50) + f"L 62 {T} Q 112 {T} 112 {T - 60} Q 113 385 88 330"), 0)
    g["yod"] = G(s, SO + 6, SF, dagesh=(-30, 400))

    # ---- final kaf
    s = W(stem(ent(0) + f"L 240 {T} Q 362 {T} 362 {T - 120} L 362 {DESC + F}", 362, DESC), 0)
    g["finalkaf"] = G(s, SO, SF, dagesh=(175, 300), below=(160, 215))

    # ---- kaf
    s = S(ent(28) + f"L 235 {T} C 350 {T} 398 410 398 {K / 2} C 398 150 350 {B} 235 {B} L 22 {B}")
    g["kaf"] = G(W(W(s, 28), 22, B), SO, SR, dagesh=(210, 282))

    # ---- lamed
    s = S(f"M 44 {ASC - 40} Q 58 700 62 {T} L 290 {T} C 372 {T} 404 470 396 392 C 384 270 300 120 160 {B + 4}")
    g["lamed"] = G(N(s, 46, ASC - 10), SO + 4, SO, dagesh=(215, 290), above=(280, K + 70))

    # ---- final mem
    s = S(ent(12) + f"L 345 {T} Q 412 {T} 412 {T - RS} L 412 {B + 30} Q 412 {B} 382 {B} "
          f"L 88 {B} Q 58 {B} 58 {B + 30} L 58 {T}")
    g["finalmem"] = G(W(s, 12), SO + 6, SF - 4, dagesh=(235, 282))

    # ---- mem
    s = S(ent(92, lift=20, run=90) + f"L 290 {T} C 388 {T} 434 440 434 330 L 434 {B + 60} "
          f"Q 434 {B} 374 {B} L 210 {B}")
    s = W(W(s, 210, B), 92, T + 10) | S(f"M 128 {T - 10} Q 96 300 54 {B + 2}", PL)
    g["mem"] = G(s, SR, SF - 6, dagesh=(268, 282))

    # ---- final nun
    s = W(stem(ent(0, run=50) + f"L 60 {T} Q 105 {T} 105 {T - 50} L 105 {DESC + F}", 105, DESC), 0)
    g["finalnun"] = G(s, SO + 6, SF + 2, dagesh=(-25, 290))

    # ---- nun
    s = S(ent(38, run=60) + f"L 160 {T} Q 212 {T} 212 {T - 55} L 212 {B + 45} Q 212 {B} 170 {B} L 5 {B}")
    g["nun"] = G(W(W(s, 38), 5, B), SO, SF - 4, dagesh=(80, 290))

    # ---- samekh
    s = S(ent(18) + f"L 270 {T} C 385 {T} 440 420 440 300 C 440 150 360 {B} 245 {B} "
          f"C 135 {B} 62 130 62 280 L 62 {T}")
    g["samekh"] = G(W(s, 18), SR, SR, dagesh=(250, 282))

    # ---- ayin
    s = W(S(f"M 284 {T + 4} Q 340 {T + 6} 340 {T - 55} L 340 290 C 340 140 250 66 20 {B - 4}"), 284, T + 4)
    s = s | W(S(f"M 44 {T + 4} Q 100 {T + 6} 102 {T - 55} Q 108 300 205 160", PL), 44, T + 4)
    g["ayin"] = G(s, SO, SF - 6, dagesh=(221, 405))

    # ---- final pe
    s = stem(f"M 62 330 L 62 {T - 50} Q 62 {T} 112 {T} L 260 {T} Q 385 {T} 385 {T - 120} L 385 {DESC + F}", 385, DESC)
    s = s | S(f"M 62 372 C 62 318 90 300 140 300 L 180 300", PT)
    g["finalpe"] = G(s, SR + 4, SF, dagesh=(235, 400))

    # ---- pe
    s = S(f"M 62 340 L 62 {T - 50} Q 62 {T} 112 {T} L 240 {T} C 355 {T} 402 410 402 {K / 2} "
          f"C 402 150 355 {B} 240 {B} L 22 {B}")
    s = W(s, 22, B) | S(f"M 62 372 C 62 318 90 300 140 300 L 186 300", PT)
    g["pe"] = G(s, SO, SR, dagesh=(250, 190))

    # ---- final tsadi
    s = W(stem(f"M 26 {T + 4} Q 82 {T + 6} 90 {T - 50} Q 105 340 160 300 Q 178 280 178 200 L 178 {DESC + F}", 178, DESC), 26, T + 4)
    s = s | W(S(f"M 284 {T + 4} Q 340 {T + 6} 338 {T - 50} Q 332 360 200 290", PL), 284, T + 4)
    g["finaltsadi"] = G(s, SO, SR, dagesh=(216, 450))

    # ---- tsadi
    s = W(S(f"M 18 {T + 4} Q 70 {T + 6} 100 {T - 40} L 350 {B}"), 18, T + 4) | W(S(f"M 8 {B} L 356 {B}"), 8, B)
    s = s | W(S(f"M 294 {T + 4} Q 350 {T + 6} 348 {T - 50} Q 342 370 222 318", PL), 294, T + 4)
    g["tsadi"] = G(s, SO, SR, dagesh=(110, 215))

    # ---- qof
    s = W(S(ent(15) + f"L 250 {T} C 355 {T} 402 450 402 360 C 402 240 330 150 215 105"), 15)
    s = s | N(stem(f"M 72 340 L 72 {DESC + F}", 72, DESC), 72, 355)
    g["qof"] = G(s, SO + 4, SR, dagesh=(230, 310), below=(292, by))

    # ---- resh
    s = W(stem(ent(0) + f"L 215 {T} Q 350 {T} 350 {T - RR} L 350 {F}", 350), 0)
    g["resh"] = G(s, SO, SF, dagesh=(170, 270), below=(200, by))

    # ---- shin
    s = S(f"M 14 {T + 4} Q 64 {T + 6} 64 {T - 55} L 64 190 C 64 95 120 {B} 215 {B} L 290 {B} "
          f"C 420 {B} 490 170 490 {T - 55} Q 490 {T + 6} 436 {T + 4}")
    s = W(W(s, 14, T + 4), 436, T + 4)
    s = s | W(S(f"M 226 {T + 4} Q 280 {T + 6} 280 {T - 55} Q 280 250 170 140", PL), 226, T + 4)
    g["shin"] = G(s, SR, SR, dagesh=(385, 250), shindot=(480, K + 60), sindot=(60, K + 60))

    # ---- tav
    s = W(stem(ent(55) + f"L 340 {T} Q 402 {T} 402 {T - RS} L 402 {F}", 402), 55)
    s = s | W(S(f"M 140 {T} L 140 130 Q 140 {B} 30 {B}"), 30, B)
    g["tav"] = G(s, SO, SF, dagesh=(270, 250))

    # ---- Hebrew punctuation
    mq = S(f"M 0 {T - 8} Q 80 {T - 16} 175 {T - 10}", Pen(NX, NY * 0.82, NA))
    g["maqaf"] = G(cut(cut(mq, 0, T - 8), 175, T - 10, ang=LEAN + 180), 30, 30)
    g["paseq"] = G(S(f"M 0 -40 L 0 {K + 40}", Pen(44, 44)), 84, 84, soft=False)
    g["sofpasuq"] = G(dot(0, 95, 50, "diamond") | dot(0, 395, 50, "diamond"), 70, 50, soft=False)
    tick = S(f"M 60 {K + 30} Q 40 {K - 60} 0 {K - 120}", Pen(62, 80, NA))
    g["geresh"] = G(tick, 40, 40, soft=False)
    g["gershayim"] = G(tick | tick.move(140, 0), 40, 40, soft=False)
    nb = g["nun"].shape
    x0, _, x1, _ = nb.bounds
    g["nunhafukha"] = G(nb.flip_x((x0 + x1) / 2), SF, SO, soft=False)
    return g

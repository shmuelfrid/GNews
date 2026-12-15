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

INFO = dict(family="Shalva", kav=565, ascender=1050, descender=-530, space=248,
            below_y=-74, mark_gap=44)
MARK_STYLE = dict(dot=47, bar=57, bar_round=0.5, vowel_w=212, stem=54, meteg_w=50, dagesh=41,
                  taam=48, taam_contrast=0.22, taam_angle=-20, rafe_h=40)

K = 565
NX, NY, NA = 65.0, 112.0, -20.0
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
ENT = 18                    # lift of the roof entry stroke
LEAN = 68                   # direction of the nib edge that cuts roof ends
TOPCUT = 16                 # slope of the cut on stem tops

SF = 52    # side-bearing beside a flat stem
SR = 39    # beside a round side
SO = 31    # beside an open side / roof end


# ----------------------------------------------------------------------------- helpers
def S(d, pen=P):
    return stroke(d, pen, cap="round", join="round")


def ent(x, y=None, run=60, lift=ENT):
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


def foot(x, y=0, h=150, hx=None, flare=6, r=FR):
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


def soften(shape, rx=10, rc=9):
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


def dstem(d, x, pen=P, top=None, amt=7):
    """descender: stroke d (ending at (x, DESC+HY)) finishing in the slanted nib oval, slightly tapered"""
    s = S(d, pen)
    hx = _ext(pen)[0]
    y0, y1 = DESC + 150, DESC - 5
    s = s - fill([(x - hx - 30, y0), (x - hx, y0), (x - hx + amt, y1), (x - hx - 30, y1)])
    s = s - fill([(x + hx + 30, y0), (x + hx, y0), (x + hx - amt, y1), (x + hx + 30, y1)])
    return s


def bow(x, y0, y1, b=-10):
    """path segment: a very slightly bowed stem from the current point (x, y0) down to (x, y1)"""
    return f" Q {x + b} {(y0 + y1) / 2} {x} {y1} "


DE = DESC + HY               # skeleton end of descenders

# ----------------------------------------------------------------------------- letters
F = 70                       # skeleton end height above a foot
PT = Pen(NX * 0.96, NY * 0.66, NA)      # tongues of pe
PD = Pen(NX, NY * 0.92, NA)             # heavy diagonals (alef, tsadi): lifted a little
PM = Pen(NX * 0.98, NY * 0.80, NA)      # middle arm of shin


def W(s, x, y=None):         # nib cut, west end of a roof (default) or of any bar at height y
    return cut(s, x, T + ENT / 2 if y is None else y)


def E(s, x, y=None):         # nib cut, east end
    return cut(s, x, T if y is None else y, ang=LEAN + 180)


def N(s, x, y):              # nib cut on top of a stem
    return cut(s, x, y, ang=TOPCUT, half=60)


def letters(g):
    by = INFO["below_y"]

    # ---- alef
    diag = S(f"M 34 {T + 2} C 100 {T - 50} 310 150 422 {B}", PD)
    arm = W(S(f"M 338 {T + 10} Q 412 {T + 12} 410 {T - 62} Q 404 386 292 338", PL), 338, T + 10)
    leg = S(f"M 196 292 Q 84 262 62 {F}", PL) | fill(rpoly([(4, 0, 18), (106, 0, 18), (62 + LX, 90), (62 - LX, 90)], closed=True))
    g["alef"] = G(diag | arm | leg, SO, SO, dagesh=(215, 118))

    # ---- bet
    s = W(S(ent(28) + f"L 255 {T} C 345 {T} 378 {T - 30} 378 {T - 125}" + bow(378, T - 125, B, -6)), 28)
    s = s | W(S(f"M 0 {B} L 400 {B}"), 0, B) | rect(360, 0, 470, 2 * B, r=12)
    g["bet"] = G(s, SO, SO + 7, dagesh=(205, 282))

    # ---- gimel
    s = W(stem(ent(26, run=55) + f"L 155 {T} Q 212 {T} 212 {T - 60} Q 198 300 200 {F}", 200), 26)
    s = s | S(f"M 194 258 Q 140 120 34 46", PL)
    g["gimel"] = G(s, SO, SF, dagesh=(92, 310))

    # ---- dalet
    s = E(W(S(ent(0) + f"L 395 {T}"), 0), 395) | stem(f"M 315 {T}" + bow(315, T, F), 315)
    g["dalet"] = G(s, SO, SO, dagesh=(175, 270), below=(200, by))

    # ---- he
    s = W(stem(ent(0) + f"L 300 {T} Q 360 {T} 360 {T - RS}" + bow(360, T - RS, F), 360), 0)
    s = s | N(stem(f"M 66 300" + bow(66, 300, F, 6), 66), 66, 318)
    g["he"] = G(s, SF - 8, SF, dagesh=(213, 245))

    # ---- vav
    s = W(stem(ent(-8, run=45) + f"L 60 {T} Q 105 {T} 105 {T - 50}" + bow(105, T - 50, F), 105), -8)
    g["vav"] = G(s, SO + 14, SF + 2, dagesh=(-30, 300), holam=(55, K + 60))

    # ---- zayin
    s = E(W(S(f"M -6 {T + ENT} Q 90 {T - 6} 213 {T + 2}"), -6, T + ENT), 213) | stem(f"M 114 {T} Q 100 300 104 {F}", 104)
    g["zayin"] = G(s, SO + 10, SO + 4, dagesh=(-8, 290))

    # ---- het
    s = W(stem(ent(20) + f"L 300 {T} Q 360 {T} 360 {T - RS}" + bow(360, T - RS, F), 360), 20)
    s = s | stem(f"M 56 {T}" + bow(56, T, F, 6), 56)
    g["het"] = G(s, SF - 14, SF, dagesh=(210, 245))

    # ---- tet
    s = W(S(f"M 14 {T + 10} Q 62 {T + 8} 62 {T - 55} L 62 200 C 62 95 120 {B} 225 {B} L 270 {B} "
            f"C 385 {B} 440 130 440 250 L 440 365 C 440 465 395 {T} 328 {T} C 268 {T} 240 482 238 436"), 14, T + 10)
    g["tet"] = G(s, SR, SR, dagesh=(252, 208))

    # ---- yod
    s = W(S(ent(-4, run=48) + f"L 62 {T} Q 112 {T} 112 {T - 60} Q 113 385 88 326"), -4)
    g["yod"] = G(s, SO + 2, SF - 12, dagesh=(-34, 410))

    # ---- final kaf
    s = W(dstem(ent(0) + f"L 235 {T} Q 356 {T} 356 {T - 120}" + bow(356, T - 120, 0, -8) + f'L 356 {DE}', 356), 0)
    g["finalkaf"] = G(s, SO, SF, dagesh=(175, 300), below=(160, 215))

    # ---- kaf
    s = S(ent(28) + f"L 235 {T} C 350 {T} 398 410 398 {K / 2} C 398 150 350 {B} 235 {B} L 22 {B}")
    g["kaf"] = G(W(W(s, 28), 22, B), SO, SR, dagesh=(210, 282))

    # ---- lamed
    s = S(f"M 14 {ASC - HY - 30} Q 42 {ASC - HY - 16} 50 {ASC - HY - 48} Q 60 700 64 {T} L 290 {T} "
          f"C 372 {T} 404 470 396 392 C 384 270 300 120 160 {B + 4}")
    g["lamed"] = G(W(s, 14, ASC - HY - 26), SO + 4, SO, dagesh=(215, 290), above=(280, K + 70))

    # ---- final mem
    s = S(ent(10) + f"L 345 {T} Q 412 {T} 412 {T - RS} L 412 {B + 30} Q 412 {B} 382 {B} "
          f"L 88 {B} Q 58 {B} 58 {B + 30} L 58 {T}")
    g["finalmem"] = G(W(s, 10), SO + 6, SF - 4, dagesh=(235, 282))

    # ---- mem
    s = S(f"M 74 {T + 30} Q 116 {T + 2} 180 {T} L 290 {T} C 388 {T} 434 440 434 330 L 434 {B + 60} "
          f"Q 434 {B} 374 {B} L 238 {B}")
    s = cut(W(s, 74, T + 24), 238, B, ang=58) | S(f"M 122 {T - 2} Q 98 300 54 {B + 2}", PL)
    g["mem"] = G(s, SR, SF - 6, dagesh=(278, 285))

    # ---- final nun
    s = W(dstem(ent(-8, run=45) + f"L 60 {T} Q 105 {T} 105 {T - 50}" + bow(105, T - 50, 0) + f'L 105 {DE}', 105), -8)
    g["finalnun"] = G(s, SO + 14, SF + 2, dagesh=(-30, 300))

    # ---- nun
    s = S(ent(38, run=55) + f"L 160 {T} Q 212 {T} 212 {T - 55}" + bow(212, T - 55, B + 45, -6) + f"Q 212 {B} 170 {B} L -6 {B}")
    g["nun"] = G(W(W(s, 38), -6, B), SO, SF - 4, dagesh=(78, 290))

    # ---- samekh
    s = S(ent(16) + f"L 270 {T} C 385 {T} 440 420 440 300 C 440 150 360 {B} 245 {B} "
          f"C 135 {B} 62 130 62 280 L 62 {T}")
    g["samekh"] = G(W(s, 16), SR, SR, dagesh=(250, 282))

    # ---- ayin
    s = W(S(f"M 280 {T + 8} Q 340 {T + 8} 340 {T - 55} L 340 290 C 340 150 250 70 44 {B - 2}"), 280, T + 8)
    s = W(s, 44, B - 2)
    s = s | W(S(f"M 40 {T + 8} Q 100 {T + 8} 102 {T - 55} Q 108 300 205 164", PL), 40, T + 8)
    g["ayin"] = G(s, SO, SF - 6, dagesh=(221, 405))

    # ---- final pe
    s = dstem(f"M 62 330 L 62 {T - 50} Q 62 {T} 112 {T} L 260 {T} Q 385 {T} 385 {T - 120}" + bow(385, T - 120, 0, -8) + f'L 385 {DE}', 385)
    s = s | S(f"M 62 372 C 62 318 90 300 140 300 L 180 300", PT)
    g["finalpe"] = G(s, SR + 4, SF, dagesh=(235, 400))

    # ---- pe
    s = S(f"M 62 340 L 62 {T - 50} Q 62 {T} 112 {T} L 240 {T} C 355 {T} 402 410 402 {K / 2} "
          f"C 402 150 355 {B} 240 {B} L 22 {B}")
    s = W(s, 22, B) | S(f"M 62 372 C 62 318 90 300 140 300 L 186 300", PT)
    g["pe"] = G(s, SO, SR, dagesh=(250, 190))

    # ---- final tsadi: the stem continues the left head, the right arm is a small branch
    s = W(dstem(f"M 30 {T + 8} Q 92 {T + 8} 104 {T - 50} Q 122 372 138 300" + bow(138, 300, 0, -4) + f'L 138 {DE}', 138), 30, T + 8)
    s = s | W(S(f"M 272 {T - 2} Q 332 {T - 2} 330 {T - 56} Q 322 372 168 292", PL), 272, T - 2)
    g["finaltsadi"] = G(s, SO, SR, dagesh=(40, 230))

    # ---- tsadi
    s = W(S(f"M 18 {T + 8} Q 72 {T + 8} 102 {T - 40} L 330 {B + 6}", PD), 18, T + 8) | W(S(f"M 6 {B} L 352 {B}"), 6, B)
    s = s | W(S(f"M 292 {T + 8} Q 352 {T + 8} 350 {T - 50} Q 344 384 236 338", PL), 292, T + 8)
    g["tsadi"] = G(s, SO, SR, dagesh=(108, 205))

    # ---- qof
    s = W(S(ent(15) + f"L 250 {T} C 355 {T} 402 450 402 360 C 402 250 340 165 250 124"), 15)
    s = s | N(dstem(f"M 72 330" + bow(72, 330, 0, 6) + f'L 72 {DE}', 72), 72, 348)
    g["qof"] = G(s, SO + 4, SR, dagesh=(230, 315), below=(316, by))

    # ---- resh
    s = W(stem(ent(0) + f"L 205 {T} Q 336 {T} 336 {T - RR}" + bow(336, T - RR, F), 336), 0)
    g["resh"] = G(s, SO, SF, dagesh=(165, 270), below=(195, by))

    # ---- shin
    s = S(f"M 12 {T + 8} Q 64 {T + 8} 64 {T - 55} L 64 190 C 64 95 120 {B} 215 {B} L 290 {B} "
          f"C 420 {B} 490 170 490 {T - 55} Q 490 {T + 8} 434 {T + 8}")
    s = W(W(s, 12, T + 8), 434, T + 8)
    s = s | W(S(f"M 228 {T + 8} Q 284 {T + 8} 284 {T - 55} Q 284 240 204 122", PM), 228, T + 8)
    g["shin"] = G(s, SR, SR, dagesh=(385, 250), shindot=(480, K + 60), sindot=(60, K + 60))

    # ---- tav
    s = W(stem(ent(52) + f"L 325 {T} Q 386 {T} 386 {T - RS}" + bow(386, T - RS, F), 386), 52)
    s = s | W(S(f"M 138 {T}" + bow(138, T, 130, 6) + f"Q 138 {B} 28 {B}"), 28, B)
    g["tav"] = G(s, SO, SF, dagesh=(262, 250))

    # ---- Hebrew punctuation
    mq = S(f"M 0 {T} Q 80 {T - 8} 168 {T - 2}", Pen(NX, NY * 0.66, NA))
    g["maqaf"] = G(cut(cut(mq, 0, T), 168, T - 2, ang=LEAN + 180), 40, 40)
    g["paseq"] = G(S(f"M 0 -10 L 0 {K + 10}", Pen(52, 80, NA)), 82, 82, soft=False)
    dm = dot(0, 0, 54, "diamond").rotate(-8)
    g["sofpasuq"] = G(dm.move(0, 105) | dm.move(0, 450), 62, 52, soft=False)
    tick = S(f"M 60 {K + 30} Q 40 {K - 60} 0 {K - 120}", Pen(62, 80, NA))
    g["geresh"] = G(tick, 40, 40, soft=False)
    g["gershayim"] = G(tick | tick.move(140, 0), 40, 40, soft=False)
    nb = g["nun"].shape
    x0, _, x1, _ = nb.bounds
    g["nunhafukha"] = G(nb.flip_x((x0 + x1) / 2), SF, SO, soft=False)


# ----------------------------------------------------------------------------- punctuation, digits
DP = Pen(70, 96, NA)                      # digits: the same reed, a little less contrast
QP = Pen(60, 76, NA)                      # punctuation strokes
DX, DY = _ext(DP)
DH = K + 35                               # lining digits: a little taller than the kav
DT, DB = DH - DY, DY
DW = 484                                  # tabular digit advance


def nib_dot(cx, cy, r=50):
    """a full stop written with the reed: a slightly slanted oval"""
    return ellipse(0, 0, r * 0.9, r * 1.08).rotate(NA).move(cx, cy)


def _oval(cx, cy, rx, ry):
    k = KAPPA
    return (f"M {cx + rx} {cy} C {cx + rx} {cy + ry * k} {cx + rx * k} {cy + ry} {cx} {cy + ry} "
            f"C {cx - rx * k} {cy + ry} {cx - rx} {cy + ry * k} {cx - rx} {cy} "
            f"C {cx - rx} {cy - ry * k} {cx - rx * k} {cy - ry} {cx} {cy - ry} "
            f"C {cx + rx * k} {cy - ry} {cx + rx} {cy - ry * k} {cx + rx} {cy} Z")


def punct(g):
    def Pn(shape, lsb, rsb, soft=False):
        return G(shape, lsb, rsb, soft=soft, xs=1)

    def D(shape):                         # tabular, centred digit
        shape = shape.clean()
        x0, _, x1, _ = shape.bounds
        lsb = (DW - (x1 - x0)) / 2
        return G(shape, lsb, lsb, soft=False, xs=1)

    def Sd(d, pen=DP, **kw):
        return stroke(d, pen, cap=kw.get("cap", "round"), join="round", closed=kw.get("closed", False))

    t, b, m = DT, DB, DH / 2
    # ---- digits
    g["zero"] = D(Sd(_oval(190, m, 168, m - DY), closed=True))
    g["one"] = D(Sd(f"M 40 {t - 105} Q 130 {t - 70} 172 {t + 6} L 172 {F}") | foot(172, hx=DX))
    g["two"] = D(Sd(f"M 34 {t - 95} C 50 {t + 30} 322 {t + 40} 322 {t - 120} C 322 300 110 170 36 {b} L 345 {b}"))
    g["three"] = D(Sd(f"M 40 {t - 70} C 90 {t + 28} 318 {t + 30} 318 {t - 112} C 318 {m + 40} 240 {m + 22} 165 {m + 22} "
                      f"C 262 {m + 22} 345 {m - 10} 345 {b + 118} C 345 {b - 28} 110 {b - 34} 22 {b + 62}"))
    g["four"] = D(Sd(f"M 270 {t + 10} L 24 178 L 372 178") | Sd(f"M 276 {t + 10} L 276 {F}") | foot(276, hx=DX))
    g["five"] = D(Sd(f"M 318 {t} L 96 {t} L 70 {m + 40} C 150 {m + 96} 345 {m + 80} 345 {b + 140} "
                     f"C 345 {b - 34} 110 {b - 30} 24 {b + 56}"))
    six = Sd(f"M 300 {t - 30} C 170 {t + 30} 38 430 38 205 C 38 85 105 {b} 192 {b} C 282 {b} 346 100 346 200 "
             f"C 346 300 282 366 192 366 C 110 366 46 300 38 205")
    g["six"] = D(six)
    x0, y0, x1, y1 = six.bounds
    g["nine"] = D(six.rotate(180, ((x0 + x1) / 2, DH / 2)))
    g["seven"] = D(Sd(f"M 24 {t} L 338 {t} C 240 400 170 230 150 {b - 10}"))
    g["eight"] = D(Sd(_oval(190, DH - 152, 128, 152 - DY), closed=True) | Sd(_oval(190, 172, 158, 172 - DY), closed=True))

    # ---- punctuation
    dt = nib_dot(0, 54, 54)
    tail = fill("M 44 40 C 52 -30 20 -95 -42 -128 L -52 -108 C -8 -78 -2 -40 -30 10 Z")
    comma = (nib_dot(0, 54, 54) | tail)
    g["period"] = Pn(dt, 62, 62)
    g["comma"] = Pn(comma, 58, 62)
    g["colon"] = Pn(dt | dt.move(0, 330), 66, 66)
    g["semicolon"] = Pn(comma | dt.move(0, 330), 62, 66)
    g["ellipsis"] = Pn(dt | dt.move(215, 0) | dt.move(430, 0), 62, 62)
    ex = taper((0, DH - 46), (0, 200), 92, 54)
    g["exclam"] = Pn(ex | dt, 72, 72)
    q = stroke(f"M 20 {DH - 150} C 30 {DH - 20} 290 {DH - 10} 290 {DH - 170} C 290 350 150 330 150 196", QP.scaled(1.12))
    g["question"] = Pn(q | dt.move(150, 0), 50, 50)
    # brackets
    top, bot = K + 105, -125
    mid = (top + bot) / 2
    pl = stroke(f"M 150 {top} C 30 {top - 180} 30 {bot + 180} 150 {bot}", QP)
    g["parenleft"] = Pn(pl, 62, 34)
    g["parenright"] = Pn(pl.flip_x(90), 34, 62)
    bl = stroke([(150, top), (20, top, 16), (20, bot, 16), (150, bot)], QP)
    g["bracketleft"] = Pn(bl, 70, 34)
    g["bracketright"] = Pn(bl.flip_x(85), 34, 70)
    cl = stroke(f"M 190 {top} C 80 {top} 110 {top - 60} 110 {mid + 130} C 110 {mid + 30} 90 {mid} 30 {mid} "
                f"C 90 {mid} 110 {mid - 30} 110 {mid - 130} C 110 {bot + 60} 80 {bot} 190 {bot}", QP)
    g["braceleft"] = Pn(cl, 44, 34)
    g["braceright"] = Pn(cl.flip_x(110), 34, 44)
    # dashes
    dash = Pen(NX, NY * 0.62, NA)
    hy = K * 0.44
    g["hyphen"] = Pn(stroke(f"M 0 {hy} L 190 {hy}", dash), 62, 62)
    g["endash"] = Pn(stroke(f"M 0 {hy} L 400 {hy}", dash), 52, 52)
    g["emdash"] = Pn(stroke(f"M 0 {hy} L 760 {hy}", dash), 40, 40)
    g["bar"] = Pn(stroke(f"M 0 {bot + 20} L 0 {top - 20}", Pen(52, 80, NA)), 90, 90)
    g["slash"] = Pn(stroke(f"M 0 {bot + 40} L 290 {top - 20}", QP), 30, 30)
    cy = K * 0.46
    g["plus"] = Pn(stroke(f"M 0 {cy} L 370 {cy}", dash) | stroke(f"M 185 {cy - 185} L 185 {cy + 185}", Pen(66, 66)), 66, 66)
    g["equal"] = Pn(stroke(f"M 0 {cy + 82} L 370 {cy + 82}", dash) | stroke(f"M 0 {cy - 82} L 370 {cy - 82}", dash), 66, 66)
    arm = taper((0, 0), (0, 128), 40, 62)
    ast = union(*[arm.rotate(a) for a in (0, 72, 144, 216, 288)]).move(0, K - 95)
    g["asterisk"] = Pn(ast, 52, 52)
    # quotes
    qy = K + 55
    sq = taper((0, qy), (0, qy - 175), 76, 44)
    g["quotesingle"] = Pn(sq, 62, 62)
    g["quotedbl"] = Pn(sq | sq.move(150, 0), 62, 62)
    c9 = comma.move(0, qy - 110)                               # raised comma  ’
    x0, y0, x1, y1 = c9.bounds
    c6 = c9.rotate(180, ((x0 + x1) / 2, (y0 + y1) / 2))        # turned comma  ‘
    g["quoteright"] = Pn(c9, 50, 50)
    g["quoteleft"] = Pn(c6, 50, 50)
    g["quotedblright"] = Pn(c9 | c9.move(158, 0), 50, 50)
    g["quotedblleft"] = Pn(c6 | c6.move(158, 0), 50, 50)
    g["quotedblbase"] = Pn(comma | comma.move(158, 0), 50, 50)
    # sheqel
    sp = Pen(66, 88, NA)
    sx, sy = _ext(sp)
    st, sb = DH - sy, sy
    sh = stroke(f"M 40 {sb} L 40 {st - 70} Q 40 {st} 110 {st} L 250 {st} Q 320 {st} 320 {st - 70} L 320 200", sp)
    sh = sh | stroke(f"M 190 {DH - 200} L 190 {sb + 70} Q 190 {sb} 260 {sb} L 400 {sb} Q 470 {sb} 470 {sb + 70} L 470 {st}", sp)
    g["sheqel"] = Pn(sh, 60, 60)


def build():
    g = {}
    letters(g)
    punct(g)
    return g

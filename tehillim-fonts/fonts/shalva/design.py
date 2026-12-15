"""Shalva - "the warm one": a quiet scribal book hand.

Every stroke is written with one broad reed nib held at a constant angle (long axis leaning to
"1 o'clock"), so roofs and bases are full, the shoulders that turn from roof into stem are heavy,
stems are lighter and strokes falling to the left are thin.  On top of the nib model the stems are
shaped by hand: they bow, thin to a waist and swell again into a soft foot (stand()).

System
------
* K      kav 565;  XS widens the whole drawing grid (generous, round proportions)
* P      the reed: Pen(NX, NY, NA) -> roofs ~106, stem ends ~74, waist ~60, thinnest diagonals ~56
* PL/PM/PT lighter nibs for inner strokes;  PD for the heavy alef/tsadi diagonals
* roof() a roof begins with a small pen entry above the line, dips and swings up to the right
* stand() bowed, waisted stem on a softly flared foot;  tail() living descender, swinging left
* W/E/N  nib cuts on stroke ends;  soften() rounds every corner so nothing is sharp
"""
import math
from engine.draw import *

INFO = dict(family="Shalva", kav=565, ascender=1010, descender=-460, space=255,
            below_y=-74, mark_gap=50,
            stems=(68, 106), roof_share=0.7)
MARK_STYLE = dict(dot=46, dot_kind="diamond", bar=60, bar_round=0.42, vowel_w=216, stem=54, stem_len=104, meteg_w=46, meteg_h=186,
                  dagesh=41, taam=58, taam_scale=1.34, taam_contrast=0.22, taam_angle=-24, rafe_h=40,
                  gap_x=40, hataf_gap=46)

K = 565
NX, NY, NA = 52.0, 114.0, -25.0
P = Pen(NX, NY, NA)
PL = Pen(NX * 1.04, NY * 0.84, NA)


def _ext(pen):
    """half extents (x, y) of the rotated nib"""
    t = math.radians(pen.angle)
    a, b = pen.wx / 2, pen.wy / 2
    return (math.hypot(a * math.cos(t), b * math.sin(t)), math.hypot(a * math.sin(t), b * math.cos(t)))


HX, HY = _ext(P)            # ~33.7, ~52.9
LX, LY = _ext(PL)
T = K - HY                  # roof centre-line
B = HY                      # base centre-line
DESC = -228                 # bottom of descenders
ASC = K + 258               # top of lamed
RS = 78                     # squarish corner radius
RR = 150                    # round corner radius
ENT = 17                    # lift of the roof entry stroke
DIP = 6                     # the roof sags a little after the entry ...
SWING = 4                   # ... and swings up towards its right end
LEAN = 66                   # direction of the nib edge that cuts roof ends
TOPCUT = 18                 # slope of the cut on stem tops
BOW = -11                   # sideways bow of a stem at mid-height
F = 70                      # skeleton end height above a foot
FDX = -5                    # a foot stands a little to the left of the top of its stem

SF = 50    # side-bearing beside a flat stem
SR = 38    # beside a round side
SO = 30    # beside an open side / roof end
XS = 1.10


# ----------------------------------------------------------------------------- helpers
def S(d, pen=P):
    return stroke(d, pen, cap="round", join="round")


def roof(x, x1=None, y=None, run=64, lift=ENT, dip=DIP):
    """start of a roof (SVG path prefix): pen entry a little high at x, a slight sag, then - when x1 is
    given - a line swinging up to (x1, y+SWING)"""
    y = T if y is None else y
    d = f"M {x} {y + lift} Q {x + run * 0.42} {y - dip} {x + run} {y - dip} "
    if x1 is not None:
        d += f"L {x1} {y + SWING} "
    return d


TS = T + SWING              # height of the right end of a roof


def cut(shape, x, y, ang=LEAN, half=80, depth=170):
    """slice a stroke end with the nib edge: removes what lies on the LEFT of the directed line through
    (x, y) with direction `ang`"""
    t = math.radians(ang)
    dx, dy = math.cos(t), math.sin(t)
    nx, ny = -dy, dx
    a = (x - dx * half, y - dy * half)
    b = (x + dx * half, y + dy * half)
    return shape - fill([a, b, (b[0] + nx * depth, b[1] + ny * depth), (a[0] + nx * depth, a[1] + ny * depth)])


def W(s, x, y=None):         # nib cut, west end of a roof (default) or of any bar at height y
    return cut(s, x, T + ENT / 2 if y is None else y)


def E(s, x, y=None):         # nib cut, east end
    return cut(s, x, TS if y is None else y, ang=LEAN + 180)


def N(s, x, y):              # nib cut on top of a stem
    return cut(s, x, y, ang=TOPCUT, half=60)


def _edge(e0, y0, e2, y1, off):
    """cubic from (e0, y0) to (e2, y1) that leaves e0 vertically and is displaced by `off` at t=0.5
    (relative to the chord); returns the SVG 'C ...' segment"""
    h = y0 - y1
    xm = (e0 + e2) / 2 + off
    em = (8 * xm - 4 * e0 - e2) / 3
    return f" C {e0} {y0 - 0.36 * h} {em} {y1 + 0.30 * h} {e2} {y1} "


def bow(x, y0, y1, b=BOW, xb=None):
    """path segment: a bowed stem from the current point (x, y0) to (xb, y1); it leaves vertically and its
    middle is displaced by b"""
    return _edge(x, y0, x + FDX if xb is None else xb, y1, b)


EY = (NY * NY - NX * NX) / 4 * math.sin(math.radians(-NA)) * math.cos(math.radians(NA)) / HX   # ~29


def stand(s, x, ya, xb=None, b=BOW, dl=7.0, dr=5.0, fl=7.0, fr=3.0, hx=None, yb=0, sh=False):
    """finish a standing stem: between ya (full nib width, centre x) and the foot at (xb, yb) the stem is
    bowed by b, thinned by dl / dr on its left / right side and flared by fl / fr at the foot.
    `s` must already contain the stem stroke, ending at (xb, yb + F).  sh=True: the stem hangs from a
    round shoulder whose curve ends at ya (the slanted nib leaves the curve EY higher on the right side
    and EY lower on the left side, so the two edges start there)."""
    hx = HX if hx is None else hx
    xb = x + FDX if xb is None else xb
    l0, l2, r0, r2 = x - hx, xb - hx - fl, x + hx, xb + hx + fr
    yl, yr = (ya - EY, ya + EY) if sh else (ya, ya)
    body = fill(f"M {l0} {yl} L {r0} {yl}" + _edge(r0, yl, r2 + 8, yb, b + 10) + f"L {l2 - 8} {yb}"
                + f"L {l2 - 8} {yb + 60} L {min(l0, l2) - 26} {(ya + yb) / 2} Z")
    s = s | body
    s = s - fill(f"M {l0} {yl}" + _edge(l0, yl, l2, yb, b + dl + fl / 2) + f"L {l2 - 70} {yb} L {l0 - 70} {yl} Z")
    s = s - fill(f"M {r0} {yr}" + _edge(r0, yr, r2, yb, b - dr - fr / 2) + f"L {r2 + 70} {yb} L {r0 + 70} {yr} Z")
    return s


def waist(s, x, y0, y1, b=0.0, dl=5.0, dr=5.0, xb=None, hx=None):
    """thin a plain vertical stroke segment (centre x at y0, xb at y1, bowed by b) to a waist: dl / dr are
    removed at mid-height on the left / right side, nothing at the two ends"""
    hx = HX if hx is None else hx
    xb = x if xb is None else xb
    h = y0 - y1

    def lens(e0, e2, off, out):
        em, ym = (e0 + e2) / 2 + off, (y0 + y1) / 2
        return fill(f"M {e0} {y0} C {e0} {y0 - h * 0.2} {em} {y0 - h * 0.3} {em} {ym} "
                    f"C {em} {y1 + h * 0.3} {e2} {y1 + h * 0.2} {e2} {y1} L {e2 + out} {y1} L {e0 + out} {y0} Z")
    if dl:
        s = s - lens(x - hx, xb - hx, b + dl, -40)
    if dr:
        s = s - lens(x + hx, xb + hx, b - dr, 40)
    return s


DE = DESC + HY + 6           # skeleton end of descenders


def tail(x, y0, sw=26):
    """path segment: a descender from the current point (x, y0): straight at first, then swinging gently
    to the left, where the nib makes it thinner; ends in the slanted oval of the nib"""
    return f" L {x} 20 C {x} -70 {x - sw * 0.3} {DE + 70} {x - sw} {DE} "


def _try(fn, radii, ref=None):
    for r in radii:
        try:
            out = fn(r)
            if out.bounds and (ref is None or 0.93 < out.area / ref < 1.07):
                return out
        except Exception:
            continue
    return None


def soften(shape, rx=11, rc=10):
    """round every convex corner (rx) and fillet every concave join (rc)"""
    s = shape.clean()

    def close_(r):
        d = (s | stroke(s.path, 2 * r, closed=True)).clean()
        return (d - stroke(d.path, 2 * r, closed=True)).clean()

    def open_(r):
        e = (s - stroke(s.path, 2 * r, closed=True)).clean()
        return (e | stroke(e.path, 2 * r, closed=True)).clean()

    if rc:
        s = _try(close_, [rc, rc + 0.7, rc - 0.9, rc + 1.6, rc - 2], s.area) or s
    if rx:
        s = _try(open_, [rx, rx + 0.6, rx - 0.7, rx + 1.3, rx - 2], s.area) or s
    return s


def G(shape, lsb, rsb, soft=True, xs=None, **anchors):
    xs = XS if xs is None else xs
    shape = shape.scale(xs, 1)
    anchors = {k: (v[0] * xs, v[1]) for k, v in anchors.items()}
    return spaced(soften(shape) if soft else shape, lsb, rsb, anchors)


def foot(x, y=0, h=150, hx=None, flare=6, r=20):
    hx = HX if hx is None else hx
    return fill(rpoly([(x - hx - flare, y, r), (x + hx + flare, y, r), (x + hx, y + h), (x - hx, y + h)], closed=True))


# ----------------------------------------------------------------------------- letters
PT = Pen(NX * 1.04, NY * 0.62, NA)      # tongues of pe
PD = Pen(NX * 1.04, NY * 0.90, NA)      # heavy diagonals (alef, tsadi)
PM = Pen(NX * 1.04, NY * 0.78, NA)      # middle arm of shin
PX = _ext(PL)[0]


def letters(g):
    by = INFO["below_y"]

    # ---- alef: diagonal, then the yod-like arm, then the leg
    diag = S(f"M 30 {T + 8} C 72 {T + 2} 108 {T - 70} 210 300 S 368 {B + 18} 432 {B + 6}", PD)
    arm = W(S(f"M 332 {T + 14} Q 372 {T - 2} 398 {T + 2} Q 426 {T - 8} 418 {T - 70} Q 404 388 292 338", PL), 332, T + 14)
    leg = S(f"M 204 300 Q 104 262 70 {F}", PL)
    leg = leg | fill(rpoly([(70 - PX - 22, 0), (70 + PX + 10, 0), (70 + PX, 96), (70 - PX, 96)], closed=True))
    g["alef"] = G(diag | arm | leg, SO, SO, dagesh=(215, 118))

    # ---- bet
    s = W(S(roof(28, 250) + f"C 345 {TS} 380 {T - 30} 380 {T - 130}" + f"L 378 {B}"), 28)
    s = waist(s, 379.6, T - 162, 2 * B + 8, 0, 9, 3, 378.2)
    s = s | W(S(f"M 0 {B + 4} Q 200 {B - 4} 400 {B}"), 0, B + 4) | fill(rpoly([(360, 0), (476, 0, 16), (466, 2 * B - 6, 16), (360, 2 * B)], closed=True))
    g["bet"] = G(s, SO, SO + 6, dagesh=(205, 282))

    # ---- gimel
    s = S(roof(26, 150, run=52) + f"Q 212 {TS} 212 {T - 62}" + bow(212, T - 62, F, -8, 204))
    s = W(stand(s, 212, T - 62, 204, b=-8, sh=True), 26)
    s = s | S(f"M 184 252 Q 140 120 36 44", PL)
    g["gimel"] = G(s, SO, SF, dagesh=(92, 310))

    # ---- dalet
    s = E(W(S(roof(0, 400)), 0), 400)
    s = s | stand(S(f"M 318 {T}" + bow(318, T, F)), 318, T - HY - 2)
    g["dalet"] = G(s, SO, SO, dagesh=(175, 270), below=(200, by))

    # ---- he
    s = S(roof(0, 292) + f"Q 364 {TS} 364 {T - RS}" + bow(364, T - RS, F))
    s = W(stand(s, 364, T - RS, sh=True), 0)
    leg = stand(S(f"M 68 300" + bow(68, 300, F, -5)), 68, 300, b=-5, dl=4, dr=3)
    s = s | N(leg, 68, 322)
    g["he"] = G(s, SF - 8, SF, dagesh=(213, 245))

    # ---- vav
    s = S(roof(-8, 56, run=42) + f"Q 106 {TS} 106 {T - 54}" + bow(106, T - 54, F))
    s = W(stand(s, 106, T - 54, sh=True), -8)
    g["vav"] = G(s, SO + 14, SF + 2, dagesh=(-30, 300), holam=(100, K + 60), holamhaser=(10, K + 60))

    # ---- zayin
    s = E(W(S(f"M -8 {T + ENT} Q 60 {T - 8} 216 {T + 4}"), -8, T + ENT), 216, T + 4)
    s = s | stand(S(f"M 116 {T}" + bow(116, T, F, -9, 106)), 116, T - HY - 2, 106, b=-9)
    g["zayin"] = G(s, SO + 10, SO + 4, dagesh=(-8, 290))

    # ---- het
    s = S(roof(20, 292) + f"Q 364 {TS} 364 {T - RS}" + bow(364, T - RS, F))
    s = W(stand(s, 364, T - RS, sh=True), 20)
    s = s | stand(S(f"M 58 {T}" + bow(58, T, F, -7)), 58, T - HY - 2, b=-7, dl=5, dr=6, fl=5, fr=3)
    g["het"] = G(s, SF - 14, SF, dagesh=(210, 245))

    # ---- tet
    s = W(S(f"M 14 {T + 14} Q 62 {T + 8} 62 {T - 60} L 62 210 C 62 100 126 {B} 232 {B} L 262 {B} "
            f"C 380 {B} 444 136 444 262 L 444 350 C 444 462 398 {T} 330 {T} C 270 {T} 240 480 238 430"), 14, T + 14)
    s = waist(s, 62, T - 62, 205, 0, 4, 4)
    g["tet"] = G(s, SR, SR, dagesh=(252, 208))

    # ---- yod: a pen drop
    s = W(S(roof(-6, None, run=44) + f"L 56 {T} Q 116 {T + 2} 114 {T - 66} Q 112 372 70 312"), -6)
    g["yod"] = G(s, SO + 2, SF - 12, dagesh=(-34, 410))

    # ---- final kaf
    s = W(S(roof(0, 225) + f"Q 358 {TS} 358 {T - 130}" + tail(358, 200)), 0)
    s = waist(s, 358, T - 162, 24, 0, 7, 4)
    g["finalkaf"] = G(s, SO, SF, dagesh=(175, 348), below=(160, 215))

    # ---- kaf
    s = S(roof(28, 170) + f"C 330 {TS + 2} 410 430 410 {K / 2 + 6} C 410 140 330 {B} 195 {B} L 20 {B + 3}")
    g["kaf"] = G(W(W(s, 28), 20, B + 3), SO, SR, dagesh=(205, 282))

    # ---- lamed: flag, neck, roof, sweeping body
    a = ASC - HY
    s = S(roof(2, None, y=a, run=34, lift=14, dip=3) + f"Q 70 {a + 2} 70 {a - 58} Q 60 690 66 {T - 4} L 285 {TS} "
          f"C 372 {TS} 408 470 398 388 C 384 262 300 118 158 {B + 2}")
    s = cut(s, 2, a + 7)
    g["lamed"] = G(s, SO + 4, SO, dagesh=(215, 290), above=(280, K + 70))

    # ---- final mem
    s = S(roof(8, 318) + f"C 388 {TS} 416 {T - 28} 416 {T - 100} L 416 {B + 78} C 416 {B + 20} 394 {B} 336 {B} "
          f"L 118 {B} Q 62 {B} 62 {B + 56} L 60 {T - 4}")
    s = waist(waist(s, 416, T - 100, B + 78, 0, 5, 5), 61, T - 72, B + 70, 0, 5, 5)
    g["finalmem"] = G(W(s, 8), SO + 6, SF - 6, dagesh=(238, 282))

    # ---- mem
    s = S(f"M 74 {T + 34} Q 118 {T + 2} 186 {T} L 280 {T + 2} C 386 {T + 2} 438 440 438 322 L 438 {B + 70} "
          f"Q 438 {B} 368 {B} L 240 {B}")
    s = cut(W(s, 74, T + 26), 240, B, ang=58) | S(f"M 124 {T - 2} Q 104 300 56 {B + 2}", PL)
    g["mem"] = G(s, SR, SF - 6, dagesh=(280, 285))

    # ---- final nun
    s = W(S(roof(-8, 56, run=42) + f"Q 106 {TS} 106 {T - 54}" + tail(106, 220, sw=22)), -8)
    s = waist(s, 106, T - 86, 24, 0, 7, 4)
    g["finalnun"] = G(s, SO + 14, SF + 2, dagesh=(-30, 300), below=(-56, by))

    # ---- nun
    s = S(roof(38, 156, run=52) + f"Q 214 {TS} 214 {T - 58}" + f"L 211 {B + 56} Q 211 {B} 160 {B} L -6 {B + 3}")
    s = waist(s, 213.7, T - 90, B + 100, 0, 9, 3, 211.3)
    g["nun"] = G(W(W(s, 38), -6, B + 3), SO, SF - 4, dagesh=(78, 290))

    # ---- samekh
    s = S(roof(16, 250) + f"C 380 {TS} 444 420 444 296 C 444 150 362 {B} 248 {B} "
          f"C 136 {B} 62 126 62 286 Q 58 400 64 {T - 4}")
    g["samekh"] = G(W(s, 16), SR, SR, dagesh=(252, 282))

    # ---- ayin
    s = W(S(f"M 282 {T + 14} Q 342 {T + 8} 342 {T - 60} L 342 290 C 342 150 250 70 44 {B - 2}"), 282, T + 14)
    s = W(s, 44, B - 2)
    s = s | W(S(f"M 38 {T + 14} Q 100 {T + 8} 102 {T - 58} Q 110 300 208 166", PL), 38, T + 14)
    g["ayin"] = G(s, SO, SF - 6, dagesh=(221, 405), belowR=(402, by))

    # ---- final pe
    s = S(f"M 62 336 L 62 {T - 62} Q 62 {T - 2} 124 {T - 2} L 250 {TS} Q 388 {TS} 388 {T - 130}" + tail(388, 200))
    s = waist(s, 388, T - 162, 24, 0, 7, 4)
    s = s | S(f"M 62 372 C 62 318 90 300 140 300 L 182 300", PT)
    g["finalpe"] = G(s, SR + 4, SF, dagesh=(235, 400), below=(216, by))

    # ---- pe
    s = S(f"M 62 340 L 62 {T - 62} Q 62 {T - 2} 124 {T - 2} L 200 {T + 2} C 345 {TS + 2} 410 420 410 {K / 2 + 4} "
          f"C 410 140 340 {B} 205 {B} L 20 {B + 3}")
    s = W(s, 20, B + 3) | S(f"M 62 372 C 62 318 90 300 140 300 L 188 300", PT)
    g["pe"] = G(s, SO, SR, dagesh=(252, 190))

    # ---- final tsadi: a final-nun-like stem with its own head; the right arm is a yod leaning on it
    s = W(S(roof(6, 70, run=42) + f"Q 122 {TS} 122 {T - 54}" + tail(122, 220, sw=20)), 6)
    s = waist(s, 122, T - 86, 24, 0, 7, 0)
    s = s | W(S(f"M 262 {T + 12} Q 300 {T - 2} 322 {T + 2} Q 348 {T - 6} 342 {T - 64} Q 330 330 150 252", PL), 262, T + 12)
    g["finaltsadi"] = G(s, SO + 4, SR, dagesh=(30, 300), below=(282, by))

    # ---- tsadi
    s = W(S(f"M 16 {T + 12} Q 72 {T + 8} 104 {T - 42} L 334 {B + 6}", PD), 16, T + 12) | W(S(f"M 4 {B + 3} Q 180 {B - 3} 356 {B}"), 4, B + 3)
    s = s | W(S(f"M 290 {T + 14} Q 330 {T - 2} 350 {T + 2} Q 374 {T - 6} 366 {T - 62} Q 352 384 238 336", PL), 290, T + 14)
    g["tsadi"] = G(s, SO, SR, dagesh=(108, 205))

    # ---- qof
    s = W(S(roof(15, 235) + f"C 350 {TS} 406 450 406 356 C 406 246 340 160 246 122"), 15)
    s = s | N(waist(S(f"M 74 330" + tail(74, 200, sw=20)), 74, 296, 24, 0, 5, 3), 74, 352)
    g["qof"] = G(s, SO + 4, SR, dagesh=(230, 315), below=(296, by))

    # ---- resh
    s = S(roof(0, 190) + f"Q 340 {TS} 340 {T - RR}" + bow(340, T - RR, F))
    s = W(stand(s, 340, T - RR, sh=True), 0)
    g["resh"] = G(s, SO, SF, dagesh=(165, 270), below=(195, by))

    # ---- shin
    s = S(f"M 10 {T + 14} Q 64 {T + 8} 64 {T - 58} L 64 196 C 64 98 122 {B} 220 {B} L 288 {B} "
          f"C 420 {B} 494 170 494 {T - 58} Q 496 {T + 6} 468 {T + 4} Q 452 {T + 2} 428 {T + 14}")
    s = waist(W(W(s, 10, T + 14), 428, T + 14), 64, T - 60, 192, 0, 4, 4)
    s = s | W(S(f"M 226 {T + 14} Q 286 {T + 8} 286 {T - 58} Q 286 240 206 124", PM), 226, T + 14)
    g["shin"] = G(s, SR, SR, dagesh=(388, 250), shindot=(480, K + 60), sindot=(60, K + 60))

    # ---- tav
    s = S(roof(52, 318) + f"Q 390 {TS} 390 {T - RS}" + bow(390, T - RS, F))
    s = W(stand(s, 390, T - RS, sh=True), 52)
    s = s | W(S(f"M 140 {T - 12}" + bow(140, T - 12, 136, -6, 140) + f"Q 140 {B} 26 {B + 2}"), 26, B + 2)
    g["tav"] = G(s, SO, SF, dagesh=(264, 250))

    # ---- Hebrew punctuation
    mq = S(f"M 0 {T + 8} Q 70 {T - 10} 172 {T}", Pen(NX, NY * 0.66, NA))
    g["maqaf"] = G(cut(cut(mq, 0, T + 4), 172, T, ang=LEAN + 180), 40, 40)
    g["paseq"] = G(S(f"M 0 -105 L 0 {K + 85}", Pen(38, 60, NA)), 130, 130, soft=False)
    dm = dot(0, 0, 54, "diamond").rotate(-8)
    g["sofpasuq"] = G(dm.move(0, 105) | dm.move(0, 450), 62, 52, soft=False)
    tick = S(f"M 60 {K + 30} Q 40 {K - 60} 0 {K - 120}", Pen(62, 80, NA))
    g["geresh"] = G(tick, 40, 40, soft=False)
    g["gershayim"] = G(tick | tick.move(140, 0), 40, 40, soft=False)
    nb = g["nun"].shape
    x0, _, x1, _ = nb.bounds
    g["nunhafukha"] = G(nb.flip_x((x0 + x1) / 2), SF, SO, soft=False)


# ----------------------------------------------------------------------------- punctuation, digits
DP = Pen(56, 108, NA)                      # digits: the same reed, a little less contrast
QP = Pen(54, 86, NA)                      # punctuation strokes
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
    g["two"] = D(Sd(f"M 40 {t - 78} C 70 {t + 26} 318 {t + 36} 318 {t - 124} C 318 318 120 190 40 {b + 8} "
                    f"Q 150 {b + 14} 220 {b + 2} T 352 {b + 4}"))
    g["three"] = D(Sd(f"M 44 {t - 62} C 100 {t + 26} 312 {t + 30} 312 {t - 116} C 312 {m + 62} 236 {m + 34} 150 {m + 30} "
                      f"C 262 {m + 30} 346 {m - 14} 346 {b + 124} C 346 {b - 30} 116 {b - 30} 24 {b + 70}"))
    g["four"] = D(Sd(f"M 270 {t + 10} L 24 178 L 372 178") | Sd(f"M 276 {t + 10} L 276 {F}") | foot(276, hx=DX))
    g["five"] = D(Sd(f"M 326 {t + 4} Q 220 {t - 8} 100 {t} L 76 {m + 44} C 160 {m + 104} 346 {m + 84} 346 {b + 146} "
                     f"C 346 {b - 34} 112 {b - 28} 24 {b + 66}"))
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
    sq = stroke(f"M 22 {qy - 20} Q 14 {qy - 100} 0 {qy - 160}", Pen(54, 92, NA))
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
    sp = Pen(56, 100, NA)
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

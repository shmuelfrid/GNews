"""Drawing toolkit for the Tehillim font project.

Everything is in font units (UPM 1000), y-up, baseline at y=0.

Core ideas
----------
* `Shape`  - an immutable-ish filled region. Combine with `|` (union), `-` (cut), `&` (intersect).
* `Pen`    - an elliptical nib. `wx` = thickness of VERTICAL strokes, `wy` = thickness of
             HORIZONTAL strokes, `angle` rotates the nib (degrees, counter-clockwise).
             Hebrew square script traditionally has wy > wx (thick horizontals).
* `stroke(path, pen)` - expand a skeleton (centre-line) into a filled Shape.
* skeleton paths can be given as
      - an SVG path string:   "M 80 540 L 420 540 Q 470 540 470 480 L 470 0"
      - a point list for `rpoly` (polyline with rounded corners): [(80,540), (470,540,60), (470,0)]
* `fill(path)` - a filled closed outline (for serifs, tapered terminals, custom shapes).
* `Glyph(shape, adv, anchors)` - what a design returns for each glyph name.
"""
from __future__ import annotations
import math
from pathops import Path, PathOp, op, LineCap, LineJoin
from fontTools.svgLib.path import parse_path

_CAPS = {"round": LineCap.ROUND_CAP, "butt": LineCap.BUTT_CAP, "square": LineCap.SQUARE_CAP}
_JOINS = {"round": LineJoin.ROUND_JOIN, "miter": LineJoin.MITER_JOIN, "bevel": LineJoin.BEVEL_JOIN}
KAPPA = 0.5523


# --------------------------------------------------------------------------- paths
def _as_path(p) -> Path:
    """Accept Path | SVG string | list of points (-> rpoly, open)."""
    if isinstance(p, Path):
        return p
    if isinstance(p, str):
        out = Path()
        parse_path(p, out.getPen())
        return out
    if isinstance(p, (list, tuple)):
        return rpoly(p)
    raise TypeError(f"cannot make a path from {type(p)}")


def rpoly(points, r=0, closed=False) -> Path:
    """Polyline through `points` with rounded corners.

    Each point is (x, y) or (x, y, radius). `r` is the default corner radius.
    The radius is the distance cut back along each edge from the corner
    (clamped to half of the shorter adjacent edge).
    """
    pts = [(p[0], p[1], (p[2] if len(p) > 2 else r)) for p in points]
    n = len(pts)
    path = Path()
    if n < 2:
        raise ValueError("rpoly needs at least 2 points")

    def corner(i):
        x, y, rad = pts[i]
        px, py, _ = pts[(i - 1) % n]
        nx, ny, _ = pts[(i + 1) % n]
        d1 = math.hypot(px - x, py - y)
        d2 = math.hypot(nx - x, ny - y)
        if rad <= 0 or d1 == 0 or d2 == 0:
            return None
        t = min(rad, d1 / 2, d2 / 2)
        a = (x + (px - x) / d1 * t, y + (py - y) / d1 * t)
        b = (x + (nx - x) / d2 * t, y + (ny - y) / d2 * t)
        k = 1 - KAPPA
        c1 = (x + (px - x) / d1 * t * k, y + (py - y) / d1 * t * k)
        c2 = (x + (nx - x) / d2 * t * k, y + (ny - y) / d2 * t * k)
        return a, c1, c2, b

    idx = range(n) if closed else range(1, n - 1)
    corners = {i: corner(i) for i in idx}
    if closed:
        c0 = corners.get(0)
        start = c0[3] if c0 else pts[0][:2]
        path.moveTo(*start)
        order = list(range(1, n)) + [0]
    else:
        path.moveTo(*pts[0][:2])
        order = list(range(1, n))
    for i in order:
        c = corners.get(i)
        if c:
            a, c1, c2, b = c
            path.lineTo(*a)
            path.cubicTo(*c1, *c2, *b)
        else:
            path.lineTo(*pts[i][:2])
    if closed:
        path.close()
    return path


def smooth(points, tension=0.5, closed=False) -> Path:
    """A smooth curve THROUGH all points (Catmull-Rom -> cubic beziers). Good for organic strokes."""
    pts = [tuple(p[:2]) for p in points]
    n = len(pts)
    path = Path()
    path.moveTo(*pts[0])

    def get(i):
        if closed:
            return pts[i % n]
        return pts[max(0, min(n - 1, i))]

    segs = n if closed else n - 1
    for i in range(segs):
        p0, p1, p2, p3 = get(i - 1), get(i), get(i + 1), get(i + 2)
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        path.cubicTo(*c1, *c2, *p2)
    if closed:
        path.close()
    return path


# --------------------------------------------------------------------------- shapes
class Shape:
    """A filled region. Supports | (union), - (difference), & (intersection)."""

    def __init__(self, path: Path | None = None):
        self.path = path if path is not None else Path()

    # boolean ops
    def _op(self, other, kind):
        return Shape(op(self.path, _shape(other).path, kind, fix_winding=True))

    def __or__(self, other):
        return self._op(other, PathOp.UNION)

    def __sub__(self, other):
        return self._op(other, PathOp.DIFFERENCE)

    def __and__(self, other):
        return self._op(other, PathOp.INTERSECTION)

    # transforms (all return a new Shape)
    def transform(self, a, b, c, d, e, f):
        return Shape(self.path.transform(a, b, c, d, e, f))

    def move(self, dx=0, dy=0):
        return self.transform(1, 0, 0, 1, dx, dy)

    def scale(self, sx, sy=None, origin=(0, 0)):
        sy = sx if sy is None else sy
        ox, oy = origin
        return self.transform(sx, 0, 0, sy, ox - sx * ox, oy - sy * oy)

    def rotate(self, deg, origin=(0, 0)):
        t = math.radians(deg)
        c, s = math.cos(t), math.sin(t)
        ox, oy = origin
        return self.transform(c, s, -s, c, ox - c * ox + s * oy, oy - s * ox - c * oy)

    def skew(self, deg, origin=(0, 0)):
        """Horizontal shear (positive leans right)."""
        k = math.tan(math.radians(deg))
        return self.transform(1, 0, k, 1, -k * origin[1], 0)

    def flip_x(self, cx=0):
        """Mirror left<->right around the vertical line x=cx."""
        return self.transform(-1, 0, 0, 1, 2 * cx, 0)

    def flip_y(self, cy=0):
        return self.transform(1, 0, 0, -1, 0, 2 * cy)

    # info
    @property
    def bounds(self):
        """(xMin, yMin, xMax, yMax) or None when empty."""
        if not list(self.path.segments):
            return None
        return tuple(self.clean().path.bounds)

    @property
    def area(self):
        return abs(self.clean().path.area)

    def empty(self):
        return not list(self.path.segments)

    def clean(self):
        c = getattr(self, "_c", None)
        if c is not None:
            return c
        p = Path()
        p.addPath(self.path)
        p.convertConicsToQuads()
        p.simplify(fix_winding=True, keep_starting_points=False)
        c = Shape(p)
        c._c = c
        self._c = c
        return c

    def svg_d(self):
        """SVG path data in FONT coordinates (y-up): wrap it in transform="scale(1 -1)"."""
        from fontTools.pens.svgPathPen import SVGPathPen
        pen = SVGPathPen(None)
        self.clean().path.draw(pen)
        return pen.getCommands()


def _shape(x) -> Shape:
    if isinstance(x, Shape):
        return x
    if isinstance(x, Glyph):
        return x.shape
    return fill(x)


def union(*shapes) -> Shape:
    out = Shape()
    for s in shapes:
        if s is None:
            continue
        out = out | s
    return out


class Pen:
    """Elliptical nib. wx: thickness of vertical strokes, wy: thickness of horizontal strokes."""

    def __init__(self, wx, wy=None, angle=0):
        self.wx = float(wx)
        self.wy = float(wx if wy is None else wy)
        self.angle = float(angle)

    def scaled(self, k):
        return Pen(self.wx * k, self.wy * k, self.angle)

    def __repr__(self):
        return f"Pen({self.wx}, {self.wy}, angle={self.angle})"


def stroke(path, pen, cap="round", join="round", closed=False) -> Shape:
    """Expand a centre-line skeleton into a filled Shape using an elliptical `pen`.

    path : SVG path string | point list (see rpoly) | pathops.Path
    pen  : Pen or a number (circular pen of that diameter)
    cap  : 'round' | 'butt' | 'square'      join : 'round' | 'miter' | 'bevel'
    Note: with cap='butt' the stroke ends exactly at the skeleton end point; with 'round'/'square'
    it extends by half the pen. Butt/square caps are only truly perpendicular when pen.angle == 0
    and the stroke end is horizontal or vertical (or the pen is circular).
    """
    if not isinstance(pen, Pen):
        pen = Pen(pen)
    p = _as_path(path)
    if closed:
        q = Path()
        q.addPath(p)
        q.close()
        p = q
    big = max(pen.wx, pen.wy)
    sa, sb = pen.wx / big, pen.wy / big          # keep the working scale near 1 (curve precision)
    t = math.radians(pen.angle)
    c, s = math.cos(t), math.sin(t)
    q = p.transform(c / sa, -s / sb, s / sa, c / sb, 0, 0)
    q.stroke(big, _CAPS[cap], _JOINS[join], 4.0)
    q.convertConicsToQuads()
    q = q.transform(c * sa, s * sa, -s * sb, c * sb, 0, 0)
    q.simplify(fix_winding=True, keep_starting_points=False)
    return Shape(q)


def fill(path, closed=True) -> Shape:
    """A filled outline. path: SVG path string | point list (straight/rounded polygon) | Path."""
    if isinstance(path, (list, tuple)):
        p = rpoly(path, closed=True)
    else:
        p = _as_path(path)
    q = Path()
    q.addPath(p)
    q.convertConicsToQuads()
    q.simplify(fix_winding=True, keep_starting_points=False)
    return Shape(q)


def rect(x0, y0, x1, y1, r=0) -> Shape:
    return fill(rpoly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r=r, closed=True))


def ellipse(cx, cy, rx, ry=None) -> Shape:
    ry = rx if ry is None else ry
    k = KAPPA
    p = Path()
    p.moveTo(cx + rx, cy)
    p.cubicTo(cx + rx, cy + ry * k, cx + rx * k, cy + ry, cx, cy + ry)
    p.cubicTo(cx - rx * k, cy + ry, cx - rx, cy + ry * k, cx - rx, cy)
    p.cubicTo(cx - rx, cy - ry * k, cx - rx * k, cy - ry, cx, cy - ry)
    p.cubicTo(cx + rx * k, cy - ry, cx + rx, cy - ry * k, cx + rx, cy)
    p.close()
    return Shape(p)


def dot(cx, cy, r, kind="round") -> Shape:
    """A nikud-style dot. kind: 'round' | 'square' (soft-cornered) | 'diamond' (soft rhombus)."""
    if kind == "round":
        return ellipse(cx, cy, r)
    if kind == "square":
        q = r * 0.92
        return rect(cx - q, cy - q, cx + q, cy + q, r=r * 0.35)
    if kind == "diamond":
        q = r * 1.22
        return fill(rpoly([(cx - q, cy), (cx, cy - q), (cx + q, cy), (cx, cy + q)], r=r * 0.3, closed=True))
    raise ValueError(kind)


def taper(p0, p1, w0, w1, round_ends=True) -> Shape:
    """A straight stroke from p0 to p1 whose width changes from w0 to w1 (wedge / teardrop)."""
    (x0, y0), (x1, y1) = p0, p1
    d = math.hypot(x1 - x0, y1 - y0) or 1.0
    nx, ny = -(y1 - y0) / d, (x1 - x0) / d
    poly = fill([(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
                 (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)])
    if round_ends:
        if w0 > 0:
            poly = poly | ellipse(x0, y0, w0 / 2)
        if w1 > 0:
            poly = poly | ellipse(x1, y1, w1 / 2)
    return poly


# --------------------------------------------------------------------------- glyph
class Glyph:
    """shape + advance width + named anchors {name: (x, y)}.

    For MARKS (nikud / taamim): adv is ignored (forced to 0) and the glyph must be drawn so that its
    attachment point is the origin (0, 0) - see docs/DESIGN_GUIDE.md.
    """

    def __init__(self, shape: Shape, adv: float = 0, anchors: dict | None = None):
        self.shape = _shape(shape).clean()
        self.adv = int(round(adv))
        self.anchors = {k: (int(round(v[0])), int(round(v[1]))) for k, v in (anchors or {}).items()}

    @property
    def bounds(self):
        return self.shape.bounds

    def move(self, dx=0, dy=0):
        return Glyph(self.shape.move(dx, dy), self.adv,
                     {k: (x + dx, y + dy) for k, (x, y) in self.anchors.items()})


def spaced(shape, lsb, rsb, anchors=None) -> Glyph:
    """Make a Glyph by giving the shape left/right side-bearings (shape is shifted so xMin == lsb).

    Anchors are given in the ORIGINAL coordinates of `shape` and are shifted along with it.
    """
    shape = _shape(shape).clean()
    x0, _, x1, _ = shape.bounds
    dx = lsb - x0
    g = Glyph(shape.move(dx, 0), (x1 - x0) + lsb + rsb, None)
    g.anchors = {k: (int(round(v[0] + dx)), int(round(v[1]))) for k, v in (anchors or {}).items()}
    return g

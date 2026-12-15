"""Generate the OpenType layout (GDEF / GPOS) for a design.

Position model (mirrored exactly by the generated GPOS):
  1. mark-to-base: every mark is drawn with its attachment point at (0,0) and lands on the base
     anchor of its kind (below / above / dagesh / holam / ...).
  2. FIT: per (base, mark) nudges found by a geometric solver so a mark never touches its letter.
  3. Several below (or above) marks on one letter sit side by side (mkmk chain, right-to-left) and the
     group is centred on the anchor; per-base nudges keep groups clear of descenders.
  4. TOPFIT: taamim above are moved sideways / raised when a holam, shin dot, sin dot or rafe is in the way.
  5. Narrow letters carrying a wide group of below marks are widened so neighbours never collide.
  6. Furtive patah is shifted right under final het / ayin / he-mappiq.
"""
from __future__ import annotations
from collections import defaultdict
from pathops import Path, PathOp, op
from .draw import Shape, stroke, Pen
from . import charset as C

BELOW_KINDS = ("below",)
ABOVE_KINDS = ("above",)


# ------------------------------------------------------------------ geometry helpers
class Geo:
    def __init__(self, shape: Shape, clr=0):
        s = shape.clean()
        self.path = s.path
        self.b = s.bounds
        self.empty = self.b is None
        if clr and not self.empty:
            closed = Path()
            closed.addPath(s.path)
            infl = (s | stroke(closed, Pen(2 * clr))).clean()
            self.ipath, self.ib = infl.path, infl.bounds
        else:
            self.ipath, self.ib = self.path, self.b


def _hit(mark: Geo, mx, my, obst_path, obst_b):
    """Does the (inflated) mark placed at (mx,my) intersect obstacle path?"""
    if mark.empty or obst_b is None:
        return False
    b = mark.ib
    if b[2] + mx <= obst_b[0] or b[0] + mx >= obst_b[2] or b[3] + my <= obst_b[1] or b[1] + my >= obst_b[3]:
        return False
    moved = mark.ipath.transform(1, 0, 0, 1, mx, my)
    inter = op(moved, obst_path, PathOp.INTERSECTION, fix_winding=True)
    if not list(inter.segments):
        return False
    ib = inter.bounds
    return (ib[2] - ib[0]) * (ib[3] - ib[1]) > 1.0


def _hit_any(movers, mx, my, obstacles):
    """movers: [(Geo, dx, dy)] rigid group placed at (mx,my); obstacles: [(path, bounds, ox, oy)]"""
    for g, gx, gy in movers:
        for path, bnd, ox, oy in obstacles:
            if _hit(g, mx + gx - ox, my + gy - oy, path, bnd):
                return True
    return False


def _candidates(kind, limit_x=None):
    xs_both = [0] + [s * 10 * k for k in range(1, 16) for s in (1, -1)]
    if kind in ("below", "rafe_none"):
        xs, ys = xs_both, [0] + [-10 * k for k in range(1, 19)]
    elif kind == "above":
        xs, ys = xs_both, [0] + [10 * k for k in range(1, 19)]
    elif kind == "aboveL":
        xs, ys = [-10 * k for k in range(0, 17)] + [10, 20, 30], [0] + [10 * k for k in range(1, 19)]
    elif kind == "aboveR":
        xs, ys = [10 * k for k in range(0, 17)] + [-10, -20, -30], [0] + [10 * k for k in range(1, 19)]
    elif kind == "belowR":
        xs, ys = [10 * k for k in range(0, 17)] + [-10, -20, -30], [0] + [-10 * k for k in range(1, 19)]
    elif kind in ("holam", "holamhaser"):
        xs, ys = xs_both, [0] + [10 * k for k in range(1, 13)]
    elif kind == "rafe":
        xs, ys = [0], [10 * k for k in range(0, 19)]
    else:
        return [(0, 0)]
    c = [(dx, dy) for dx in xs for dy in ys]
    left_first = kind in ("holam", "holamhaser")
    wy = 2.4 if kind == "above" else 1.6
    c.sort(key=lambda t: abs(t[0]) + wy * abs(t[1]) + (0.01 if (t[0] < 0) != left_first else 0))
    return c


def _solve(movers, pos, kind, obstacles, xrange=None):
    """Smallest nudge (dx,dy) that clears all obstacles. xrange=(lo,hi) limits the first mover's bbox."""
    m0 = movers[0][0]
    for dx, dy in _candidates(kind):
        if xrange and dx:
            if m0.b[0] + pos[0] + dx < xrange[0] or m0.b[2] + pos[0] + dx > xrange[1]:
                continue
        if not _hit_any(movers, pos[0] + dx, pos[1] + dy, obstacles):
            return dx, dy
    return 0, 0


# ------------------------------------------------------------------ fea helpers
def _cls(names):
    return "[" + " ".join(names) + "]"


def _adjname(dx, dy):
    f = lambda v: ("m%d" % -v) if v < 0 else "%d" % v
    return f"ADJ_{f(int(dx))}_{f(int(dy))}"


class Model:
    """The position model; also used by tools that need predicted positions."""

    def __init__(self, info, glyphs, kinds, style):
        self.info, self.glyphs, self.kinds = info, glyphs, kinds
        self.gap = info["mark_gap"]
        self.clr = info.get("clearance", 20)
        extra = {"dagesh.sm": "dagesh"}          # alternates made by the weight stage
        self.marks = [n for n in C.MARK_NAMES if n in glyphs] + [n for n in extra if n in glyphs]
        self.kind = {n: C.MARK_KIND.get(n, extra.get(n)) for n in self.marks}
        self.bases = [n for n in glyphs if kinds[n] == "base"]
        self.letters = [n for n in C.LETTER_NAMES if n in glyphs]
        self.fit_bases = self.letters + [n for n in ("dottedcircle",) if n in glyphs]
        self.geo = {n: Geo(glyphs[n].shape) for n in self.bases}
        self.mgeo = {n: Geo(glyphs[n].shape, self.clr) for n in self.marks}
        self.mgeo_tight = {n: Geo(glyphs[n].shape, self.gap * 0.45) for n in self.marks}
        self.by_kind = defaultdict(list)
        for m in self.marks:
            self.by_kind[self.kind[m]].append(m)
        self.below = self.by_kind["below"]
        self.above = self.by_kind["above"]
        self.adj = {}        # (base, mark) -> (dx, dy)
        self.pairadj = {}    # (base, m1, m2) -> (dx, dy) extra for m1 (below pairs)
        self.topadj = {}     # (base, fixed tuple, mark) -> (dx, dy)

    def width(self, m):
        b = self.mgeo[m].b
        return (b[2] - b[0]) if b else 0

    def pair_shift(self, m2, m3=None):
        w = self.width(m2) + self.gap
        if m3:
            w += self.width(m3) + self.gap
        return int(round(w / 2))

    def anchor(self, base, mark):
        a = self.glyphs[base].anchors
        p = a.get(self.kind[mark], a["above"])
        if mark == "gereshmuqdam":   # prepositive: the centre_above lookup moves it right by the same amount
            p = (p[0] + int(self.info.get("muqdam_shift", 70)), p[1])
        return p

    # -- solvers
    def _fit(self, movers, pos, kind, obstacles, xrange=None):
        if not _hit_any(movers, pos[0], pos[1], obstacles):
            return None
        d = _solve(movers, pos, kind, obstacles, xrange)
        return d if d != (0, 0) else None

    def solve_single(self):
        for b in self.fit_bases:
            bg = self.geo[b]
            if bg.empty:
                continue
            obst = [(bg.path, bg.b, 0, 0)]
            for m in self.marks:
                k = self.kind[m]
                if k in ("dagesh", "shindot", "sindot"):
                    continue
                d = self._fit([(self.mgeo[m], 0, 0)], self.anchor(b, m), k, obst)
                if d:
                    self.adj[(b, m)] = d

    def solve_muqdam(self):
        self.muqadj = {}
        g = "gereshmuqdam"
        if g not in self.glyphs:
            return
        for b in self.fit_bases:
            bg = self.geo[b]
            if bg.empty:
                continue
            obst = [(bg.path, bg.b, 0, 0)]
            ax, ay = self.glyphs[b].anchors["above"]
            a1 = self.adj.get((b, g), (0, 0))
            for m2 in self.above:
                o2 = self.off(g, m2) - 30
                sx = int(round(-o2 * 0.6))
                d = self._fit([(self.mgeo[g], 0, 0), (self.mgeo[m2], o2, 0)], (ax + sx, ay), "above", obst,
                              (bg.b[0] - 40, bg.b[2] + 120)) or (0, 0)
                self.muqadj[(b, m2)] = (int(sx + d[0] - a1[0]), int(d[1] - a1[1]))

    def pos1(self, b, m):
        ax, ay = self.anchor(b, m)
        dx, dy = self.adj.get((b, m), (0, 0))
        return ax + dx, ay + dy

    def off(self, m1, m2):
        """x offset of m2 relative to m1 when m2 sits to the left of m1 (mkmk chain)"""
        return self.mgeo[m1].b[0] - self.gap - self.mgeo[m2].b[2]

    def raised(self, b):
        return self.glyphs[b].anchors["below"][1] - self.info["below_y"] > 100

    def solve_below_pairs(self):
        self.tripadj = {}
        self.dropadj = {}    # (base, m1, m2) -> (dx, dy) for m2 on raised-anchor bases
        taam_below = [m for m in self.below if not (0x05B0 <= dict((n, c) for n, c, _ in C.MARKS)[m] <= 0x05C7)]
        for b in self.fit_bases:
            bg = self.geo[b]
            if bg.empty or bg.b[1] > self.info["below_y"] + 5:
                continue  # nothing of the letter reaches the below zone
            obst = [(bg.path, bg.b, 0, 0)]
            for m1 in self.below:
                x1, y1 = self.pos1(b, m1)
                for m2 in self.below:
                    o2 = self.off(m1, m2)
                    if self.raised(b) and m2 in taam_below + ["meteg"] and m1 not in taam_below + ["meteg"]:
                        # vowel stays inside the letter; the accent hangs at normal depth under it
                        self.pairadj[(b, m1, m2)] = (-self.pair_shift(m2), 0)
                        ax = self.glyphs[b].anchors["below"][0]
                        tgt = (ax, self.info["below_y"])
                        n = self._fit([(self.mgeo[m2], 0, 0)], tgt, "below", obst) or (0, 0)
                        self.dropadj[(b, m1, m2)] = (int(tgt[0] + n[0] - (x1 + o2)), int(tgt[1] + n[1] - y1))
                        continue
                    d = self._fit([(self.mgeo[m1], 0, 0), (self.mgeo[m2], o2, 0)],
                                  (x1 + self.pair_shift(m2), y1), "below", obst)
                    if d:
                        self.pairadj[(b, m1, m2)] = d
                if "meteg" in self.glyphs:
                    m2 = "meteg"
                    o2 = self.off(m1, m2)
                    for m3 in taam_below:
                        o3 = o2 + self.off(m2, m3)
                        d = self._fit([(self.mgeo[m1], 0, 0), (self.mgeo[m2], o2, 0), (self.mgeo[m3], o3, 0)],
                                      (x1 + self.pair_shift(m2, m3), y1), "below", obst)
                        if d:
                            self.tripadj[(b, m1, m2, m3)] = d

    def fixed_sets(self, b):
        hol = [m for m in ("holam", "holamhaser") if m in self.glyphs]
        sets = [(h,) for h in hol]
        if b == "shin":
            for d in ("shindot", "sindot"):
                if d in self.glyphs:
                    sets.append((d,))
                    sets += [(d, h) for h in hol]
        return sets

    def fixed_pos(self, b, fixed):
        """positions of fixed top marks, including the sin-dot/holam separation"""
        out = {}
        for f in fixed:
            out[f] = self.pos1(b, f)
        if "sindot" in fixed:
            for h in ("holam", "holamhaser"):
                if h in out:
                    out[h] = (out[h][0] + self.sin_holam_shift(), out[h][1])
        return out

    def sin_holam_shift(self):
        if "sindot" not in self.glyphs or "holam" not in self.glyphs:
            return 0
        return -int(round(self.width("sindot") / 2 + self.width("holam") / 2 + self.gap * 0.6))

    def solve_top(self):
        self.toppair = {}    # (base, fixed, a1, a2) -> (dx, dy) for a1 (a2 follows)
        movers = self.by_kind["above"] + self.by_kind["aboveL"] + self.by_kind["aboveR"]
        for b in self.fit_bases:
            bg = self.geo[b]
            if bg.empty:
                continue
            for fixed in self.fixed_sets(b):
                fp = self.fixed_pos(b, fixed)
                obst = [(bg.path, bg.b, 0, 0)] + [(self.mgeo_tight[f].ipath, self.mgeo_tight[f].ib, x, y)
                                                  for f, (x, y) in fp.items()]
                for m in movers:
                    k = self.kind[m]
                    xr = (bg.b[0] - 75, bg.b[2] + 75) if k == "above" else None
                    d = self._fit([(self.mgeo[m], 0, 0)], self.pos1(b, m), k, obst, xr)
                    if d:
                        self.topadj[(b, fixed, m)] = d

    def solve_below_right(self):
        """prepositive below accents (dehi, yetiv) must clear the vowel under the same letter.
        Only the (base, single below mark) case is solved exactly; groups get a generic shift."""
        self.radj = {}   # (base, (m1,), mark) -> (dx, dy)
        movers = self.by_kind["belowR"]
        for b in self.fit_bases:
            bg = self.geo[b]
            if bg.empty:
                continue
            for m1 in self.below:
                x1, y1 = self.pos1(b, m1)
                obst = [(bg.path, bg.b, 0, 0), (self.mgeo_tight[m1].ipath, self.mgeo_tight[m1].ib, x1, y1)]
                for r in movers:
                    d = self._fit([(self.mgeo[r], 0, 0)], self.pos1(b, r), "belowR", obst)
                    if d:
                        self.radj[(b, (m1,), r)] = d
                if "meteg" in self.glyphs and m1 != "meteg" and not self.raised(b):
                    m2 = "meteg"
                    pa = self.pairadj.get((b, m1, m2), (0, 0))
                    xg, yg = x1 + self.pair_shift(m2) + pa[0], y1 + pa[1]
                    obst2 = [(bg.path, bg.b, 0, 0), (self.mgeo_tight[m1].ipath, self.mgeo_tight[m1].ib, xg, yg),
                             (self.mgeo_tight[m2].ipath, self.mgeo_tight[m2].ib, xg + self.off(m1, m2), yg)]
                    for r in movers:
                        d = self._fit([(self.mgeo[r], 0, 0)], self.pos1(b, r), "belowR", obst2)
                        self.radj[(b, (m1, m2), r)] = d or (0, 0)

    def solve(self):
        self.solve_single()
        self.solve_muqdam()
        self.solve_below_pairs()
        self.solve_below_right()
        self.solve_top()
        return self


# ------------------------------------------------------------------ fea generation
def make_fea(info, glyphs, kinds, style):
    M = Model(info, glyphs, kinds, style).solve()
    gap = M.gap
    out = []
    w = out.append
    marks, bases = M.marks, M.bases
    nonmark = [n for n in glyphs if kinds[n] != "mark"]
    w("languagesystem DFLT dflt;\nlanguagesystem hebr dflt;\n")
    w(f"@BASES = {_cls(bases)};")
    w(f"@NONMARK = {_cls(nonmark)};")
    if not marks:
        w("table GDEF { GlyphClassDef @BASES, , , ; } GDEF;")
        return "\n".join(out) + "\n"
    w(f"@MARKS = {_cls(marks)};")
    for k in ("below", "belowR", "above", "aboveL", "aboveR", "dagesh", "holam", "holamhaser",
              "shindot", "sindot", "rafe"):
        M.by_kind[k]
    KINDS = [k for k, ms in M.by_kind.items() if ms]
    for k in KINDS:
        w(f"@K_{k} = {_cls(M.by_kind[k])};")
    hol = [m for m in ("holam", "holamhaser") if m in glyphs]
    top_all = M.by_kind["above"] + M.by_kind["aboveL"] + M.by_kind["aboveR"]
    w(f"@TOPMOVERS = {_cls(top_all)};")
    w(f"@TOPSET = {_cls(top_all + hol + M.by_kind['shindot'] + M.by_kind['sindot'] + M.by_kind['rafe'])};")
    w(f"@BELOWSET = {_cls(M.below + M.by_kind['belowR'])};")
    w("table GDEF { GlyphClassDef @BASES, , @MARKS, ; } GDEF;\n")
    if "dagesh.sm" in glyphs and info.get("small_dagesh"):
        # letters too tight for the full dagesh in this weight take the smaller one
        sd = _cls(info['small_dagesh'])
        dots = [d for d in ("shindot", "sindot") if d in glyphs]
        w(f"feature ccmp {{\n  sub {sd} dagesh' by dagesh.sm;\n"
          + (f"  sub {sd} {_cls(dots)} dagesh' by dagesh.sm;\n" if dots else "") + "} ccmp;\n")

    # --- single-pos nudges used by chaining rules
    used = set()

    def adj(dx, dy):
        used.add((int(dx), int(dy)))
        return _adjname(dx, dy)

    body = []  # features text, generated first so we know which ADJ lookups are needed
    b = body.append

    # ---------------- kern: widen narrow letters under wide below groups
    inset = info.get("mark_inset", 16)
    widen = defaultdict(list)   # (dl, total) -> rules
    wgroups = defaultdict(list)
    for m in M.below:
        wgroups[int(round(M.width(m) / 10.0)) * 10].append(m)
    wl = sorted(wgroups)
    widen_rules = []
    wid_used = set()
    def bucket(wd):
        return 40 if wd <= 60 else (130 if wd <= 160 else 220)
    cgroups = defaultdict(list)
    for m in M.below:
        cgroups[bucket(M.width(m))].append(m)
    cl = sorted(cgroups)
    for base in M.letters:
        g = glyphs[base]
        ax = g.anchors["below"][0]
        seqs = [((w1,), ("BW", "BW")) for w1 in wl] + [((w1, w2), ("BW", "BW")) for w1 in wl for w2 in wl] \
            + [((c1, c2, c3), ("BC", "BC")) for c1 in cl for c2 in cl for c3 in cl]
        for seq, (pfx, _) in seqs:
            tot = sum(seq) + gap * (len(seq) - 1)
            dl = max(0, int(round(-(ax - tot / 2.0) + inset)))
            dr = max(0, int(round((ax + tot / 2.0) - g.adv + inset)))
            dl, dr = (dl + 4) // 5 * 5, (dr + 4) // 5 * 5
            if dl + dr < 10:
                continue
            widen_rules.append((len(seq), base, [f"@{pfx}_{s_}" for s_ in seq], dl, dr))
            wid_used.add((dl, dr))
    if widen_rules:
        for gw, ms in wgroups.items():
            w(f"@BW_{gw} = {_cls(ms)};")
        for gw, ms in cgroups.items():
            w(f"@BC_{gw} = {_cls(ms)};")
        for dl, dr in sorted(wid_used):
            w(f"lookup WID_{dl}_{dr} {{ pos @NONMARK <{dl} 0 {dl + dr} 0>; }} WID_{dl}_{dr};")
        b("feature kern {\n  lookup widen {\n    lookupflag UseMarkFilteringSet @K_below;")
        for n, base, seq, dl, dr in sorted(widen_rules, key=lambda r: -r[0]):
            b(f"    pos {base}' lookup WID_{dl}_{dr} " + " ".join(seq) + ";")
        b("  } widen;\n} kern;\n")

    # ---------------- mark: mark-to-base
    for m in marks:
        w(f"markClass {m} <anchor 0 0> @MC_{M.kind[m]};")
    b("feature mark {\n  lookup m2b {")
    for base in bases:
        a = glyphs[base].anchors
        parts = []
        for k in KINDS:
            x, y = a.get(k, a["above"])
            parts.append(f"<anchor {x} {y}> mark @MC_{k}")
        b(f"    pos base {base} " + " ".join(parts) + ";")
    b("  } m2b;")

    # FIT single nudges, one lookup per kind (first mark of that kind after the base)
    for k in KINDS:
        rules = defaultdict(lambda: defaultdict(list))  # adj -> mark -> bases
        for (base, m), d in M.adj.items():
            if M.kind[m] == k:
                rules[d][m].append(base)
        if not rules:
            continue
        b(f"  lookup fit_{k} {{\n    lookupflag UseMarkFilteringSet @K_{k};")
        for d, bym in rules.items():
            inv = defaultdict(list)
            for m, bs in bym.items():
                inv[tuple(sorted(bs))].append(m)
            for bs, ms2 in inv.items():
                b(f"    pos {_cls(bs)} {_cls(ms2)}' lookup {adj(*d)};")
        b(f"  }} fit_{k};")

    # below groups: centring (+ per-base nudges)
    def centring(name, cls, members, pairadj):
        groups = defaultdict(list)
        for m in members:
            groups[M.pair_shift(m)].append(m)
        b(f"  lookup {name} {{\n    lookupflag UseMarkFilteringSet {cls};")
        spec = defaultdict(lambda: defaultdict(list))  # (base, m2, total) -> m1 list
        for (base, m1, m2), d in pairadj.items():
            spec[(base, m2, (d[0] + M.pair_shift(m2), d[1]))][0].append(m1)
        if pairadj:
            tspec = defaultdict(list)
            for (base, m1, m2, m3), d in M.tripadj.items():
                tspec[(base, m2, m3, (d[0] + M.pair_shift(m2, m3), d[1]))].append(m1)
            for (base, m2, m3, tot), m1s in tspec.items():
                b(f"    pos {base} {_cls(m1s)}' lookup {adj(*tot)} {m2} {m3};")
        for (base, m2, tot), v in spec.items():
            b(f"    pos {base} {_cls(v[0])}' lookup {adj(*tot)} {m2};")
        if name == "centre_above" and "gereshmuqdam" in members:
            # revia mugrash etc.: geresh muqdam stands before (right of) the second accent, fitted per letter
            sp = defaultdict(list)
            for (base, m2), d in M.muqadj.items():
                sp[(d, m2)].append(base)
            for (d, m2), bs in sp.items():
                b(f"    pos {_cls(bs)} gereshmuqdam' lookup {adj(*d)} {m2};")
        # triples then pairs
        for s2, g2 in groups.items():
            for s3, g3 in groups.items():
                tot = M.pair_shift(g2[0], g3[0])
                b(f"    pos @NONMARK {cls}' lookup {adj(tot, 0)} {_cls(g2)} {_cls(g3)};")
        for s2, g2 in groups.items():
            b(f"    pos @NONMARK {cls}' lookup {adj(s2, 0)} {_cls(g2)};")
        if name == "centre_above" and "gereshmuqdam" in members:
            b(f"    pos @NONMARK gereshmuqdam' lookup {adj(int(info.get('muqdam_shift', 70)), 0)};")
        b(f"  }} {name};")

    if M.below:
        centring("centre_below", "@K_below", M.below, M.pairadj)
    if M.above:
        centring("centre_above", "@K_above", M.above, {})

    # prepositive below accents next to vowels
    if M.by_kind["belowR"]:
        b("  lookup belowfit {\n    lookupflag UseMarkFilteringSet @BELOWSET;")
        grp = defaultdict(list)       # (ctx[1:], d, mark, base) -> m1 list
        for (base, ctx, r), d in M.radj.items():
            grp[(ctx[1:], d, r, base)].append(ctx[0])
        grp2 = defaultdict(list)      # (rest, d, mark, m1s) -> bases
        for (rest, d, r, base), m1s in grp.items():
            grp2[(rest, d, r, tuple(sorted(m1s)))].append(base)
        gshift = defaultdict(list)
        for m in M.below:
            gshift[M.pair_shift(m)].append(m)
        for (rest, d, r, m1s), bs in grp2.items():
            if rest:
                b(f"    pos {_cls(bs)} {_cls(m1s)} {' '.join(rest)} {r}' lookup {adj(*d)};")
        for s2, g2 in gshift.items():
            b(f"    pos @K_below {_cls(g2)} @K_belowR' lookup {adj(s2, 0)};")
        for (rest, d, r, m1s), bs in grp2.items():
            if not rest and d != (0, 0):
                b(f"    pos {_cls(bs)} {_cls(m1s)} {r}' lookup {adj(*d)};")
                b(f"    pos {_cls(bs)} {r}' lookup {adj(*d)} {_cls(m1s)};")
        b("  } belowfit;")

    # sin dot + holam
    sh = M.sin_holam_shift()
    if sh and hol:
        w(f"@DOTSET = {_cls(hol + M.by_kind['sindot'] + M.by_kind['shindot'])};")
        b("  lookup sin_holam {\n    lookupflag UseMarkFilteringSet @DOTSET;")
        b(f"    pos sindot {_cls(hol)}' lookup {adj(sh, 0)};")
        b(f"    pos {_cls(hol)}' lookup {adj(sh, 0)} sindot;")
        b("  } sin_holam;")

    # holam followed by a shin with shin dot: pull the holam back over its own letter
    if hol and "shindot" in glyphs and "shin" in glyphs:
        w(f"@HSSET = [{' '.join(hol + ['shindot'] + list(M.above))}];")
        notvav = [n for n in M.letters if n != "vav"]
        b("  lookup holam_shin {\n    lookupflag UseMarkFilteringSet @HSSET;")
        b(f"    pos {_cls(notvav)} {_cls(hol)}' lookup {adj(int(info.get('holam_shin_shift', 50)), 0)} shin shindot;")
        b("  } holam_shin;")

    # TOPFIT
    if M.topadj or M.by_kind["rafe"]:
        b("  lookup topfit {\n    lookupflag UseMarkFilteringSet @TOPSET;")
        if hol and M.above:
            hb_ = M.mgeo[hol[0]].b
            pr = int(round((hb_[3] - hb_[1]) + gap * 0.7))
            b(f"    pos {_cls(hol)} @K_above' lookup {adj(0, pr)} @K_above;")
            b(f"    pos @K_above' lookup {adj(0, pr)} @K_above {_cls(hol)};")
        grouped = defaultdict(list)  # (fixed, d, mark) -> bases
        for (base, fixed, m), d in M.topadj.items():
            grouped[(fixed, d, m)].append(base)
        g2 = defaultdict(list)       # (fixed, d, bases) -> marks
        for (fixed, d, m), bs in grouped.items():
            g2[(fixed, d, tuple(sorted(bs)))].append(m)
        # longer contexts first
        for (fixed, d, bs), ms2 in sorted(g2.items(), key=lambda kv: -len(kv[0][0])):
            a_ = adj(*d)
            if len(fixed) == 2:
                b(f"    pos {_cls(bs)} {fixed[0]} {fixed[1]} {_cls(ms2)}' lookup {a_};")
                b(f"    pos {_cls(bs)} {fixed[1]} {fixed[0]} {_cls(ms2)}' lookup {a_};")
            else:
                b(f"    pos {_cls(bs)} {fixed[0]} {_cls(ms2)}' lookup {a_};")
                b(f"    pos {_cls(bs)} {_cls(ms2)}' lookup {a_} {fixed[0]};")
        b("  } topfit;")
    if M.by_kind["rafe"] and top_all:
        rb = M.mgeo["rafe"].b
        raise_ = int(round((rb[3] - rb[1]) + gap * 0.6)) if rb else 60
        w(f"@RAFESET = {_cls(top_all + ['rafe'])};")
        b("  lookup rafe_raise {\n    lookupflag UseMarkFilteringSet @RAFESET;")
        b(f"    pos rafe @TOPMOVERS' lookup {adj(0, raise_)};")
        b(f"    pos @TOPMOVERS' lookup {adj(0, raise_)} rafe;")
        b("  } rafe_raise;")

    # furtive patah
    gutt = [n for n in ("het", "ayin", "he") if n in glyphs]
    if "patah" in glyphs and gutt:
        w(f"@LETTERS = {_cls(M.letters)};")
        w("@PATAHSET = [patah];")
        b("  lookup furtive {\n    lookupflag UseMarkFilteringSet @PATAHSET;")
        b(f"    ignore pos {_cls(gutt)} patah' @LETTERS;")
        byshift = defaultdict(list)
        for n in gutt:
            bb = glyphs[n].bounds
            byshift[int(round((bb[2] - bb[0]) * info.get("furtive_shift", 0.2) / 5) * 5)].append(n)
        for s, ns in byshift.items():
            b(f"    pos @LETTERS {_cls(ns)} patah' lookup {adj(s, 0)};")
        b("  } furtive;")
    b("} mark;\n")

    # ---------------- mkmk
    b("feature mkmk {")
    for k, cls in (("below", "@K_below"), ("above", "@K_above")):
        ms = M.by_kind[k]
        if not ms:
            continue
        for m in ms:
            w(f"markClass {m} <anchor {int(round(M.mgeo[m].b[2]))} 0> @MM_{k};")
        b(f"  lookup mkmk_{k} {{\n    lookupflag UseMarkFilteringSet {cls};")
        for m in ms:
            extra = 30 if m == "gereshmuqdam" else 0
            b(f"    pos mark {m} <anchor {int(round(M.mgeo[m].b[0] - gap - extra))} 0> mark @MM_{k};")
        b(f"  }} mkmk_{k};")
    if getattr(M, "dropadj", None):
        dg = defaultdict(list)
        b("  lookup drop_below {\n    lookupflag UseMarkFilteringSet @K_below;")
        b("    ignore pos @NONMARK @K_below @K_below' @K_below;")
        tg = defaultdict(list)
        for key, d in M.dropadj.items():
            if len(key) == 4:
                tg[(key[0], key[2], d, key[1])].append(key[3])
            else:
                dg[(key[0], key[2], d)].append(key[1])
        for (base, m2, d, m1), m3s in tg.items():
            b(f"    pos {base} {m1} {m2}' lookup {adj(*d)} {_cls(m3s)};")
        for (base, m2, d), m1s in dg.items():
            b(f"    pos {base} {_cls(m1s)} {m2}' lookup {adj(*d)};")
        b("  } drop_below;")
    b("} mkmk;")

    for dx, dy in sorted(used):
        w(f"lookup {_adjname(dx, dy)} {{ pos @MARKS <{dx} {dy} 0 0>; }} {_adjname(dx, dy)};")
    return "\n".join(out) + "\n\n" + "\n".join(body) + "\n"

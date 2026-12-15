"""Collision checker: shapes real text with HarfBuzz and tests the actual outlines for collisions.

  python3 -m engine.check <font_id>            # all of Tehillim (every unique word) + synthetic matrix
  python3 -m engine.check <font_id> --quick    # unique clusters + synthetic only (fast)
  python3 -m engine.check <font_id> --word "לֵ֝צִ֗ים"   # explain one word (positions of every glyph)

Writes proofs/<id>/check.json and proofs/<id>/check.png (contact sheet of the worst offenders).
Categories:
  own    - a mark touches/too close to its own letter
  marks  - two marks of the same letter touch/too close
  neigh  - a mark touches a neighbouring letter or a neighbouring letter's marks
  unattached - a mark that was not positioned (no anchor attachment happened)
"""
from __future__ import annotations
import os, sys, json, re, collections, itertools
import uharfbuzz as hb
from . import design as D, charset as C, corpus, build
from .features import Geo, _hit

ROOT = D.ROOT
CLR_OWN, CLR_MARK, CLR_NEIGH = 10, 14, 8


class Checker:
    def __init__(self, font_id, rebuild=True):
        self.font_id = font_id
        if rebuild:
            build.build(font_id, quiet=True)
        self.info, self.glyphs, self.kinds, _ = D.load(font_id)
        data = open(os.path.join(ROOT, "dist", f"{font_id}.ttf"), "rb").read()
        self.face = hb.Face(data)
        self.font = hb.Font(self.face)
        self.names = {}
        self._geo = {}

    def geo(self, name, clr):
        k = (name, clr)
        if k not in self._geo:
            self._geo[k] = Geo(self.glyphs[name].shape, clr)
        return self._geo[k]

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.direction, buf.script, buf.language = "rtl", "Hebr", "he"
        hb.shape(self.font, buf, {})
        out, x = [], 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = self.font.glyph_to_string(info.codepoint)
            out.append(dict(name=name, cluster=info.cluster, x=x + pos.x_offset, y=pos.y_offset,
                            adv=pos.x_advance, raw=(pos.x_offset, pos.y_offset)))
            x += pos.x_advance
        return out, x

    def check_word(self, text):
        glyphs, total = self.shape(text)
        issues = []
        items = [g for g in glyphs if g["name"] in self.glyphs and self.glyphs[g["name"]].bounds]
        for g in items:
            g["mark"] = self.kinds.get(g["name"]) == "mark"
            if g["mark"] and g["raw"] == (0, 0):
                issues.append(("unattached", g["name"], "", 0))
        # assign each mark to its base: nearest preceding base in logical order = same hb cluster
        for a, b in itertools.combinations(items, 2):
            if not (a["mark"] or b["mark"]):
                continue
            m, o = (a, b) if a["mark"] else (b, a)
            same = a["cluster"] == b["cluster"]
            if same and o["mark"]:
                cat, clr = "marks", CLR_MARK
            elif same:
                cat, clr = "own", CLR_OWN
            else:
                cat, clr = "neigh", CLR_NEIGH
            mg = self.geo(m["name"], clr)
            og = self.geo(o["name"], 0)
            ob = (og.b[0] + o["x"], og.b[1] + o["y"], og.b[2] + o["x"], og.b[3] + o["y"])
            if _hit(mg, m["x"] - o["x"], m["y"] - o["y"], og.path, og.b):
                # touching (clearance 0) is worse than merely close
                hard = _hit(self.geo(m["name"], 0), m["x"] - o["x"], m["y"] - o["y"], og.path, og.b)
                issues.append((cat, m["name"], o["name"], 2 if hard else 1))
        ys = [(self.glyphs[g["name"]].bounds[1] + g["y"], self.glyphs[g["name"]].bounds[3] + g["y"]) for g in items]
        ext = (min(y[0] for y in ys), max(y[1] for y in ys)) if ys else (0, 0)
        return issues, ext

    def run(self, texts):
        res = []
        ymin = ymax = 0
        for t in texts:
            iss, ext = self.check_word(t)
            ymin, ymax = min(ymin, ext[0]), max(ymax, ext[1])
            if iss:
                res.append((t, iss))
        return res, (ymin, ymax)


def synthetic():
    L = [chr(cp) for _, cp in C.LETTERS]
    mk = {n: chr(cp) for n, cp, _ in C.MARKS}
    vow = [mk[n] for n in ("sheva", "hatafsegol", "hatafpatah", "hatafqamats", "hiriq", "tsere", "segol",
                           "patah", "qamats", "qubuts", "qamatsqatan")]
    below_t = [mk[n] for n, _, k in C.MARKS if k == "below" and mk[n] not in vow]
    above_t = [mk[n] for n, _, k in C.MARKS if k in ("above", "aboveL", "aboveR")]
    pre = [mk["yetiv"], mk["dehi"]]
    out = []
    for l in L:
        for v in vow:
            out.append(l + v)
            out.append(l + mk["dagesh"] + v)
            for t in below_t:
                out.append(l + v + t)
            for t in pre:
                out.append(l + v + t)
            out.append(l + v + mk["meteg"] + mk["merkha"])
        for t in above_t:
            out.append(l + t)
            out.append(l + mk["holam"] + t)
            out.append(l + mk["dagesh"] + mk["qamats"] + t)
        out.append(l + mk["holam"])
        out.append(l + mk["rafe"])
        out.append(l + mk["rafe"] + mk["revia"])
        out.append(l + mk["gereshmuqdam"] + mk["revia"])
    for d in (mk["shindot"], mk["sindot"]):
        s = "ש" + d
        out += [s, s + mk["dagesh"], s + mk["holam"], s + mk["dagesh"] + mk["holam"]]
        out += [s + v for v in vow] + [s + t for t in above_t] + [s + mk["holam"] + t for t in above_t]
    out += ["ו" + mk["holamhaser"], "ו" + mk["dagesh"], "ו" + mk["holam"] + mk["revia"]]
    return out


def contact_sheet(font_id, failures, path, limit=140):
    cells = "".join(
        f'<div class="c"><div class="w">{t}</div><div class="l">{", ".join(sorted(set(f"{c}:{a}/{b}" for c, a, b, s in iss)))}</div></div>'
        for t, iss in failures[:limit])
    ttf = os.path.join(ROOT, "dist", f"{font_id}.ttf")
    page = (f'<meta charset="utf8"><style>@font-face{{font-family:F;src:url("file://{ttf}")}}'
            'body{margin:16px;font:10px sans-serif}.g{display:flex;flex-wrap:wrap;gap:6px}'
            '.c{border:1px solid #eee;padding:6px 10px;text-align:center}'
            '.w{font-family:F;font-size:64px;line-height:2.1;direction:rtl}.l{color:#b00;max-width:220px}</style>'
            f'<h3>{font_id}: {len(failures)} failing strings (showing {min(limit, len(failures))})</h3><div class="g">{cells}</div>')
    hp = path[:-4] + ".html"
    open(hp, "w", encoding="utf8").write(page)
    from .proof import shot
    shot(hp, path, width=1500, dpr=1)


def main(argv):
    font_id = argv[0]
    ck = Checker(font_id)
    if "--word" in argv:
        t = argv[argv.index("--word") + 1]
        glyphs, total = ck.shape(t)
        for g in glyphs:
            print(f'{g["name"]:16} cluster {g["cluster"]:3} x {g["x"]:6} y {g["y"]:5} adv {g["adv"]}')
        print(ck.check_word(t)[0])
        return
    chapters = corpus.load()
    sets = {"clusters": list(corpus.unique_clusters(chapters)), "synthetic": synthetic()}
    if "--quick" not in argv:
        sets["words"] = list(corpus.words(chapters))
    report = {"font": font_id, "sets": {}}
    allfail = []
    for name, texts in sets.items():
        fails, ext = ck.run(texts)
        cats = collections.Counter()
        pairs = collections.Counter()
        hard = 0
        for t, iss in fails:
            for c, a, b, s in set(iss):
                cats[c] += 1
                pairs[f"{c}:{a}/{b}"] += 1
                hard += s == 2
        report["sets"][name] = dict(tested=len(texts), failing=len(fails), touching=hard, by_category=dict(cats),
                                    top_pairs=pairs.most_common(40), y_extent=ext,
                                    examples=[t for t, _ in fails[:60]])
        print(f"[{font_id}] {name}: {len(texts)} tested, {len(fails)} failing ({hard} touching) "
              f"{dict(cats)}  y-extent {ext[0]:.0f}..{ext[1]:.0f}")
        for p, n in pairs.most_common(12):
            print(f"      {n:5}  {p}")
        allfail += [(t, i) for t, i in fails]
    d = os.path.join(ROOT, "proofs", font_id)
    os.makedirs(d, exist_ok=True)
    json.dump(report, open(os.path.join(d, "check.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    if allfail:
        allfail.sort(key=lambda f: -max(s for _, _, _, s in f[1]))
        contact_sheet(font_id, allfail, os.path.join(d, "check.png"))
        print("contact sheet:", os.path.join(d, "check.png"))
    print(f"line metrics: ascender {ck.info['ascender']} descender {ck.info['descender']}")


if __name__ == "__main__":
    main(sys.argv[1:])

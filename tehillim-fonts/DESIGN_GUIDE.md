# Tehillim font project – design guide (read fully before drawing)

Goal: three original Hebrew typefaces for **reading Tehillim / tefillah on a phone screen**, fully
pointed (nikud) and cantillated (taamim). The single design priority is effortless, comfortable,
long-session reading at 16–24 px. Everything else is secondary.

All work happens in `/home/user/GNews/tehillim-fonts`. Run every command from that directory.

## Files

| path | what |
|---|---|
| `engine/draw.py` | drawing toolkit (`Pen`, `stroke`, `fill`, `rpoly`, `smooth`, `Shape`, `Glyph`, `spaced`, `dot`, `rect`, `ellipse`, `taper`, `union`) – read its docstrings |
| `engine/charset.py` | glyph names + codepoints |
| `engine/marks.py` | shared parametric nikud/taamim library, styled per font by `MARK_STYLE` |
| `engine/features.py` | generates all OpenType mark positioning from anchors (you do not write GPOS) |
| `fonts/_template/design.py` | **API example only** – crude shapes, do not copy them |
| `fonts/<id>/design.py` | one design = one file. This is the only file a font designer edits |
| `proofs/<id>/*.png` | rendered proofs (look at them with the Read tool) |

## A design module

```python
from engine.draw import *
INFO = dict(family="Name", kav=560, ascender=1000, descender=-350, space=240,
            below_y=-75, mark_gap=45)          # see engine/design.py INFO_DEFAULTS
MARK_STYLE = dict(dot=36, bar=46)              # styles the shared marks (see engine/marks.py docstring)
def build():            # -> {glyph_name: Glyph}
    g = {}
    g["bet"] = spaced(stroke(...) | stroke(...), lsb=50, rsb=55, anchors={"dagesh": (210, 280)})
    return g
```

Units: 1000 per em, y up, baseline y=0. `kav` = height of ordinary letters (≈ 540–600).
Lamed rises to about kav+230…270. Final letters (ך ן ף ץ) and ק descend to about −200…−240.

Required glyphs: the 27 letters (`alef bet gimel dalet he vav zayin het tet yod finalkaf kaf lamed
finalmem mem finalnun nun samekh ayin finalpe pe finaltsadi tsadi qof resh shin tav`) and Hebrew
punctuation `maqaf paseq sofpasuq nunhafukha geresh gershayim`. Later stage: general punctuation and
digits (names in `charset.PUNCT`, `charset.DIGITS`). Marks come from the shared library; a design may
override any mark by returning a glyph with that name.

### Drawing

* `Pen(wx, wy, angle)` – elliptical nib: `wx` = thickness of **vertical** strokes, `wy` = thickness of
  **horizontal** strokes. Traditional Hebrew has heavier horizontals than verticals.
* `stroke(skeleton, pen, cap='round'|'butt'|'square', join=...)` – skeleton is the centre line:
  an SVG path string, or a point list `[(x,y), (x,y,radius), ...]` (rounded-corner polyline).
  With `cap='round'` a stroke extends half a pen beyond its end points – account for that.
* `fill(path)` for hand-drawn outlines (serifs, wedges, tapered terminals), `taper()` for wedges.
* Combine shapes with `|`, cut with `-`. `spaced(shape, lsb, rsb, anchors)` sets side-bearings.
* Build your own small helpers and shared constants (stem weights, radii, terminal shapes) so the
  alphabet is systematically consistent – that consistency is most of what makes type look professional.

### Anchors (where marks attach) – per letter, in the coordinates you drew the shape in

The engine computes sensible defaults; override where the default is wrong:

| anchor | meaning | default |
|---|---|---|
| `below` | top-centre of nikud/taamim below | centre of the letter, y=`below_y` |
| `above` | bottom-centre of taamim above | centre, y=kav+70 |
| `dagesh` | centre of the dagesh dot | bbox centre – **always set this yourself** |
| `holam` | bottom-centre of the holam dot | top-left of the letter (vav: above the stem) |
| `holamhaser` | U+05BA | = holam (vav: top-left) |
| `shindot` / `sindot` | on shin only | top-right / top-left |
| `rafe`, `belowR`, `aboveL`, `aboveR` | rafe bar; pre/post-positive accents | centre / corners |

Conventions worth knowing: vowels under ד ר are usually centred under the letter but must not look
detached from the stem; under ו ז י ן they centre on the stem; ך takes sheva/qamats **inside**, raised
(anchor around y = kav×0.30…0.40, between the roof and the descender, left of the stem); under ק they
sit left of / clear of the leg; taamim above ל sit over the roof to the right of the ascender; the
dagesh must sit in open counter space and never touch the letter (ו ז י נ ג: to the left of the stem).
The engine nudges marks that would touch a letter, but good anchors give better results than nudges.

## Proof commands (use them constantly – draw, render, LOOK, fix)

```
python3 -m engine.proof <id> glyphs [names...]   # big outlines with guides + anchors (fast, no font build)
python3 -m engine.proof <id> letters            # alphabet, confusable groups, words at 32/22/18/15/12 px, dark mode
python3 -m engine.proof <id> nikud              # every letter × every vowel, dagesh, special cases
python3 -m engine.proof <id> taamim             # every cantillation mark, multi-mark words
python3 -m engine.proof <id> text 1 23 --size 22 # Tehillim on a phone: light/dark, with/without taamim
```
Each prints the PNG path (`proofs/<id>/<sheet>.png`). Read the PNG to see it. Add `--out path.png`
to save a copy elsewhere. The sheets are large; that is intentional – look closely.

**Milestones:** whenever the design reaches a visibly new state (first complete alphabet, after a
major revision, final), save a copy:
`python3 -m engine.proof <id> letters --out proofs/<id>/history/NN-short-label.png` (NN = 01, 02, …)
and likewise `text` when relevant. These are shown to the client as progress screenshots.

## What makes Hebrew easy to read on a screen (the craft brief)

1. **Unmistakable letters.** The classic confusions must be impossible, even at 12 px, even blurred:
   ב/כ (bet has a square bottom-right corner with a heel projecting right; kaf is fully round),
   ד/ר (dalet's roof overhangs the stem to the right with a crisp corner; resh is one smooth curve),
   ה/ח/ת (he's left leg is clearly detached with a real gap; het is closed; tav has a foot),
   ו/ז/ן/י (vav: plain stem with a head; zayin: head crossing the stem on both sides; final nun: descends;
   yod: short, hangs from the top), ס/ם (samekh round-bottomed, final mem square), ג/נ (gimel has a
   foot kicking left-down; nun has a flat base), ע/צ, ט/מ, ך/ף/ץ/ן, כ/פ.
2. **Open counters, generous apertures.** Counters must stay open at small sizes; never let joins clog.
3. **Even colour.** Squint at the 15–22 px paragraphs: no dark blobs (ש מ ט ס א צ often get too dark),
   no thin weak letters (ו י ן ז). Narrow letters need enough weight and side-bearing.
4. **Sturdy but not heavy.** Thin strokes must survive at 16 px on a phone (never under ~50 units).
5. **Rhythm and spacing.** Slightly generous letter-spacing; words must still hold together.
   Round/open sides need less side-bearing than flat stems. Check words, not just single letters.
6. **Proportions.** Most letters are roughly square; real width variety (narrow ו ז י ן ג נ, medium
   ד ר ה ח ת כ ב פ ק ך ף, wide ש מ ם ס ט צ א ע ל) gives words distinctive shapes.
7. **Room for nikud.** Flat, calm baselines and clear space below letters; descenders must leave
   space for vowels; counters must fit a dagesh.
8. **Authenticity.** Orthodox readers have read square Hebrew their whole lives. Structures must be
   the traditional ones (study how each letter is built in classic siddur/Tanakh typography); style is
   yours, structure is not. Do not imitate any specific existing font – these are original designs.

Common pitfalls: alef's diagonal too steep/thin or arms too small; lamed's ascender wrong side (it rises
from the LEFT end of the roof); shin's middle arm clogging; mem's opening at bottom-left closing up;
tet's inward curl clogging; pe's inner tongue touching; tsadi/ayin too dark at the join; final letters
too short or too long; yod too big (it should be ~45–55 % of kav, hanging from the top).

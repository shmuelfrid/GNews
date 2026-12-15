"""PLACEHOLDER mark library (to be replaced by the full parametric nikud/taamim library)."""
from .draw import *

def make_marks(style, info):
    d = style.get("dot", 34); t = style.get("bar", 44); g = {}
    D = lambda x, y: dot(x, y, d)
    bar = lambda w, y: rect(-w/2, y - t, w/2, y, r=t*0.3)
    g["sheva"] = Glyph(D(0, -d) | D(0, -d*3 - 30))
    g["hiriq"] = Glyph(D(0, -d))
    g["tsere"] = Glyph(D(-d-20, -d) | D(d+20, -d))
    g["segol"] = Glyph(D(-d-20, -d) | D(d+20, -d) | D(0, -3*d-25))
    g["patah"] = Glyph(bar(200, 0))
    g["qamats"] = Glyph(bar(200, 0) | rect(-t/2, -t-90, t/2, 0, r=10))
    g["qubuts"] = Glyph(D(70, -d) | D(0, -d-55) | D(-70, -d-110))
    g["meteg"] = Glyph(rect(-16, -150, 16, 0, r=10))
    g["holam"] = Glyph(D(0, d)); g["holamhaser"] = Glyph(D(0, d))
    g["dagesh"] = Glyph(D(0, 0)); g["shindot"] = Glyph(D(0, d)); g["sindot"] = Glyph(D(0, d))
    g["rafe"] = Glyph(rect(-90, 0, 90, 26, r=8))
    g["etnahta"] = Glyph(stroke("M -80 -150 L 0 -20 L 80 -150", 30))
    g["merkha"] = Glyph(stroke("M 40 -10 Q 20 -110 -50 -150", 30))
    g["revia"] = Glyph(dot(0, 45, 45, "diamond"))
    g["pashta"] = Glyph(stroke("M -50 130 Q 20 110 40 15", 30))
    g["dehi"] = Glyph(stroke("M -40 -10 Q -20 -110 50 -150", 30))
    g["gereshmuqdam"] = Glyph(stroke("M 40 130 L -30 15", 30))
    return g

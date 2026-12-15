"""TEMPLATE / API example only - crude monoline skeleton letters. Do NOT copy these shapes."""
from engine.draw import *

INFO = dict(family="Template", kav=560, ascender=1020, descender=-500, space=240,
            below_y=-75, mark_gap=45)
MARK_STYLE = dict(dot=36, bar=46)

K = 560            # kav height
P = Pen(72, 84)    # wx (vertical strokes), wy (horizontal strokes)
T = K - P.wy / 2   # centre-line of the roof
B = P.wy / 2       # centre-line of the base bar
SB = 55            # default side-bearing


def L(skeletons, lsb=SB, rsb=SB, anchors=None, pen=P, cap="round"):
    s = union(*[stroke(sk, pen, cap=cap) for sk in skeletons])
    return spaced(s, lsb, rsb, anchors)


def build():
    g = {}
    g["alef"] = L(["M 60 %d L 400 20" % K, "M 400 %d Q 400 400 300 330" % K, "M 60 0 Q 60 180 170 240"])
    g["bet"] = L([[(40, T), (350, T, 70), (350, B)], [(0, B), (420, B)]])
    g["gimel"] = L([[(60, T), (220, T, 50), (220, 0)], [(200, 150), (40, B)]])
    g["dalet"] = L([[(0, T), (400, T)], [(320, T), (320, 0)]], anchors={"below": (320, -75)})
    g["he"] = L([[(0, T), (380, T, 70), (380, 0)], [(40, 0), (40, 330)]])
    g["vav"] = L([[(0, T), (90, T, 40), (90, 0)]], anchors={"dagesh": (-40, 300)})
    g["zayin"] = L([[(0, T), (200, T)], [(110, T), (110, 0)]])
    g["het"] = L([[(40, 0), (40, T, 30), (380, T, 70), (380, 0)]])
    g["tet"] = L([[(120, T), (40, T, 40), (40, B, 80), (400, B, 80), (400, T, 60), (250, T, 40), (250, 400)]])
    g["yod"] = L([[(0, T), (90, T, 40), (90, 300)]])
    g["finalkaf"] = L([[(0, T), (330, T, 70), (330, -230)]], anchors={"below": (140, 200), "dagesh": (150, 330)})
    g["kaf"] = L([[(0, T), (350, T, 110), (350, B, 110), (0, B)]])
    g["lamed"] = L([[(40, 820), (40, T), (330, T, 50), (330, 300, 120), (120, 0)]], anchors={"above": (230, 640)})
    g["finalmem"] = L([rpoly([(40, B), (40, T, 40), (400, T, 70), (400, B, 30)], closed=True)])
    g["mem"] = L([[(40, 0), (40, 420, 40), (130, T, 30), (400, T, 80), (400, B, 40), (200, B)], [(40, 420), (40, T)]])
    g["finalnun"] = L([[(0, T), (90, T, 40), (90, -230)]])
    g["nun"] = L([[(60, T), (210, T, 50), (210, B, 30), (0, B)]])
    g["samekh"] = L([rpoly([(40, 300), (40, T, 60), (400, T, 90), (400, 200, 200), (220, B, 160), (40, 200, 100)], closed=True)])
    g["ayin"] = L([[(360, T), (360, 200, 150), (40, B)], [(120, T), (120, 300, 100), (250, 110)]])
    g["finalpe"] = L([[(190, 300), (60, 300, 40), (60, T, 60), (370, T, 70), (370, -230)]])
    g["pe"] = L([[(190, 290), (60, 290, 40), (60, T, 60), (370, T, 90), (370, B, 90), (20, B)]])
    g["finaltsadi"] = L([[(40, T), (40, 420, 60), (200, 300, 30), (200, -230)], [(330, T), (330, 430, 80), (200, 320)]])
    g["tsadi"] = L([[(40, T), (350, 60, 30), (350, B, 20), (0, B)], [(340, T), (340, 440, 60), (220, 350)]])
    g["qof"] = L([[(0, T), (380, T, 90), (380, 250, 120), (190, 130)], [(60, 330), (60, -230)]], anchors={"below": (240, -75)})
    g["resh"] = L([[(0, T), (330, T, 90), (330, 0)]])
    g["shin"] = L([[(40, T), (40, B, 110), (460, B, 150), (460, T)], [(250, T), (250, 300, 80), (120, 110)]])
    g["tav"] = L([[(60, T), (390, T, 70), (390, 0)], [(130, T), (130, B, 40), (20, B)]])
    g["maqaf"] = L([[(0, 480), (190, 480)]], lsb=30, rsb=30)
    g["sofpasuq"] = spaced(dot(0, 90, 48, "diamond") | dot(0, 400, 48, "diamond"), 70, 60)
    g["paseq"] = L([[(0, -60), (0, 640)]], pen=Pen(40), lsb=90, rsb=90)
    g["period"] = spaced(dot(0, 50, 50), 60, 60)
    return g

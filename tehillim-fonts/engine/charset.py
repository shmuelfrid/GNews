"""Glyph inventory: names, codepoints and mark behaviour."""

# ---- letters (bases) ---------------------------------------------------------
LETTERS = [
    ("alef", 0x05D0), ("bet", 0x05D1), ("gimel", 0x05D2), ("dalet", 0x05D3), ("he", 0x05D4),
    ("vav", 0x05D5), ("zayin", 0x05D6), ("het", 0x05D7), ("tet", 0x05D8), ("yod", 0x05D9),
    ("finalkaf", 0x05DA), ("kaf", 0x05DB), ("lamed", 0x05DC), ("finalmem", 0x05DD), ("mem", 0x05DE),
    ("finalnun", 0x05DF), ("nun", 0x05E0), ("samekh", 0x05E1), ("ayin", 0x05E2), ("finalpe", 0x05E3),
    ("pe", 0x05E4), ("finaltsadi", 0x05E5), ("tsadi", 0x05E6), ("qof", 0x05E7), ("resh", 0x05E8),
    ("shin", 0x05E9), ("tav", 0x05EA),
]
LETTER_NAMES = [n for n, _ in LETTERS]

# ---- marks -------------------------------------------------------------------
# kind:
#   below   - centred below the letter; several below marks sit side by side (right-to-left)
#   belowR  - prepositive below (sits under the right edge of the letter)
#   above   - centred above the letter; several above marks sit side by side
#   aboveL  - postpositive above (top-left corner of the letter)
#   aboveR  - prepositive above (top-right corner of the letter)
#   dagesh  - inside the letter
#   holam   - top-left dot (on vav: above the stem = holam male)
#   holamhaser - U+05BA, top-left dot even on vav
#   shindot / sindot - top-right / top-left of shin
#   rafe    - bar directly above the letter (below the taamim zone)
MARKS = [
    # nikud
    ("sheva", 0x05B0, "below"), ("hatafsegol", 0x05B1, "below"), ("hatafpatah", 0x05B2, "below"),
    ("hatafqamats", 0x05B3, "below"), ("hiriq", 0x05B4, "below"), ("tsere", 0x05B5, "below"),
    ("segol", 0x05B6, "below"), ("patah", 0x05B7, "below"), ("qamats", 0x05B8, "below"),
    ("holam", 0x05B9, "holam"), ("holamhaser", 0x05BA, "holamhaser"), ("qubuts", 0x05BB, "below"),
    ("dagesh", 0x05BC, "dagesh"), ("meteg", 0x05BD, "below"), ("rafe", 0x05BF, "rafe"),
    ("shindot", 0x05C1, "shindot"), ("sindot", 0x05C2, "sindot"),
    ("upperdot", 0x05C4, "above"), ("lowerdot", 0x05C5, "below"), ("qamatsqatan", 0x05C7, "below"),
    # taamim (cantillation)
    ("etnahta", 0x0591, "below"), ("segolta", 0x0592, "aboveL"), ("shalshelet", 0x0593, "above"),
    ("zaqefqatan", 0x0594, "above"), ("zaqefgadol", 0x0595, "above"), ("tipha", 0x0596, "below"),
    ("revia", 0x0597, "above"), ("zarqa", 0x0598, "above"), ("pashta", 0x0599, "aboveL"),
    ("yetiv", 0x059A, "belowR"), ("tevir", 0x059B, "below"), ("gereshaccent", 0x059C, "above"),
    ("gereshmuqdam", 0x059D, "above"), ("gershayimaccent", 0x059E, "above"),
    ("qarneypara", 0x059F, "above"), ("telishagedola", 0x05A0, "aboveR"), ("pazer", 0x05A1, "above"),
    ("atnahhafukh", 0x05A2, "below"), ("munah", 0x05A3, "below"), ("mahpakh", 0x05A4, "below"),
    ("merkha", 0x05A5, "below"), ("merkhakefula", 0x05A6, "below"), ("darga", 0x05A7, "below"),
    ("qadma", 0x05A8, "above"), ("telishaqetana", 0x05A9, "aboveL"), ("yerahbenyomo", 0x05AA, "below"),
    ("ole", 0x05AB, "above"), ("iluy", 0x05AC, "above"), ("dehi", 0x05AD, "belowR"),
    ("zinor", 0x05AE, "aboveL"), ("masoracircle", 0x05AF, "above"),
]
MARK_NAMES = [n for n, _, _ in MARKS]
MARK_KIND = {n: k for n, _, k in MARKS}

# ---- Hebrew punctuation ------------------------------------------------------
HEB_PUNCT = [
    ("maqaf", 0x05BE), ("paseq", 0x05C0), ("sofpasuq", 0x05C3), ("nunhafukha", 0x05C6),
    ("geresh", 0x05F3), ("gershayim", 0x05F4),
]

# ---- general punctuation & digits -------------------------------------------
PUNCT = [
    ("period", 0x2E), ("comma", 0x2C), ("colon", 0x3A), ("semicolon", 0x3B), ("exclam", 0x21),
    ("question", 0x3F), ("parenleft", 0x28), ("parenright", 0x29), ("bracketleft", 0x5B),
    ("bracketright", 0x5D), ("braceleft", 0x7B), ("braceright", 0x7D), ("hyphen", 0x2D),
    ("endash", 0x2013), ("emdash", 0x2014), ("quotesingle", 0x27), ("quotedbl", 0x22),
    ("quoteleft", 0x2018), ("quoteright", 0x2019), ("quotedblleft", 0x201C), ("quotedblright", 0x201D),
    ("quotedblbase", 0x201E), ("slash", 0x2F), ("asterisk", 0x2A), ("ellipsis", 0x2026),
    ("bar", 0x7C), ("plus", 0x2B), ("equal", 0x3D), ("sheqel", 0x20AA),
]
DIGITS = [("zero", 0x30), ("one", 0x31), ("two", 0x32), ("three", 0x33), ("four", 0x34),
          ("five", 0x35), ("six", 0x36), ("seven", 0x37), ("eight", 0x38), ("nine", 0x39)]

# glyphs the engine synthesises itself
SPECIAL = [("space", 0x20), ("nbsp", 0xA0), ("thinspace", 0x2009), ("hairspace", 0x200A),
           ("zwnj", 0x200C), ("zwj", 0x200D), ("lrm", 0x200E), ("rlm", 0x200F), ("cgj", 0x034F),
           ("dottedcircle", 0x25CC)]

REQUIRED_DESIGN = LETTER_NAMES + [n for n, _ in HEB_PUNCT]
OPTIONAL_DESIGN = [n for n, _ in PUNCT] + [n for n, _ in DIGITS]

# Presentation forms (precomposed) -> (base, [marks])
PRESENTATION = {
    0xFB1D: ("yod", ["hiriq"]), 0xFB1F: ("yodyod_", ["patah"]),
    0xFB2A: ("shin", ["shindot"]), 0xFB2B: ("shin", ["sindot"]),
    0xFB2C: ("shin", ["dagesh", "shindot"]), 0xFB2D: ("shin", ["dagesh", "sindot"]),
    0xFB2E: ("alef", ["patah"]), 0xFB2F: ("alef", ["qamats"]), 0xFB30: ("alef", ["dagesh"]),
    0xFB31: ("bet", ["dagesh"]), 0xFB32: ("gimel", ["dagesh"]), 0xFB33: ("dalet", ["dagesh"]),
    0xFB34: ("he", ["dagesh"]), 0xFB35: ("vav", ["dagesh"]), 0xFB36: ("zayin", ["dagesh"]),
    0xFB38: ("tet", ["dagesh"]), 0xFB39: ("yod", ["dagesh"]), 0xFB3A: ("finalkaf", ["dagesh"]),
    0xFB3B: ("kaf", ["dagesh"]), 0xFB3C: ("lamed", ["dagesh"]), 0xFB3E: ("mem", ["dagesh"]),
    0xFB40: ("nun", ["dagesh"]), 0xFB41: ("samekh", ["dagesh"]), 0xFB43: ("finalpe", ["dagesh"]),
    0xFB44: ("pe", ["dagesh"]), 0xFB46: ("tsadi", ["dagesh"]), 0xFB47: ("qof", ["dagesh"]),
    0xFB48: ("resh", ["dagesh"]), 0xFB49: ("shin", ["dagesh"]), 0xFB4A: ("tav", ["dagesh"]),
    0xFB4B: ("vav", ["holam"]), 0xFB4C: ("bet", ["rafe"]), 0xFB4D: ("kaf", ["rafe"]),
    0xFB4E: ("pe", ["rafe"]),
}
# Yiddish digraphs built from letters: codepoint -> [letters, right-to-left visual order]
DIGRAPHS = {0x05F0: ["vav", "vav"], 0x05F1: ["vav", "yod"], 0x05F2: ["yod", "yod"]}

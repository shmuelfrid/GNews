"""Tehillim corpus (Miqra according to the Masorah, CC-BY-SA, via Sefaria) + cluster statistics."""
import json, os, re, unicodedata, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "corpus", "psalms_mam.json")
OUT = os.path.join(ROOT, "corpus", "tehillim.json")
TAAMIM = re.compile("[֑-֯]")


def clean(v):
    v = re.sub(r'<span class="mam-spi-[a-z]+">\{[^}]*\}</span>', "", v)
    v = re.sub(r'<span class="mam-kq-k">[^<]*</span>\s*', "", v)          # drop ketiv, keep qere
    v = re.sub(r'<span class="mam-kq-q">\[([^\]]*)\]</span>', r"\1", v)
    v = re.sub(r"<[^>]+>", "", v)
    v = v.replace("&thinsp;", " ").replace("&nbsp;", " ")
    v = v.replace("[", "").replace("]", "")
    return re.sub(r" +", " ", v).strip()


def load():
    if not os.path.exists(OUT):
        d = json.load(open(SRC, encoding="utf8"))
        chapters = [[clean(v) for v in ch] for ch in d["text"]]
        json.dump(chapters, open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=0)
    return json.load(open(OUT, encoding="utf8"))


def strip_taamim(s):
    """nikud-only text (keeps meteg U+05BD? no: removes taamim U+0591-05AF and meteg stays)."""
    return TAAMIM.sub("", s)


def is_mark(ch):
    return unicodedata.category(ch) in ("Mn", "Cf") or ch == "͏"


def clusters(text):
    """split into (base + marks) clusters; non-letters yielded alone"""
    out, cur = [], ""
    for ch in text:
        if is_mark(ch) and cur:
            cur += ch
        else:
            if cur:
                out.append(cur)
            cur = ch
    if cur:
        out.append(cur)
    return out


def words(chapters=None):
    chapters = chapters or load()
    c = collections.Counter()
    for ch in chapters:
        for v in ch:
            for wd in re.split(r"[  ]+", v):
                if wd:
                    c[wd] += 1
    return c


def unique_clusters(chapters=None):
    chapters = chapters or load()
    c = collections.Counter()
    for ch in chapters:
        for v in ch:
            for cl in clusters(v):
                if len(cl) > 1 or "א" <= cl <= "ת":
                    c[cl] += 1
    return c


if __name__ == "__main__":
    ch = load()
    uc = unique_clusters(ch)
    print(len(ch), "chapters;", sum(len(c) for c in ch), "verses;", len(words(ch)), "unique words;", len(uc), "unique clusters")
    marks = collections.Counter(m for cl in uc for m in cl[1:])
    print({("%04X" % ord(k)): v for k, v in sorted(marks.items())})
    print(ch[0][0]); print(ch[4][8]); print(ch[50][19])

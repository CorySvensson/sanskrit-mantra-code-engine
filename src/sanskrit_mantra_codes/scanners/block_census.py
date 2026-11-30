"""Block census: classify every verse / paragraph block of a text by kind.

Ported from an earlier scanner. Unchanged: aksaras (onset-tracking
variant), FUNC, BIJA_KNOWN, TERMS, ELEMENT_BIJA, tok_cover, clean_line, block_features,
classify. Changed for release:
  * the Monier-Williams headword set is a parameter (`set_lexicon`) instead of a DB read;
  * `iter_blocks` takes (line_number, text) pairs instead of opening a project file.
Without a lexicon, lexical coverage is 0 and the LEXICAL / OPAQUE split is meaningless; the
structural flags (constrained inventory, palindromic pāda, gomūtrikā pair) do not need it.
The project threshold was calibrated by a shuffle null at the null's 95th percentile (0.42).
"""
import collections
import re

from ..iast import as_lines

DEFAULT_THRESH = 0.42

VOW = ["ai", "au", "a", "ā", "i", "ī", "u", "ū", "ṛ", "ṝ", "ḷ", "ḹ", "e", "o"]
CONS = ["kh", "gh", "ch", "jh", "ṭh", "ḍh", "th", "dh", "ph", "bh",
        "k", "g", "ṅ", "c", "j", "ñ", "ṭ", "ḍ", "ṇ", "t", "d", "n", "p", "b", "m",
        "y", "r", "l", "v", "ś", "ṣ", "s", "h", "ḻ"]
CONS_SORTED = sorted(CONS, key=len, reverse=True)
VOW_SORTED = sorted(VOW, key=len, reverse=True)
IAST_CHARS = set("aāiīuūṛṝḷḹeokgṅcjñṭḍṇtdnpbmyrlvśṣshḻṃḥ'’")
NORM = str.maketrans({"ṁ": "ṃ", "ï": "i", "ü": "u", "ĕ": "e", "ŏ": "o", "ê": "e", "ô": "o", "’": "'", "‘": "'", "`": "'"})

def aksaras(s):
    """split an IAST string into akṣaras (C*)V(ṃ|ḥ)?; returns list of (onset, aks)"""
    s = re.sub(r"[^a-zāīūṛṝḷḹṅñṭḍṇśṣḻṃḥ]", "", s)
    toks, i, cur, onset = [], 0, "", ""
    n = len(s)
    while i < n:
        m = None
        for c in CONS_SORTED:
            if s.startswith(c, i):
                m = c; break
        if m:
            cur += m; onset += m; i += len(m); continue
        v = None
        for vv in VOW_SORTED:
            if s.startswith(vv, i):
                v = vv; break
        if v:
            cur += v; i += len(v)
            if i < n and s[i] in "ṃḥ":
                cur += s[i]; i += 1
            toks.append((onset, cur)); cur = ""; onset = ""
            continue
        i += 1
    if cur:
        toks.append((onset, cur))
    return toks

FUNC = set("ca tu na hi vā iti api atha tat sa te tam yat yaḥ saḥ tvam mama tava me tvā tāḥ tān tām imam idam evam eva atra tatra yatra"
           " kim kaḥ kā ke kau kva na no vai ha sma u ā ā'pi tu'pi ye yā yam yena tena yasya tasya asya ayam iyam etat etad tad yad"
           " om oṃ aham asmi asti syāt syāt bhavet kuryāt japet yajet ekaṃ dve trīṇi śrī devī deva guru".split())
BIJA_KNOWN = set("hrīṃ klīṃ śrīṃ aiṃ krīṃ strīṃ hūṃ huṃ glauṃ kṣaṃ sauḥ hsauḥ hskhphreṃ phreṃ dhūṃ dhuṃ bhūṃ hlīṃ ślīṃ blūṃ kroṃ jūṃ"
                 " gaṃ laṃ vaṃ raṃ yaṃ haṃ kṣmryūṃ hsraiṃ hskl krauṃ traiṃ hsauṃ hrauṃ klauṃ śrauṃ chrīṃ ṭhaṃ khphreṃ".split())
TERMS = {"namaḥ": "namaḥ", "namo": "namaḥ", "svāhā": "svāhā", "phaṭ": "phaṭ", "vaṣaṭ": "vaṣaṭ", "vauṣaṭ": "vauṣaṭ",
         "hūṃ": "hūṃ", "huṃ": "hūṃ", "vaṣaṭ": "vaṣaṭ", "namaḥ|": "namaḥ"}
ELEMENT_BIJA = {"laṃ", "vaṃ", "raṃ", "yaṃ", "haṃ"}

MW = set()  # headwords (>= 4 chars, normalised); set with set_lexicon()


def set_lexicon(headwords):
    """Install a headword lexicon (iterable of IAST strings) for lexical coverage."""
    global MW
    s = set()
    for h in headwords:
        if not h:
            continue
        h = re.sub(r"[^a-zāīūṛṝḷḹṅñṭḍṇśṣḻṃḥ]", "", h.lower().translate(NORM))
        if len(h) >= 4:
            s.add(h)
    MW = s
    return len(MW)

def tok_cover(tok):
    """chars of tok covered by MW headword prefixes (greedy, up to 3 segments)"""
    if len(tok) < 4:
        return len(tok) if tok in FUNC else 0
    cov, i, segs = 0, 0, 0
    while i < len(tok) and segs < 3:
        hit = 0
        for L in range(min(len(tok) - i, 16), 3, -1):
            if tok[i:i + L] in MW:
                hit = L; break
        if hit:
            cov += hit; i += hit; segs += 1
        else:
            if segs == 0:
                # try the FUNC/short-word tail (e.g. 'ca' glued): ignore, just fail
                return cov
            break
    return cov

# ---------- blocking ----------
GRETIL_REF = re.compile(r"(/+)[A-Za-z_]+[\d.,]+[a-z]*/+")
REF_PATTERNS = [
    (re.compile(r"\[[^\]]*\]"), " "),                            # [editorial]
    (re.compile(r"\(\s*p\.?\s*\d+\s*\)|p\.\s*\d+\s*\)"), " "),   # (p. 271) / p. 271)
    (re.compile(r"\{[^}]*\}"), " "),
    (re.compile(r"<[^>]*>"), " "),
]
VERSE_END = re.compile(r"\|\|\s*[\d.a-z*]*\s*\|\||\|\|\s*$")
SKIP_LINE = re.compile(r"^\s*(#|%|:[a-z]|<|-{4,}|={4,}|\*{3,})")

def clean_line(line):
    line = GRETIL_REF.sub(lambda m: " || " if m.group(1).startswith("//") else " | ", line)  # /ap_1.2cd/ -> danda
    line = re.sub(r"//", " || ", line)
    line = re.sub(r"(?<!\|)/(?!\|)", " | ", line)
    for pat, rep in REF_PATTERNS:
        line = pat.sub(rep, line)
    return line

def iter_blocks(lines):
    """yield (line_start, line_end, [raw_lines]); a block ends at a verse-end mark or blank line."""
    cur, start, ln = [], None, 0
    for ln, raw in as_lines(lines):
        line = raw.rstrip("\n")
        if SKIP_LINE.match(line):
            line = ""
        line = clean_line(line)
        if not line.strip():
            if cur:
                yield start, ln - 1, cur
                cur, start = [], None
            continue
        parts = re.split(r"(?<=\|\|)", line)
        for part in parts:
            if not part.strip():
                continue
            if start is None:
                start = ln
            cur.append(part)
            if VERSE_END.search(part):
                yield start, ln, cur
                cur, start = [], None
    if cur:
        yield start, ln, cur

# ---------- features ----------
def block_features(lines):
    raw = " ".join(lines)
    txt = clean_line(raw).lower().translate(NORM)
    # pādas: split on danda / half-verse bars / line breaks
    padas = [p for p in re.split(r"\s*\|+\s*|\s*/+\s*|\n", clean_line("\n".join(lines)).lower().translate(NORM)) if p.strip()]
    toks = [t for t in re.split(r"[\s,.;:!?\"()]+", txt) if t]
    digit_toks = sum(1 for t in toks if t.isdigit())
    letters = [c for t in toks if not t.isdigit() for c in t if c.isalpha()]
    if not letters:
        return None
    non_iast = sum(1 for c in letters if c not in IAST_CHARS)
    ctoks = [re.sub(r"[^a-zāīūṛṝḷḹṅñṭḍṇśṣḻṃḥ]", "", t) for t in toks if not t.isdigit()]
    ctoks = [t for t in ctoks if t]
    nchar = sum(len(t) for t in ctoks)
    if nchar == 0:
        return None
    cov = sum(tok_cover(t) for t in ctoks) / nchar
    aks_all = aksaras("".join(ctoks))
    n_aks = len(aks_all)
    cons_set = set()
    for onset, _ in aks_all:
        i = 0
        while i < len(onset):
            for c in CONS_SORTED:
                if onset.startswith(c, i):
                    cons_set.add(c); i += len(c); break
            else:
                i += 1
    om = sum(1 for t in ctoks if t in ("oṃ", "om", "auṃ"))
    term = collections.Counter()
    for t in ctoks:
        if t in TERMS:
            term[TERMS[t]] += 1
    bija_strict = 0; bija_elem = 0
    for t in ctoks:
        a = aksaras(t)
        if 1 <= len(a) <= 2 and t[-1] in "ṃḥ":
            if t in BIJA_KNOWN and t not in ELEMENT_BIJA:
                bija_strict += 1
            elif t in ELEMENT_BIJA:
                bija_elem += 1
            elif len(a[0][0]) >= 2 and t not in FUNC:
                bija_strict += 1
    # structural
    palin = 0; gomu = 0
    pk = [[a for _, a in aksaras(p)] for p in padas]
    pk = [p for p in pk if len(p) >= 6]
    for p in pk:
        cands = [p]
        h = len(p) // 2
        if h >= 6:
            cands += [p[:h], p[h:]]
        q = len(p) // 4
        if q >= 6:
            cands += [p[:q], p[q:2*q], p[2*q:3*q], p[3*q:]]
        for c in cands:
            if len(c) >= 6 and c == c[::-1]:
                palin += 1
    for p, q in zip(pk, pk[1:]):
        if len(p) == len(q) and len(p) >= 8:
            same_even = sum(1 for i in range(0, len(p), 2) if p[i] == q[i])
            same_odd = sum(1 for i in range(1, len(p), 2) if p[i] == q[i])
            ne, no = len(range(0, len(p), 2)), len(range(1, len(p), 2))
            if (same_even == ne and same_odd <= no // 2) or (same_odd == no and same_even <= ne // 2):
                gomu += 1
    starts_atha = 1 if ctoks and ctoks[0] in ("atha", "athātaḥ") else 0
    ends_iti = 1 if ctoks and (ctoks[-1] == "iti" or ctoks[-1].endswith("iti") and len(ctoks[-1]) <= 8) else 0
    return dict(cov=round(cov, 3), n_aks=n_aks, n_tok=len(ctoks), digits=digit_toks,
                non_iast=round(non_iast / max(1, len(letters)), 3), ndist_cons=len(cons_set),
                om=om, term=dict(term), n_term=sum(term.values()), bija=bija_strict, bija_elem=bija_elem,
                palin=palin, gomu=gomu, atha=starts_atha, iti=ends_iti)

def classify(f, thresh):
    if f["non_iast"] > 0.06:
        return "GARBAGE"
    if f["digits"] >= 5 and f["digits"] >= 0.4 * (f["n_tok"] + f["digits"]):
        return "NUMERIC"
    if (f["ndist_cons"] <= 3 and f["n_aks"] >= 24) or f["palin"] >= 1 or f["gomu"] >= 1:
        return "CONSTRAINED"
    if f["n_term"] >= 4:
        return "NYASA_TABLE"
    om, bija, nt = f["om"], f["bija"] + (f["bija_elem"] if f["bija_elem"] >= 3 else 0), f["n_term"]
    if (om and (bija or nt)) or bija >= 2 or nt >= 2 or (bija and nt):
        return "MANTRA"                      # unambiguous mantra register, whatever the lexicality
    if (om or bija or nt) and f["cov"] < thresh + 0.15:
        return "MANTRA"
    if f["cov"] >= thresh:
        return "LEXICAL"
    if f["n_aks"] < 12:
        return "SHORT"
    return "OPAQUE"


def census(text, thresh=DEFAULT_THRESH):
    """Classify every block. Returns (class counts, records of non-LEXICAL, non-SHORT blocks)."""
    counts = collections.Counter()
    records = []
    for ls, le, blines in iter_blocks(text):
        f = block_features(blines)
        if f is None or f["n_aks"] < 4:
            continue
        cls = classify(f, thresh)
        counts[cls] += 1
        if cls not in ("LEXICAL", "SHORT"):
            snippet = re.sub(r"\s+", " ", " ".join(blines))[:220]
            records.append(dict(l0=ls, l1=le, cls=cls, snippet=snippet,
                                **{k: v for k, v in f.items() if k != "term"}))
    return dict(counts), records

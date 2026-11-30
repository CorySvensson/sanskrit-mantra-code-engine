"""Acrostic / first-letter extraction (registry key: acrostic_extraction).

Definition (registry): the ordered FIRST letters of successive units spell a bīja or mantra;
the registry cites the Vīrāgama (vv. 95-97) as the instruction. No public-domain e-text of
that passage is bundled here.

Ported from an earlier scanner: AKSARA_RE, TARGETS, MARKER, first_aksara,
seg_cover, target_hits, the unit splitter (fallback chain || or //, then danda, then lines)
and the verse-order shuffle null with z-scores. Changed for release: input is text, not a
DB-listed file; the MW lexicon is an optional parameter; the seed and replicate count are
parameters. Project rule kept: a text is acrostic-positive only if z >= 4 on either statistic
AND a human reading confirms it.
"""
import random
import re
import statistics

from ..iast import as_lines

KEY = "acrostic_extraction"
NAME = "Acrostic / first-letter (ādyakṣara) extraction"
HAS_SCANNER = True
N_SHUFFLE = 30
MAX_UNITS = 3000

CONS = ['kṣ','kh','gh','ch','jh','ṭh','ḍh','th','dh','ph','bh','ṅ','ñ','ṭ','ḍ','ṇ','ś','ṣ',
        'k','g','c','j','t','d','n','p','b','m','y','r','l','v','s','h','ḻ']
VOW = ['ai','au','ā','ī','ū','ṝ','ḹ','ṛ','ḷ','a','i','u','e','o']
AKSARA_RE = re.compile(
    r'^((?:' + '|'.join(CONS) + r')*)(' + '|'.join(VOW) + r')([ṃḥ]?)')

TARGETS = ["namaḥśivāya","namośivāya","saccidānanda","hrīṃśrīṃklīṃ","śrīṃhrīṃklīṃ",
           "klīṃhrīṃśrīṃ","aiṃhrīṃśrīṃ","aiṃklīṃsauḥ","haṃsaḥ","soham","sohaṃ",
           "svāhā","namaḥ","hrīṃ","śrīṃ","klīṃ","krīṃ","sauḥ","glauṃ","hsauḥ"]
TARGETS = [t for t in TARGETS if len(t) >= 4]

MARKER = re.compile(r'[A-Z0-9_()\[\]<>#*=@%{}]')

def first_aksara(seg):
    for tok in seg.split():
        if MARKER.search(tok):        # reference/marker token (SvaT_1.9, (AVŚ_1,1.2a), p., headers)
            continue
        tok = tok.strip('.,;:!?"\'`-\u2013\u2014|\u0964\u0965')
        if not tok:
            continue
        m = AKSARA_RE.match(tok)
        if m:
            return (m.group(1) or '') + m.group(2) + (m.group(3) or '')
        return None                   # first clean token isn't IAST -> no initial for this unit
    return None

def seg_cover(stream, words, maxw):
    s = ''.join(stream); n = len(s)
    if n == 0:
        return 0.0
    covered = i = 0
    while i < n:
        for L in range(min(maxw, n-i), 2, -1):
            if s[i:i+L] in words:
                covered += L; i += L; break
        else:
            i += 1
    return covered / n

def target_hits(stream):
    s = ''.join(stream)
    return sum(s.count(t) for t in TARGETS)

def units_of_text(txt):
    """Verse-initial akṣaras of an IAST text (fallback chain as in the project scanner)."""
    if not isinstance(txt, str):
        txt = "\n".join(t for _, t in as_lines(txt))
    for pat in (r'\|\||//', r'[|।॥]', None):
        segs = ([s for s in re.split(pat, txt) if len(s.strip()) >= 10] if pat
                else [s for s in txt.splitlines() if len(s.strip()) >= 10])
        if len(segs) >= 30:
            break
    inits = [a for a in (first_aksara(s) for s in segs) if a]
    if len(inits) > MAX_UNITS:
        step = len(inits) / MAX_UNITS
        inits = [inits[int(i * step)] for i in range(MAX_UNITS)]
    return inits


def encode(target_aksaras, filler_units):
    """Prefix each filler unit with the next target akṣara (one unit per akṣara), joined by ||.
    Toolkit addition for controls; real acrostics are composed, not padded."""
    return " || ".join(a + u for a, u in zip(target_aksaras, filler_units)) + " ||"


def decode(text):
    """The stitched string of verse-initial akṣaras."""
    return "".join(units_of_text(text))


def scan(text, lexicon=None, n_shuffle=N_SHUFFLE, seed=243, min_units=30):
    """Text-level acrostic test. Returns [] if fewer than `min_units` units, else one result dict
    (z-scores for target hits and, with a lexicon, MW-segment coverage). `positive` is True when
    z >= 4 on either statistic."""
    inits = units_of_text(text)
    if len(inits) < min_units:
        return []
    rng = random.Random(seed)
    words = set(lexicon or ())
    maxw = min(max((len(w) for w in words), default=0), 20)
    real_seg = seg_cover(inits, words, maxw) if words else 0.0
    real_hit = target_hits(inits)
    segs_null, hits_null = [], []
    sh = inits[:]
    for _ in range(n_shuffle):
        rng.shuffle(sh)
        if words:
            segs_null.append(seg_cover(sh, words, maxw))
        hits_null.append(target_hits(sh))
    z_seg = 0.0
    if words:
        mu, sd = statistics.mean(segs_null), (statistics.pstdev(segs_null) or 1e-9)
        z_seg = (real_seg - mu) / sd
    hmu, hsd = statistics.mean(hits_null), (statistics.pstdev(hits_null) or 1e-9)
    z_hit = (real_hit - hmu) / hsd if (real_hit or hmu) else 0.0
    return [{"method": KEY, "n": len(inits), "hits": real_hit, "null_hits": round(hmu, 2),
             "z_hit": round(z_hit, 2), "seg": round(real_seg, 4), "z_seg": round(z_seg, 2),
             "positive": z_seg >= 4 or z_hit >= 4, "stream": "".join(inits)[:400]}]

"""Shared detectors for positional letter references (ordinal_position, positional_grid).

A positional reference names a letter by where it stands, not by a code-word:
  ORD_LETTER  an ordinal next to a letter noun ("the fifth letter")       -> ordinal_position
  ORD_VOWEL   an ordinal next to svara ("the sixth vowel")                 -> positional_grid
  ORD_VARGA   an ordinal next to a varga name ("the fifth of the ka-group") -> positional_grid
  ORD_NVARGA  an ordinal next to "N-th varga" ("tṛtīyaṃ dvitīyavargasya"); no decode, since texts
              count the vargas from a or from ka
  LETTER_REL  a letter name with pūrva / para / uttara ("the one before ta") -> positional_grid
Decoding follows the 50-letter mātṛkā (a .. aḥ, ka .. ha, kṣa). The vowel row is the first 16.
Ordinals covered: 1 to 16 (prathama .. ṣoḍaśa). For 11-16 the stem compounded straight onto a
letter noun is read as a cardinal ("dvādaśākṣara", of twelve syllables) and skipped; before svara it
is kept but flagged maybe_cardinal ("ekādaśasvara" is the 11th vowel e in Agni Purāṇa 316, but
"ṣoḍaśasvara" is usually "the 16 vowels"); suvarṇa / sauvarṇa (gold) are not letter nouns. `ādya` / `antya` alone are not used as
ordinals (too common); they are read only in the LETTER_REL form.
Character level throughout (see scanners/sites.py), so unspaced e-texts are covered.
"""
import re

from ..scanners import sites
from .atbash import ATBASH_ALPHABET

MATRKA = list(ATBASH_ALPHABET)            # 50 letters
VOWELS = MATRKA[:16]
VARGAS = {"k": MATRKA[16:21], "c": MATRKA[21:26], "ṭ": MATRKA[26:31], "t": MATRKA[31:36],
          "p": MATRKA[36:41], "y": MATRKA[41:45], "ś": MATRKA[45:50]}

ORD_STEMS = [("pañcadaś", 15), ("caturdaś", 14), ("trayodaś", 13), ("dvādaś", 12), ("ekādaś", 11),
             ("ṣoḍaś", 16), ("prathama", 1), ("dvitīy", 2), ("tṛtīy", 3), ("caturth", 4),
             ("pañcam", 5), ("ṣaṣṭh", 6), ("saptam", 7), ("aṣṭam", 8), ("navam", 9), ("daśam", 10)]
ORD_N = dict(ORD_STEMS)
ORD_RE = re.compile("(" + "|".join(s for s, _ in ORD_STEMS) + ")")
# letter nouns. varṇana / varṇita (description) are excluded; arṇa only in the sandhi form -ārṇa,
# since a bare "arṇa" inside a token also hits karṇa, parṇa, pūrṇa and arṇava (ocean).
LETTER_NOUN_RE = re.compile(r"((?<!su)(?<!sau)varṇ(?!an|it|ay|y)|akṣar|ārṇ[aā](?!v)|lipi)")
# 11-16 compounded straight onto a letter noun is a cardinal ("dvādaśākṣara" = of twelve syllables)
CARDINAL_COMPOUND = re.compile(r"([aā]?\s?a?(kṣar|varṇ|ārṇ|arṇ)|ānāṃ|ānām|ābhi|abhi|ai[rḥs])")
SVARA_COMPOUND = re.compile(r"[aā]?\s?svar")
SVARA_RE = re.compile(r"svar[aāe]")
# (?<!ī): "dvitīyavarga" / "tṛtīyavarga" (the 2nd / 3rd group) is not the ya-varga
VARGA_RE = re.compile(r"(k|c|ṭ|t|p|(?<!ī)y|ś)(?:a|ādi)\s?varg")
NVARGA_RE = re.compile("(" + "|".join(s for s, _ in ORD_STEMS[5:]) + r")[aā]?\s?varg")
_C = r"(?:kṣ|kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|[kgṅcjñṭḍṇtdnpbmyrlvśṣsh])"
# "X-kārādi" means "the letters from X on", so ādi / anta are not read; only pūrva / para / uttara
LREL_RE = re.compile(r"(" + _C + r"a|ai|au|[aāiīuūṛṝeo])kār(?:a|ā|asya|āt)\s?(pūrv|para[ḥṃs]?\b|uttar)")
W = 14                                     # characters between ordinal and its noun


def _neighbour(letter, rel):
    if letter not in MATRKA:
        return None
    i = MATRKA.index(letter)
    if rel.startswith("pūrv"):
        return MATRKA[i - 1] if i > 0 else None
    if rel.startswith("par") or rel.startswith("uttar"):
        return MATRKA[i + 1] if i + 1 < len(MATRKA) else None
    for row in VARGAS.values():
        if letter in row:
            return row[0] if rel.startswith("ād") else row[-1]
    return None


def detect(flat):
    """All positional sites in a Flat text. Returns list of dicts (no decoding claims beyond
    the arithmetic of position)."""
    ords = sites.find(flat, ORD_RE)
    nouns = [p for p, _ in sites.find(flat, LETTER_NOUN_RE, False)]
    svaras = [p for p, _ in sites.find(flat, SVARA_RE, False)]
    vargas = sites.find(flat, VARGA_RE, False)
    vpos = [p for p, _ in vargas]
    nv = sites.find(flat, NVARGA_RE, False)
    nvspan = sorted([(q, m.end()) for q, m in nv] + [(m.end(), q) for q, m in nv])
    nvar = [a for a, _ in nvspan]          # both ends of every "N-th varga" match
    out = []
    for p, m in ords:
        n = ORD_N[m.group(1)]
        if n >= 11 and CARDINAL_COMPOUND.match(flat.s, m.end()):
            continue
        k = sites.near(p, nvar, W)
        if k is not None and not (min(nvspan[k]) <= p < max(nvspan[k])):
            out.append({"kind": "ORD_NVARGA", "pos": p, "ordinal": n, "letter": None})
            continue
        j = sites.near(p, vpos, W)
        if j is not None:
            row = VARGAS[vargas[j][1].group(1)]
            out.append({"kind": "ORD_VARGA", "pos": p, "ordinal": n, "varga": vargas[j][1].group(1) + "a",
                        "letter": row[n - 1] if n <= len(row) else None})
            continue
        if sites.near(p, svaras, W) is not None:
            out.append({"kind": "ORD_VOWEL", "pos": p, "ordinal": n, "letter": VOWELS[n - 1],
                        "maybe_cardinal": n >= 11 and bool(SVARA_COMPOUND.match(flat.s, m.end()))})
            continue
        if sites.near(p, nouns, W) is not None:
            out.append({"kind": "ORD_LETTER", "pos": p, "ordinal": n, "letter": MATRKA[n - 1]})
    for p, m in sites.find(flat, LREL_RE):
        out.append({"kind": "LETTER_REL", "pos": p, "of": m.group(1), "rel": m.group(2),
                    "letter": _neighbour(m.group(1), m.group(2))})
    for h in out:
        h["line_start"] = h["line_end"] = flat.line(h["pos"])
        h["context"] = flat.snippet(h["pos"], pad=40)
    return sorted(out, key=lambda h: h["pos"])


def null_counts(flat, kinds, reps, rng):
    """Circular-shift null: ordinal positions shifted against the noun / varga / svara
    positions (LETTER_REL is a single compound and has no co-location null)."""
    n = len(flat)
    ords = [p for p, _ in sites.find(flat, ORD_RE)]
    anchors = []
    if "ORD_VARGA" in kinds:
        anchors += [p for p, _ in sites.find(flat, VARGA_RE, False)]
    if "ORD_VOWEL" in kinds:
        anchors += [p for p, _ in sites.find(flat, SVARA_RE, False)]
    if "ORD_LETTER" in kinds:
        anchors += [p for p, _ in sites.find(flat, LETTER_NOUN_RE, False)]
    return sites.shift_null(anchors, ords, W, n, reps, rng), sites.cooc_count(anchors, ords, W)

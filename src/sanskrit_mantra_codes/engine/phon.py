"""Engine L0: phonology (IAST).

Units:
  phoneme  : 'k', 'kh', 'a', 'ā', 'ṃ', 'ḥ' ...
  letter   : the mātṛkā unit as the tradition tables write it: consonants carry the
             inherent a ('ka', 'kṣa'), vowels bare ('ā'), 'ṃ', 'ḥ'; also aṃ / aḥ.
  akṣara   : syllable = consonant cluster + vowel (+ ṃ/ḥ).
"""
import re
import unicodedata

ISO = [("r\u0325\u0304", "ṝ"), ("r\u0304\u0325", "ṝ"), ("l\u0325\u0304", "ḹ"), ("l\u0304\u0325", "ḹ"),
       ("r\u0325", "ṛ"), ("l\u0325", "ḷ"), ("ē", "e"), ("ō", "o"), ("ṁ", "ṃ"),
       # DCS encoding corruption (half-width forms standing for the rare vowels): kﾱpta = kḷpta (6,063x),
       # ﾲ = ḹ (LiPur 1.17 vowel nyāsa), ￞ = ṝ (lemma prakṝ), ﾡ = ṛ (Hindi ड़ in glosses). ﾰ (Vedic refrain) left as is.
       ("ﾱ", "ḷ"), ("ﾲ", "ḹ"), ("￞", "ṝ"), ("ﾡ", "ṛ")]
def nfc(s):
    """NFC, then ISO 15919 spellings to IAST (r̥ was read as plain r, losing the vowel)."""
    t = unicodedata.normalize("NFD", s or "")
    for a, b in ISO: t = t.replace(unicodedata.normalize("NFD", a), unicodedata.normalize("NFD", b))
    return unicodedata.normalize("NFC", t)

VOWELS16 = ["a", "ā", "i", "ī", "u", "ū", "ṛ", "ṝ", "ḷ", "ḹ", "e", "ai", "o", "au", "aṃ", "aḥ"]
VARGAS = [["ka", "kha", "ga", "gha", "ṅa"], ["ca", "cha", "ja", "jha", "ña"], ["ṭa", "ṭha", "ḍa", "ḍha", "ṇa"],
          ["ta", "tha", "da", "dha", "na"], ["pa", "pha", "ba", "bha", "ma"]]
VARGA_NAMES = ["ka", "ca", "ṭa", "ta", "pa"]
ANTAHSTHA = ["ya", "ra", "la", "va"]
USMA = ["śa", "ṣa", "sa", "ha"]
MATRKA50 = VOWELS16 + [x for v in VARGAS for x in v] + ANTAHSTHA + USMA + ["kṣa"]
MATRKA51 = MATRKA50[:-1] + ["ḻa", "kṣa"]
assert len(MATRKA50) == 50 and len(MATRKA51) == 51
IDX = {l: i for i, l in enumerate(MATRKA50)}

# groups for positional descriptors (svara, 5 vargas, ya-group, śa-group incl. kṣa)
GROUPS = {"a": VOWELS16, "ka": VARGAS[0], "ca": VARGAS[1], "ṭa": VARGAS[2], "ta": VARGAS[3], "pa": VARGAS[4],
          "ya": ANTAHSTHA, "śa": USMA + ["kṣa"]}

CONS_PH = ["kṣ", "kh", "gh", "ch", "jh", "ṭh", "ḍh", "th", "dh", "ph", "bh",
           "k", "g", "ṅ", "c", "j", "ñ", "ṭ", "ḍ", "ṇ", "t", "d", "n", "p", "b", "m",
           "y", "r", "l", "ḻ", "v", "ś", "ṣ", "s", "h"]
# 'kṣ' kept as one phoneme only for letter-level work; for kaṭapayādi/Āryabhaṭa it is k+ṣ
VOW_PH = ["ai", "au", "ā", "ī", "ū", "ṝ", "ḹ", "ṛ", "ḷ", "a", "i", "u", "e", "o"]
MARKS = ["ṃ", "ḥ", "ṁ"]

def phonemes(s, ksa_unit=True):
    """IAST string -> phoneme list. Non-letters dropped. 'ṁ' folded to 'ṃ'."""
    s = nfc(s).lower().replace("ṁ", "ṃ")
    s = re.sub(r"[^a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣḻ]", "", s)
    cons = CONS_PH if ksa_unit else [c for c in CONS_PH if c != "kṣ"]
    out, i = [], 0
    while i < len(s):
        # 'ai'/'au' ambiguity: treat as diphthong (standard IAST)
        for lst in (cons, VOW_PH, MARKS):
            hit = next((t for t in lst if s.startswith(t, i)), None)
            if hit:
                out.append(hit); i += len(hit); break
        else:
            i += 1
    return out

def is_vowel(p): return p in VOW_PH
def is_cons(p): return p in CONS_PH

def letters(s):
    """IAST -> mātṛkā letters as the tables write them (consonant+'a', vowel bare, ṃ, ḥ)."""
    out = []
    for p in phonemes(s):
        if is_cons(p): out.append(p + "a")
        elif p in ("ṃ", "ḥ"): out.append(p)
        else: out.append(p)
    return out

def aksaras(s, ksa_unit=False):
    """IAST -> list of akṣaras (cluster + vowel [+ṃ/ḥ]); a trailing bare consonant
    cluster (virāma) attaches to the previous akṣara."""
    ph = phonemes(s, ksa_unit=ksa_unit); out = []; cur = ""
    for p in ph:
        if is_cons(p): cur += p
        elif is_vowel(p): out.append(cur + p); cur = ""
        else:
            if out: out[-1] += p
            else: cur += p
    if cur:
        if out: out[-1] += cur
        else: out.append(cur)
    return out

def aksara_parts(a):
    """akṣara -> (consonant phonemes, vowel, marks)"""
    ph = phonemes(a, ksa_unit=False)
    cons = [p for p in ph if is_cons(p)]
    vow = next((p for p in ph if is_vowel(p)), None)
    marks = [p for p in ph if p in ("ṃ", "ḥ")]
    return cons, vow, marks

def join_letters(ls):
    """letters -> IAST string (drop inherent a of a consonant followed by a vowel letter)."""
    out = ""
    for i, l in enumerate(ls):
        nxt = ls[i + 1] if i + 1 < len(ls) else None
        if l.endswith("a") and l[:-1] and is_cons(l[:-1]) and nxt in VOWELS16 + ["ṃ", "ḥ"] and nxt not in ("aṃ", "aḥ") and nxt not in ("ṃ", "ḥ"):
            out += l[:-1]
        else:
            out += l
    return out

def varga_of(letter):
    for n, v in zip(VARGA_NAMES, VARGAS):
        if letter in v: return n, v.index(letter)
    for n, g in GROUPS.items():
        if letter in g: return n, g.index(letter)
    return None, None

# kaṭapayādi (consonant -> digit)
KATA = {}
for row, d0 in ((VARGAS[0] + VARGAS[1], 1), (VARGAS[2] + VARGAS[3], 1), (VARGAS[4], 1), (ANTAHSTHA + USMA, 1)):
    for i, l in enumerate(row):
        KATA[l[:-1]] = (i + d0) % 10
# ḻ is 9 in Kerala usage (ḷa = 9 after ha); kṣ = 0 in some lists; we leave kṣ to its parts
KATA["ḻ"] = 9

# Āryabhaṭa (Gītikā 2): varga k..m = 1..25 ; y..h = 30..100 ; vowels mark powers of 100
ARYA_CONS = {}
for i, l in enumerate([x for v in VARGAS for x in v]):
    ARYA_CONS[l[:-1]] = i + 1
for i, l in enumerate(ANTAHSTHA + USMA):
    ARYA_CONS[l[:-1]] = 30 + 10 * i
ARYA_VOW = {"a": 0, "ā": 0, "i": 1, "ī": 1, "u": 2, "ū": 2, "ṛ": 3, "ṝ": 3, "ḷ": 4, "ḹ": 4,
            "e": 5, "ai": 6, "o": 7, "au": 8}

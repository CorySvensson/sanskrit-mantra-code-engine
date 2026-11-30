"""Sandhi (euphonic joining) of two words, as printed: vidyut 0.4.0's rule table plus the Aṣṭādhyāyī rules it
lacks (each cited by sūtra number). Words are SLP1 (use grammar.slp1 / grammar.iast to convert).

  join2(left, right, pragrhya=False) -> the printed form of 'left right' (a space where the words stay apart)
  norm(s)                            -> a comparison key for printed text (spaces ignored, 8.3.36 option folded)
"""
import csv, functools, os, re
from . import grammar as G

@functools.lru_cache(None)
def table():
    """vidyut 0.4.0 sandhi rules (first, second) -> result, with the corrections below."""
    t = {}
    G._v()   # raises data.MissingData with instructions when vidyut or its data is missing
    for r in csv.DictReader(open(os.path.join(G.data_dir(), "sandhi", "rules.csv"), encoding="utf-8")):
        t.setdefault((r["first"], r["second"]), r["result"])
    t.update(FIXES)
    return t
# corrections to vidyut's rules.csv, found where it disagreed with the Aṣṭādhyāyī rules cited on each line and with
# the printed DCS text (bench/p4_boundary.py)
FIXES = {("n", "h"): "n h",                      # table had "d D" (that is t + h, 8.4.62); n before h is unchanged
         ("n", "S"): "Y S",                      # second table row "c C" is wrong; 8.4.40 gives ñ ś (8.4.63 ñ ch optional)
         ("t", "Y"): "Y Y", ("n", "Y"): "Y Y",   # 8.4.40 stoḥ ścunā ścuḥ, then 8.4.45 nasal
         ("t", "R"): "R R", ("n", "R"): "R R",   # 8.4.41 ṣṭunā ṣṭuḥ, then 8.4.45 nasal
         ("o", "a"): "o '",                      # table has NO rows for final o: 6.1.109 eṅaḥ padāntād ati (sādho 'tra)
         **{("o", x): "a " + x for x in "AiIuUfFxXeEoO"}}   # 6.1.78 eco 'yavāyāvaḥ o -> av, 8.3.19 v dropped (as the table does for e)
PAUSA = {"c": "k", "j": "k", "S": "w", "z": "w", "h": "k",   # 8.2.30 coḥ kuḥ, 8.2.36 vraśca...: final consonant to its pausa form
         # (boundary test): a word-final voiced or aspirated stop goes to its voiceless unaspirated form
         # (8.2.39 jhalāṃ jaśo 'nte + 8.4.56 vāvasāne); the table then re-voices it where the next sound requires.
         "g": "k", "G": "k", "K": "k", "d": "t", "D": "t", "T": "t", "b": "p", "B": "p", "P": "p", "q": "w", "Q": "w", "W": "w"}
VOICE = {"k": "g", "w": "q", "t": "d", "p": "b"}   # 8.2.39: final stop voiced before a vowel or voiced sound (table gaps: k/p/w + vowel)
VOW = set("aAiIuUfFxXeEoO")
PRAGRHYA_WORDS = {"amI", "amU", "aho", "ho", "utAho", "Bo", "A", "i", "u", "a"}   # 1.1.12 adaso māt, 1.1.14-15 nipātas
def is_pragrhya(word, dual=False):
    """1.1.11 īdūded dvivacanaṃ pragṛhyam: a dual ending in ī, ū or e; 1.1.12-15 the listed words."""
    return (dual and word[-1:] in ("I", "U", "e")) or word in PRAGRHYA_WORDS
def join2(left, right, pragrhya=False):
    T = table()
    if (pragrhya or left in PRAGRHYA_WORDS) and right[:1] in VOW: return left + " " + right      # 6.1.125 plutapragṛhyā aci nityam: no sandhi
    if left == "an" and right[:1] in VOW: return "an" + right                                     # negative prefix an- (6.3.74): no 8.3.32 doubling
    if left in ("saH", "ezaH") and right[:1] not in VOW: return left[:-1] + " " + right       # 6.1.132 etattadoḥ sulopo...
    if left.endswith("H"):
        left = left[:-1] + "s"                                                                    # visarga is underlying s (8.2.66)
    elif left.endswith(("Yc", "Yj")):                                                          # 8.2.23 final cluster keeps its first; añc stems -> ṅ (prāṅ, udaṅ)
        left = left[:-2] + "N"
    elif left.endswith(("diS", "dfS", "spfS")):                                                # 8.2.62 kvinpratyayasya kuḥ: diś, dṛś, spṛś -> k
        left = left[:-1] + "k"
    elif left.endswith(("rAj", "vrAj", "BrAj", "sfj", "mfj", "Brasj", "vraSc")) and left != "asfj":   # (asṛj 'blood' is not in the list: asṛk)              # 8.2.36 vraścabhrasjasṛjamṛjayajarājabhrājacchaśāṃ ṣaḥ:
        left = left[:-2 if left.endswith("Sc") else -1] + "w"                                      # rāj, (pari)vrāj, bhrāj, sṛj, mṛj -> ṣ -> ṭ/ḍ
    elif left[-1:] in PAUSA and len(left) > 1 and left[-2] not in "kgN":
        left = left[:-1] + PAUSA[left[-1]]
    for k in (2, 1):
        if len(left) >= k and (left[-k:], right[:1]) in T:
            res = T[(left[-k:], right[:1])]
            if " " in res:
                a, b = res.split(" ", 1); return left[:-k] + a + " " + b + right[1:]
            return left[:-k] + res + right[1:]
    if left.endswith("s"): left = left[:-1] + "H"   # no rule fired: s back to visarga
    if len(left) > 1 and left[-1] in "NRn" and left[-2] in "aiufx" and right[:1] in VOW:
        left = left + left[-1]                       # 8.3.32 ṅamo hrasvād aci ṅamuṇ nityam (table covers only an/in)
    if left[-1:] in VOICE and len(left) > 1 and right[:1] and right[:1] in VOW:
        left = left[:-1] + VOICE[left[-1]]
    return left + " " + right
def norm(s):
    t = re.sub(r"[\s'’]", "", G.slp1(s.replace("ṁ", "ṃ")))
    return re.sub(r"[Hsz](?=[Szs])|S(?=S)", "H", t)   # 8.3.36 vā śari: visarga before a sibilant may stay or assimilate (both correct)

"""Engine layer 4: the rules of Sanskrit (Pāṇinian grammar, sandhi, prosody) as engine services.

Needs the optional dependency vidyut 0.4.0 (``pip install vidyut==0.4.0``) and its data
(``python tools/fetch_vidyut_data.py``; location from data.vidyut_dir(): SMC_VIDYUT_DATA or the user cache).
vidyut 0.4.0 data (MIT): Aṣṭādhyāyī sūtrapāṭha 3,983, dhātupāṭha 2,259, uṇādi 748, phiṭ 87,
liṅgānuśāsana 189, vārttikas 102, sandhi pairs 1,468, meters 144.

Services:
  slp1 / iast                 transliteration
  weights(text)               guru/laghu per akṣara (vidyut chandas)
  meter(verse)                named vṛtta (vidyut) or anuṣṭubh by the śloka rule (implemented here)
  sandhi_splits(word)         candidate (first, second) splits at every position (vidyut sandhi)
  pratyahara(code)            Śiva-sūtra letter set for a pratyāhāra ('ac', 'hal', 'yaṇ', 'jhaś' ...)
  SAMJNA                      Pāṇini's technical code names (vṛddhi, guṇa, ghu, ghi, ṭi, upadhā ...)
  VIBHAKTI_ROLE               Pāṇini's positional reading of case endings (1.1.49, 1.1.66, 1.1.67)
"""
import functools, os, re
from . import phon as P
from . import data as _data

def data_dir():
    """the vidyut data directory (chandas/, sandhi/, kosha/)."""
    return _data.vidyut_dir()

@functools.lru_cache(None)
def _v():
    if not _data.have_vidyut():
        raise _data.MissingData("vidyut 0.4.0 and its data are needed: `pip install vidyut==0.4.0` then "
                                "`python tools/fetch_vidyut_data.py` (or set SMC_VIDYUT_DATA)")
    import vidyut.lipi as lipi, vidyut.chandas as ch, vidyut.sandhi as sd
    D = data_dir()
    return lipi, ch.Chandas(os.path.join(D, "chandas", "meters.tsv")), sd.Splitter.from_csv(os.path.join(D, "sandhi", "rules.csv"))

def slp1(s):
    # vidyut-lipi reads IAST "oṃ" as the Om sign and writes SLP1 "AUM" (= āuṃ). Shield it.
    lipi, _, _ = _v(); t = P.nfc(s).replace("oṃ", "o\ue000").replace("oṁ", "o\ue000")
    return lipi.transliterate(t, lipi.Scheme.Iast, lipi.Scheme.Slp1).replace("\ue000", "M")
def iast(s):
    lipi, _, _ = _v(); return lipi.transliterate(s, lipi.Scheme.Slp1, lipi.Scheme.Iast)

import collections
DROPPED = collections.Counter()   # characters removed before meter classification (inspect after a run)
def weights(text):
    """list of lines, each a list of (akṣara_iast, 'G'|'L')."""
    # vidyut-chandas panics (Rust index out of bounds) on any character outside SLP1; keep SLP1 only.
    t = slp1(text); clean = re.sub(r"[^A-Za-z~\n ]", " ", t)
    if clean != t: DROPPED.update(ch for ch in t if not re.match(r"[A-Za-z~\n ]", ch))
    _, c, _ = _v(); r = c.classify(clean)
    return [[(iast(a.text), a.weight) for a in line] for line in r.aksharas]

def prosodic(text):
    """the printed text as it is pronounced for scansion: editions often print ch undoubled after
    a short vowel (6.1.73 / 6.1.76 make it cch, so the vowel's syllable is heavy) and a final n undoubled before a
    vowel after a short vowel (8.3.32 makes it nn: tasminn avasare). Scanning the spelling literally made such lines
    look unmetrical."""
    t = re.sub(r"(?<=[aiuṛḷ])(\s?)ch", lambda m: m.group(1) + "cch", text)
    t = re.sub(r"([aiuṛ])([ṅṇn])(\s+)(?=[aāiīuūṛeo])", r"\1\2\2\3", t)
    return t

def is_sloka_pada_pair(odd, even):
    """anuṣṭubh (śloka) half-verse = two pādas of 8. Standard rule: syllables 2-3 of either pāda are not
    both light; the EVEN pāda's syllables 5-7 are L G L; the ODD pāda's 5-7 are L G G (pathyā) or one of
    the four vipulās: L L L (na), G L L (bha), G G G (ma), G L G (ra). The 8th syllable is free.
    Returns 'pathya' | 'na-vipula' | 'bha-vipula' | 'ma-vipula' | 'ra-vipula' | None."""
    if len(odd) != 8 or len(even) != 8: return None
    if even[1:3] == ["L", "L"] or odd[1:3] == ["L", "L"]: return None
    if even[4:7] != ["L", "G", "L"]: return None
    return {("L", "G", "G"): "pathya", ("L", "L", "L"): "na-vipula", ("G", "L", "L"): "bha-vipula",
            ("G", "G", "G"): "ma-vipula", ("G", "L", "G"): "ra-vipula"}.get(tuple(odd[4:7]))

def meter(verse):
    """verse = pādas separated by newlines or '/', '|'. Returns (name, detail)."""
    lines = [l for l in re.split(r"[\n/|]+", verse) if l.strip()]
    _, c, _ = _v(); r = c.classify(slp1("\n".join(lines)))
    W = [[w for _, w in line] for line in weights("\n".join(lines))]
    flat0 = [w for line in W for w in line]
    if len(flat0) in (16, 32):   # śloka rule first: a valid śloka can also match a jāti meter (upagīti) in vidyut's list
        pads = [flat0[i:i + 8] for i in range(0, len(flat0), 8)]
        kinds = [is_sloka_pada_pair(pads[i], pads[i + 1]) for i in range(0, len(pads), 2)]
        if all(kinds): return "anuṣṭubh", ",".join(kinds)
    if r.padya: return r.padya, "vidyut"
    flat = [w for line in W for w in line]
    if len(flat) in (16, 32):
        pads = [flat[i:i + 8] for i in range(0, len(flat), 8)]
        kinds = [is_sloka_pada_pair(pads[i], pads[i + 1]) for i in range(0, len(pads), 2)]
        if all(kinds): return "anuṣṭubh", ",".join(kinds)
    return None, f"{len(flat)} syllables"

def sandhi_splits(word, maxn=40):
    _, _, s = _v(); w = slp1(word); out = []
    for i in range(1, len(w)):
        for sp in s.split_at(w, i):
            out.append((iast(sp.first), iast(sp.second)))
    seen = []; [seen.append(x) for x in out if x not in seen]
    return seen[:maxn]

# ---- Śiva-sūtras (Maheśvara sūtras): 14 lists, the last letter of each is an it-marker
SIVA = [("a i u", "ṇ"), ("ṛ ḷ", "k"), ("e o", "ṅ"), ("ai au", "c"), ("ha ya va ra", "ṭ"), ("la", "ṇ"),
        ("ña ma ṅa ṇa na", "m"), ("jha bha", "ñ"), ("gha ḍha dha", "ṣ"), ("ja ba ga ḍa da", "ś"),
        ("kha pha cha ṭha tha ca ṭa ta", "v"), ("ka pa", "y"), ("śa ṣa sa", "r"), ("ha", "l")]
SIVA_ORDER = [x for grp, _ in SIVA for x in grp.split()]   # 43 entries (ha twice), the grammar's own alphabet order

def pratyahara(code):
    """'ac' -> vowels; 'hal' -> consonants; first letter + it-marker (ac = a ... c)."""
    code = P.nfc(code)
    first, it = code[:-1], code[-1]   # NB 'aṇ' is ambiguous (1st or 2nd ṇ, cf. 1.1.69); the first is taken
    seq = []; started = False
    first_l = first  # Pāṇini writes consonant pratyāhāras with the a (ha-l, ya-ṇ, jha-ś, kha-r)
    for grp, marker in SIVA:
        for x in grp.split():
            if x == first_l: started = True
            if started and x not in seq: seq.append(x)
        if started and marker == it: return seq
    return None

PRATYAHARAS = ["ac", "hal", "al", "ik", "yaṇ", "ec", "aic", "eṅ", "aṇ", "ak", "ic", "ay", "yar", "jhal", "jhaś", "jaś", "khar",
               "car", "śal", "yay", "may", "ṅam", "jhay", "jhar", "hay", "vaś", "yam", "ñam", "chav", "khay", "bhaṣ", "haś", "aś", "ral"]

# Pāṇini's technical names (saṃjñā), each defined by a sūtra: the grammar's own code vocabulary
SAMJNA = {"vṛddhi": ("1.1.1", ["ā", "ai", "au"]), "guṇa": ("1.1.2", ["a", "e", "o"]), "ghu": ("1.1.20", "roots dā/dhā"),
          "ṭi": ("1.1.64", "the last vowel and what follows"), "upadhā": ("1.1.65", "the penultimate sound"),
          "ghi": ("1.4.7", "i/u-stems (not nadī)"), "nadī": ("1.4.3", "feminine ī/ū-stems"), "pada": ("1.4.14", "inflected word"),
          "saṃyoga": ("1.1.7", "consonant cluster"), "anunāsika": ("1.1.8", "nasalised"), "savarṇa": ("1.1.9", "homorganic"),
          "pragṛhya": ("1.1.11", "exempt from sandhi"), "it": ("1.3.2-9", "marker letter, later deleted"), "lopa": ("1.1.60", "disappearance"),
          "luk": ("1.1.61", "zero-replacement (luk)"), "ślu": ("1.1.61", "zero-replacement (ślu)"), "lup": ("1.1.61", "zero-replacement (lup)"),
          "hrasva": ("1.2.27", "short"), "dīrgha": ("1.2.27", "long"), "pluta": ("1.2.27", "prolated"),
          "udātta": ("1.2.29", "raised"), "anudātta": ("1.2.30", "not raised"), "svarita": ("1.2.31", "falling"), "laghu": ("1.4.10", "light"),
          "guru": ("1.4.11-12", "heavy")}

# Pāṇini's meta-rules reading case endings as POSITIONS (the grammar's own operation encoding)
VIBHAKTI_ROLE = {"genitive": ("1.1.49 ṣaṣṭhī sthāneyogā", "the element REPLACED"),
                 "locative": ("1.1.66 tasminn iti nirdiṣṭe pūrvasya", "the operation applies to what PRECEDES the locative item"),
                 "ablative": ("1.1.67 tasmād ity uttarasya", "the operation applies to what FOLLOWS the ablative item"),
                 "nominative": ("(1.1.49 context)", "the SUBSTITUTE")}

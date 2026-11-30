"""Key-free cipher PRESENCE screen (port of an earlier scanner script).

From the original docstring: the key-invisible methods (mantroddhāra, bīja compound, herb
cipher) are arbitrary codebooks, so a key-free tool cannot decode them. Its job is presence
detection: flag that a text carries an encoding system so a human extracts its key.
Features: cipher metalanguage density, short-token ratio, bhūtasaṃkhyā density,
kaṭapayādi load, varga-walk runs. Each is a robust z-score against a baseline of texts
(median / MAD); the composite is an outlier score, not a count.

Ported unchanged: META_STEMS, VARGA_SEQ, features (renamed `features_from_tokens`),
robust_z. Not ported: the project's labelled text-id sets and the corpus driver, which
depend on a private database. `screen` gives the corpus step on texts you pass in.
Known instrument fact (from an audit): presence recall on the 41 labelled
positives is 46.3 %, so a low score is not evidence of absence.
"""
import re

from ..iast import tokenize
from ..methods.bhutasamkhya import BHUTA_REVERSE
from ..methods.katapayadi import kata_digit

META_STEMS = [
    # extraction / concealment / structure words
    "uddhāra", "uddhar", "saṅketa", "saṃketa", "sanketa", "gupta", "gupti",
    "guhya", "rahasya", "kūṭa", "kuṭa", "koṣa", "kosa", "prastāra",
    "prastara", "kīlaka", "kīlana", "utkīlana", "kilita", "sampuṭa",
    "sampuṭa", "samputa", "viparīta", "viparita", "vinimaya", "channa",
    "lupta", "gopya", "ḍāmara", "ullekha", "vidhāna", "saṃjñā", "sanjna",
    # letter / seed metalanguage
    "akṣara", "aksara", "varṇa", "varna", "mātṛkā", "matṛka", "matrka",
    "bīja", "bija", "bindu", "kalā ", "mantroddhāra", "mantroddhara",
    "nyāsa", "nyasa", "lipi", "kāra", "kara", "varga", "ākāra", "halant",
    "anusvāra", "anusvara", "svara", "vyañjana", "vyanjana",
    # --- cipher-PROCEDURE stems for the later-registered methods ---
    # (bhūtalipi/kaṭapayādi method-naming, structural-walk methods, key-text
    #  markers). All cipher-specific, low plaintext-FP; the Śulba anchor
    #  carries none of them so the 0-FPR operating point is preserved.
    "bhūtalipi", "bhutalipi", "kaṭapayādi", "katapayadi", "kaṭapay",
    "gomūtrikā", "gomutrika", "aśvakrama", "asvakrama", "khaṇḍameru",
    "khandameru", "meruprastāra", "meruprastara", "chadma", "praticchanna",
    "kuñjikā", "kunjika", "varṇauṣadh", "varnausadh", "sūryakalā",
    "suryakala",
]
VOWELS = set("aāiīuūṛṝḷeaioau")
# Consonant-class heads in canonical varga order (ka-varga ... ya-varga).
VARGA_SEQ = ["k", "kh", "g", "gh", "ṅ", "c", "ch", "j", "jh", "ñ",
             "ṭ", "ṭh", "ḍ", "ḍh", "ṇ", "t", "th", "d", "dh", "n",
             "p", "ph", "b", "bh", "m"]
# Hot-path precompute (was re-sorted + .index()'d per token = the bottleneck).
VARGA_SORTED = sorted(VARGA_SEQ, key=len, reverse=True)
VARGA_IDX = {c: i for i, c in enumerate(VARGA_SEQ)}


def norm(w):
    return w.lower().strip().replace("ṁ", "ṃ")


def features_from_tokens(tokens):
    n = len(tokens)
    if n < 30:
        return None
    joined = " ".join(tokens)
    meta = sum(1 for t in tokens
               if any(s in t for s in META_STEMS))
    # also catch "X-kāra" / "Xkāra" patterns generically
    kara = len(re.findall(r"\w?kāra|\w?kara\b", joined))
    short = sum(1 for t in tokens if len(t) <= 3)
    bhuta = sum(1 for t in tokens if norm(t) in BHUTA_REVERSE)
    # kaṭapayādi numeric load: long consonant-initial tokens that yield a
    # digit (cipher-carrier "nonsense" words), normalised per token.
    kata = sum(1 for t in tokens
               if len(t) >= 5 and kata_digit(t) is not None
               and t[0] not in VOWELS)
    # varga-walk: count maximal runs that step through VARGA_SEQ in order
    heads = []
    for t in tokens:
        h = None
        for c in VARGA_SORTED:
            if t.startswith(c):
                h = VARGA_IDX[c]
                break
        heads.append(h)
    varga_runs = 0
    i = 0
    nh = len(heads)
    while i < nh:
        if heads[i] is None:
            i += 1
            continue
        j = i
        idx = heads[i]
        run = 1
        while j + 1 < nh and heads[j + 1] is not None and \
                heads[j + 1] == idx + 1:
            idx += 1
            run += 1
            j += 1
        if run >= 4:
            varga_runs += run
        i = j + 1
    k = 1000.0 / n
    return {
        "tokens": n,
        "meta_density": round((meta + kara) * k, 3),
        "short_ratio": round(short / n, 4),
        "bhuta_density": round(bhuta * k, 3),
        "kata_density": round(kata * k, 3),
        "varga_run_density": round(varga_runs * k, 3),
    }


def robust_z(vals):
    """median + MAD -> per-value robust z, clamped at 0 (one-sided)."""
    s = sorted(vals)
    n = len(s)
    med = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    devs = sorted(abs(v - med) for v in vals)
    mad = devs[n // 2] if n % 2 else (devs[n // 2 - 1] + devs[n // 2]) / 2
    scale = 1.4826 * mad if mad > 0 else (
        (sum((v - med) ** 2 for v in vals) / n) ** 0.5 or 1.0)
    return med, scale


# Project operating score (an earlier census script): weighted mean of one-sided robust z.
SCORE_WEIGHTS = {"meta_density": 1.0, "bhuta_density": 0.25}


def presence_features(text):
    """Features of one text (string). None if fewer than 30 tokens."""
    return features_from_tokens(tokenize(text))


def screen(texts):
    """texts: {name: text}. Returns {name: {features..., 'z': {...}, 'score': ...}} with the
    baseline (median / MAD) taken over the texts given, as an earlier scanner script does over the corpus.
    `score` is the project's weighted mean of one-sided z (meta 1.0, bhuta 0.25); `varga_z` is
    reported separately. The flag threshold is a calibration choice (the project used the highest
    score of known plaintext controls); none is applied here."""
    feats = {k: presence_features(v) for k, v in texts.items()}
    feats = {k: v for k, v in feats.items() if v}
    if not feats:
        return {}
    base = {ft: robust_z([v[ft] for v in feats.values()])
            for ft in list(SCORE_WEIGHTS) + ["varga_run_density"]}
    out = {}
    for k, v in feats.items():
        zs, zsum, wsum = {}, 0.0, 0.0
        for ft, w in SCORE_WEIGHTS.items():
            med, scale = base[ft]
            z = max(0.0, (v[ft] - med) / scale)
            zs[ft] = round(z, 2); zsum += w * z; wsum += w
        med, scale = base["varga_run_density"]
        out[k] = dict(v, z=zs, score=round(zsum / wsum, 3),
                      varga_z=round(max(0.0, (v["varga_run_density"] - med) / scale), 2))
    return out

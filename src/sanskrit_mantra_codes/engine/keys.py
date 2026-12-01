"""Engine layer 1: the key store (reads the release dataset through data.py).

Every table is returned as {letter: {term: weight}} or {term: {letter: weight}} so the
methods can return weighted sets. Weights inside a table are uniform unless the dataset
carries a confidence.
"""
import collections, functools, re
from . import data as _data
from .phon import nfc, MATRKA50, VARGAS, ANTAHSTHA, USMA, VOWELS16

def norm(x): return nfc((x or "").strip().lower())

@functools.lru_cache(None)
def tradition_table(tid):
    """letter -> {term: confidence} for one tradition (cipher_entries)."""
    t = collections.defaultdict(dict)
    for term, letter, conf in _entries_by_tradition().get(tid, ()):
        t[norm(letter)][norm(term)] = conf or 0.8
    return dict(t)

@functools.lru_cache(None)
def _entries_by_tradition():
    out = collections.defaultdict(list)
    for tid, term, letter, conf in _data.cipher_entries(): out[tid].append((term, letter, conf))
    return dict(out)

# Family keys read the code words differently from the common key (register R001) and lower the pooled benchmarks
# when mixed in (README, "Limits and failed tests"); they are left out of the common pool and used only when asked for.
FAMILY_KEYS = frozenset({"pancaratra", "vidyapitha_sakta"})

@functools.lru_cache(None)
def traditions(method_type=None, family=None):
    rows = _data.traditions()   # (id, key, name, entry_count, method_type, text_id)
    fam = _data.tradition_families()
    keep = (lambda f: f == family) if family else (lambda f: f not in FAMILY_KEYS)
    return [r for r in rows if (method_type is None or r[4] == method_type) and keep(fam.get(r[0], ""))]

@functools.lru_cache(None)
def pooled_term_index(method_type="mantroddhara"):
    """term -> {letter: fraction of traditions (of that method_type) giving that letter}."""
    tids = [r[0] for r in traditions(method_type)]
    cnt = collections.defaultdict(collections.Counter)
    for tid in tids:
        for letter, terms in tradition_table(tid).items():
            for term in terms: cnt[term][letter] += 1
    return {t: {l: n / sum(c.values()) for l, n in c.items()} for t, c in cnt.items()}

def invert(table):
    inv = collections.defaultdict(dict)
    for l, terms in table.items():
        for t, w in terms.items(): inv[t][l] = w
    return dict(inv)

# ---- small stated keys, each with its source ----
DHATU = {  # Mātṛkārṇanighaṇṭu (Muktabodha M00626) e-text lines 132-150 (a variant of the Rudrayāmala list)
    "ra": "asṛk", "la": "māṃsa", "va": "medas", "śa": "asthi", "ṣa": "majjā", "sa": "śukra", "ha": "prāṇa"}

GRAHA_GEM = {  # Kriyāsāra vol. 2 (varga -> planet / gem)
    "a": ("āditya", "māṇikya", VOWELS16[:8]), "ḷ": ("soma", "vaiḍūrya", VOWELS16[8:]),
    "ka": ("budha", "puṣyarāga", VARGAS[0]), "ca": ("guru", "vajra", VARGAS[1]),
    "ṭa": ("śukra", "vidruma", VARGAS[2]), "ta": ("aṅgāraka", "indranīla", VARGAS[3]),
    "pa": ("śani", "mauktika", VARGAS[4]), "ya": ("rāhu", "gomedha", ANTAHSTHA),
    "śa": ("ketu", "marakata", USMA + ["kṣa"])}

ELEMENT_VARGA = {  # varga_element_constraint (Sva-tantra-tantra via Tantrābhidhāna L8160-8464)
    "vāyu": VARGAS[0] + ANTAHSTHA, "agni": VARGAS[1], "pṛthivī": VARGAS[2], "jala": VARGAS[3],
    "ākāśa": VARGAS[4] + USMA}
ELEMENT_WORDS = {  # surface words that classify as each element (bhūta synonyms)
    "vāyu": ["vāyu", "anila", "pavana", "marut", "samīraṇa"], "agni": ["agni", "vahni", "anala", "pāvaka", "jvalana"],
    "pṛthivī": ["pṛthivī", "bhū", "dharā", "medinī", "kṣiti"], "jala": ["jala", "ap", "ambu", "vāri", "salila"],
    "ākāśa": ["ākāśa", "kha", "vyoman", "nabhas", "gagana"]}

USMA_DERIV = {"ha": ("pa", "va"), "sa": ("ta", "la"), "ṣa": ("ṭa", "ra"), "śa": ("ca", "ya"), "kṣa": ("ka", None)}  # MCV L2689-2719

PHON_EQ = [{"ba", "va"}, {"śa", "ṣa", "sa"}, {"ḷ", "la"}, {"pa", "pha"}, {"ḻa", "la", "ḍa"}]  # Uddhārakośa L2413-2415 + candidates

INTENT_ORIENT = {"uccāṭana": "adhomukha", "māraṇa": "adhomukha", "vaśīkaraṇa": "ūrdhvamukha", "śānti": "ūrdhvamukha"}  # Yantracintāmaṇi A5/A6
INTENT_COLOR = {"vaśya": "rakta", "ākarṣaṇa": "rakta", "stambhana": "pīta", "uccāṭana": "dhūmra",
                "śānti": "śveta", "puṣṭi": "śveta", "māraṇa": "kṛṣṇa"}  # colour by rite (Yantracintāmaṇi pigment rules)
DEFECT_PIGMENT = {"stupidity": "gardabha-rakta", "pride": "aśva-rakta", "self-binding": "sva-rakta"}  # pigment by target (a candidate reading, not cross-validated)

BHUTA_NUM = {
    0: ["kha", "ākāśa", "śūnya", "nabhas", "gagana", "ambara", "vyoman", "ananta"],
    1: ["candra", "bhūmi", "ātman", "rūpa", "indu", "śaśin", "soma", "pṛthivī", "dharā"],
    2: ["netra", "aśvin", "pakṣa", "kara", "nayana", "locana", "akṣi", "yamala", "bāhu"],
    3: ["agni", "loka", "guṇa", "kāla", "rāma", "vahni", "pāvaka", "hutāśana"],
    4: ["veda", "abdhi", "yuga", "sāgara", "samudra", "sindhu", "jaladhi"],
    5: ["bāṇa", "indriya", "bhūta", "prāṇa", "śara", "iṣu", "viṣaya", "artha"],
    6: ["ṛtu", "rasa", "aṅga", "darśana"],
    7: ["svara", "muni", "adri", "aśva", "parvata", "ṛṣi", "giri"],
    8: ["nāga", "vasu", "gaja", "sarpa"],
    9: ["graha", "randhra", "nanda", "aṅka"]}

ORDINALS = ["prathama", "dvitīya", "tṛtīya", "caturtha", "pañcama", "ṣaṣṭha", "saptama", "aṣṭama", "navama", "daśama",
            "ekādaśa", "dvādaśa", "trayodaśa", "caturdaśa", "pañcadaśa", "ṣoḍaśa", "saptadaśa", "aṣṭādaśa", "ekonaviṃśa", "viṃśa",
            "ekaviṃśa", "dvāviṃśa", "trayoviṃśa", "caturviṃśa", "pañcaviṃśa", "ṣaḍviṃśa", "saptaviṃśa", "aṣṭāviṃśa", "ekonatriṃśa", "triṃśa",
            "ekatriṃśa", "dvātriṃśa", "trayastriṃśa", "catustriṃśa", "pañcatriṃśa", "ṣaṭtriṃśa", "saptatriṃśa", "aṣṭātriṃśa", "ekonacatvāriṃśa", "catvāriṃśa",
            "ekacatvāriṃśa", "dvācatvāriṃśa", "tricatvāriṃśa", "catuścatvāriṃśa", "pañcacatvāriṃśa", "ṣaṭcatvāriṃśa", "saptacatvāriṃśa", "aṣṭācatvāriṃśa", "ekonapañcāśa", "pañcāśa"]
assert len(ORDINALS) == 50

@functools.lru_cache(None)
def varada_table():
    """phoneme-letter -> set of values, from the varada_semantic inline keys (single-letter rows only)
    plus the method's own axioms (ha, ra, ī, nāda, bindu)."""
    t = collections.defaultdict(set)
    rows = [(letter, term) for _, _, kt, letter, term in _data.inline_mappings() if kt == "varada_semantic"]
    for letter, term in rows:
        m = re.match(r"^\s*([a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ]+)\b", norm(letter))
        if not m or not term: continue
        L = m.group(1)
        if L not in MATRKA50 and L + "a" in MATRKA50: L = L + "a"
        if L in MATRKA50: t[L].add(norm(term))
    for L, v in (("ha", "śiva"), ("ra", "brahma / bhakti"), ("ī", "mahāmāyā"), ("nāda", "viśva-prasū"), ("bindu", "duḥkha-hara")):
        t[L].add(v)
    return {k: frozenset(v) for k, v in t.items()}

@functools.lru_cache(None)
def mithuna_table():
    """letter -> {(male, female) couple: 1}: the Gaṇeśa+śakti and Kāma+śakti couples assigned
    to each mātṛkā letter (Prāṇatoṣiṇī 95/96, ŚVT 33/34, 31/32)."""
    t = collections.defaultdict(dict)
    for m_id, f_id in ((95, 96), (33, 34), (31, 32)):
        M, F = tradition_table(m_id), tradition_table(f_id)
        for L in set(M) & set(F):
            for a in M[L]:
                for b in F[L]: t[L][f"{a}+{b}"] = 1.0
    return dict(t)

@functools.lru_cache(None)
def paroksa_pairs():
    seen = []
    for a, b in _data.paroksa_names():
        if (a, b) not in seen: seen.append((a, b))
    return [(norm(a), norm(b)) for a, b in seen]

@functools.lru_cache(None)
def mw_headwords():
    """Monier-Williams headwords (normalised IAST). Needs tools/fetch_mw.py; raises data.MissingData otherwise."""
    return frozenset(norm(h) for h in _data.mw_headwords_raw() if h)

# ---- inline keys as extra code-books: only rows whose letter is a clean mātṛkā letter and whose
# term is a short code word (split on '/', parentheses removed). Pseudo-tradition id = -key_id.
CODEBOOK_TYPES = ("mantroddhara", "bhutalipi", "matrka_nyasa", "deity_matrka_codebook", "matrka_deity_codebook",
                  "aksara_abhidha_codebook", "meru_substitution_plus_closed_opset", "mantroddhara_vishnu", "mahavidya_mantroddhara",
                  "bija_compound", "bīja_compound", "ekaksarakosa_lexicon", "sarva_varna_kosa", "pancabhuta_matrka", "matrkapitha_varna_grid")
@functools.lru_cache(None)
def inline_codebooks():
    from .phon import MATRKA51
    books = {}; textof = {}
    for kid, tid, kt, letter, term in _data.inline_mappings():
        if kt not in CODEBOOK_TYPES: continue
        L = norm(letter)
        if L not in MATRKA51 or not term: continue
        for t in re.split(r"\s*/\s*|,\s*|;\s*", re.sub(r"\(.*?\)|\[.*?\]", "", norm(term))):
            t = t.strip(" .-'")
            if 3 <= len(t) <= 24 and re.fullmatch(r"[a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ\-]+", t):
                books.setdefault(-kid, {}).setdefault(L, {})[t.replace("-", "")] = 0.8
        textof[-kid] = tid
    return books, textof

# ---- formula rows: keys written as derivations, e.g. 'krodhīśa(ka) + kṣataja(ra) + dhūmrabhairavī(ī)' or
# 'HA=vyomavaktra (sky-mouth)'. Each 'term(letter)' and 'LETTER=term' pair becomes a code-book entry under the
# key's pseudo id (-key_id), so an evaluator can exclude a book's own keys from its own test items.
FORMULA_PAIR = re.compile(r"([a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ]{3,24})\s*\(\s*([a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ]{1,3})\s*\)")
EQ_PAIR = re.compile(r"(?:^|[\s/;,])([a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ]{1,3})\s*=\s*([a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ]{3,24})")
@functools.lru_cache(None)
def formula_codebooks():
    from .phon import MATRKA51
    books = {}; textof = {}
    fix = {"ṃ": "ṃ", "ḥ": "ḥ", "aṃ": "ṃ", "aḥ": "ḥ", "visarga": "ḥ"}
    for kid, tid, _kt, letter, term in _data.inline_mappings():
        txt = norm(f"{letter or ''} / {term or ''}")
        pairs = [(t, L) for t, L in FORMULA_PAIR.findall(txt)] + [(t, L) for L, t in EQ_PAIR.findall(txt)]
        for t, L in pairs:
            L = fix.get(L, L)
            if L not in MATRKA51 and L + "a" in MATRKA51: L = L + "a"
            if L in MATRKA51 or L in ("ṃ", "ḥ"):
                books.setdefault(-kid, {}).setdefault(L, {})[t] = 0.8; textof[-kid] = tid
    return books, textof

# ---- bīja NAMES: 'lakṣmī-bīja' = śrīṃ, 'māyā-bīja' = hrīṃ ... harvested from inline-key mapping rows that
# pair a bīja with '<name>-bīja' (either column). Returns {name: {bīja: [text_id, ...]}} so evaluators can drop a
# book's own entries.
BIJA_RE = re.compile(r"^(?:[a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ]{1,6}(?:ṃ|ḥ)|svāhā|vaṣaṭ|vauṣaṭ|phaṭ|haṃsaḥ)$")
NAME_RE = re.compile(r"([a-zāīūṛṝḷḹṅñṭḍṇśṣ]{3,16})[- ]?bīja")
@functools.lru_cache(None)
def bija_names():
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for _kid, tid, _kt, letter, term in _data.inline_mappings():
        if "bīja" not in (term or "").lower() and "bīja" not in (letter or "").lower(): continue
        a, b = norm(letter).replace("ṁ", "ṃ"), norm(term).replace("ṁ", "ṃ")
        for x, y in ((a, b), (b, a)):
            head = re.split(r"[\s(|/,]+", x.strip())[0] if x.strip() else ""
            if not BIJA_RE.match(head): continue
            for nm in NAME_RE.findall(y):
                if nm not in ("opening", "central", "first", "second", "third", "the", "this") and not nm.endswith("ṃ"):
                    out[nm][head].append(tid)
    return {k: dict(v) for k, v in out.items()}

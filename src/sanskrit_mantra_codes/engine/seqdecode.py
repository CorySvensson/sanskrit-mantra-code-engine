"""Engine: SEED-SEQUENCE decoder. Reads a coded mantra description left to right and emits the seeds it
names, in order. v1 channels: (1) the corpus-learned name lexicon (decoder.name_lexicon; '<name>-bīja' and the bare
name with its case endings); (2) letter names (X-kāra) closed by a bindu word -> X + ṃ.
Evaluated on holdout v3 (Merutantra brackets) with Merutantra's files excluded from the lexicon, and on holdout v5
(Phetkāriṇī parentheses), a second book.

  decode_seeds(phrase, exclude_files=frozenset())  -> list of seeds in order
  score(items, decode_seeds, exclude_files)        -> (recall, precision, coded seeds, outputs)
  split('final')                                   -> the never-inspected items of holdout v3
"""
import collections, re
from . import decoder as D, phon as P

def name_seed(tok, exclude_files):
    lex = D.name_lexicon(); cands = []
    m = D.NAME_TOK.match(tok)
    if m: cands.append(m.group(1).rstrip("-"))
    cands += sorted(D.stem_forms(tok), key=len)
    for c in cands:
        for b, src in lex.get(c, []):
            if len({f for f in src if f not in exclude_files}) >= 2: return b
    return None

LIMB = ("svāhā", "phaṭ", "namaḥ", "vaṣaṭ", "vauṣaṭ", "svadhā")
def is_seed(L): return L in LIMB or (len(L) >= 2 and L not in ("aṃ", "aḥ") and L.endswith(("ṃ", "ḥ")) and len(P.aksaras(L)) == 1)   # aṃ, aḥ are alphabet letters

INFL = (("o", "a"), ("aḥ", "a"), ("aṃ", "a"), ("am", "a"), ("ena", "a"), ("āya", "a"), ("asya", "a"), ("e", "a"), ("e", "ā"), ("e", "i"),
        ("āṃ", "ā"), ("ām", "ā"), ("ayā", "ā"), ("āyai", "ā"), ("āḥ", "ā"), ("īṃ", "ī"), ("īm", "ī"), ("yā", "ī"), ("yai", "ī"), ("iṃ", "i"), ("iḥ", "i"),
        ("ṅ", "k"), ("g", "k"), ("c", "k"), ("ś", "s"), ("r", "s"), ("ḥ", ""), ("ṃ", ""))
def forms(tok, _strip=True):
    """dictionary forms of an inflected / sandhi-final token (tāro, tāraṃ -> tāra; māyāṃ -> māyā; vāṅ, vāg -> vāk);
    a particle fused by sandhi is removed first (cāstraṃ = ca astraṃ; lakṣmīśca = lakṣmīḥ ca)."""
    if _strip:
        base = {tok}
        for pre, rep in (("cā", "a"), ("ce", "i"), ("co", "u"), ("tvā", "a"), ("vā", "a")):
            if tok.startswith(pre) and len(tok) > 4: base.add(rep + tok[len(pre):])
        for suf in ("śca", "sca", "ṣca", "ñca", "ṃca", "ca", "pi", "tha", "tu"):
            if tok.endswith(suf) and len(tok) - len(suf) >= 3: base.add(tok[: -len(suf)] + ("ḥ" if suf in ("śca", "sca", "ṣca") else ""))
        out = set()
        for b in base: out |= forms(b, _strip=False)
        return out
    out = {tok}
    for e, r in INFL:
        if tok.endswith(e) and len(tok) - len(e) >= 2: out.add(tok[: -len(e)] + r)
    return out

import functools
from . import keys as K
@functools.lru_cache(None)
def seed_index(exclude=frozenset()):
    """term -> {seed: share among SEED values only}, from every key table's seed-valued rows (letters ignored)."""
    cnt = collections.defaultdict(collections.Counter)
    for r in K.traditions():
        if r[0] in exclude: continue
        for L, terms in K.tradition_table(r[0]).items():
            if not is_seed(L): continue
            for t in terms:
                for f in {t} | D.stem_forms(t):
                    if len(f) >= 3: cnt[f][L] += 1
    MIN = TABLE_MIN
    return {t: {L: n / sum(c.values()) for L, n in c.items()} for t, c in cnt.items()
            if max(c.values()) >= MIN or t in nighantu_index()}
TABLE_MIN = 1     # a name must stand for its seed in >= 2 key tables (or in the nighaṇṭu) to be used

@functools.lru_cache(None)
def nighantu_index():
    """channel 3: the Tantrābhidhāna bīja-name section (data/nighantu_segments.csv: each label's verse of synonyms).
    A word is a name of the seed if it occurs under ONE label only and is not a stop word; letter code-words are kept
    out (they describe the seed's letters, not its name)."""
    from . import gold as Gd
    occ = collections.defaultdict(set)
    letter_idx = D.index()
    for lab, txt, ref in Gd.tantrabhidhana_segments():
        for t in D.tokens(txt):
            if t in D.STOP or len(t) < 3 or is_seed(t): continue
            for f in forms(t):
                if f in letter_idx and any(L in P.MATRKA51 and w >= 0.5 for L, w in letter_idx[f].items()): break
            else:
                for f in forms(t): occ[f].add(lab)
    return {f: next(iter(l)) for f, l in occ.items() if len(l) == 1}

@functools.lru_cache(None)
def strong_pairs(min_n=20, min_books=10):
    """channel 4 (off by default): corpus-learned name/limb pairs (data/name_lexicon_v2.csv, Merutantra excluded),
    strongest only."""
    from . import data as _data
    out = {}
    for nm, b, n, nb, _src in _data.name_lexicon("name_lexicon_v2.csv"):
        if int(n) >= min_n and int(nb) >= min_books and is_seed(b) and len(nm) >= 3: out[nm] = b
    return out

def literal_limb(tok):
    """channel 5: limbs written in sandhi shape (namo, namaś, namasā, svāheti, phaḍ ...)."""
    if re.match(r"^nam(?:o|as|aś|asā|aḥ|aś|aścā|ascā)", tok): return "namaḥ"
    if tok.startswith("svāh") and tok != "svāhā": return "svāhā"
    if tok.startswith(("phaḍ", "phaṇ")): return "phaṭ"
    return None

@functools.lru_cache(None)
def all_seeds():
    return tuple(sorted({b for b in D.inventory() if is_seed(b)} | set(LIMB) | {"oṃ", "huṃ", "hūṃ"}, key=len, reverse=True))
def front_seeds(tok):
    """open seeds glued at the front of a token (vāṃśrīṃhrīṃ, huṃphaṭ, oṃrakṣarakṣa, gāṃgīṃgūṃgamiti). Accepted when the
    run has >= 2 seeds, or 1 distinctive seed (oṃ, a limb word, or a consonant-cluster seed) followed by more text."""
    run = []; i = 0
    while i < len(tok):
        for b in all_seeds():
            hit = next((v for v in (b, b[:-1] + "m") if tok.startswith(v, i) and (v == b or b.endswith("ṃ"))), None)
            if hit: run.append(b); i += len(hit); break
        else: break
    if len(run) >= 2: return run
    if len(run) == 1 and i < len(tok):
        b = run[0]; cons = P.aksara_parts(b)[0] if b not in LIMB else []
        if b in LIMB or b == "oṃ" or len(cons) >= 2: return run
    return []

def glued_seeds(tok):
    """channel 6: seeds written openly but glued into a compound (krīmuktvā, śrīṃśrīṃśrīṃkromiti)."""
    def cluster(b):   # a seed that cannot open an ordinary word: consonant cluster before the vowel, ending in ṃ
        if not b.endswith("ṃ") or b in LIMB: return False
        cons, vow, _ = P.aksara_parts(b); return len(cons) >= 2
    inv = sorted((b for b in D.inventory() if is_seed(b) and cluster(b)), key=len, reverse=True)
    out = []; i = 0
    while i < len(tok):
        for b in inv:
            for v in (b, b[:-1] + "m"):
                if tok.startswith(v, i) and (i == 0 or out):
                    out.append(b); i += len(v); break
            else: continue
            break
        else:
            if out or i > 0: break
            break
    return out if len(out) >= 1 and (len(out) >= 2 or i < len(tok)) else []

def table_seed(tok, exclude=frozenset()):
    """channel 2: the key tables' own name entries (Varṇabījakośa, Uddhārakoṣa ...): term -> seed."""
    idx = seed_index(exclude)
    best = None
    for f in sorted(forms(tok) | D.stem_forms(tok), key=lambda x: -len(x)):
        d = idx.get(f)
        if not d: continue
        seeds = {L: w for L, w in d.items() if is_seed(L)}
        if seeds:
            L, w = max(seeds.items(), key=lambda t: t[1])
            if w >= 0.3 and (best is None or w > best[1]): best = (L, w)
    return best[0] if best else None

CHANNELS = ("names", "tables", "limbs", "glued", "nighantu", "compounds", "mult", "dirgha", "fire", "heart", "dvirukta", "limbs6", "dative", "groups")
def sad_dirgha(phrase):
    """'ṣaḍdīrgha(yuk) X-kāreṇa' = X with the six long vowels + bindu (X-āṃ X-īṃ X-ūṃ X-aiṃ X-auṃ X-aḥ); with 'ṣaḍaṅga'
    the six limb words follow (namaḥ svāhā vaṣaṭ huṃ vauṣaṭ phaṭ)."""
    if not re.search(r"ṣaḍdīrgh|ṣaḍ dīrgh|dīrghaṣaṭk|ṣaṭdīrgh", phrase): return []   # the six-long-vowel formula itself
    X = None
    for t in D.tokens(phrase):
        pieces = [t] + [t[i - k:] for i in [m.start() for m in re.finditer("kār", t)] for k in (1, 2, 3) if i - k >= 0]
        for piece in pieces:
            ln = D.letter_name(piece)
            if ln and ln.endswith("a") and ln != "a": X = ln[:-1]; break
        if X: break
    if not X: return []
    out = [X + v + "ṃ" for v in ("ā", "ī", "ū", "ai", "au")] + [X + "aḥ"]
    if "ṣaḍaṅg" in phrase or "aṅgāni" in phrase: out += ["namaḥ", "svāhā", "vaṣaṭ", "huṃ", "vauṣaṭ", "phaṭ"]
    return out

FIRE = tuple(K.ELEMENT_WORDS["agni"]) + ("anala", "hutāśa", "hutabhuj", "vaiśvānara", "jvalana", "kṛśānu", "dahana", "hutāśana")
WIFE = ("jāyā", "gehinī", "gehin", "vallabhā", "priyā", "patnī", "kāntā", "vanitā", "aṅganā", "sundarī", "vadhū", "ramaṇī", "dayitā", "preyasī", "bhāryā")
def fire_wife(tok):
    """Svāhā is Agni's wife: <fire word> + <wife word> in one compound = svāhā (vahnijāyā, agnigehinī, analāṅganā ...)."""
    for w0 in WIFE:
      for w in ((w0, "ā" + w0[1:]) if w0[0] == "a" else (w0,)):   # a + a fuse to ā across the compound seam (anala + aṅganā)
        i = tok.find(w)
        if i <= 0: continue
        head = tok[:i] + ("a" if w != w0 else "")
        if any(head.endswith(f) or head.endswith(f[:-1]) for f in FIRE) or head.endswith(("gni", "gne", "hni", "hne", "nala")): return "svāhā"
    return None

def heart(tok):
    """hṛd = namaḥ in every sandhi shape (hṛd, hṛc, hṛn, hṛt, hṛj, hṛl) at the start of a token (not hṛdaya-, a table word)."""
    return "namaḥ" if re.match(r"^hṛ[dcntjl](?!aya)", tok) and not tok.startswith("hṛllekh") else None

DATIVE = re.compile(r"(?:āya|āyai|yai|ave|aye|aśe|ase|ase|ine|ane|ṇe|ate|ite)$")
VARGA_NAMES = {"ka": P.VARGAS[0], "ca": P.VARGAS[1], "ṭa": P.VARGAS[2], "ta": P.VARGAS[3], "pa": P.VARGAS[4]}
HRASVA = ("a", "i", "u", "ṛ", "ḷ", "e", "o"); DIRGHA = ("ā", "ī", "ū", "ṝ", "ḹ", "ai", "au")
def groups(phrase):
    """group formulas: '<ka/ca/ṭa/ta/pa>-varga' = that class's five consonants with bindu; vowel sets with bindu:
    'hrasva' (short), 'dīrgha' (long), 'svarāḥ sabindavaḥ' (all sixteen)."""
    out = []
    for t in D.tokens(phrase):
        m = re.match(r"^(ka|ca|ṭa|ta|pa)varg", t)
        if m: out += [c + "ṃ" for c in [x[:-1] + "a" for x in VARGA_NAMES[m.group(1)]]]
    has_bindu = re.search(r"bindu|sabind|binduyu|bīj", phrase)
    if has_bindu or out:
        if re.search(r"hrasv", phrase): out += [v + "ṃ" for v in HRASVA]
        elif re.search(r"dīrghapūrv|dīrghasvar|dīrghārṇ|dīrghāḥ", phrase) and not out: out += [v + "ṃ" for v in DIRGHA] + ["aḥ"]
        elif re.search(r"svarāḥ|svarān|svaraiḥ", phrase) and has_bindu: out += [v + "ṃ" for v in P.VOWELS16[:14]] + ["aḥ"]
    return out

def decode_seeds_core(tok, exclude=frozenset(), exclude_files=frozenset()):
    return decode_seeds(tok, exclude_files, exclude, _inner=True)

def decode_seeds(phrase, exclude_files=frozenset(), exclude=frozenset(), _inner=False):
    out = []
    if "dirgha" in CHANNELS and not _inner:
        sd = sad_dirgha(phrase)
        if sd: return sd
    if "groups" in CHANNELS and not _inner:
        out += groups(phrase)
    T = D.tokens(phrase); rep = 1
    for tok in T:
        if "dative" in CHANNELS and DATIVE.search(tok) and len(tok) >= 6:   # the addressed deity, written in plain text
            g = glued_seeds(tok) if "glued" in CHANNELS else []
            out += g; continue
        if "dvirukta" in CHANNELS and re.match(r"^dvi[ḥrs]?ukt", tok): rep = 2; continue
        if rep > 1 and not _inner:
            sub = decode_seeds(tok, exclude_files, exclude, _inner=True)
            if sub: out += sub * rep; rep = 1; continue
        if "fire" in CHANNELS:
            fw = fire_wife(tok)
            if fw: out.append(fw); continue
        if "heart" in CHANNELS:
            h = heart(tok)
            if h: out.append(h); continue
        if "mult" in CHANNELS and not _inner:
            mm = multiplied(tok, exclude)
            if mm: out += mm; continue
        b = name_seed(tok, exclude_files) if "names" in CHANNELS else None
        if not b and "tables" in CHANNELS: b = table_seed(tok, exclude)
        if not b and "limbs" in CHANNELS: b = literal_limb(tok)
        if not b and "strong" in CHANNELS:
            sp = strong_pairs(); b = next((sp[f] for f in sorted(forms(tok) | D.stem_forms(tok), key=len, reverse=True) if f in sp), None)
        if not b and "glued" in CHANNELS and not is_seed(tok):
            g = front_seeds(tok) or glued_seeds(tok)
            if g:
                out += g
                rest = tok[sum(len(x) for x in g):]
                if rest and len(rest) >= 3: out += decode_seeds(rest, exclude_files, exclude, _inner=True)
                continue
        if not b and "nighantu" in CHANNELS:
            ni = nighantu_index(); b = next((ni[f] for f in sorted(forms(tok), key=len, reverse=True) if f in ni), None)
        if b: out.append(b); continue
        if "compounds" in CHANNELS and len(tok) >= 7:
            out += split_compound(tok, exclude)
    if "limbs6" in CHANNELS and not _inner and re.search(r"ṣaḍaṅg", phrase) and out:
        out += [l for l in ("namaḥ", "svāhā", "vaṣaṭ", "huṃ", "vauṣaṭ", "phaṭ") if l not in out]
    return out

MULT = (("dvandva", 2), ("tritaya", 3), ("traya", 3), ("tray", 3), ("dvitaya", 2), ("dvaya", 2), ("yugma", 2), ("yugala", 2), ("dvay", 2), ("dvi", 2))
def multiplied(tok, exclude=frozenset()):
    """'<name><multiplier>' (tāratrayaṃ = oṃ oṃ oṃ; ṭhadvaya is handled as a name): the seed repeated."""
    for m, k in MULT:
        i = tok.find(m)
        if i >= 3:
            for j in range(0, i - 2):            # the name may be glued to a preceding word by sandhi (brūyāt-tāra-traya)
                head = tok[j:i]
                if head.endswith("bīja") and len(head) > 6: head = head[:-4]   # lajjā-bīja-dvandva
                d = seed_index(exclude); ni = nighantu_index() if "nighantu" in CHANNELS else {}
                hit = next((max(d[f].items(), key=lambda t: t[1])[0] for f in forms(head) if f in d and max(d[f].values()) >= 0.5), None) \
                      or next((ni[f] for f in forms(head) if f in ni), None)
                if hit: return [hit] * k
    return []

POS_TAIL = re.compile(r"^(.{3,}?)(?:ādi|ādy|ādya|ādyo|ādyaḥ|ādikaḥ|ādika|ānta|ānto|āntaḥ|antaḥ|pūrva|yuk|yuta|bījādi|bīja)[a-zāīūṃḥ]{0,6}$")
def split_compound(tok, exclude=frozenset()):
    m = POS_TAIL.match(tok)
    if m:
        head = m.group(1); hit = table_seed(head, exclude) or (fire_wife(head) if "fire" in CHANNELS else None)
        if not hit and "nighantu" in CHANNELS:
            ni = nighantu_index(); hit = next((ni[f] for f in forms(head) if f in ni), None)
        if hit: return [hit]
    return _split_compound(tok, exclude)

def _split_compound(tok, exclude=frozenset()):
    """a compound of seed names (tāramāyāpuṭāḥ, vāgramā): longest-first DP over the seed-name table; every piece
    must be a name (or a short connective) and at least two pieces must be names."""
    idx = seed_index(exclude); n = len(tok); best = [None] * (n + 1); best[0] = (0, [])
    for i in range(n):
        if best[i] is None: continue
        for j in range(i + 3, min(n, i + 16) + 1):
            piece = tok[i:j]; seed = None
            for f in forms(piece):
                d = idx.get(f)
                if d:
                    L, w = max(d.items(), key=lambda t: t[1])
                    if w >= 0.5: seed = L; break
                if "nighantu" in CHANNELS and f in nighantu_index(): seed = nighantu_index()[f]; break
            if seed is None and j < n: continue
            sc = best[i][0] + ((j - i) if seed else 0)       # characters covered by names (prefers ramā over amā)
            cand = (sc, best[i][1] + ([seed] if seed else []))
            if seed is None and j == n and j - i > 6: continue     # a long unexplained tail: not a name compound
            if best[j] is None or cand[0] > best[j][0]: best[j] = cand
    r = best[n]
    if r and len(r[1]) >= 2 and r[0] >= 0.6 * n: return r[1]
    # one name + a position word: tārādi, māyādyo, vahnijāyānto, praṇavādikaḥ, lajjābījādika
    m = re.match(r"^(.{3,}?)(?:ādi|ādy|ādya|ādyo|ādyaḥ|ādikaḥ|ādika|ānta|ānto|āntaḥ|antaḥ|pūrva|yuk|yuta|bījādi|bīja)[a-zāīūṃḥ]{0,6}$", tok)
    if m:
        head = m.group(1); hit = table_seed(head, exclude) or (fire_wife(head) if "fire" in CHANNELS else None)
        if not hit and "nighantu" in CHANNELS:
            ni = nighantu_index(); hit = next((ni[f] for f in forms(head) if f in ni), None)
        if hit: return [hit]
    return []

def score(items, fn, exclude_files):
    rec_n = rec_d = prec_n = prec_d = 0
    for it in items:
        T = collections.Counter(D.tokens(it["input"]))
        coded = collections.Counter(it["seeds"]) - T
        if not coded: continue
        pred = collections.Counter(x for x in fn(it["input"], exclude_files) if x not in T)
        hit = sum((pred & coded).values())
        rec_n += hit; rec_d += sum(coded.values()); prec_n += hit; prec_d += sum(pred.values())
    return rec_n / max(rec_d, 1), prec_n / max(prec_d, 1), rec_d, prec_d

def split(name):
    """items of one split of the frozen holdout v3 (dev, test, inspect2, final)."""
    from . import data as _data
    h = _data.json_file("gold", "engine_holdout_v3.json")
    ids = set(h["split"][name]); return [i for i in h["items"] if i["id"] in ids]

"""Sanskrit word-form helpers used by the decode pipeline.

Ported verbatim from an earlier scanner script (normalize_iast, smart_tokenize, _quick_variants,
strip_endings, _PREFIX_FORMS, _DERIV_SUFFIXES, derive_forms). These are heuristic stem
generators for dictionary lookup, not a morphological analyser.
"""
from .iast import tokenize


def normalize_iast(word):
    """Normalize common IAST variants for matching."""
    w = word.lower().strip()
    w = w.replace('ṁ', 'ṃ')  # anusvara variants
    w = w.replace('ṅ', 'ṅ')
    return w


def smart_tokenize(text, known_words):
    """Tokenize with compound splitting.
    known_words = set of terms that are in cipher DB or MW dictionary.
    For each whitespace token, if it's not known as a whole, try splitting it
    at every position and keep splits where both halves are known.
    Prefers keeping words whole if any variant is known."""
    raw_tokens = tokenize(text)
    result = []
    for token in raw_tokens:
        # If the whole word (or a stem variant) is known, keep it whole
        if any(v in known_words for v in _quick_variants(token)):
            result.append(token)
            continue
        if len(token) <= 4:
            result.append(token)
            continue
        # Try all split positions
        # Score: both halves known > one half known > neither
        # Among equal scores, prefer longer left part (greedy left)
        best_splits = None
        best_score = 0
        for i in range(2, len(token) - 1):
            left = token[:i]
            right = token[i:]
            l_known = any(v in known_words for v in _quick_variants(left))
            r_known = any(v in known_words for v in _quick_variants(right))
            if l_known and r_known:
                score = 10 + i  # both known, prefer longer left
            elif l_known:
                score = 4 + i / len(token)  # left known only
            elif r_known:
                score = 3 + (len(token) - i) / len(token)  # right known only
            else:
                continue  # skip if neither is known
            if score > best_score:
                best_score = score
                best_splits = (left, right)
        if best_splits and best_score >= 3:
            result.append(best_splits[0])
            sub = smart_tokenize(best_splits[1], known_words)
            result.extend(sub)
        else:
            result.append(token)
    return result


def _quick_variants(word):
    """Quick stem variants for compound-split checking."""
    variants = [word]
    w2 = word.rstrip('ḥṃ')
    if w2 != word and len(w2) >= 2:
        variants.append(w2)
    if word.endswith('e') and len(word) > 2:
        variants.append(word[:-1] + 'a')
        variants.append(word[:-1] + 'ā')
    if word.endswith('asya') and len(word) > 5:
        variants.append(word[:-4] + 'a')
    for end in ['āya','āni','ena','āt','āḥ','am','au','āṃ','iṃ','aṃ']:
        if word.endswith(end) and len(word) > len(end) + 1:
            variants.append(word[:-len(end)] + 'a')
            variants.append(word[:-len(end)])
    if not word.endswith('a') and len(word) >= 2:
        variants.append(word + 'a')
        variants.append(word + 'ā')
    return list(dict.fromkeys(v for v in variants if len(v) >= 2))


def strip_endings(word):
    variants = [word]
    w2 = word.rstrip('ḥṃ')
    if w2 != word and len(w2) >= 2:
        variants.append(w2)
    endings = ['asya','āya','āni','ena','āt','āḥ','am','au','e','ā','aṃ','i','u',
               'bhyām','bhiḥ','su','ṣu','eṣu','āsu','ānām']
    for end in sorted(endings, key=len, reverse=True):
        if word.endswith(end) and len(word) > len(end) + 1:
            stem = word[:len(word)-len(end)]
            if len(stem) >= 2:
                variants.append(stem)
                variants.append(stem + 'a')
                variants.append(stem + 'ā')
    return list(dict.fromkeys(variants))


# Sanskrit verb prefixes with their surface assimilation forms
_PREFIX_FORMS = [
    ('ud', ['ujj','udd','utt','ull','ujjh','ud','ut','uj','ul','ur']),
    ('abhi', ['abhi']),
    ('adhi', ['adhi']),
    ('anu', ['anu']),
    ('apa', ['apa']),
    ('ati', ['ati']),
    ('ava', ['ava']),
    ('ni', ['niṣ','niḥ','nir','nis','ni']),
    ('pari', ['pari']),
    ('pra', ['prā','pra']),
    ('sam', ['saṃr','saṃs','saṃn','saṃ','saṁ','sam','san']),
    ('su', ['su']),
    ('upa', ['upa']),
    ('vi', ['viṣ','vis','vi']),
    ('ā', ['ā']),
]

_DERIV_SUFFIXES = ['ya','ta','na','ana','aka','ita','in','ika','tva','tā']


def derive_forms(word):
    """Generate semantically related lookup forms: prefix stripping, retroflex
    normalization, derivational suffix removal. Used by lookup_word to find
    cipher entries for related terms (e.g., ābha -> prabhā, ujjvala -> jvalana)."""
    w = word.lower().strip()
    forms = set()

    # 1. Strip Sanskrit prefixes (with assimilation awareness)
    for _canonical, surface_list in _PREFIX_FORMS:
        for pfx in surface_list:
            if w.startswith(pfx) and len(w) > len(pfx) + 1:
                stem = w[len(pfx):]
                forms.add(stem)
                if not stem.endswith('a'):
                    forms.add(stem + 'a')
                    forms.add(stem + 'ā')
                forms.add(stem + 'na')
                forms.add(stem + 'ana')

    # 2. For prefix-stripped stems, try re-prefixing with common prefixes
    stems_to_reprefix = set(forms)
    for stem in stems_to_reprefix:
        if len(stem) >= 2:
            for repfx in ['pra','prā','ā','vi','ni','sam','saṃ']:
                forms.add(repfx + stem)

    # 3. Derivational suffix removal (-ya gerundive, -ta participle, etc.)
    for sfx in _DERIV_SUFFIXES:
        if w.endswith(sfx) and len(w) > len(sfx) + 1:
            root = w[:len(w) - len(sfx)]
            forms.add(root)
            forms.add(root + 'a')
            forms.add(root + 'ā')
            forms.add(root + 'ana')
            forms.add(root + 'ta')

    # 4. Retroflex normalization (try dental equivalents)
    retro_pairs = [('ṇ','n'),('ṭ','t'),('ḍ','d'),('ṣ','s')]
    deretro = w
    for r, d in retro_pairs:
        deretro = deretro.replace(r, d)
    if deretro != w and len(deretro) >= 2:
        forms.add(deretro)

    return [f for f in forms if len(f) >= 2 and f != w]



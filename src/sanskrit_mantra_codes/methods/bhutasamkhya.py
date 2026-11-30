"""Bhūtasaṃkhyā word-numerals (registry key: bhutasamkhya).

Definition: a number is written with words for things that come in that count (candra = 1,
netra = 2, agni = 3, veda = 4 ...), digits read from the right ("aṅkānāṃ vāmato gatiḥ").
Attested throughout jyotiṣa, e.g. the Āryabhaṭīya commentaries and the Sūryasiddhānta
(Burgess 1860 translation discusses the system). The registry entry also cites the ŚVT
element ciphers and the Pañcabhūtamātṛkā.

Ported from an earlier scanner: BHUTA_NUMBERS, BHUTA_REVERSE (unchanged, last-wins build),
BHUTA_ALT, NUMERIC_CONTEXT, BHUTA_CONTEXT_GATED and bhuta_lookup (the context-aware
lookup). Known limit kept as is: `diś` is listed under 4 and 10; the flat table returns 10.

Toolkit additions (marked): `encode` / `decode` of a whole number using the right-to-left
rule with single-digit words, and `scan`, which reports runs of consecutive numeral words.
A run of number words in ordinary prose can be a plain list (the four Vedas, the five
elements); a hit is a place to read, not a decoded number.
"""
import re

from ..iast import as_lines
from ..morph import strip_endings

KEY = "bhutasamkhya"
NAME = "Bhūtasaṃkhyā"
HAS_SCANNER = True

BHUTA_NUMBERS = {
    0: ['kha','śūnya','ākāśa','ambara','gagana','vyoma','nabhas','ananta',
        'pūrṇa','bindu','randhra','chidra'],
    1: ['candra','indu','śaśin','soma','himagu','vidhu','bhū','kṣiti',
        'dharā','rūpa','ātman','pṛthivī','dhara','eka','ādi','tanu',
        'pitāmaha','śaśāṅka','sudhākara','himāṃśu'],
    2: ['netra','akṣi','locana','cakṣus','nayana','dṛṣṭi','kara','bāhu',
        'pakṣa','yama','aśvin','dvaya','yugma','yugala','dvandva'],
    3: ['agni','vahni','jvalana','hutāśa','pāvaka','loka','guṇa','rāma',
        'kāla','trikāla','hutabhuj','anala','dahana','traya','trilocana'],
    4: ['veda','samudra','sāgara','abdhi','yuga','diś','ambhonidhi',
        'jaladhi','payodhi','udadhi','caturtha'],
    5: ['bāṇa','śara','iṣu','viṣaya','indriya','bhūta','prāṇa',
        'pāṇḍava','sāyaka','artha','pañca'],
    6: ['ṛtu','rasa','aṅga','darśana','ari','ṣaḍ'],
    7: ['aga','parvata','giri','muni','aśva','svara','naga','dvīpa',
        'ṛṣi','adri','acala','śaila','saptan','sapta'],
    8: ['vasu','gaja','nāga','sarpa','siddhi','aṣṭa','ahi','bhujaga',
        'pannaga','uraga'],
    9: ['graha','nanda','aṅka','nava','nidhi','go','ratna','durga','anta'],
    10: ['diś','dik','daśa','avatāra','rāvaṇa'],
    11: ['rudra','īśvara','śiva','maheśvara','ekādaśa'],
    12: ['āditya','sūrya','arka','ravi','bhānu','māsa','dvādaśa'],
    13: ['viśva','atideva'],
    14: ['manu','indra','vidyā'],
    15: ['tithi','pañcadaśa'],
    16: ['kalā','nṛpa','bhūpa','rāja'],
    18: ['dhṛti','purāṇa'],
    22: ['śruti','akṣara'],
    27: ['nakṣatra'],
    33: ['deva','sura','amara'],
    36: ['tattva'],
    49: ['marut','vāyu','anila'],
    108: ['nāma'],
}
BHUTA_REVERSE = {}
for num, words in BHUTA_NUMBERS.items():
    for w in words:
        BHUTA_REVERSE[w] = num

# ---------------------------------------------------------------- polysemous word-numerals
# A bhūtasaṃkhyā word does not name ONE number -- it names a number IN A DOMAIN, and the same word
# can carry different values in different domains. The table above collapses that, and the flat
# `BHUTA_REVERSE[w] = num` build lets a later key silently overwrite an earlier one (last-wins),
# so one reading is dropped with no trace: `diś` is listed under BOTH 4 (the directions) and 10,
# and decode.py silently returns 10.
#
# The Tantrasamuccaya (paṭala 2, Vimarśinī on vv.12) forced this out into the open. Its commentary
# GLOSSES its own number-words while giving building proportions: it explains the range
# "from śruti to nanda" as the numbers from four to nine (quotation omitted in this release copy;
# see the edition, paṭala 2, commentary on v.12).
#
# So in an architectural-proportion context śruti = 4 (the four Vedas = śruti). But the table maps
# śruti -> 22 (the 22 śrutis of music theory), which is right for a SANGĪTA text and wrong here.
# Decoding this passage context-free returns 22 and the proportion is nonsense.
#
# The root verse names the divisor set with word-numerals: veda(4) darśana(6) aṣṭaka(8) nanda(9)
# pātāla(?) bhūta(5). The commentary says the set runs 4..9, so the one unfilled slot is 7, and
# pātāla (the SEVEN netherworlds, saptapātāla) supplies it. `pātāla` was absent from the table.
#
# Fix without disturbing any existing decode: keep BHUTA_REVERSE as the (unchanged) default, add
# the alternative readings alongside, and only PREFER an alternative when the surrounding text
# actually supplies the domain. `pātāla` is gated hard: 88% of its corpus occurrences are the
# NETHERWORLD, not a numeral, so an ungated entry would be a false-positive engine.
BHUTA_ALT = {
    'śruti':  {4: 'architecture/proportion (śruti = the four Vedas; natively glossed "caturādi"'
                  ' in Tantrasamuccaya paṭala 2, Vimarśinī ad v.12)'},
    'pātāla': {7: 'architecture/proportion (saptapātāla = the seven netherworlds; forced by the'
                  ' 4..9 divisor set of Tantrasamuccaya paṭala 2 v.12)'},
    'diś':    {4: 'the four cardinal directions (vs 10 = the ten directions)'},
}
# A word-numeral is only a NUMERAL inside a counting/measuring context. Outside it, pātāla is a
# place and śruti is scripture.
NUMERIC_CONTEXT = re.compile(
    r'(aṃś|aṃsh|bhāg|tala|hasta|aṅgul|yava|māna|vistār|dairghya|utsedh|samutsedh|ucchraya'
    r'|vibhaj|saṃvibhaj|saṅkhyā|saṃkhyā|pramāṇ|parimāṇ|guṇit|khaṇḍ)')
# Words that may ONLY be read as numerals when the context proves it (else they are ordinary nouns).
BHUTA_CONTEXT_GATED = {'pātāla'}


def bhuta_lookup(stem, context=''):
    """Resolve a bhūtasaṃkhyā word to (number, candidates, note).

    Returns None when the word is not a numeral here. `context` is the surrounding passage text;
    without it the behaviour is byte-for-byte the old one, so no previously-recorded decode moves.
    """
    numeric = bool(context) and bool(NUMERIC_CONTEXT.search(context))
    if stem in BHUTA_CONTEXT_GATED:
        if not numeric:
            return None                      # a netherworld, not the numeral 7
        num = sorted(BHUTA_ALT[stem])[0]
        return {'stem': stem, 'number': num, 'candidates': sorted(BHUTA_ALT[stem]),
                'note': BHUTA_ALT[stem][num], 'context_gated': True}
    if stem not in BHUTA_REVERSE:
        return None
    default = BHUTA_REVERSE[stem]
    alts = BHUTA_ALT.get(stem, {})
    num, note = default, None
    if alts and numeric:                     # a measuring context prefers the metrological reading
        num = sorted(alts)[0]
        note = alts[num]
    cands = sorted({default} | set(alts))
    return {'stem': stem, 'number': num, 'candidates': cands, 'note': note,
            'ambiguous': len(cands) > 1}


_TOKEN = re.compile(r"[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]+")


def _number_of(word, context=""):
    for v in strip_endings(word.lower()):
        bh = bhuta_lookup(v, context)
        if bh:
            return bh
    return None


def encode(n):
    """Integer -> number words, units first (right-to-left rule). Toolkit addition."""
    return " ".join(BHUTA_NUMBERS[int(d)][0] for d in reversed(str(int(n))))


def decode(text, context=""):
    """Number words -> integer, read right to left. Non-numeral tokens are skipped.
    A word whose value has several digits fills that many places as one group (tithi = 15 gives "15"),
    so bhū agni tithi = 1531 (the Rasasaṃketakalikā colophon, rsk 5.40). Returns None if none found."""
    ds = []
    for w in _TOKEN.findall(text.lower()):
        bh = _number_of(w, context)
        if bh and bh["number"] >= 0:
            ds.append(str(bh["number"]))
    if not ds:
        return None
    return int("".join(reversed(ds)))


def scan(text, min_run=3):
    """Per line: runs of >= min_run consecutive numeral words."""
    hits = []
    for ln, t in as_lines(text):
        toks = _TOKEN.findall(t.lower())
        run = []
        for w in toks + [None]:
            bh = _number_of(w, t) if w else None
            if bh:
                run.append((w, bh["number"]))
                continue
            if len(run) >= min_run:
                hits.append({"method": KEY, "line_start": ln, "line_end": ln,
                             "words": [r[0] for r in run], "values": [r[1] for r in run]})
            run = []
    return hits

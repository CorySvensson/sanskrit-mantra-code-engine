"""Kaṭapayādi (registry key: katapayadi).

Definition: the kaṭapayādi letter-numeral rule. Each consonant class starting at ka, ṭa, pa
and ya counts 1, 2, 3 ...; ña and na are 0; vowels alone are 0. Classical statement: the
Sadratnamālā of Śaṅkaravarman (1823) and the Kerala astronomical tradition (e.g. the
Karaṇapaddhati).

Ported from an earlier scanner: KATA_MAP, kata_digit (word-initial digit, as the pipeline
uses it), KNOWN_CONSTANTS and the forward/reversed constant match.

Toolkit additions (not in the project code, marked here): `encode` (digits to placeholder
syllables, one per digit, so the word-initial reading round-trips) and `scan` (per line,
looks for constants of length >= min_len in the stitched digit string).
A constant match is a coincidence check, not evidence of a hidden number by itself.
"""
from ..iast import as_lines, tokenize

KEY = "katapayadi"
NAME = "Kaṭapayādi"
HAS_SCANNER = True

KATA_MAP = [
    ('kh', 2), ('gh', 4), ('ch', 7), ('jh', 9),
    ('ṭh', 2), ('ḍh', 4), ('th', 7), ('dh', 9), ('ph', 2), ('bh', 4),
    ('ṭ', 1), ('ḍ', 3), ('ṇ', 5),
    ('t', 6), ('d', 8), ('n', 0),
    ('k', 1), ('g', 3), ('ṅ', 5),
    ('c', 6), ('j', 8), ('ñ', 0),
    ('p', 1), ('b', 3), ('m', 5),
    ('y', 1), ('r', 2), ('l', 3), ('v', 4),
    ('ś', 5), ('ṣ', 6), ('s', 7), ('h', 8),
]
VOWELS = set('aāiīuūṛṝḷḹeo')

KNOWN_CONSTANTS = {
    '314159': ('pi_6', 'pi to 6 digits'),
    '31416': ('pi_5r', 'pi to 5 digits rounded'),
    '3141': ('pi_4', 'pi to 4 digits'),
    '314': ('pi_3', 'pi to 3 digits'),
    '16180': ('phi_5', 'golden ratio to 5 digits'),
    '1618': ('phi_4', 'golden ratio to 4 digits'),
    '27182': ('e_5', 'e to 5 digits'),
    '2718': ('e_4', 'e to 4 digits'),
    '14142': ('sqrt2_5', 'sqrt(2) to 5 digits'),
    '1414': ('sqrt2_4', 'sqrt(2) to 4 digits'),
    '1732': ('sqrt3_4', 'sqrt(3) to 4 digits'),
    '2236': ('sqrt5_4', 'sqrt(5) to 4 digits'),
    '355113': ('pi_frac', '355/113 Zu Chongzhi approximation'),
    '25920': ('precession', 'traditional round figure for the precession cycle in years (72 x 360); the measured period is about 25,770 years'),
    '432000': ('kali_yuga', 'Kali Yuga in years'),
    '10800': ('rgveda', 'muhurtas in a year and the rows into which the Rgveda is rearranged (Satapatha Brahmana 10.4.2.20, 23); not the Rgveda verse count'),
    '86400': ('day_sec', 'seconds per day'),
    '108': ('sacred_108', 'sacred number 108'),
    '1008': ('sacred_1008', 'sacred number 1008'),
    '137': ('fine_struct', 'fine structure constant inverse'),
    '1836': ('proton_electron', 'proton/electron mass ratio'),
}


def kata_digit(word):
    w = word.lower().strip()
    if not w:
        return None
    if w[0] in VOWELS:
        return 0
    for cons, digit in KATA_MAP:
        if w.startswith(cons):
            return digit
    return None


def digits(text):
    """Word-initial kaṭapayādi digit string of a passage, as decode.py stitches it."""
    out = []
    for w in tokenize(text):
        d = kata_digit(w)
        if d is not None:
            out.append(str(d))
    return "".join(out)


def constant_matches(digit_str, min_len=1):
    """KNOWN_CONSTANTS found in the digit string, forward and reversed (decode.py logic)."""
    rev = digit_str[::-1]
    hits = []
    for const, (name, desc) in KNOWN_CONSTANTS.items():
        if len(const) < min_len:
            continue
        if const in digit_str:
            hits.append({'name': name, 'value': const, 'desc': desc, 'in': 'forward'})
        if const in rev:
            hits.append({'name': name, 'value': const, 'desc': desc, 'in': 'reversed'})
    return hits


# one representative consonant per digit (first in KATA_MAP order); toolkit addition
_REP = {}
for _c, _d in KATA_MAP:
    _REP.setdefault(_d, _c)


def encode(digit_str):
    """Digits -> space-separated placeholder words whose initial letters give those digits."""
    return " ".join(_REP[int(ch)] + "a" for ch in digit_str)


def decode(text):
    """Text -> word-initial digit string (same as `digits`)."""
    return digits(text)


def scan(text, min_len=5):
    """Per line: known constants (length >= min_len) in the word-initial digit string."""
    hits = []
    for ln, t in as_lines(text):
        ds = digits(t)
        for m in constant_matches(ds, min_len=min_len):
            hits.append({"method": KEY, "line_start": ln, "line_end": ln, "digits": ds, **m})
    return hits

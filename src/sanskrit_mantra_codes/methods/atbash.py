"""Ātbaś / sūrya-kalā mirror (registry key: atbash).

Definition: the mātṛkā is folded on itself, first letter paired with last (a <-> kṣa,
ā <-> ha ...). Registry source: Śāradātilaka sūrya-kalā system with Rāghavabhaṭṭa's
commentary. The 50-letter order below is the pipeline's working alphabet.

Ported from an earlier scanner: ATBASH_ALPHABET and ATBASH_MAP (unchanged). The map is an
involution, so encode and decode are the same function.
No standalone corpus scanner exists; the project runs this layer inside the decode pipeline
(on the stitched consensus letters), so `scan` is None here.
"""
KEY = "atbash"
NAME = "Ātbaś (Sūrya-kalā)"
HAS_SCANNER = False
scan = None

ATBASH_ALPHABET = [
    'a','ā','i','ī','u','ū','ṛ','ṝ','ḷ','ḹ','e','ai','o','au','aṃ','aḥ',
    'ka','kha','ga','gha','ṅa','ca','cha','ja','jha','ña',
    'ṭa','ṭha','ḍa','ḍha','ṇa','ta','tha','da','dha','na',
    'pa','pha','ba','bha','ma','ya','ra','la','va','śa','ṣa','sa','ha','kṣa'
]
ATBASH_MAP = {}
n_atb = len(ATBASH_ALPHABET)
for i, letter in enumerate(ATBASH_ALPHABET):
    ATBASH_MAP[letter] = ATBASH_ALPHABET[n_atb - 1 - i]


def encode(letters):
    """List of mātṛkā letters -> mirrored letters. Letters outside the alphabet pass through."""
    return [ATBASH_MAP.get(x, x) for x in letters]


decode = encode

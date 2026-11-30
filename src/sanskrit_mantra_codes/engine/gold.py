"""The frozen benchmark sets (stated plaintexts), loaded from data/gold/.

Gold v1 (144 items, frozen before the decoder was tuned; sha256 of the items is stored in the file):
  A. worked bīja derivations whose seed the text prints (Tantrābhidhāna bījābhidhāna and mantrārthābhidhāna,
     cut at each printed '|| bīja ||' label; Kaṅkālamālinī and Tripurā-stotra worked examples). Input = the raw
     phrase. 'leak' = the phrase literally contains the answer (the scorer strips that token first).
  B. code-word cribs: a text states term = letter (73). Input = the term.
  C. structural cases whose plaintext is printed: Tantrarāja vyatyasta verse (the commentary quotes the plaintext),
     Siddhasārasvata bhūtalipi order, Tirumantiram rotations, Dīkṣāprakāśa vidarbha, the kaṭapayādi π verse,
     the two Āryabhaṭa yuga numbers.
Errata (post-hoc label corrections; the frozen file is not edited): engine_gold_v1_errata.json.
Holdout v2: Prāṇatoṣiṇī letter-name blocks (31). Holdout v3: Merutantra editor brackets (149, split into
dev / test / inspect2 / final as items were viewed). Holdout v5: Phetkāriṇī editor parentheses (23).
"""
import hashlib, json
from . import data as _data


def _sha(items):
    return hashlib.sha256(json.dumps(items, ensure_ascii=False, sort_keys=True, indent=1).encode()).hexdigest()


def gold_v1(check=True):
    g = _data.json_file("gold", "engine_gold_v1.json")
    if check and _sha(g["items"]) != g["sha256"]:
        raise ValueError("gold v1 items do not match their frozen sha256")
    return g


def errata():
    return _data.json_file("gold", "engine_gold_v1_errata.json")


def gold_items(use_errata=False):
    """gold v1 items, optionally with the errata applied (relabelled items; dropped items removed)."""
    items = gold_v1()["items"]
    if use_errata:
        er = errata()["corrections"]
        items = [dict(i, accept=er[i["id"]]["now"]) if i["id"] in er and er[i["id"]]["now"] else i
                 for i in items if not (i["id"] in er and er[i["id"]]["now"] is None)]
    return items


def holdout(version):
    """'v2', 'v3' or 'v5' -> the frozen holdout dict."""
    return _data.json_file("gold", f"engine_holdout_{version}.json")


def tantrabhidhana_segments():
    """[(label, derivation text, reference)]: each bīja label of the Tantrābhidhāna bīja-name section with the
    text printed since the previous label."""
    return list(_data.nighantu_segments())

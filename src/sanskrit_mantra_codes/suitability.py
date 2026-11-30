"""Mantra suitability check.

The Śāradātilaka's siddha / sādhya / susiddha / ari check of a mantra against a person's
name (Śāradātilaka ch. 2 with Rāghavabhaṭṭa's commentary). Three methods from that passage,
reported side by side, because the text itself gives several:
  (B) four cells: the alphabet a ... ha is dealt in order into four cells; counting from the
      cell of the name's first letter to the cell of the mantra's letter gives 1 siddha,
      2 sādhya, 3 susiddha, 4 ari.
  (C) the sum rule: letters of mantra + name, divided by four; remainder 1 siddha, 2 sādhya,
      3 susiddha, 0 ari.
  (D) twelve spokes (Tattvasāgara, quoted by Rāghavabhaṭṭa): letters a ... ha without kṣa
      and the four "neuter" vowels ṛ ṝ ḷ ḹ on 12 spokes; 9,1,5 siddha; 6,10,2 sādhya;
      3,7,11 mitra; 4,8,12 ripu.
Excluded from counting: namaḥ, the praṇava (oṃ), and ṛ ṝ ḷ ḹ. Verdict rules for first and
last letters follow the Piṅgalāmata as quoted by Rāghavabhaṭṭa.

Logic unchanged from the study tool; `check` returns a dict instead of printing.
This reproduces the tradition's procedure for study. It says nothing about whether a
mantra "works".
"""
import re
import sys

VOW = ["a", "ā", "i", "ī", "u", "ū", "ṛ", "ṝ", "ḷ", "ḹ", "e", "ai", "o", "au", "aṃ", "aḥ"]
CONS = ["k", "kh", "g", "gh", "ṅ", "c", "ch", "j", "jh", "ñ", "ṭ", "ṭh", "ḍ", "ḍh", "ṇ", "t", "th", "d", "dh", "n",
        "p", "ph", "b", "bh", "m", "y", "r", "l", "v", "ś", "ṣ", "s", "h"]
MATRKA = VOW + CONS                                  # a ... ha (kṣa omitted, as a compound)
SANDHA = {"ṛ", "ṝ", "ḷ", "ḹ"}
CLASS4 = {1: "siddha", 2: "sādhya", 3: "susiddha", 0: "ari"}
SPOKE = {9: "siddha", 1: "siddha", 5: "siddha", 6: "sādhya", 10: "sādhya", 2: "sādhya",
         3: "mitra (susiddha)", 7: "mitra (susiddha)", 11: "mitra (susiddha)", 4: "ripu (ari)", 8: "ripu (ari)",
         12: "ripu (ari)"}


def letters(s):
    s = s.lower().replace("ṁ", "ṃ")
    s = re.sub(r"\boṃ\b|\bom\b", " ", s)
    s = re.sub(r"\bnama[ḥs]?\b|\bnamo\b", " ", s)
    s = re.sub(r"[^a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]", "", s)
    out, i = [], 0
    keys = sorted(set(VOW + CONS), key=len, reverse=True)
    while i < len(s):
        k = next((k for k in keys if s.startswith(k, i)), None)
        if k is None:
            i += 1; continue
        if k not in SANDHA:
            out.append(k)
        i += len(k)
    return out


def cell4(l):
    return MATRKA.index(l) % 4


def spoke12(l):
    seq = [x for x in MATRKA if x not in SANDHA]
    return seq.index(l) % 12


def verdict(first, last):
    bad = lambda c: c.startswith("ari") or c.startswith("ripu")
    if bad(first) or bad(last):
        return "reject (an enemy letter at the beginning or end; Piṅgalāmata in Rāghavabhaṭṭa)"
    if first.startswith("siddha") and last.startswith("siddha"):
        return "quickly effective (siddha at both ends; Piṅgalāmata in Rāghavabhaṭṭa)"
    if "susiddha" in first and "susiddha" in last:
        return "grants all desires (susiddha at both ends; Piṅgalāmata in Rāghavabhaṭṭa)"
    if first.startswith("sādhya") or last.startswith("sādhya"):
        return "needs extra japa (a sādhya letter at an end; Piṅgalāmata in Rāghavabhaṭṭa)"
    return "acceptable as given (Piṅgalāmata in Rāghavabhaṭṭa)"


def check(name, mantra):
    """name, mantra: IAST strings. Returns the three methods' classes and verdicts."""
    nm, mt = letters(name), letters(mantra)
    if not nm or not mt:
        raise ValueError("could not read the letters; use IAST")

    def b(l):
        d = (cell4(l) - cell4(nm[0])) % 4 + 1
        return CLASS4[d % 4 if d != 4 else 0]

    def dd(l):
        d = (spoke12(l) - spoke12(nm[0])) % 12 + 1
        return SPOKE[d]
    r = (len(mt) + len(nm)) % 4
    return {
        "name_letters": nm, "mantra_letters": mt,
        "four_cells": {"first": b(mt[0]), "last": b(mt[-1]), "verdict": verdict(b(mt[0]), b(mt[-1]))},
        "sum_rule": {"total": len(mt) + len(nm), "remainder": r, "class": CLASS4[r]},
        "twelve_spokes": {"first": dd(mt[0]), "last": dd(mt[-1]), "verdict": verdict(dd(mt[0]), dd(mt[-1]))},
        "note": "The methods can disagree; the text gives them as alternatives.",
    }


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2:
        print(__doc__); return 2
    try:
        res = check(argv[0], argv[1])
    except ValueError as e:
        print(e); return 1
    print(f"name letters:   {' '.join(res['name_letters'])}")
    print(f"mantra letters: {' '.join(res['mantra_letters'])}   (oṃ and namaḥ excluded)")
    fc, sr, ts = res["four_cells"], res["sum_rule"], res["twelve_spokes"]
    print(f"(B) four cells:    first = {fc['first']}; last = {fc['last']}; verdict: {fc['verdict']}")
    print(f"(C) sum rule:      total {sr['total']}; remainder {sr['remainder']} = {sr['class']}")
    print(f"(D) twelve spokes: first = {ts['first']}; last = {ts['last']}; verdict: {ts['verdict']}")
    print(res["note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

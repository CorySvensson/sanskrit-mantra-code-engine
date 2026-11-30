#!/usr/bin/env python3
"""Download the Monier-Williams Sanskrit-English Dictionary (Cologne Digital Sanskrit Lexicon, CC BY-SA 4.0) and
build the two files the engine reads:

  <dir>/headwords.txt   one headword per line (IAST, from each entry's key1; unique)
  <dir>/meanings.tsv    headword <TAB> one meaning (approximate plain-text rendering of each entry body)

<dir> is SMC_MW, else <cache>/mw (see sanskrit_mantra_codes.engine.data). The dictionary itself is not
redistributed by this package; credit: Cologne Digital Sanskrit Dictionaries, University of Cologne.

  python tools/fetch_mw.py                     # download mwxml.zip from Cologne
  python tools/fetch_mw.py --from-zip mwxml.zip   # use a copy you already have
"""
import argparse, io, os, re, sys, unicodedata, zipfile
import _paths  # noqa: F401
from sanskrit_mantra_codes.engine import data

URL = "https://www.sanskrit-lexicon.uni-koeln.de/scans/MWScan/2020/downloads/mwxml.zip"

# SLP1 -> IAST. L (ḻ) and | (ḻh) are left as written, which is how the engine's lexicon was built.
SLP1 = {"A": "ā", "I": "ī", "U": "ū", "f": "ṛ", "F": "ṝ", "x": "ḷ", "X": "ḹ", "E": "ai", "O": "au", "M": "ṃ", "H": "ḥ", "~": "ṁ",
        "K": "kh", "G": "gh", "N": "ṅ", "C": "ch", "J": "jh", "Y": "ñ", "w": "ṭ", "W": "ṭh", "q": "ḍ", "Q": "ḍh", "R": "ṇ",
        "T": "th", "D": "dh", "P": "ph", "B": "bh", "S": "ś", "z": "ṣ"}
def slp1_to_iast(s): return unicodedata.normalize("NFC", "".join(SLP1.get(c, c) for c in s))

ENTRY = re.compile(r"<(H\d[A-Z]?)>(.*?)</\1>", re.S)
KEY1 = re.compile(r"<key1>([^<]+)</key1>")
BODY = re.compile(r"<body>(.*?)</body>", re.S)
def body_text(b):
    b = re.sub(r"<lex>([^<]*)</lex>", r"(\1)", b)
    b = re.sub(r"<s>([^<]*)</s>", lambda m: slp1_to_iast(m.group(1)), b)
    b = re.sub(r"<[^>]+>", "", b)
    return re.sub(r"\s+", " ", b).strip()

def build(xml_text, out_dir):
    os.makedirs(out_dir, exist_ok=True); n = 0; seen = set()
    with open(os.path.join(out_dir, "headwords.txt"), "w", encoding="utf-8") as hw, \
         open(os.path.join(out_dir, "meanings.tsv"), "w", encoding="utf-8") as mn:
        for m in ENTRY.finditer(xml_text):
            k = KEY1.search(m.group(2))
            if not k: continue
            h = slp1_to_iast(k.group(1))
            if h not in seen:
                seen.add(h); hw.write(h + "\n"); n += 1
            b = BODY.search(m.group(2))
            if b:
                t = body_text(b.group(1)).replace("\t", " ")
                if t: mn.write(f"{h}\t{t}\n")
    return n

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from-zip", help="path to an existing mwxml.zip"); ap.add_argument("--out", default=data.mw_dir())
    a = ap.parse_args()
    if a.from_zip:
        raw = open(a.from_zip, "rb").read()
    else:
        import urllib.request
        print("downloading", URL, "...", flush=True)
        raw = urllib.request.urlopen(URL).read()
    z = zipfile.ZipFile(io.BytesIO(raw))
    name = next(n for n in z.namelist() if n.endswith("mw.xml"))
    n = build(z.read(name).decode("utf-8"), a.out)
    print(f"{n} headwords -> {a.out}")

if __name__ == "__main__":
    sys.exit(main())

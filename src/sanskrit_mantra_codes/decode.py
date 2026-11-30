"""Multi-layer decode pipeline for a Sanskrit passage.

Ported from an earlier scanner (the project's unified decoder). The decode logic is
unchanged: per-word lookup across every loaded tradition, consensus and trunk letters,
atbash, kaṭapayādi, bhūtasaṃkhyā (context-aware), dhātu / herb / mithuna / bīja table
lookups, the scripted structural layers (viparīta, varga reversal, ordinal position, the
atbash-then-viparīta chain), Monier-Williams segmentation, constant matching and the
per-tradition decode.

Changed for release:
  * `Codebook` is built from plain rows, not from a fixed database path. Use
    `sanskrit_mantra_codes.db.load_codebook(path)` to build it from a database that has
    `traditions` and `cipher_entries` tables (the bundled data/mantra_codes.sqlite), or
    `Codebook.from_rows(...)` with your own data.
  * `MWDict` (was MWDB) takes a headword set and an optional meaning map.
  * `parse_verses` accepts text as well as a file path.
  * The CLI needs `--db PATH` (or env SMC_DB) for codebook data; there is no default path.
No codebook data ships with this package. Codebooks belong to the dataset record.

What the output is: every layer, for every word, as a table. A layer being "active" means
at least one word matched; it does not mean the passage carries a hidden message. The
project's hygiene guards (cross-tradition convergence, cross-verse continuity, shuffle
controls) are needed before any reading is claimed.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .iast import tokenize
from .morph import _quick_variants, derive_forms, normalize_iast, smart_tokenize, strip_endings
from .methods.atbash import ATBASH_ALPHABET, ATBASH_MAP
from .methods.bhutasamkhya import BHUTA_ALT, BHUTA_NUMBERS, BHUTA_REVERSE, bhuta_lookup
from .methods.katapayadi import KATA_MAP, KNOWN_CONSTANTS, VOWELS, kata_digit

# A mantroddhāra cipher value is a Sanskrit varṇa / bīja string (optionally a
# poly-valent set joined by '/', e.g. 'truṃ/trauṃ/troṃ'). Tokens carrying a
# digit, '-', '|', '_' or whitespace are positional-index / element-class /
# parse-junk placeholders (svt_pancabhuta_* 'jala-5', svt_tara 'ext-51',
# vbk OCR scraps, st_50_kala 'nāda-upper'). They are legitimate inputs to
# their OWN structural/positional methods but are NOT phonemes and must not
# vote in the letter-substitution consensus; left unguarded they inject
# fabricated element-words (jala/agni/…) into the consensus of every verse
# corpus-wide.
_NON_PHONEME = re.compile(r'[0-9|_\s\-]')


def is_phoneme_letter(letter):
    if not letter:
        return False
    return not _NON_PHONEME.search(letter)


def normalize_letter(letter):
    """Slash-joined alternative readings (e.g. 'truṃ/trauṃ/troṃ') are ONE
    cipher slot, not three letters. Left raw they get stitched/segmented as
    literal letters and fabricate words (seen in Atharvaveda cross-verse
    reads). Collapse to the first alternative before any
    emit/stitch/segment. Single-letter values pass through untouched."""
    if letter and '/' in letter:
        return letter.split('/')[0].strip()
    return letter


class Codebook:
    """Cipher codebook data, loaded once (port of decode.py CipherDB).

    traditions: iterable of (id, key, name, method_type, family, entry_count)
    entries:    iterable of (term, letter, tradition_key, method_type, family)
    trunk:      iterable of (term, letter, family_count, families) with family_count >= 2

    `exclude_families`: families omitted from the cross-family consensus / trunk /
    per-word-tradition layers. Their entries stay in `trad_tables` so a per-tradition
    query still sees them (a cross-family contamination guard).
    """

    def __init__(self, traditions, entries, trunk=(), exclude_families=None):
        self.exclude_families = set(exclude_families or [])
        self.traditions = {}
        for row in traditions:
            self.traditions[row[0]] = {
                'id': row[0], 'key': row[1], 'name': row[2],
                'method': row[3], 'family': row[4], 'count': row[5]
            }
        self.trad_tables = defaultdict(dict)
        self.global_map = defaultdict(list)
        for term, letter, tkey, method, family in entries:
            letter = normalize_letter(letter)
            tl = term.lower().strip()
            self.trad_tables[tkey][tl] = letter
            if family in self.exclude_families:
                continue
            self.global_map[tl].append((tkey, letter, method, family))

        # Consensus (majority vote across traditions). Only phoneme-valued
        # entries vote; positional-index / element-class / parse-junk letter
        # values stay in trad_tables for their own methods but are barred
        # from the substitution consensus.
        self.consensus = {}
        for term, ents in self.global_map.items():
            ph = [e for e in ents if is_phoneme_letter(e[1])]
            if not ph:
                continue
            lc = Counter(e[1] for e in ph)
            top_letter, top_count = lc.most_common(1)[0]
            families = set(e[3] for e in ph if e[3])
            self.consensus[term] = {
                'letter': top_letter,
                'count': top_count,
                'total': len(ph),
                'families': families,
                'family_count': len(families),
                'is_trunk': len(families) >= 3,
            }

        # Conserved mappings (trunk keys)
        self.trunk = {}
        for term, letter, fc, fams in trunk:
            letter = normalize_letter(letter)
            if term not in self.trunk or fc > self.trunk[term]['family_count']:
                self.trunk[term] = {'letter': letter, 'family_count': fc, 'families': fams}

    @classmethod
    def from_tables(cls, tables, exclude_families=None):
        """Simple form: {tradition_key: {term: letter}}. Each key is its own family.
        The trunk is computed as terms mapped to the same letter by >= 2 families."""
        trads, entries = [], []
        for i, (tkey, table) in enumerate(sorted(tables.items()), 1):
            trads.append((i, tkey, tkey, 'mantroddhara', tkey, len(table)))
            for term, letter in table.items():
                entries.append((term, letter, tkey, 'mantroddhara', tkey))
        agg = defaultdict(set)
        for term, letter, tkey, _m, fam in entries:
            agg[(term.lower().strip(), letter)].add(fam)
        trunk = [(t, l, len(f), ",".join(sorted(f))) for (t, l), f in agg.items() if len(f) >= 2]
        return cls(trads, entries, trunk, exclude_families=exclude_families)

    def lookup_word(self, word, context=''):
        """Look up a word across ALL cipher methods. Returns full result dict."""
        base_variants = strip_endings(word)
        derived = derive_forms(word)
        variants = list(dict.fromkeys(base_variants + derived))
        result = {
            'word': word,
            'variants_tried': variants,
            'consensus': None,
            'trunk': None,
            'traditions': [],
            'families_hit': set(),
            'bhutasamkhya': None,
            'katapayadi': kata_digit(word),
            'atbash': None,
        }

        for v in variants:
            # Consensus mantroddhara
            if v in self.consensus and not result['consensus']:
                c = self.consensus[v]
                result['consensus'] = {
                    'stem': v, 'letter': c['letter'],
                    'traditions': c['count'], 'family_count': c['family_count'],
                    'families': list(c['families']), 'is_trunk': c['is_trunk'],
                }
                if result['consensus']['letter'] in ATBASH_MAP:
                    result['atbash'] = ATBASH_MAP[result['consensus']['letter']]

            # Trunk key
            if v in self.trunk and not result['trunk']:
                t = self.trunk[v]
                result['trunk'] = {
                    'stem': v, 'letter': t['letter'],
                    'family_count': t['family_count'], 'families': t['families'],
                }

            # All tradition hits
            if v in self.global_map:
                for tkey, letter, method, family in self.global_map[v]:
                    result['traditions'].append({
                        'stem': v, 'tradition': tkey, 'letter': letter,
                        'method': method, 'family': family,
                    })
                    if family:
                        result['families_hit'].add(family)

            # Bhutasamkhya (context-aware; see BHUTA_ALT / bhuta_lookup)
            if result['bhutasamkhya'] is None:
                bh = bhuta_lookup(v, context)
                if bh:
                    result['bhutasamkhya'] = bh

        # Specialized single-tradition methods
        for method_key in ['dhatu', 'varnaushadhi', 'mithuna']:
            if method_key in self.trad_tables:
                table = self.trad_tables[method_key]
                for v in variants:
                    if v in table:
                        result[method_key] = {'stem': v, 'letter': table[v]}
                        break

        # Bija compound
        for bija_trad in ['devirahasya-uddharakosa', 'dr-uk2-bija']:
            if bija_trad in self.trad_tables:
                table = self.trad_tables[bija_trad]
                for v in variants:
                    if v in table:
                        if 'bija' not in result or result.get('bija') is None:
                            result['bija'] = {'stem': v, 'syllable': table[v], 'tradition': bija_trad}
                        break

        result['families_hit'] = list(result['families_hit'])
        return result



class MWDict:
    """Monier-Williams lookup (port of decode.py MWDB) over a headword set you supply."""

    def __init__(self, headwords=(), meanings=None):
        self.headwords = {h.lower() for h in headwords if h and len(h) >= 2}
        self.meanings = {k.lower(): v[:300] for k, v in (meanings or {}).items() if k and v}

    def lookup(self, word):
        """Get first MW meaning for a word."""
        w = word.lower().strip()
        if w in self.meanings:
            return self.meanings[w]
        for v in strip_endings(w):
            if v in self.meanings:
                return self.meanings[v]
        return None

    def segment(self, letter_string, min_len=2):
        """Find all valid Sanskrit words as substrings of a decoded letter string.
        Uses greedy longest-match from left to right."""
        s = letter_string.lower().strip()
        if len(s) < min_len:
            return []
        words = []
        i = 0
        while i < len(s):
            best = None
            for end in range(min(len(s), i + 12), i + min_len - 1, -1):
                candidate = s[i:end]
                if candidate in self.headwords:
                    best = candidate
                    break
            if best:
                meaning = self.meanings.get(best, '')
                words.append({'word': best, 'pos': i, 'len': len(best), 'meaning': meaning[:200]})
                i += len(best)
            else:
                i += 1
        return words

    def find_all_words(self, letter_string, min_len=2):
        """Find ALL valid Sanskrit words anywhere in the string (not just greedy)."""
        s = letter_string.lower().strip()
        words = []
        for i in range(len(s)):
            for end in range(i + min_len, min(len(s) + 1, i + 15)):
                candidate = s[i:end]
                if candidate in self.headwords:
                    meaning = self.meanings.get(candidate, '')
                    words.append({'word': candidate, 'pos': i, 'len': len(candidate), 'meaning': meaning[:200]})
        return words




def parse_verses(filepath=None, text=None):
    """Parse a text file (or a text string) into verses. Handles dandas, GRETIL //, and fallback."""
    verses = []
    current = []
    ref = "?"
    ln = 0
    if text is None:
        text = Path(filepath).read_text(encoding='utf-8')
    lines = text.splitlines()

    # GRETIL leading-parenthetical-ref format: "(AVŚ_1,1.1a) text |"
    # Shared by the Vedic plaintext corpus (Ṛg/Sāma/Atharva/Yajur). One verse
    # = one mantra, accumulated across pāda lines until the "||N||" close. Ref
    # normalized to mantra level (pāda letter dropped: AVŚ_1,1.1a -> AVŚ_1,1.1).
    LEAD_REF = re.compile(r'^\(([^)]+?)\)\s*(.*)')
    lead = sum(1 for line in lines[:50]
               if LEAD_REF.match(line.strip())) >= 5

    if lead:
        cur_ref = '?'
        cur_start = 1
        for raw in lines:
            ln += 1
            line = raw.strip()
            if not line or line.startswith('%'):
                continue
            m = LEAD_REF.match(line)
            if not m:
                if current:
                    current.append(line)
                continue
            raw_ref, text = m.group(1), m.group(2).strip()
            verse_ref = re.sub(r'([0-9])[a-z]$', r'\1', raw_ref.strip())
            if not current:
                cur_start = ln
            current.append(text)
            cur_ref = verse_ref
            if re.search(r'\|\|\s*\d+\s*\|\||\|\|\d+\|\||॥', line):
                verses.append({'ref': cur_ref,
                                'text': ' '.join(current),
                                'line_start': cur_start, 'line_end': ln})
                current = []
        if current:
            verses.append({'ref': cur_ref, 'text': ' '.join(current),
                            'line_start': cur_start, 'line_end': ln})
        return verses

    # GRETIL Sāmaveda / vedicreserve numeric-prefix format. Verses run
    # together on long prapāṭhaka lines, each verse-pāda anchored by a
    # "<book> <chapter> <section> <NNNNx>" numeric ref, hemistichs split by
    # " . ", verse closed by " .. " then a running global serial. Neither
    # the leading-paren nor the trailing-// branch sees it; the danda
    # fallback mis-merges (no | or ||). One mantra = all pādas sharing
    # (b,c,s,num); ref normalised to "sv_<b>,<c>.<s>_<num>".
    fulltext = '\n'.join(lines)
    SV_ANCHOR = re.compile(r'(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{3,4})([a-z])\b')
    sv_anchors = list(SV_ANCHOR.finditer(fulltext))
    if len(sv_anchors) >= 20:
        recs = []
        for i, m in enumerate(sv_anchors):
            b, c, s, num, pada = m.groups()
            seg_start = m.end()
            seg_end = sv_anchors[i + 1].start() if i + 1 < len(sv_anchors) else len(fulltext)
            seg = fulltext[seg_start:seg_end]
            # drop the trailing " .. <serial>" and any stray danda dots
            seg = re.split(r'\.\.\s*\d+', seg)[0]
            seg = seg.replace('..', ' ').replace(' . ', ' ').strip(" .\n")
            if not seg:
                continue
            key = f"sv_{b},{c}.{s}_{num}"
            recs.append((key, seg))
        # merge consecutive pādas sharing the same normalised ref
        merged = {}
        order = []
        for key, seg in recs:
            if key not in merged:
                merged[key] = []
                order.append(key)
            merged[key].append(seg)
        for key in order:
            txt = ' '.join(merged[key])
            verses.append({'ref': key, 'text': txt,
                            'line_start': 0, 'line_end': 0})
        return verses

    # Taittirīya Saṁhitā (one common e-text layout): leading per-line serial
    # integers, mantra closed by "|| <pratīka phrase> || K| P| A||" (kāṇḍa|
    # prapāṭhaka| anuvāka). No (), no //; the danda fallback mis-splits on
    # the many internal "||". One mantra = text between consecutive closing
    # markers; ref normalised to "TS_<K>,<P>.<A>".
    TS_CLOSE = re.compile(
        r'\|\|\s*[^|]*\|\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\|')
    ts_marks = list(TS_CLOSE.finditer(fulltext))
    if len(ts_marks) >= 20:
        prev_end = 0
        for m in ts_marks:
            K, P, A = m.groups()
            seg = fulltext[prev_end:m.start()]
            prev_end = m.end()
            # strip leading line-serial integers + danda pipes/newlines
            seg = re.sub(r'(?m)^\s*\d+\s+', ' ', seg)
            seg = seg.replace('||', ' ').replace('|', ' ')
            seg = re.sub(r'\s+', ' ', seg).strip()
            if seg:
                verses.append({'ref': f"TS_{K},{P}.{A}", 'text': seg,
                                'line_start': 0, 'line_end': 0})
        return verses

    # GRETIL trailing-ref padapāṭha / saṃhitāpāṭha: "word | word ... // rv_1,1.1 //"
    # (Ṛgveda Aufrecht saṃhitā + padapāṭha). The text-sigil is lowercase so
    # the generic gretil detector below (which requires [A-Z]) misses it,
    # and the danda fallback mis-merges because '|' is the padapāṭha word
    # separator, not a verse close. One mantra per "// <sigil>_M,S.V //";
    # '//N//.' are aṣṭaka/adhyāya markers (skip); "-rv_1:1/1- (rv_1,1)"
    # sūkta headers are stripped to their text tail. '|' word-separators are
    # left in place (the tokenizer splits on them).
    TRAIL_REF = re.compile(r'//\s*([a-zŚśA-Z]{1,6}_[\d,.]+)\s*//')
    trail = sum(1 for line in lines[:200] if TRAIL_REF.search(line)) >= 5
    if trail:
        for raw in lines:
            ln += 1
            line = raw.strip()
            if not line or line.startswith('%') or line.startswith('#'):
                continue
            # strip sūkta-header prefix "-rv_1:1/1- (rv_1,1) " if present
            line = re.sub(r'^-\S+-\s*(?:\([^)]*\)\s*)?', '', line).strip()
            if not line:
                continue
            if re.match(r'^//\s*\d+\s*//', line):  # //13//. aṣṭaka marker
                continue
            m = TRAIL_REF.search(line)
            if m:
                ref = m.group(1)
                text = line[:m.start()].strip()
                if text:
                    current.append(text)
                if current:
                    verses.append({'ref': ref, 'text': ' '.join(current),
                                   'line_start': ln - len(current) + 1,
                                   'line_end': ln})
                    current = []
            else:
                current.append(line)
        if current:
            verses.append({'ref': ref, 'text': ' '.join(current),
                           'line_start': ln - len(current) + 1, 'line_end': ln})
        return verses

    # Detect GRETIL format (// markers)
    gretil = any('//' in line and re.search(r'[A-Z][a-z]*_\d', line) for line in lines[:50])

    if gretil:
        for raw in lines:
            ln += 1
            line = raw.strip()
            if not line or line.startswith('%'):
                continue
            rm = re.search(r'//\s*(\S+)', line)
            if rm:
                ref = rm.group(1)
                text = line[:rm.start()].strip()
                if current:
                    current.append(text)
                    verses.append({'ref': ref, 'text': ' '.join(current),
                                   'line_start': ln - len(current) + 1, 'line_end': ln})
                    current = []
                elif text:
                    verses.append({'ref': ref, 'text': text,
                                   'line_start': ln, 'line_end': ln})
            else:
                current.append(line)
    else:
        for raw in lines:
            ln += 1
            line = raw.strip()
            if not line:
                continue
            rm = re.search(r'(\d+[.\s/]+\d+)', line)
            danda = '||' in line or '॥' in line or line.endswith('|')
            if danda:
                current.append(line)
                if rm:
                    ref = rm.group(1).strip()
                verses.append({'ref': ref, 'text': ' '.join(current),
                               'line_start': ln - len(current) + 1, 'line_end': ln})
                current = []
            else:
                current.append(line)
                if rm:
                    ref = rm.group(1).strip()
        if current:
            verses.append({'ref': ref, 'text': ' '.join(current),
                           'line_start': ln - len(current) + 1, 'line_end': ln})

    if len(verses) < 3:
        verses = []
        for i in range(0, len(lines), 4):
            chunk = ' '.join(l.strip() for l in lines[i:i+4] if l.strip())
            if chunk:
                verses.append({'ref': f"L{i+1}", 'text': chunk,
                               'line_start': i+1, 'line_end': min(i+4, len(lines))})
    return verses


# ===== CORE DECODE =====

def decode_verse(text, cipher_db, mw_db):
    """Full multi-layer decode of a single verse/passage. Returns rich result dict."""
    known = set(cipher_db.global_map.keys()) | set(cipher_db.trunk.keys()) | \
            set(BHUTA_REVERSE.keys()) | mw_db.headwords
    words = smart_tokenize(text, known)
    if not words:
        return None

    word_results = []
    for w in words:
        wr = cipher_db.lookup_word(w, context=text)
        wr['mw_meaning'] = mw_db.lookup(w)
        word_results.append(wr)

    # Stitch consensus letters
    cons_letters = []
    for wr in word_results:
        if wr['consensus']:
            cons_letters.append(wr['consensus']['letter'])
        else:
            cons_letters.append('')
    cons_str = ''.join(l for l in cons_letters if l)

    # Stitch trunk-only letters
    trunk_letters = []
    for wr in word_results:
        if wr['trunk']:
            trunk_letters.append(wr['trunk']['letter'])
    trunk_str = ''.join(trunk_letters)

    # Atbash of consensus
    atbash_letters = []
    for l in cons_letters:
        if l and l in ATBASH_MAP:
            atbash_letters.append(ATBASH_MAP[l])
        elif l:
            atbash_letters.append(l)
    atbash_str = ''.join(l for l in atbash_letters if l)

    # Katapayadi
    kata_digits = []
    for wr in word_results:
        if wr['katapayadi'] is not None:
            kata_digits.append(str(wr['katapayadi']))
    kata_str = ''.join(kata_digits)
    kata_rev = kata_str[::-1]

    # Bhutasamkhya
    bhuta_parts = []
    for wr in word_results:
        if wr['bhutasamkhya']:
            bhuta_parts.append(wr['bhutasamkhya'])

    # Per-family letter sequences. Same phoneme guard as the substitution
    # consensus: an earlier fix was consensus-
    # scoped only, so positional-index / element-class tokens (svt_pancabhuta
    # 'jala-3'/'agni-1', tantrabhidhana positional '20') still leaked into
    # the family-layer stitch (~30% svt, ~2.7% tantrabhidhana) and fabricated
    # element-words. Bar non-phoneme letters here too; a family with no
    # phoneme letter for a word contributes nothing for that word.
    family_sequences = defaultdict(list)
    for wr in word_results:
        fam_letters = defaultdict(list)
        for t in wr['traditions']:
            if t['family'] and is_phoneme_letter(t['letter']):
                fam_letters[t['family']].append(t['letter'])
        for fam, letters in fam_letters.items():
            lc = Counter(letters)
            family_sequences[fam].append(lc.most_common(1)[0][0])

    # ===== STRUCTURAL / CLASS-B TRANSFORMS (deterministic, scripted) =====
    # Operate on the ordered list of non-empty consensus letter-tokens.
    cl = [l for l in cons_letters if l]
    # viparīta: whole-sequence reversal (Devīrahasya Paṭala 5).
    viparita_str = ''.join(reversed(cl))
    # varga_reversal: intra-varga pairwise swap (Prāṇatoṣiṇī nyāsa order): ka<->kha,
    # ga<->gha (ṅa fixed) per sparśa varga; non-varga letters unchanged.
    _VARGAS = [('ka','kha','ga','gha','ṅa'), ('ca','cha','ja','jha','ña'),
               ('ṭa','ṭha','ḍa','ḍha','ṇa'), ('ta','tha','da','dha','na'),
               ('pa','pha','ba','bha','ma')]
    _VR = {}
    for g in _VARGAS:
        _VR[g[0]], _VR[g[1]] = g[1], g[0]
        _VR[g[2]], _VR[g[3]] = g[3], g[2]
        _VR[g[4]] = g[4]
    vargarev_str = ''.join(_VR.get(l, l) for l in cl)
    # ordinal_position: nth content word -> nth mātṛkā letter (man_full
    # table). Independent of the substitution layer.
    ordinal_str = ''.join(
        ATBASH_ALPHABET[(i) % len(ATBASH_ALPHABET)]
        for i in range(len(word_results)))
    # NOTE: bhutalipi (9-group permutation) + positional_grid (5x10
    # coordinate) are NOT scripted here; they need their exact source
    # tables (Śrīvidyārṇava M00217 / mātṛkā grid). Implementing them from
    # memory would silently corrupt the exhaustive sweep; they remain the
    # analytical-pass + next-scripted item. decode.py scripted-structural =
    # viparīta, varga_reversal, ordinal_position.

    # MW segmentation of decoded strings (incl. structural + nested/chained)
    cons_mw = mw_db.find_all_words(cons_str, min_len=2) if cons_str else []
    trunk_mw = mw_db.find_all_words(trunk_str, min_len=2) if trunk_str else []
    viparita_mw = mw_db.find_all_words(viparita_str, min_len=3) if viparita_str else []
    vargarev_mw = mw_db.find_all_words(vargarev_str, min_len=3) if vargarev_str else []
    ordinal_mw = mw_db.find_all_words(ordinal_str, min_len=3) if ordinal_str else []
    # Nested / chained (meta-game #9): feed one layer's output into the next.
    chain_atbash_vip = ''.join(reversed(
        [ATBASH_MAP.get(l, l) for l in cl]))
    chain_mw = mw_db.find_all_words(chain_atbash_vip, min_len=3) if chain_atbash_vip else []
    atbash_mw = mw_db.find_all_words(atbash_str, min_len=2) if atbash_str else []

    # Katapayadi constant matching
    kata_constants = []
    for const_str_key, (name, desc) in KNOWN_CONSTANTS.items():
        if const_str_key in kata_str:
            kata_constants.append({'name': name, 'value': const_str_key, 'desc': desc, 'in': 'forward'})
        if const_str_key in kata_rev:
            kata_constants.append({'name': name, 'value': const_str_key, 'desc': desc, 'in': 'reversed'})

    # Checksum detection: ANY MW-valid word in the decoded strings (not just 13 hardcoded)
    checksums = []
    for mw_hit in cons_mw:
        if mw_hit['len'] >= 3:
            checksums.append({'word': mw_hit['word'], 'meaning': mw_hit['meaning'],
                              'source': 'consensus', 'pos': mw_hit['pos'], 'len': mw_hit['len']})
    for mw_hit in atbash_mw:
        if mw_hit['len'] >= 3:
            checksums.append({'word': mw_hit['word'], 'meaning': mw_hit['meaning'],
                              'source': 'atbash', 'pos': mw_hit['pos'], 'len': mw_hit['len']})

    # Specialized method strings
    dhatu_str = ''.join(wr.get('dhatu', {}).get('letter', '') for wr in word_results if wr.get('dhatu'))
    herb_str = ''.join(wr.get('varnaushadhi', {}).get('letter', '') for wr in word_results if wr.get('varnaushadhi'))
    mithuna_str = ''.join(wr.get('mithuna', {}).get('letter', '') for wr in word_results if wr.get('mithuna'))
    bija_str = ''.join(wr.get('bija', {}).get('syllable', '') for wr in word_results if wr.get('bija'))

    # Layer activity summary
    active_layers = []
    if cons_str: active_layers.append('mantroddhara')
    if trunk_str: active_layers.append('trunk_keys')
    if kata_str: active_layers.append('katapayadi')
    if bhuta_parts: active_layers.append('bhutasamkhya')
    if atbash_str and atbash_str != cons_str: active_layers.append('atbash')
    if dhatu_str: active_layers.append('dhatu')
    if herb_str: active_layers.append('herb')
    if mithuna_str: active_layers.append('mithuna')
    if bija_str: active_layers.append('bija')
    if viparita_mw: active_layers.append('viparita')
    if vargarev_mw: active_layers.append('varga_reversal')
    if ordinal_mw: active_layers.append('ordinal_position')
    if chain_mw: active_layers.append('chain_atbash_viparita')

    return {
        'viparita_letters': viparita_str,
        'viparita_mw_words': viparita_mw,
        'vargarev_letters': vargarev_str,
        'vargarev_mw_words': vargarev_mw,
        'ordinal_letters': ordinal_str,
        'ordinal_mw_words': ordinal_mw,
        'chain_atbash_viparita': chain_atbash_vip,
        'chain_mw_words': chain_mw,
        'text': text,
        'word_count': len(words),
        'words': word_results,
        'consensus_letters': cons_str,
        'consensus_hits': sum(1 for l in cons_letters if l),
        'trunk_letters': trunk_str,
        'trunk_hits': sum(1 for wr in word_results if wr['trunk']),
        'atbash_letters': atbash_str,
        'katapayadi': kata_str,
        'katapayadi_reversed': kata_rev,
        'kata_constants': kata_constants,
        'bhutasamkhya': bhuta_parts,
        'dhatu': dhatu_str,
        'herb': herb_str,
        'mithuna': mithuna_str,
        'bija': bija_str,
        'family_sequences': {k: ''.join(v) for k, v in family_sequences.items()},
        'consensus_mw_words': cons_mw,
        'trunk_mw_words': trunk_mw,
        'atbash_mw_words': atbash_mw,
        'checksums': checksums,
        'active_layers': active_layers,
        'cipher_density': sum(1 for l in cons_letters if l) / len(words) if words else 0,
        'trunk_density': sum(1 for wr in word_results if wr['trunk']) / len(words) if words else 0,
    }


# ===== PER-TRADITION DECODE =====

def decode_verse_per_tradition(text, cipher_db, mw_db, min_hits=1):
    """Decode through each tradition independently. Returns per-tradition results."""
    known = set(cipher_db.global_map.keys()) | set(cipher_db.trunk.keys()) | \
            set(BHUTA_REVERSE.keys()) | mw_db.headwords
    words = smart_tokenize(text, known)
    if not words:
        return []
    word_variants = [(w, strip_endings(w)) for w in words]

    results = []
    for tkey, table in cipher_db.trad_tables.items():
        letters = []
        hits = 0
        for word, variants in word_variants:
            matched = False
            for v in variants:
                if v in table:
                    letters.append(table[v])
                    hits += 1
                    matched = True
                    break
            if not matched:
                letters.append('')
        if hits >= min_hits:
            letter_str = ''.join(l for l in letters if l)
            mw_words = mw_db.find_all_words(letter_str, min_len=2) if letter_str else []
            tinfo = None
            for t in cipher_db.traditions.values():
                if t['key'] == tkey:
                    tinfo = t
                    break
            results.append({
                'tradition': tkey,
                'family': tinfo['family'] if tinfo else '',
                'method': tinfo['method'] if tinfo else '',
                'letters': letter_str,
                'hits': hits,
                'density': hits / len(words),
                'mw_words': mw_words,
                'word_map': [(word, letters[i]) for i, (word, _) in enumerate(word_variants) if letters[i]],
            })
    results.sort(key=lambda r: r['hits'], reverse=True)
    return results


# ===== FORMATTING =====

def format_verse_md(ref, result, trad_results=None):
    """Format a single verse decode as readable markdown."""
    lines = []
    lines.append(f"### {ref}")
    lines.append(f"**Sanskrit:** {result['text'][:300]}")
    lines.append(f"**Words:** {result['word_count']} | **Cipher density:** {result['cipher_density']:.0%} | "
                 f"**Trunk density:** {result['trunk_density']:.0%}")
    lines.append(f"**Active layers:** {', '.join(result['active_layers'])}")
    lines.append("")

    # Word-by-word table
    lines.append("| # | Word | MW Meaning | Consensus | Trunk | Families | Bhutasamkhya | Kata |")
    lines.append("|---|------|-----------|-----------|-------|----------|-------------|------|")
    for i, wr in enumerate(result['words'], 1):
        mw = (wr.get('mw_meaning') or '')[:60]
        cons = wr['consensus']['letter'] if wr['consensus'] else ''
        trunk = ''
        if wr['trunk']:
            trunk = f"{wr['trunk']['letter']} ({wr['trunk']['family_count']}fam)"
        fams = ', '.join(wr.get('families_hit', []))[:30]
        bhuta = ''
        if wr['bhutasamkhya']:
            bhuta = f"{wr['bhutasamkhya']['stem']}={wr['bhutasamkhya']['number']}"
        kata = str(wr['katapayadi']) if wr['katapayadi'] is not None else ''
        lines.append(f"| {i} | {wr['word']} | {mw} | {cons} | {trunk} | {fams} | {bhuta} | {kata} |")
    lines.append("")

    # Decoded strings
    if result['consensus_letters']:
        lines.append(f"**Consensus decode:** {result['consensus_letters']}")
    if result['trunk_letters']:
        lines.append(f"**Trunk decode:** {result['trunk_letters']}")
    if result['atbash_letters']:
        lines.append(f"**Atbash:** {result['atbash_letters']}")
    if result['katapayadi']:
        lines.append(f"**Katapayadi:** {result['katapayadi']} (reversed: {result['katapayadi_reversed']})")
    if result['bhutasamkhya']:
        bhuta_display = ', '.join(f"{b['stem']}={b['number']}" for b in result['bhutasamkhya'])
        lines.append(f"**Bhutasamkhya:** {bhuta_display}")
    if result['dhatu']:
        lines.append(f"**Dhatu:** {result['dhatu']}")
    if result['herb']:
        lines.append(f"**Herb cipher:** {result['herb']}")
    if result['mithuna']:
        lines.append(f"**Mithuna:** {result['mithuna']}")
    if result['bija']:
        lines.append(f"**Bija:** {result['bija']}")
    lines.append("")

    # Per-family sequences
    if result['family_sequences']:
        lines.append("**Per-family decode:**")
        for fam, seq in sorted(result['family_sequences'].items(), key=lambda x: len(x[1]), reverse=True):
            if seq:
                lines.append(f"  - {fam}: {seq}")
        lines.append("")

    # MW words found in decoded output
    if result['consensus_mw_words']:
        lines.append("**MW words in consensus decode:**")
        for mw in result['consensus_mw_words']:
            lines.append(f"  - **{mw['word']}** (pos {mw['pos']}, len {mw['len']}): {mw['meaning'][:150]}")
        lines.append("")

    if result['atbash_mw_words']:
        lines.append("**MW words in atbash decode:**")
        for mw in result['atbash_mw_words']:
            lines.append(f"  - **{mw['word']}** (pos {mw['pos']}, len {mw['len']}): {mw['meaning'][:150]}")
        lines.append("")

    if result['kata_constants']:
        lines.append("**Katapayadi constant matches:**")
        for kc in result['kata_constants']:
            lines.append(f"  - {kc['name']} ({kc['value']}) [{kc['in']}]: {kc['desc']}")
        lines.append("")

    if result['checksums']:
        lines.append("**Checksum words (3+ letter MW words in decoded output):**")
        seen = set()
        for cs in result['checksums']:
            key = f"{cs['source']}:{cs['word']}"
            if key not in seen:
                seen.add(key)
                lines.append(f"  - [{cs['source']}] **{cs['word']}**: {cs['meaning'][:150]}")
        lines.append("")

    # Top traditions
    if trad_results:
        top = [t for t in trad_results if t['hits'] >= 2][:10]
        if top:
            lines.append("**Top traditions (2+ hits):**")
            for t in top:
                mw_summary = ', '.join(f"{m['word']}" for m in t['mw_words'][:3]) if t['mw_words'] else 'none'
                lines.append(f"  - **{t['tradition']}** ({t['family']}): {t['letters']} "
                             f"({t['hits']} hits, {t['density']:.0%}) MW: {mw_summary}")
            lines.append("")

    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def format_passage_md(verses_decoded, source_info=""):
    """Format multi-verse decode with cross-verse analysis."""
    lines = []
    lines.append(f"# Full Cipher Decode{': ' + source_info if source_info else ''}")
    lines.append("")
    lines.append(f"**Verses:** {len(verses_decoded)}")
    lines.append("**Method coverage:** substitution layers over every loaded codebook "
                 "(mantroddhāra consensus, trunk, atbash, kaṭapayādi forward and reversed, "
                 "bhūtasaṃkhyā, dhātu, herb, mithuna, bīja) and the scripted structural layers "
                 "(viparīta, varga reversal, ordinal position, atbash-then-viparīta chain). "
                 "Not scripted here: positional grid, varadā semantic, varga element "
                 "constraint, bhūtalipi, and the methods with their own scanners "
                 "(see METHODS.md).")
    lines.append("")

    # Summary table
    lines.append("## Summary")
    lines.append("")
    lines.append("| Ref | Words | Density | Trunk | Active Layers | Decoded Words | Key Finding |")
    lines.append("|-----|-------|---------|-------|---------------|--------------|-------------|")
    for tup in verses_decoded:
        ref, result = tup[0], tup[1]
        density = f"{result['cipher_density']:.0%}"
        trunk = f"{result['trunk_density']:.0%}"
        layers = ', '.join(result['active_layers'][:3])
        decoded = ', '.join(m['word'] for m in (result.get('consensus_mw_words') or [])[:2]) or '-'
        checksums = ', '.join(c['word'] for c in (result.get('checksums') or [])[:2]) or '-'
        lines.append(f"| {ref} | {result['word_count']} | {density} | {trunk} | {layers} | {decoded} | {checksums} |")
    lines.append("")

    # Cross-verse consensus continuity
    all_cons = ''.join(r['consensus_letters'] for r in (t[1] for t in verses_decoded))
    if all_cons:
        lines.append("## Cross-Verse Decoded Strings")
        lines.append("")
        lines.append(f"**Full consensus sequence:** {all_cons}")
        all_trunk = ''.join(r['trunk_letters'] for r in (t[1] for t in verses_decoded))
        if all_trunk:
            lines.append(f"**Full trunk sequence:** {all_trunk}")
        all_kata = ''.join(r['katapayadi'] for r in (t[1] for t in verses_decoded))
        if all_kata:
            lines.append(f"**Full katapayadi:** {all_kata}")
        lines.append("")

    # Per-verse detail
    lines.append("## Verse-by-Verse Decode")
    lines.append("")
    for tup in verses_decoded:
        ref, result, trad_results = tup[0], tup[1], tup[2]
        lines.append(format_verse_md(ref, result, trad_results))

    return "\n".join(lines)


# ===== MAIN =====



# ===== CLI =====

def main(argv=None):
    parser = argparse.ArgumentParser(prog='smc-decode', description='Multi-layer cipher decoder')
    parser.add_argument('text', nargs='?', help='Sanskrit text to decode (inline, IAST)')
    parser.add_argument('--file', '-f', help='Input file path')
    parser.add_argument('--verse', '-v', help='Specific verse ref to decode from file')
    parser.add_argument('--db', default=os.environ.get('SMC_DB'),
                        help='SQLite database with traditions + cipher_entries tables (or env SMC_DB; default: the bundled data/mantra_codes.sqlite)')
    parser.add_argument('--out', '-o', help='Output file path (markdown)')
    parser.add_argument('--json', action='store_true', help='Output JSON instead of markdown')
    parser.add_argument('--traditions', '-t', action='store_true', help='Include per-tradition decode')
    parser.add_argument('--exclude-family', default='',
                        help='Comma-separated families to exclude from the cross-family layers')
    args = parser.parse_args(argv)
    if not args.text and not args.file:
        parser.error("Provide either inline text or --file")
    from .db import load_codebook, load_mwdict, default_db
    if not args.db:
        args.db = default_db()
    if not args.db:
        parser.error("--db (or SMC_DB) is required: build the bundled database with tools/csv_to_sqlite.py")
    excluded = {f.strip() for f in args.exclude_family.split(',') if f.strip()}
    cipher_db = load_codebook(args.db, exclude_families=excluded)
    mw_db = load_mwdict(args.db)
    if args.text:
        result = decode_verse(args.text, cipher_db, mw_db)
        trad = decode_verse_per_tradition(args.text, cipher_db, mw_db) if args.traditions else None
        print(json.dumps(result, indent=2, default=str, ensure_ascii=False) if args.json
              else format_verse_md("inline", result, trad))
        return 0
    verses = parse_verses(args.file)
    if args.verse:
        verses = [v for v in verses if args.verse in v['ref']]
    decoded = []
    for v in verses:
        r = decode_verse(v['text'], cipher_db, mw_db)
        if r is None:
            continue
        t = decode_verse_per_tradition(v['text'], cipher_db, mw_db) if args.traditions else None
        decoded.append((v['ref'], r, t, v.get('line_start', 0), v.get('line_end', 0)))
    if args.json:
        output = json.dumps([{'ref': ref, 'result': r, 'traditions': t, 'line_start': ls, 'line_end': le}
                             for ref, r, t, ls, le in decoded], indent=2, default=str, ensure_ascii=False)
    else:
        output = format_passage_md(decoded, Path(args.file).name)
    if args.out:
        Path(args.out).write_text(output, encoding='utf-8')
    else:
        print(output)
    return 0


if __name__ == '__main__':
    sys.exit(main())

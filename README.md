# sanskrit-mantra-code-engine

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24704292.svg)](https://doi.org/10.5281/zenodo.24704292)

Version 0.2.0 (2026-11-30): adds three family keys and an optional "X-ānta" decoder channel; benchmarks unchanged from 0.1.1. Version 0.1.1 corrected the code tables of 0.1.0, see [CORRECTIONS.md](CORRECTIONS.md), which also lists the tables not yet checked row by row. Python package: `sanskrit_mantra_codes` (`pip install .`).

A Python library of the letter codes and concealment methods described in Sanskrit mantra literature, with
decoders benchmarked on stated-plaintext gold sets and a composer that writes metrical verse carrying a payload.

What is in it:

- **The codes.** 94 code tables (10,353 entries) that map code words to letters: the mantroddhāra code words of
  the Tantrābhidhāna, Śāradātilaka, Śrīvidyārṇava, Devīrahasya, Mātṛkārṇanighaṇṭu, Uddhārakośa, Prāṇatoṣiṇī and
  others; element and number tables; a reversed-alphabet table; herb and mineral codes; bīja compounds. Each table names its source
  text, its e-text and that e-text's licence.
- **Family keys (v0.2).** Three tables that read code words differently from the common key, kept out of the pooled
  decoder and used only when asked for (`decoder.KEY_FAMILY = "pancaratra"` or `"vidyapitha_sakta"`): the letter names
  of the Jayākhya Saṃhitā 6.32-57 and its copy in the Lakṣmītantra 25 (Pāñcarātra), and the ṭīkā on the 290-syllable
  mālāmantra of the Jayadrathayāmala (312 entries in all). Each row was read against its verse before release.
- **The methods.** All 37 registered methods as executable encode / decode pairs: mantroddhāra code words,
  saṃpuṭa (enclosing a mantra between seed syllables), vidarbha and grathana (interleaving), viparīta (reversal),
  vyatyasta (positional swap), rodhana (enclosure), utkīlana (un-sealing), yoga / pallava (prefix and suffix),
  citrabandha figures, the knight's-walk grid, acrostics, kaṭapayādi, Āryabhaṭa and bhūtasaṃkhyā numerals,
  phonetic equivalence classes, Pāṇinian pratyāhāra letter codes, and others. Every method is round-trip tested.
- **Decoders.** A blind decoder that reads a coded bīja description (a phrase such as "the fire-letter on the
  sky-mouth, with nāda and bindu") and proposes the seed syllable; a seed-sequence decoder that reads a coded
  mantra description and lists its seeds in order; a structural decoder that tries each method unnamed. Each is
  scored on frozen sets whose plaintext the text or its editor prints, against shuffled nulls.
- **A composer.** Writes anuṣṭubh (śloka) verses that scan and are sandhi-correct as printed, carrying a payload
  as code words, as an acrostic, as kaṭapayādi digits, as a bhūtasaṃkhyā number, or interleaved at keyed
  positions; readers recover the payload from the printed verse.
- **The method toolkit.** One module per method with a corpus scanner and its shuffle null, a multi-layer decode
  pipeline, a word segmenter for unspaced e-texts, and the Śāradātilaka suitability check (see METHODS.md).

The library implements methods and measures them. It makes no claim that any particular text carries a hidden
message; a scanner hit is a place to read, counted only against its null.

## Install

Python 3.10 or later. The core has no dependencies.

```
pip install .                    # core: methods, decoders, dataset
pip install .[grammar]           # adds vidyut 0.4.0 (metre, sandhi, the composer)
pip install .[test]              # adds pytest
python tools/fetch_vidyut_data.py   # vidyut's linguistic data (MIT), into a user cache
python tools/fetch_mw.py            # Monier-Williams headwords (Cologne CDSL, CC BY-SA 4.0), into a user cache
python tools/fetch_dcs.py           # DCS CoNLL-U files (CC BY 4.0), only for the sentence-level sandhi benchmarks
pytest
```

Nothing is downloaded at import or test time. Without MW, vidyut or DCS the tests that need them are skipped
with the command that fetches them. Cache location: `SMC_CACHE`, else `$XDG_CACHE_HOME/sanskrit_mantra_codes`,
else `~/.cache/sanskrit_mantra_codes`; each resource can also be pointed to directly (`SMC_MW`,
`SMC_VIDYUT_DATA`, `SMC_DCS`). `SMC_DATA` points the loader at another copy of the dataset.

## Quick examples

```python
from sanskrit_mantra_codes.engine import methods as M, decoder as D, seqdecode as S

# a method as an encode / decode pair (vidarbha: two carrier syllables before each name syllable)
vid = M.REG["vidarbha_interleave"]
cover = vid.encode(["rāṃ", "rā", "mā", "ya"], mantra=("yaṃ",))[0][0]
# ['yaṃ', 'yaṃ', 'rāṃ', 'yaṃ', 'yaṃ', 'rā', 'yaṃ', 'yaṃ', 'mā', 'yaṃ', 'yaṃ', 'ya']
vid.decode(cover)[0]          # (['rāṃ', 'rā', 'mā', 'ya'], 0.7)

# blind bīja decoder on a derivation verse of the Tantrābhidhāna (the text prints hrīṃ)
D.decode_bija("kṣatajastho vyomavaktro dhūmrabhairavyalaṅkṛtaḥ nādabindusamāyukto bījaṃ")[:3]
# [('hīṃ', 0.759), ('hrīṃ', 0.742), ('hlīṃ', 0.665)]   the printed answer hrīṃ ranks second

# seed-sequence decoder: a coded mantra description -> its seeds in order
S.decode_seeds("tāratrayaṃ māyābījaṃ vahnijāyā")     # ['oṃ', 'oṃ', 'oṃ', 'hrīṃ', 'svāhā']
```

```python
from sanskrit_mantra_codes.engine import acrostic as A      # needs vidyut
lines, words = A.compose_acrostic(["na", "ma", "śi", "vā"])
# ['nanv anātha supratīko madhyād ārtā tu paśyasi', 'śirasā dīptaṃ tridaśa vākyāny uśanaso gatim']
A.read_acrostic(lines)     # ['na', 'ma', 'śi', 'vā'], read from the printed (sandhi-joined) verse
# the composer guarantees metre, sandhi and payload, not sense
```

Command-line benchmarks: `python -m sanskrit_mantra_codes.engine.bench.<name>` with `p1_roundtrip`,
`p3_decoder`, `holdout_v2`, `seq_holdouts`, `p4_meter`, `p4_sandhi`, `p4_boundary`, `p5_cover`, `p5_acrostic`,
`p5_katapayadi`, `p5_number`, `p5_interleave`.

## Benchmarks

Every number below is reproduced by the named test (in `tests/`). "Own excluded" means the source book's own
tables (and any table copied from the same book) are removed before its items are decoded.

| benchmark | result | null / control | test |
|---|---|---|---|
| P1 method round-trip: 300 random plaintexts per method, top-3 encodings, plaintext must be in the decoded readings | 37 / 37 methods; stated exemplars 25 / 26 | exactness test | `test_engine_methods.py::test_roundtrip`, `::test_exemplars` |
| method chains: one substitution method followed by up to 3 structural methods, decoded right to left | 500 / 500 | exactness test | `test_engine_methods.py::test_chains` |
| P3 blind bīja decoder, gold set A (56 stated derivations, own excluded) | top-1 0.357, top-5 0.589 (v0.1.0: 0.393, 0.607, before the table corrections) | prose false-positive rate 0.035 at the prose-calibrated threshold (v0.1.0: 0.035) | `test_engine_decoder.py::test_p3_set_a` |
| P3, same items, own tables included | top-1 0.661, top-5 0.768 (v0.1.0: 0.821) | | `::test_p3_set_a` |
| P3 set B: 72 code words whose letter the text states (own source excluded) | support 0.833, rank-1 0.736 (v0.1.0, 73 items: 0.781, 0.699) | | `::test_p3_set_b` |
| P3 set C: 7 structural cases with printed plaintext, method unnamed | 7 / 7 | structural false-positive rate 0.05 on prose | `::test_p3_set_c` (needs MW) |
| letter channel, holdout v2 (31 Prāṇatoṣiṇī letter-name blocks, frozen before tuning) | top-1 0.710, top-5 1.000 (v0.1.0: 0.677) | names shuffled across blocks: top-1 0.026, top-5 0.084 | `::test_holdout_v2_letter_channel` |
| seed-sequence decoder, Merutantra editor's brackets, final split (52 never-inspected items, 189 coded seeds) | recall 0.302, precision 0.613 | | `::test_seed_sequence_holdouts` |
| seed-sequence decoder, Phetkāriṇī editor's parentheses (a second book, 23 items, 140 coded seeds) | recall 0.286, precision 0.635 (v0.1.0: 0.656) | | `::test_seed_sequence_holdouts` |
| P4 metre: śloka rule + vidyut weights on the first 600 Viṣṇu Purāṇa verses (573 śloka-shaped) | 571 recognised (0.997) | weights shuffled within each verse: 0.002 | `test_engine_grammar.py::test_p4_meter` |
| P4 sandhi, exact sentences: 1,000 epic sentences re-joined from DCS's separated words | 0.752 | plain concatenation 0.037 | `::test_p4_sandhi_sentences` (needs DCS) |
| P4 sandhi, junctions: 11,266 junctions of 2,000 epic sentences | 0.994 (changed junctions 0.993, n = 5,200) | no sandhi 0.538 | `::test_p4_sandhi_junctions` (needs DCS) |
| P5 code-word cover verse: 20 random 3-6 letter payloads | 18 composed, 18 scan, 18 read exactly with the key | blind (no key) per-letter 0.38, exact 5 | `::test_p5_cover_verse` |
| P5 acrostic: 30 four-syllable payloads | 30 composed, 30 scan, 30 read back from print | 33 of 48 letters can open a word in the vocabulary | `::test_p5_acrostic` |
| P5 kaṭapayādi number: 30 numbers of 3-10 digits | 28 composed, 28 scan, 28 read exactly from print | read from the unjoined words: 25 (sandhi moved 12 of 179 digits) | `::test_p5_katapayadi` |
| P5 bhūtasaṃkhyā number: 30 numbers 10-9999 | 28 composed, 28 scan, 27 read exactly by the keyed reader | number-word runs in 0.005 of 600 real verses; keyed reader fires on 0.000 | `::test_p5_number` (slow, `SMC_SLOW=1`) |
| P5 interleave at keyed positions: 30 payloads of 4-5 syllables | 15 composed, 15 scan, 15 read exactly | | `::test_p5_interleave` (slow, `SMC_SLOW=1`) |

## Honest failures and nulls

- **The P3 gate was fixed before tuning and is failed.** It asked for set A top-5 >= 0.70 and top-1 >= 0.50
  with own tables excluded; the decoder reaches top-5 0.589 and top-1 0.357 (0.607 and 0.393 in v0.1.0, before the table corrections in CORRECTIONS.md). The first run scored 0.46 and 0.28; part of the
  gain came from correcting mislabelled gold items (an errata file, applied without editing the frozen set) and
  part from decoder changes made after seeing the misses. Both are disclosed in the gold files. The test
  `test_p3_gate_fails_as_preregistered` keeps this visible.
- **Shuffled code-word phrases are not a fair null for the bīja channel** (false-positive rate 0.492): any
  arrangement of code words is itself a valid encoding of some letter string, so a "salad" decodes. Prose is the
  fair null (0.035; v0.1.0: 0.035). The pre-registered shuffled-phrase criterion is reported as failed, not redefined.
- **Seed-sequence decoder: the dev split overfit.** Dev recall 0.434 against final 0.302. Most remaining misses
  are not recoverable from the verse alone (the mantra continues in the next verse; Vedic mantras named by their
  opening words).
- **Negative results kept in the code, off by default:** composing a seed from per-unit letters lowered set A
  (top-1 / top-5 0.32 / 0.48 and 0.21 / 0.45 at two weights, against 0.39 / 0.61); an MW synonym bridge moved top-5 by +0.02 and top-1 by -0.02
  (noise); inline-key code books gave no gain.
- **A blind reader cannot recover a composed cover verse.** With the key the payload reads exactly; without it
  the pooled decoder gets 0.38 of the letters. The code is many-to-many, so this is a property of the method.
- **P5 interleave fails half the time by metre.** Most failures put a long-vowel payload syllable on a slot the
  śloka rule fixes as light; a keyed interleave constrains which keys can carry which syllables.
- **One exemplar fails:** the Mātṛkātantra reading of śiva as the letter śa is held only in that text's own key;
  every code table here reads śiva as ha, u or a.
- **Rank-1 for set-valued methods depends on Python's hash seed.** Methods whose decode returns an unordered
  equivalence class (phonetic equivalence, varga-element) have a rank-1 rate that varies between processes;
  support, the P1 criterion, does not.
- **17 of the 37 methods have no stated-plaintext exemplar yet** (P1 prints the list).
- **Family keys are not yet shown to help their own texts.** Pooling them into the common key lowered P3 (set A top-5
  0.607 to 0.589, set B rank-1 0.699 to 0.685, measured before the 0.1.1 corrections), so they ship separately; a holdout
  of Pāñcarātra recipes decoded with the Pāñcarātra key alone is still to be run.
- **The "X-ānta" channel is off by default** (`decoder.ANTA = True` to use it). It reads "X-ānta" as the letter after X
  (Padoux 1978: 72 n. 3; Kavaleuskaya 2020: 69, 72). On the Jayadrathayāmala ṭīkā holdout it moves rank-1 from 0 of 7
  to 1 of 7 seeds and leaves P3 unchanged: too few items to switch it on.

## Data

`src/sanskrit_mantra_codes/data/` holds the dataset as CSV files (the source of truth), the frozen gold sets
and nulls, and `mantra_codes.sqlite`, an SQLite copy built by `tools/csv_to_sqlite.py`. `data/LICENSES.md`
gives the source and terms of every file. The inline keys (letter-code tables found inside
individual texts) ship only where each entry was checked by hand against the verses it cites: fifteen tables, from
the Jayākhya Saṃhitā (6.32-57), the Kubjikāmata (4.41-49, 17.94-109, 18.55, 21, 23.140, 23.152, 24.4-20, 24.70-78, 25.222-231),
the Svacchandatantra (1.32-36), the Prakāśa Saṃhitā (1.1.86-91), Puruṣottamadeva's Ekākṣarakośa (complete, 38 verses), the Rasasaṃketakalikā (4.78, 4.80, 5.5, 5.40: numbers written as words) and the Saṅgītaratnākara (1.3.6). `inline_keys.csv` names the verses (`checked_against`); in the mappings,
`verified` = 1 when the verse states the pairing, 0 when it follows from the stated order or the e-text is unclear (the row's note says which). Other tables found
during extraction are held back until they are re-transcribed from their verses. No benchmark number depends on
them. Several tables are extracted from e-texts released for
non-commercial use (Muktabodha, CC BY-NC 4.0; GRETIL, CC BY-NC-SA 4.0) and keep those conditions; the code
licence (Apache-2.0) does not cover them.

## Credits and prior work

- Numeral systems (kaṭapayādi, Āryabhaṭa, bhūtasaṃkhyā) are already implemented by H. Terdalkar
  (Saṅkhyāpaddhatiḥ, ISCLS 2019, and the IIT Kanpur thesis), and by katapayadi-gen and LibIndic katapayadi. This
  library re-implements them only so the decoders and composers can use them alongside the other methods.
- Grammar, metre and sandhi rest on vidyut (Ambuda; MIT), with corrections cited by Aṣṭādhyāyī sūtra in
  `engine/sandhi.py`.
- Monier-Williams Sanskrit-English Dictionary: Cologne Digital Sanskrit Dictionaries (CC BY-SA 4.0), downloaded
  by the user.
- E-texts the tables and gold sets were extracted from: Muktabodha Indological Research Institute and GRETIL
  (Göttingen Register of Electronic Texts in Indian Languages); the Digital Corpus of Sanskrit (Oliver Hellwig;
  CC BY 4.0) for the epic vocabulary and the sandhi benchmarks; the editors of the printed editions those
  e-texts reproduce. The Kubjikāmata keys are read from GRETIL's e-text; the Saṅgītaratnākara key from Wikisource.
- Scholarship on mantroddhāra: A. Padoux, *Tantric Mantras* (Routledge 2011), pp. 13-14, on the conventional letter
  names and the teacher's role in reading them; Padoux, *Tāntrikābhidhānakośa* I (2000), s.v. uddhāra.
- Related Sanskrit computing work: SanskritShala (IIT Kharagpur), Samsaadhanii (University of Hyderabad),
  sanskrit_parser, and the survey by A. Pradeep and R. Mamidi, "Sandarśana", *ACM Computing Surveys* 57(10) (2025).
  As far as we found, none of these covers mantroddhāra code words, letter grids or verse payloads.

## Related projects

- [Akṣara Editions](https://github.com/CorySvensson/sanskrit-akshara-editions): Sanskrit texts transcribed letter by
  letter from public-domain prints (CC BY 4.0).
- [Indic Findings Register](https://github.com/CorySvensson/indic-findings-register): dated findings about how these
  texts encode knowledge, with their evidence and prior work.

## Author

Cory Svensson. ORCID [0009-0007-1628-6065](https://orcid.org/0009-0007-1628-6065).
Contact: C.J.Svensson@proton.me. Citation: see CITATION.cff; DOI for all versions [10.5281/zenodo.24704292](https://doi.org/10.5281/zenodo.24704292) (v0.2.0: 10.5281/zenodo.24704293).

## Licence

Code: Apache License 2.0 (LICENSE, NOTICE). Data: per file, see `src/sanskrit_mantra_codes/data/LICENSES.md`.

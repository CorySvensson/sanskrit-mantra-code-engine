# sanskrit-mantra-code-engine

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24704292.svg)](https://doi.org/10.5281/zenodo.24704292)

Tantric texts often do not write a mantra out. They describe it in code. A verse of the Tantrābhidhāna reads
"standing on blood, sky-mouthed, adorned by Dhūmrabhairavī, joined with nāda and bindu" (kṣatajastho vyomavaktro
dhūmrabhairavyalaṅkṛtaḥ nādabindusamāyuktaḥ): each phrase names one letter, and together they spell hrīṃ. The rules for reading these descriptions are called
mantroddhāra ("extracting the mantra"), and the dictionaries that list the code words (the Tantrābhidhāna,
Mātṛkārṇanighaṇṭu, Uddhārakośa and others) disagree with one another in places.

This library collects those code-word dictionaries, each table tied to its text, verse or line, and the e-text it
was read from; implements the methods of concealment the texts describe as working encode / decode functions; and
measures how well a program can read coded descriptions, using passages whose answer the text or its editor prints.

**For Sanskritists who do not program:** the tables are plain CSV files in
[`src/sanskrit_mantra_codes/data/`](src/sanskrit_mantra_codes/data/) (`cipher_entries.csv`: code word, letter,
source; `traditions.csv`: which text each table comes from), and [CORRECTIONS.md](CORRECTIONS.md) records how every
table was checked against its source and what was changed. Corrections and missing sources are very welcome.

Version 0.2.1 (2026-11-30). Python package `sanskrit_mantra_codes`. Changes are listed in
[CORRECTIONS.md](CORRECTIONS.md).

## What is in it

- **The code tables.** 94 code tables (10,353 entries) that map code words to letters: the mantroddhāra
  dictionaries of the Tantrābhidhāna, Śāradātilaka, Śrīvidyārṇava, Devīrahasya, Mātṛkārṇanighaṇṭu, Uddhārakośa,
  Prāṇatoṣiṇī and others; element and number tables; a reversed-alphabet table; herb and mineral codes; bīja
  compounds.
- **Family keys.** Three tables that read code words differently from the common key, kept apart and used only when
  asked for (`decoder.KEY_FAMILY = "pancaratra"` or `"vidyapitha_sakta"`): the letter names of the Jayākhya Saṃhitā 6.32-57 and its copy in Lakṣmītantra 25 (Pāñcarātra), and
  the ṭīkā on the 290-syllable mālāmantra of the Jayadrathayāmala (312 entries in all).
- **The methods.** All 37 methods as encode / decode pairs: mantroddhāra code words; saṃpuṭa (enclosing a mantra
  between seed syllables); vidarbha and grathana (interleaving); viparīta (reversal); vyatyasta (swapping positions);
  rodhana (enclosure); utkīlana (un-sealing); yoga and pallava (prefix and suffix); citrabandha figures; the
  knight's-walk grid; acrostics; kaṭapayādi, Āryabhaṭa and bhūtasaṃkhyā numerals; phonetic equivalence classes;
  Pāṇini's pratyāhāra letter codes; and others. Each method is tested by encoding and decoding random text.
- **Readers.** A reader for a coded seed-syllable (bīja) description; a reader that lists the seeds of a coded
  mantra description in order; and a reader that tries each concealment method in turn on a passage.
- **A verse composer.** Writes anuṣṭubh (śloka) verses that scan and are joined by correct sandhi, with a hidden
  text carried as code words, as an acrostic, as kaṭapayādi digits, as a bhūtasaṃkhyā number, or at agreed
  positions. The hidden text is read back from the printed verse.
- **Corpus scanners.** For 32 of the 37 methods, a module that searches e-texts for its pattern; most compare the
  count with a null (the same count on text in which the pattern has been broken). See METHODS.md.

The library implements the methods and measures them. It makes no claim that any particular text carries a hidden
message; a scanner hit is a place to read, counted only against shuffled text.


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

## How well it works

Each figure is reproduced by the test named in the last column (in `tests/`). The test sets are passages whose
answer is printed by the text itself or by its editor, frozen before the readers were tuned unless stated. "Own
tables removed" means the tables taken from the same book (and any copy of them) are left out before its passages
are read, so the reader cannot simply look the answer up.

| what is measured | result | comparison | test |
|---|---|---|---|
| Every method, encoding then decoding 300 random texts | 37 of 37 methods recover the text; 25 of 26 worked examples stated in the texts | | `test_engine_methods.py::test_roundtrip`, `::test_exemplars` |
| Chains: one code-word method followed by up to three structural methods, undone in reverse order | 500 of 500 | | `test_engine_methods.py::test_chains` |
| Seed-syllable reader: 56 coded seed descriptions with the answer printed, own tables removed | right answer first 0.357, in the top five 0.589 | fires on ordinary prose 0.035 of the time | `test_engine_decoder.py::test_p3_set_a` |
| The same 56, own tables included | first 0.661, top five 0.768 | | `::test_p3_set_a` |
| 72 single code words whose letter the text states, own source removed | some table supports the stated letter 0.833; it ranks first 0.736 | | `::test_p3_set_b` |
| 7 passages concealed by a structural method that the text does not name | 7 of 7 found | fires on prose 0.05 of the time | `::test_p3_set_c` (needs Monier-Williams) |
| Letter-name blocks of the Prāṇatoṣiṇī (31, set aside before tuning) | first 0.710, top five 1.000 | names shuffled between blocks: 0.026, 0.084 | `::test_holdout_v2_letter_channel` |
| Seed lists in the Merutantra editor's brackets (52 never-inspected items, 189 coded seeds) | recall 0.302, precision 0.613 | | `::test_seed_sequence_holdouts` |
| Seed lists in the Phetkāriṇī editor's parentheses (a second book: 23 items, 140 coded seeds) | recall 0.286, precision 0.635 | | `::test_seed_sequence_holdouts` |
| Metre: the śloka rule on the first 600 verses of the Viṣṇu Purāṇa (573 of śloka shape) | 571 recognised (0.997) | syllable weights shuffled within each verse: 0.002 | `test_engine_grammar.py::test_p4_meter` |
| Sandhi, whole sentences: 1,000 epic sentences re-joined from the separated words of the Digital Corpus of Sanskrit | 0.752 exact | words simply run together: 0.037 | `::test_p4_sandhi_sentences` (needs DCS) |
| Sandhi, single junctions: 11,266 word junctions in 2,000 epic sentences | 0.994 (junctions where the sound changes: 0.993, n = 5,200) | no sandhi applied: 0.538 | `::test_p4_sandhi_junctions` (needs DCS) |
| Composer, code words: 20 random hidden texts of 3-6 letters | 18 composed, 18 scan; every composed verse reads back exactly with the key (the composer returns only verses that do) | without the key: 0.58 of the letters, 9 of 18 verses exactly | `::test_p5_cover_verse` |
| Composer, acrostic: 30 four-syllable hidden texts | 30 composed, 30 scan, 30 read back from the printed verse | 33 of 48 letters can begin a word in the vocabulary | `::test_p5_acrostic` |
| Composer, kaṭapayādi number: 30 numbers of 3-10 digits | 28 composed, 28 scan, 28 read back exactly | read from the unjoined words: 25 (sandhi moved 12 of 179 digits) | `::test_p5_katapayadi` |
| Composer, bhūtasaṃkhyā number: 30 numbers from 10 to 9999 | 28 composed, 28 scan, 27 read back exactly with the key | runs of number words occur in 0.005 of 600 real verses; the keyed reader fires on none | `::test_p5_number` (slow: `SMC_SLOW=1`) |
| Composer, syllables at agreed positions: 30 hidden texts of 4-5 syllables | 15 composed, 15 scan, 15 read back exactly | | `::test_p5_interleave` (slow: `SMC_SLOW=1`) |

Tests that need Monier-Williams, vidyut or the Digital Corpus of Sanskrit are skipped when those are not installed
(see Install). The figures above were checked with all three installed.

## Limits and failed tests

- **The seed-syllable reader failed the target set before tuning.** The target was top five 0.70 and first 0.50
  with own tables removed; it reaches 0.589 and 0.357 (0.607 and 0.393 before the table corrections of 0.1.1). The
  first run scored 0.46 and 0.28. Part of the gain came from correcting mislabelled test items (listed in an errata
  file; the frozen set itself is unchanged) and part from changes made after seeing the misses. The test
  `test_p3_gate_fails_as_preregistered` keeps this visible.
- **Shuffled code words are not a fair comparison for the seed reader** (it fires on 0.492 of them): any string of
  code words is itself a valid code for some letters. Ordinary prose is the fair comparison (0.035). The planned
  shuffled-phrase criterion is reported as failed, not redefined.
- **The seed-list reader was over-fitted to its development set:** recall 0.434 there, 0.302 on the final set. Most
  remaining misses cannot be recovered from the verse alone (the mantra continues in the next verse, or a Vedic
  mantra is named by its opening words).
- **Ideas that did not help are kept in the code, switched off:** building a seed from letter-by-letter readings
  lowered the scores; a synonym bridge through Monier-Williams moved the top-five rate by +0.02 and the first-place
  rate by -0.02 (noise); the tables found inside single texts added nothing.
- **Without the key, a code-word verse is only partly recoverable:** with the key the hidden text reads back exactly; without it, the pooled reader recovers
  0.58 of the letters and 9 of 18 verses exactly. The codes are many-to-many, so
  this is a property of the method, not only of this reader.
- **Syllables at agreed positions fail half the time because of the metre:** most failures put a long syllable of
  the hidden text where the śloka needs a light one. Choosing the positions with the metre in mind would help.
- **One worked example fails:** the Mātṛkātantra reads śiva as the letter śa, but only in that text's own key;
  every table here reads śiva as ha, u or a.
- **First-place rates for methods that return an unordered set** (phonetic equivalence, element classes) vary
  between runs, because Python orders sets differently from run to run; whether the right answer is in the set does
  not vary.
- **17 of the 37 methods have no worked example stated in a text yet** (the method test prints the list).
- **The three Ahirbudhnya Saṃhitā lists (Pāñcarātra) are still in the common pool**, although they belong to the same
  family as the Pāñcarātra family key; whether to move them is still to be measured.
- **Family keys do not yet help their own texts.** Mixed into the common pool they lowered the scores (top five 0.607 to
  0.589 and code-word first place 0.699 to 0.685, measured before the 0.1.1 corrections), so they are kept apart. Used
  alone, on six Lakṣmītantra seed descriptions whose seed the 1959 editor's gloss states (found by a search of
  the gloss that missed at least two more, klīṃ at 26.28-29 and auḥ at 26.30-34; a complete set is part of the 0.3 test), the Pāñcarātra key put the right seed first in none and in the top five in one, against one
  and one for the common pool, and on four of the six it found no code word at all
  (`test_engine_decoder.py::test_family_key_on_its_own_text`): with only its own 179 terms the
  reader cannot divide printed compounds such as paramātmānamādāya. A mode that takes the family's values where it has
  them and the common vocabulary elsewhere is planned for 0.3.
- **The "X-anta" reading is off by default** (`decoder.ANTA = True` to use it). It reads "X-anta" as the letter after
  X (Padoux 1978: 72 n. 3, on Netra Tantra 2.21 with Kṣemarāja; Kovalevskaya 2020: 69, 72). On the Jayadrathayāmala ṭīkā it moves the first-place count
  from 0 of 7 seeds to 1 of 7, too few items to switch it on.

## Data

`src/sanskrit_mantra_codes/data/` holds the dataset as CSV files (the source of truth), the frozen gold sets
and nulls, and `mantra_codes.sqlite`, an SQLite copy built by `tools/csv_to_sqlite.py`. `data/LICENSES.md`
gives the source and terms of every file. The inline keys (letter-code tables found inside
individual texts) ship only where they were read against the verses they cite (`checked_against` records how: in full or on sampled
verses, with any open rows): fifteen tables, from
the Jayākhya Saṃhitā (6.32-57), the Kubjikāmata (4.41-49, 17.94-109, 18.55, 21, 23.140, 23.152, 24.4-20, 24.70-78, 25.222-231),
the Svacchandatantra (1.32-36), the Prakāśa Saṃhitā (1.1.86-91), Puruṣottamadeva's Ekākṣarakośa (complete, 38 verses), the Rasasaṃketakalikā (4.78, 4.80, 5.5, 5.40: numbers written as words) and the Saṅgītaratnākara (1.3.6). In the mappings,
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
  names and the teacher's role in reading them; Padoux, *Tāntrikābhidhānakośa* I (2000), s.v. uddhāra; Padoux, "Contributions à
  l'étude du mantraśāstra I: la sélection des mantra (mantroddhāra)", *Bulletin de l'École française d'Extrême-Orient* 65
  (1978), pp. 65-85 ("X-anta" for the letter after X: p. 72 n. 3).
- A. Kovalevskaya (Kavaleuskaya), "Extraction of Mantras", *Etnografia* 2020 no. 4 (10), pp. 59-79: the code-word and
  letter-grid methods, and "X-anta" for the letter after X (pp. 69, 72).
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
Contact: C.J.Svensson@proton.me. Citation: see CITATION.cff; DOI (all versions): [10.5281/zenodo.24704292](https://doi.org/10.5281/zenodo.24704292).

## Licence

Code: Apache License 2.0 (LICENSE, NOTICE). Data: per file, see `src/sanskrit_mantra_codes/data/LICENSES.md`; much of
it is for non-commercial use only (CC BY-NC 4.0 and CC BY-NC-SA 4.0), so the package as distributed is not free for
commercial use.

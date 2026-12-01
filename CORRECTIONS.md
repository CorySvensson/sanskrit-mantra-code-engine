# Corrections

Errors found after release are listed here, with what was changed. Reports are welcome (see the README for contact).

## v0.2.1 (2026-11-30): a benchmark misreported since v0.1.1, and its causes

- **The code-word composer's figure was wrong in 0.1.1 and 0.2.0.** The README said all 18 composed verses were read
  back exactly with the key; after the table corrections of 0.1.1 it was 14 of 18. The test that checks this figure
  needs vidyut's data and had been skipped in the runs made before release, so the change went unnoticed. All tests
  are now run with Monier-Williams, vidyut and the Digital Corpus of Sanskrit installed before a release.
- **Causes, all fixed:** (1) the reader did not undo three sandhi changes the composer produces: final t assimilated
  to a following j, c, l, n or ḍ (8.4.40, 8.4.60, 8.4.45, 8.4.41), and -iḥ / -uḥ lengthened before r with the visarga
  dropped (8.3.14, 6.3.111); (2) the reader dropped the avagraha instead of restoring the elided a (dāmo 'mṛto ->
  amṛtaḥ); the unkeyed reader in the benchmark had the same fault; (3) four code words were entered with h for the
  visarga, as the e-text writes them: dāmah, tapanādih, rudrakāntih (table 82, the Tantrābhidhāna index) and somavāh
  (table 8). A Sanskrit word cannot end in h after a vowel, so these are ḥ; corrected.
- **The composer now checks its own output:** a code-word verse is returned only if the keyed reader recovers the
  hidden text from the printed verse; otherwise it tries again (up to five times) or returns nothing.
- **New figures:** 18 composed, 18 scan, and all 18 read back exactly with the key (now guaranteed, see above); without the key, 0.58 of the letters and
  9 of 18 verses exactly (the 0.1.1-0.2.0 README said 0.38 and 5; that code in fact gave 0.44 and 6). All other benchmark figures are unchanged.
- **The SQLite copy lost trailing zeros in verse numbers** (0.1.0-0.2.0): `inline_keys` stored verse_start / verse_end as
  numbers, so 10.120 read as 10.12, 24.20 as 24.2, 23.140 as 23.14 (twice) and 24.70 as 24.7. The CSV files were right.
  A column is now stored as a number only if every value reads back exactly as written, and a test checks every value.
- **METHODS.md and data/LICENSES.md corrected after an independent review**: the code tables do ship (METHODS said
  they did not); the engine's encode / decode for bhūtalipi and the three physical methods is described, with the
  Śrīvidyārṇava 3.3-3.6 as the source of the bhūtalipi grouping and order; licence rows added for the SQLite copy and
  the checksums; sources described exactly for the name lexicons, paroksa_names, the Ekākṣarakośa key and gold set A;
  the package metadata no longer presents the bundled non-commercial data as Apache-2.0.
- **The family-key test owed since 0.2.0 was run** (six Lakṣmītantra items): no gain over the common pool;
  the reason and the planned remedy are in the README ("Limits and failed tests").
- **Citations for the "X-anta" reading** now have full references in the README: Padoux 1978 (BEFEO 65), p. 72 n. 3, and
  Kovalevskaya 2020 (Etnografia 2020 no. 4), pp. 69 and 72; both checked against the articles.

## How the code tables were checked (v0.1.1, 2026-11-30)

Every row of every code table (1-100; the family keys 101-103 likewise before v0.2.0) was read against the source the table names: the verse or prose list, the
commentary's own gloss ("X is Y-kāra"), or worship formulas that state each letter ("kaṃ ... namaḥ"). Each row is now
one of: confirmed; corrected (letter, or name restored to the source's reading); kept with confidence 0.5 or 0.6
because the source does not settle it (for example a list with fewer names than letters, or a reading the e-text
garbles); or withheld from the release because the source does not support it. Withheld rows are kept, with the reason
for each, in the maintainer's records (not shipped), and will be restored if a source is found.

## v0.1.1 (data corrections to v0.1.0)

Found in a source-by-source check of the code tables against their e-texts (scripts and outputs kept with the build).

- **Table 82** was labelled "Varṇabījakośa". It is the index (sūcīpatra) to the whole Tantrābhidhāna volume (Tantrik
  Texts I, 1913; Muktabodha M00366, the "term - letter | page | line" list at the start of the e-text), which pools all
  the dictionaries printed in that volume. Renamed; 14 rows that were parsing debris removed.
- **Tables 3-5 (Ahirbudhnya Saṃhitā ch. 17, Vaiṣṇava letter names)**: 11 rows corrected against the edition (Muktabodha
  M00002a, verses 17.4-17.28; checked with the parallel lists of the Jayākhya Saṃhitā 6 and Lakṣmītantra 25):
  dīrghaghoṇa, aurva, gharmāṃśu, jhaṣa (was "iṣa"), phullanayana, śārṅgadhṛgdhāman, sṛṣṭikṛt = visarga (was anusvāra),
  tryaśra (was "tryakṣa"), cañcala (was "calacakrī"), auṣadhātmaka, pūrṇāṅga; 4 missing rows added (the three names of
  anusvāra; cakrin). Tables 3-6 now name their e-text (M00002a).
- **Table 1 (Mahīdāsa, Kādimata letter names)**: rows gha to pha followed the editor's printed table (Tantrik Texts I,
  p. 41), which runs two names together ("vāryu") and is one place off against the verse (Mātṛkānighaṇṭu 56) and against
  the Manoramā commentary on the Tantrarāja (1603-04). Corrected to the verse order; "raya" (ta) marked uncertain.
- **Table 98 (Kāmikāgama mātṛkā-nyāsa)**: 26 rows removed whose "terms" were English labels for grid positions
  ("brahma-center" and the like), not code words; 25 rows assigning letters to the direction guardians could not be
  located in the Kāmika and are withheld until traced. The remaining 50 rows (the fifty Rudras) were checked against
  Kāmika Pūrvabhāga 6.120-167.
- **Tables 15-17 (kalā lists)**: table 16 (Śāradātilaka's fifty kalās) put four of the sixteen vowel kalās on
  ṣa-kṣa and labelled the other twelve with levels of sound (nāda, śakti ...) instead of vowels; corrected to ŚT
  1.24-28 with Rāghavabhaṭṭa ("oṃ aṃ nivṛttyai namaḥ"), and the five ṣa-group kalās (pītā ... anantā) added. Table 17
  (solar kalās) had the backward half (bha back to ḍa) wrong for seven names; corrected to ŚT 1.14 with Rāghavabhaṭṭa
  ("kaṃ bhaṃ tapinyai namaḥ"). Table 15 (Tantrarāja kalās): the fire kalā jvālinī = va restored and havyavahā = ḻa
  (it was labelled with the vowel ḷ).
- **Table 92 (Mātṛkārṇanighaṇṭu)**: checked row by row against the letter sections of the e-text (M00626); one mis-split
  name removed (calā, from "citracārī ca lakṣmī"), one duplicate removed (naraṇa), one spelling restored (ālija).
- **Table 99 (Uddhārakośa)**: three names restored to the e-text's reading (dhrauva, vaiṣṭaraśravabīja, cārvaṅgī).
- **Śrīvidyārṇava letter lists (tables 18-72)**: each list not already rebuilt by hand was read against its verses.
  Tables 36, 37, 52, 64, 67 (and the consonants of 54 and 56, the vowels of 50) had dropped names that occur twice or
  were hard to split, so the following names slid onto the wrong letters; rebuilt in text order. 69 rebuilt, with its
  vowel/consonant boundary marked uncertain (the text's count of fifty fits two readings). 18, 38, 42, 70, 71 had a few
  wrong or missing rows (fixed; 38 against the text's own worship formulas, which state the letters); 19, 30, 33, 39, 44,
  46, 60 checked and correct. 29 (the fifty pīṭhas) and the consonants of 40 (Trimūrti, an interpretation of
  kabhādīnām) are marked uncertain. Where a list in the text has more or fewer
  names than letters (47, 50, 51, the vowels of 54 and 56) the rows are kept with confidence 0.5 and a note. Table 72
  (the Tārā list, for a 63-sound alphabet with a lacuna) is marked uncertain and its 14 "ext-NN" rows, which were not
  letters, are withheld. Table 14 relabelled: its source is a manuscript compilation (Kuladīpikā, then the
  Tripurāsārasamuccaya with the Saṃpradāyadīpikā), and most rows come from the latter.
- **Table 81 (Prakārāntara-Mantrābhidhāna)**: checked row by row against the letter sections of the e-text (M00366);
  210 of 1,606 rows were not in their letter's section (179 of them filed under ā: function words, seed syllables and
  names from other sections) and are withheld.
- **Table 2**: provenance traced (the Manoramā's decodes, Muktabodha M00122).
- **Dates** replaced with sourced ones: Śāradātilaka probably 12th c. (Sanderson 2014: 82); Kāmikāgama after the 12th c.
  (Sanderson 2014: 89); Ahirbudhnya Saṃhitā after c. 1000, not 3rd-5th c. (Sanderson 2009: 70); Prāṇatoṣiṇī AD 1820,
  Tattvacintāmaṇi AD 1577, Devīrahasya late medieval Kashmir (Sanderson 2014: 81); Setubandha 18th c. (Bhāskararāya
  AD 1690-1785, Sanderson 2014: 72); Tantrābhidhāna lexicons: date unknown.
- **Second pass (2026-11-30), every remaining table read row by row** (tables 2, 7-14, 73-91, 93-100; the earlier
  tables re-read):
  - Lists in which one name had been dropped, so that every following name sat one letter early: table 87 (herbs of
    the Prapañcasāra; the e-text's prose list omits kakkola, 42 rows moved), table 94 (Kāma names; bhrama dropped,
    20 rows), table 95 (Gaṇeśa names; dvidanta dropped and śūra-vīra merged, 39 rows), table 97 (Kṣetrapāla names,
    10 rows; the list's own rule is that each name begins with its letter).
  - Letter groups merged under a neighbouring heading: table 81 (the edition prints the ṣa verses under śa and the
    ḻa verses under la; 24 + 16 rows moved), table 93 (the ā names had been filed under a and the i names under ā;
    10 rows), table 8 (the kośa line "aḥ śrīkaṇṭhaḥ ..." is the letter a in the nominative, not visarga; 4 rows).
  - Rows that were not code words: tables 75-79 (placeholder position labels instead of letters; the same names with
    their letters are table 84) withheld; in table 8 three names of substances (camphor, saffron) and in table 82 a
    misprint and debris, and the entries from p. 45 of the volume, where the edition swaps the ṣa and sa labels of
    Mādhava's Mātṛkānighaṇṭu vv. 47-48 (the Rudrayāmala's parallel has them the right way): 9 corrected, 7 duplicates; table 98 "tattvaga" (a mis-split of "yat tvagātmane pāline": the name is pālin).
  - Names restored to the source's reading: table 1 (five misprints in the editor's printed table, replaced by the
    readings of Mahīdāsa's verse; "halā" is "ilā grāsaḥ", two names), table 11 (ilā = ḻa), table 88 (akrūreśa, not
    "amakrūreśa"), table 98 (khaḍgīśa), and a few others.
  - Tables whose letters were confirmed in full by an independent statement in the text: 2, 7, 12, 15-17, 73, 74, 80,
    83, 84, 85, 89, 90, 99 (most with a few rows withheld or marked uncertain).
  - Uncertain rows (confidence 0.5): where a list has fewer or more names than letters (Śrīvidyārṇava 42, 44, 46,
    52, 61, 67 and those noted above), where two recensions differ (95, 96), or where the e-text reading is unclear.
  - Effect on the benchmarks (same items, same thresholds): gold set A with the item's own tables excluded is
    unchanged (top-1 0.357, top-5 0.589); with them included top-1 0.661, top-5 0.768; set B (now 72 items) support 0.833, rank-1
    0.736 (was 73 items, 0.781, 0.699); holdout v2 letter channel top-1 0.710 (was 0.677); prose false-positive rate 0.035.
    Tables: 99 -> 94; entries 10,682 (v0.1.0) -> 10,353.
- **Inline keys (the fifteen letter tables stated inside single texts), re-read 2026-11-30**: Kubjikāmata 21 (key
  576): the ga row listed the yoginīs of gha (21.27-28); corrected to those of ga (21.25-26). Kubjikāmata 25.226 (key
  572): pala, not palala. Kubjikāmata 17.94-109 (key 570): eight rows whose letter follows from the order rather than
  a stated pairing now have `verified` = 0. Saṅgītaratnākara 1.3.6 (key 1252): the pairing is stated; `verified` = 1.
  The other keys were confirmed row by row against their verses.
- **Stated code words (codeword_cribs.csv), re-read 2026-11-30**: 71 of 73 confirmed in the commentary passages;
  bhūmi = va corrected to ba (the commentary writes va for ba: the seed is blūṃ, and it glosses bhūmi = ba elsewhere);
  vāta = o withheld (inferred from a decoded syllable, never stated). Gold set B therefore has 72 items.
- **Numeric constants**: two descriptions were wrong. 25,920 is the traditional round figure for the precession cycle
  (72 x 360), not the measured period (about 25,770 years); 10,800 is the number of muhūrtas in a year and of the rows
  into which the Śatapatha Brāhmaṇa (10.4.2.20, 23) rearranges the Ṛgveda, not the Ṛgveda's verse count.
- **Documentation**: LICENSES.md said every code-table row carries its e-text line; most rows do not, and table 99's
  numbers are verse numbers. Now described exactly.
- **Effect on the benchmarks after the first pass** (where the second-pass figures above differ, they supersede these;
  the README gives the figures the tests assert): with the corrected tables the decoder scores a little lower on gold set A: top-1
  0.357 and top-5 0.589 with the item's own tables excluded (v0.1.0: 0.393, 0.607), top-5 0.786 with them included
  (0.821). No single correction accounts for the drop (removing any one corrected table moves set A by at most two of
  its 56 items); the v0.1.0 figures were measured on tables that contained the errors listed here. Other figures:
  prose false-positive rate 0.030 (0.035); seed-sequence v5 precision 0.635 (0.656); letter-channel shuffled null on
  holdout v2 0.026 / 0.077 (0.019 / 0.090); shuffled-phrase rate for the bīja channel 0.497 (0.476).
  Entries after the first pass: 10,482.

References: A. Sanderson, "The Śaiva Age", in S. Einoo (ed.), *Genesis and Development of Tantrism* (Tokyo 2009);
A. Sanderson, "The Śaiva Literature", *Journal of Indological Studies* (2012-2013), pp. 1-113; T. Goudriaan and
S. Gupta, *Hindu Tantric and Śākta Literature* (Wiesbaden 1981).

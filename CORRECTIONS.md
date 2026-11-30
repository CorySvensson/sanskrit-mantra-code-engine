# Corrections

Errors found after release are listed here, with what was changed. Reports are welcome (see the README for contact).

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
- **Table 2**: provenance traced (the Manoramā's decodes, Muktabodha M00122).
- **Dates** replaced with sourced ones: Śāradātilaka probably 12th c. (Sanderson 2014: 82); Kāmikāgama after the 12th c.
  (Sanderson 2014: 89); Ahirbudhnya Saṃhitā after c. 1000, not 3rd-5th c. (Sanderson 2009: 70); Prāṇatoṣiṇī AD 1820,
  Tattvacintāmaṇi AD 1577, Devīrahasya late medieval Kashmir (Sanderson 2014: 81); Setubandha 18th c. (Bhāskararāya
  AD 1690-1785, Sanderson 2014: 72); Tantrābhidhāna lexicons: date unknown.
- **Documentation**: LICENSES.md said every code-table row carries its e-text line; most rows do not, and table 99's
  numbers are verse numbers. Now described exactly.
- **Effect on the benchmarks**: P3 set A top-1 rose from 0.393 to 0.411 (top-5 unchanged at 0.607); the letter
  channel's shuffled null on holdout v2 fell from 0.090 to 0.084 (top-5); the shuffled-phrase null's false-positive
  rate for the bīja channel moved from 0.476 to 0.497. Entries: 10,682 -> 10,625.

References: A. Sanderson, "The Śaiva Age", in S. Einoo (ed.), *Genesis and Development of Tantrism* (Tokyo 2009);
A. Sanderson, "The Śaiva Literature", *Journal of Indological Studies* (2012-2013), pp. 1-113; T. Goudriaan and
S. Gupta, *Hindu Tantric and Śākta Literature* (Wiesbaden 1981).

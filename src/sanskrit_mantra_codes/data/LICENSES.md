# Data files: sources and terms

The code of this package is under the Apache License 2.0. The data files below are NOT covered by that
licence; each keeps the terms of the material it was taken from. Where a table is extracted from a
pre-modern Sanskrit work, the facts it records (which code word stands for which letter, in which text)
come from that work; the e-text the extraction was read from is named, together with that e-text's
licence. Anyone reusing a file should keep the attribution and the condition stated for it.

Abbreviations:
- **Muktabodha**: e-texts of the Muktabodha Indological Research Institute (muktabodha.org), released under
  CC BY-NC 4.0. Each Muktabodha e-text has a catalogue number (M00366 and so on).
- **GRETIL**: Göttingen Register of Electronic Texts in Indian Languages, SUB Göttingen; e-texts distributed
  under CC BY-NC-SA 4.0.
- **DCS**: Digital Corpus of Sanskrit, Oliver Hellwig; CC BY 4.0.

| file | content | source | terms |
|---|---|---|---|
| traditions.csv | the key tables; columns id, key, name, method_type, family, approx_date, source_text, source_etext, etext_licence, text_id, entry_count | per row (`source_etext`, `etext_licence`) | per row: Muktabodha-derived rows CC BY-NC 4.0 (non-commercial, attribution); the Agni Purāṇa 316 row GRETIL CC BY-NC-SA 4.0; table 100 (code words stated in commentaries) cites the e-text in each row |
| cipher_entries.csv | code word -> letter, per table (10,665 rows in 97 tables); `source_line` is where the entry was recorded. Tables 1-100: an e-text line reference or note (2,315 rows, one of them a bare line number in table 2), the verse number of the Uddhārakośa (table 99, 263 rows), or empty (7,775 rows). Family keys 101-103 (312 rows): a line number (15 rows, table 103) or empty (297) | as traditions.csv for each `tradition_id` | as the row's tradition |
| codeword_cribs.csv | places where a text states code word = letter | Muktabodha e-texts (text ids in texts.csv) | CC BY-NC 4.0 |
| inline_keys.csv, inline_key_mappings.csv | letter-code tables stated inside a text, read against the verses named in `checked_against`, which records how each was checked (in full, or on sampled verses) and any open or uncertain rows; `verified` = 1 stated by the verse, 0 inferred from the stated order | Jayākhya Saṃhitā (Muktabodha M00123), Kubjikāmata (GRETIL), Svacchandatantra (GRETIL), Prakāśa Saṃhitā (GRETIL), Ekākṣarakośa of Puruṣottamadeva (GRETIL for vv. 1-27; vv. 28-38 from the copy in the Tantrābhidhāna, Muktabodha M00366), Rasasaṃketakalikā (GRETIL), Saṅgītaratnākara (Wikisource) | Muktabodha rows CC BY-NC 4.0; GRETIL rows CC BY-NC-SA 4.0; Wikisource rows CC BY-SA 4.0 |
| paroksa_names.csv | direct form and its cover name | Vedic Brāhmaṇas, Upaniṣads and two Upaniṣad commentaries, as named in the `source` column: GRETIL e-texts, and for the Aitareya Brāhmaṇa the Sanskrit Library / TITUS e-text; 16 Gopatha Brāhmaṇa rows do not name their e-text | as the e-text of each row: GRETIL rows CC BY-NC-SA 4.0; Sanskrit Library / TITUS rows under those sites' terms |
| nighantu_segments.csv | the bīja-name verses of the Tantrābhidhāna, one per printed label | Muktabodha M00366 | CC BY-NC 4.0 |
| name_lexicon.csv, name_lexicon_v2.csv | name -> bīja pairs counted across e-texts (counts and source ids only, no text; counts from sanskritdocuments.org files are excluded, as that site does not permit database extraction) | the e-texts listed in sources.csv: mostly Muktabodha and GRETIL, also SARIT, TITUS, the Sanskrit Library, Wikisource and the author's OCR of printed editions (some printed after 1928) | CC BY 4.0 for the counts (no text of any source is included); the sources keep their own terms |
| seed_counts.csv | seed-syllable word -> number of mantra strings containing it (counts only; strings attested only in sanskritdocuments.org files excluded) | mantra strings of the source inventory | CC BY 4.0 |
| mantra_inventory.csv | mantra strings (up to 240 characters) with their occurrence counts | strings with at least one occurrence in an e-text whose licence allows release: GRETIL (incl. the Vedic saṃhitās), Muktabodha, public-domain prints; strings found only in other sources are left out | as the e-texts they occur in (GRETIL CC BY-NC-SA 4.0, Muktabodha CC BY-NC 4.0, public domain); the file does not record which, so use it as a whole under CC BY-NC-SA 4.0 |
| cipher_methods.csv, known_constants.csv, texts.csv, sources.csv | method names; numeric constants; text and source titles (source ids are file names of the e-texts; some titles note how a text was converted, for example by OCR) | the author | CC BY 4.0 |
| gold/engine_gold_v1.json, gold/engine_gold_v1_errata.json | stated-plaintext benchmark: short quoted phrases with their printed answer, each with its source reference | Tantrābhidhāna (Muktabodha M00366), Kaṅkālamālinī (Muktabodha M00026), Tripurā-stotra commentary, Tantrarāja (Muktabodha M00122), Śrīvidyārṇava (Muktabodha M00217), Dīkṣāprakāśa (Muktabodha M00015), Tirumantiram, Āryabhaṭīya, the traditional kaṭapayādi π verse (single well-known verses, cited by verse); set B cites Muktabodha e-texts by text id. The Tantrābhidhāna items' `text_id` points to the copy in R. K. Rai's reprint (text 1045); their `source` field cites Muktabodha M00366. The errata cite the Bījanighaṇṭu from GRETIL | short quotations for benchmarking; the quoted e-texts keep their terms (Muktabodha CC BY-NC 4.0; GRETIL CC BY-NC-SA 4.0) |
| gold/engine_holdout_v2.json | letter-name blocks | Prāṇatoṣiṇī Sargakāṇḍa (Muktabodha M00070) | short quotations for benchmarking; CC BY-NC 4.0 |
| gold/engine_holdout_v3.json | coded verses with the editor's bracketed decode | Merutantra, Venkateshwar edition (Muktabodha M00195) | short quotations for benchmarking; CC BY-NC 4.0 |
| gold/engine_holdout_v5.json | coded verses with the editor's parenthesised decode | Phetkāriṇītantra (Muktabodha M00190) | short quotations for benchmarking; CC BY-NC 4.0 |
| gold/engine_holdout_lt_family.json | coded seed verses with the seed stated in the 1959 editor's gloss (2026-12-01) | Lakṣmītantra, Adyar edition 1959 (Muktabodha M00206) | short quotations for benchmarking; CC BY-NC 4.0 |
| nulls/prose_units.csv | 400 verse units used as a false-positive null | GRETIL Upaniṣad e-texts | CC BY-NC-SA 4.0 |
| gold/SHA256SUMS.json | checksums of the gold files | the author | CC BY 4.0 |
| nulls/visnupurana_600.csv | the first 600 verses, used for the metre benchmark and as a null | GRETIL, Viṣṇu Purāṇa critical text | CC BY-NC-SA 4.0 |
| dcs_epic_vocab_4000.csv | the 3,990 forms of 1-5 syllables among the 4,000 commonest un-sandhied word forms of the first 20,000 Mahābhārata and Rāmāyaṇa sentences | DCS | CC BY 4.0 (attribution: Oliver Hellwig, Digital Corpus of Sanskrit) |

Not bundled (fetched by the user at install time, see the tools/ folder): the Monier-Williams dictionary
(Cologne Digital Sanskrit Dictionaries, CC BY-SA 4.0), vidyut's linguistic data (MIT), the DCS corpus
(CC BY 4.0).

**mantra_codes.sqlite** is an SQLite copy of the CSV files above (built by `tools/csv_to_sqlite.py`). Each table keeps
the terms of its CSV; the file as a whole mixes them, so use it as a whole only under the most restrictive terms it
contains (non-commercial and ShareAlike: CC BY-NC-SA 4.0).

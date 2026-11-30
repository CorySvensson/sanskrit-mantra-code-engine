"""Short verbatim snippets used as golden inputs.

All snippets come from GRETIL e-texts (Göttingen Register of Electronic Texts in Indian
Languages), which are distributed under CC BY-NC-SA 4.0. They are quoted here, with
attribution, for testing only; they are not covered by this package's MIT licence.
No Muktabodha text is quoted anywhere in the tests.
"""

# Āryabhaṭīya 1.3a (Gītikāpāda), GRETIL e-text based on K.S. Shukla's edition (INSA 1976).
# The three $-marked words are alphabetic numerals: revolutions of the sun (4,320,000),
# moon (57,753,336) and earth (1,582,237,500) in a yuga.
ARYABHATIYA_1_3A = "yuga-ravi-bha-gaṇās $khyughṛ śaśi $cayagiyiṅuśuchlṛ ku $ṅiśibuṇḷṣkhṛ prāk/"
ARYABHATIYA_1_3A_NUMERALS = {"khyughṛ": 4320000, "cayagiyiṅuśuchlṛ": 57753336, "ṅiśibuṇḷṣkhṛ": 1582237500}

# Agni Purāṇa 342.033ab-039ab, GRETIL e-text (data entry Jun Takashima). The citrakāvya
# chapter: niyama / vidarbha / bandha; 342.038 names the gomūtrikā figure.
AGNI_PURANA_342_33_39 = """niyamācca vidarbhāca bandhācca bhavati tridhā /ap_342.033ab/
sthānenāpi svareṇāpi vyañjanenāpi sa tridhā /ap_342.034ab/
pratilomyānulomyañca śabdenārthena jāyate /ap_342.035ab/
tattatprasiddhavastūnāṃ bandha ity abhidhīyate /ap_342.036ab/
cakrañcakrābjakaṃ daṇḍo murajāśceti cāṣṭadhā /ap_342.037ab/
dvidhā gomūtrikāṃ pūrvāmāhuraśvapadāṃ pare /ap_342.038ab/
ardhābhyāmardhapādaiś ca kuryādvinyāsametayoḥ /ap_342.039ab/"""

# Tantrāloka 22.31cd-32, GRETIL e-text (data entry Jun Takashima). The injunction
# "rahasyaṃ na prakāśayet" (do not reveal the secret).
TANTRALOKA_22_32 = """kṛtvā rahasyaṃ kathayennānyathā kāmike kila /
anyatantrābhiṣikte@pi rahasyaṃ na prakāśayet // 32 AbhT_22.32"""

# Nāradapurāṇa, GRETIL e-text: a prohibition with no secrecy word (negative for the
# injunction detector, which needs both).
NARADAPURANA_PROHIBITION = "na vadetparapāpāni svapuṇyaṃ na prakāśayet /"

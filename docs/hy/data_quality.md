# Տվյալների որակ

Ստեղծված է DuckDB բազայից `make docs` հրամանով․ ձեռքով մի խմբագրեք։

Ստուգումները կատարվում են յուրաքանչյուր կառուցման ժամանակ։ `ERROR`-ը արգելում է աշխատանքային բազայի փոխարինումը, իսկ `WARN`-ը նշում է ոչ ամբողջական իմաստ կամ աղբյուրի առանձնահատկություն։

| ստուգում | կարգավիճակ | արդյունք |
|---|---|---|
| canonical_document_coverage | PASS | 0 documents without canonical observations |
| canonical_observations | PASS | 611330 values |
| declared_language_mismatch | WARN | 5 English-labelled links whose text is not English |
| duplicate_files | PASS | 4 non-canonical duplicate file records |
| missing_table_numbers | WARN | 482 distinct catalogue table numbers without the same extracted table number |
| normalized_observations | PASS | 1159281 values |
| numeric_tokens | PASS | 1411209 tokens; 1157024 mapped to observations |
| observation_cell_lineage | PASS | 0 value mismatches |
| observations_with_unspecified_unit | WARN | 582409 values with unspecified unit |
| observations_without_period | WARN | 712226 values without an explicit single year/date |
| observations_without_row_label | WARN | 31154 values without a row label |
| ocr_pending | PASS | 0 embedded-text pages still require OCR |
| official_translation_conflicts | WARN | 2229 pairs with more than one observed official English target |
| official_translation_lineage | PASS | 0 official pairs with a missing source table |
| official_translation_pairs | PASS | 6686 uniquely aligned bilingual text pairs |
| pdf_pages | PASS | 7693 pages |
| reference_live_births_2025 | PASS | 1 matching values; expected 31997 live births |
| reference_morbidity_2025 | PASS | 1 matching values; expected 28697.7 per 100000 for total morbidity in 2025 |
| reference_mortality_1990 | PASS | 1 matching values; expected 2.1 percent |
| reference_neonatal_rate_2014 | PASS | 1 matching values; expected neonatal rate 6.7 per 1000 in 2014 |
| reference_population_2026 | PASS | 1 matching values; expected 3096.69 thousand on 2026-01-01 |
| reference_rotated_table | PASS | 1 matching cells in rotated table 5; expected female all-age count 160 |
| source_documents | PASS | 21 of 21 publications |
| source_files | PASS | 38 of 38 PDF files, 445009883 bytes |
| translation_completeness | WARN | 22346 source texts missing a required target language |
| unparsed_table_tokens | WARN | 989 tokens inside tables but not mapped to an observation |

- Արժեքները ինքնաշխատ չեն ուղղվում, մասշտավորվում կամ փոխակերպվում այլ միավորների։
- Ապահով ճանաչված աղյուսակից դուրս գտնվող թիվը պահվում է `raw_numeric_token`-ում՝ էջի կոորդինատներով և համապատասխանեցման կարգավիճակով։
- Մեքենական թարգմանությունները ունեն `translation.reviewed = FALSE`, իսկ ձեռքի տերմինաբանական փոփոխությունները նշված են առանձին։
- Օգտագործեք `v_health_canonical` լեզվային կրկնօրինակները բացառելու համար և `v_health_observation`՝ բոլոր տարբերակները ուսումնասիրելու համար։

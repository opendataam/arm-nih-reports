INSERT INTO qc_summary
SELECT 'source_documents', CASE WHEN count(*) = (SELECT expected_documents FROM meta_snapshot) THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' of ' || (SELECT expected_documents FROM meta_snapshot) || ' publications' FROM meta_document;

INSERT INTO qc_summary
SELECT 'source_files', CASE WHEN count(*) = (SELECT expected_files FROM meta_snapshot) AND count(*) = count(sha256) THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' of ' || (SELECT expected_files FROM meta_snapshot) || ' PDF files, ' || sum(size_bytes) || ' bytes' FROM meta_file;

INSERT INTO qc_summary
SELECT 'pdf_pages', 'PASS', count(*) || ' pages' FROM meta_pdf_page;

INSERT INTO qc_summary
SELECT 'ocr_pending', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' embedded-text pages still require OCR' FROM meta_pdf_page WHERE needs_ocr;

INSERT INTO qc_summary
SELECT 'canonical_document_coverage', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' documents without canonical observations'
FROM meta_document d WHERE NOT EXISTS (
    SELECT 1 FROM v_health_canonical o WHERE o.document_id = d.document_id
);

INSERT INTO qc_summary
SELECT 'observation_cell_lineage', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' value mismatches'
FROM health_observation o JOIN raw_table_cell c USING (table_id, row_index, col_index)
WHERE o.value IS DISTINCT FROM c.value_number;

INSERT INTO qc_summary
SELECT 'reference_population_2026', CASE WHEN count(*) = 1 AND max(value) = 3096.69 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' matching values; expected 3096.69 thousand on 2026-01-01'
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '1' AND region_code = 'AM' AND sex_code = 'total'
  AND period_year = 2026 AND unit_code = 'thousand_persons';

INSERT INTO qc_summary
SELECT 'reference_mortality_1990', CASE WHEN count(*) = 1 AND max(value) = 2.1 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' matching values; expected 2.1 percent'
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '4' AND period_year = 1990
  AND row_label_raw LIKE 'Վարակիչ%' AND unit_code = 'percent';

INSERT INTO qc_summary
SELECT 'reference_live_births_2025', CASE WHEN count(*) = 1 AND max(value) = 31997 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' matching values; expected 31997 live births'
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '3' AND period_year = 2025
  AND row_label_raw LIKE 'Կենդանի%' AND column_label_raw LIKE '%բ.ա%' AND value = 31997;

INSERT INTO qc_summary
SELECT 'reference_morbidity_2025', CASE WHEN count(*) = 1 AND max(value) = 28697.7 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' matching values; expected 28697.7 per 100000 for total morbidity in 2025'
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '7' AND row_label_raw = 'ԸՆԴԱՄԵՆԸ'
  AND period_year = 2025 AND unit_code = 'per_100000' AND value = 28697.7;

INSERT INTO qc_summary
SELECT 'reference_neonatal_rate_2014', CASE WHEN count(*) = 1 AND max(value) = 6.7 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' matching values; expected neonatal rate 6.7 per 1000 in 2014'
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '27' AND period_year = 2014
  AND column_label_raw LIKE '%ցուցանիշ%' AND unit_code = 'per_1000' AND value = 6.7;

INSERT INTO qc_summary
SELECT 'reference_rotated_table', CASE WHEN count(*) >= 1 AND max(value) = 160 THEN 'PASS' ELSE 'ERROR' END,
       count(*) || ' matching cells in rotated table 5; expected female all-age count 160'
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '5' AND period_year = 2025
  AND row_label_raw LIKE 'Վարակիչ%' AND value = 160;

INSERT INTO qc_summary
SELECT 'normalized_observations', 'PASS', count(*) || ' values' FROM health_observation;

INSERT INTO qc_summary
SELECT 'canonical_observations', 'PASS', count(*) || ' values' FROM v_health_canonical;

INSERT INTO qc_summary
SELECT 'numeric_tokens', 'PASS', count(*) || ' tokens; ' || count(*) FILTER (WHERE mapping_status = 'observation') || ' mapped to observations'
FROM raw_numeric_token;

INSERT INTO qc_summary
SELECT 'unparsed_table_tokens', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' tokens inside tables but not mapped to an observation'
FROM raw_numeric_token WHERE mapping_status IN ('table_unparsed', 'table_unassigned');

INSERT INTO qc_summary
SELECT 'missing_table_numbers', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' distinct catalogue table numbers without the same extracted table number'
FROM (SELECT DISTINCT document_id, table_number FROM expected_table WHERE table_number IS NOT NULL) e
WHERE NOT EXISTS (
    SELECT 1 FROM source_table t WHERE t.document_id = e.document_id AND t.table_number = e.table_number AND t.parse_status = 'parsed'
);

INSERT INTO qc_summary
SELECT 'observations_without_period', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' values without an explicit single year/date' FROM health_observation WHERE period_year IS NULL AND period_date IS NULL;

INSERT INTO qc_summary
SELECT 'observations_without_row_label', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' values without a row label' FROM health_observation WHERE coalesce(row_label_raw, '') = '';

INSERT INTO qc_summary
SELECT 'observations_with_unspecified_unit', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' values with unspecified unit' FROM health_observation WHERE unit_code = 'unspecified';

INSERT INTO qc_summary
SELECT 'duplicate_files', 'PASS', count(*) || ' non-canonical duplicate file records'
FROM meta_file WHERE duplicate_of_file_id IS NOT NULL;

INSERT INTO qc_summary
SELECT 'declared_language_mismatch', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' English-labelled links whose text is not English'
FROM meta_file WHERE source_lang = 'en' AND detected_lang <> 'en';

INSERT INTO qc_summary
SELECT 'translation_completeness', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' source texts missing a required target language'
FROM v_required_translation
WHERE (source_lang = 'hy' AND (en IS NULL OR ru IS NULL)) OR (source_lang = 'en' AND (hy IS NULL OR ru IS NULL));

INSERT INTO qc_summary
SELECT 'official_translation_pairs', 'PASS', count(*) || ' uniquely aligned bilingual text pairs' FROM translation_official_pair;

INSERT INTO qc_summary
SELECT 'official_translation_lineage', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' official pairs with a missing source table'
FROM translation_official_pair p
WHERE NOT EXISTS (SELECT 1 FROM source_table t WHERE t.table_id = p.table_id_hy)
   OR NOT EXISTS (SELECT 1 FROM source_table t WHERE t.table_id = p.table_id_en);

INSERT INTO qc_summary
SELECT 'official_translation_conflicts', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) || ' pairs with more than one observed official English target'
FROM translation_official_pair WHERE conflict_count > 1;

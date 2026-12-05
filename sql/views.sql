CREATE VIEW v_sources AS
SELECT f.file_id, f.document_id, f.family, d.publication_year, d.reference_year,
       f.source_lang, f.detected_lang, f.is_official_translation, f.is_canonical,
       f.duplicate_of_file_id, f.original_filename, f.size_bytes, f.sha256,
       f.url, f.local_path, f.page_count, f.characters, f.empty_text_pages,
       d.title_hy, d.title_en, d.title_ru,
       (SELECT count(*) FROM meta_pdf_page p WHERE p.file_id = f.file_id) AS extracted_pages,
       (SELECT count(*) FROM source_table t WHERE t.file_id = f.file_id AND t.object_kind = 'table' AND t.parse_status = 'parsed') AS parsed_tables,
       (SELECT count(*) FROM health_observation o JOIN source_table t USING (table_id) WHERE t.file_id = f.file_id) AS observations
FROM meta_file f JOIN meta_document d USING (document_id);
COMMENT ON VIEW v_sources IS 'Complete source inventory with actual languages, checksums, canonical selection and extraction counts.';

CREATE VIEW v_health_observation AS
SELECT o.table_id, t.file_id, t.document_id, t.page_number, t.table_index, t.table_number,
       t.family, t.topic, dt.name_hy AS topic_hy, dt.name_en AS topic_en, dt.name_ru AS topic_ru,
       t.title_raw AS table_title_raw, tt.hy AS table_title_hy, tt.en AS table_title_en, tt.ru AS table_title_ru,
       o.row_index, o.col_index, o.row_label_raw, o.column_label_raw,
       rt.hy AS row_label_hy, rt.en AS row_label_en, rt.ru AS row_label_ru,
       ct.hy AS column_label_hy, ct.en AS column_label_en, ct.ru AS column_label_ru,
       o.row_label_inherited, o.period_year, o.period_date,
       o.region_code, dr.name_hy AS region_hy, dr.name_en AS region_en, dr.name_ru AS region_ru,
       o.sex_code, ds.name_hy AS sex_hy, ds.name_en AS sex_en, ds.name_ru AS sex_ru,
       o.age_group_raw, o.unit_code, du.name_hy AS unit_hy, du.name_en AS unit_en, du.name_ru AS unit_ru,
       o.value, o.qualifier, o.is_percent, c.text_raw AS source_cell_text,
       f.source_lang AS source_link_lang, f.detected_lang AS source_lang, f.is_canonical, d.publication_year,
       d.title_hy AS document_title_hy, d.title_en AS document_title_en, d.title_ru AS document_title_ru,
       f.url AS source_url, f.local_path AS source_local_path
FROM health_observation o
JOIN source_table t USING (table_id)
JOIN meta_file f ON f.file_id = t.file_id
JOIN meta_document d ON d.document_id = t.document_id
JOIN raw_table_cell c ON c.table_id = o.table_id AND c.row_index = o.row_index AND c.col_index = o.col_index
JOIN dim_topic dt ON dt.topic_code = t.topic
LEFT JOIN translation tt ON tt.text_id = t.title_text_id
LEFT JOIN translation rt ON rt.text_id = o.row_label_text_id
LEFT JOIN translation ct ON ct.text_id = o.column_label_text_id
LEFT JOIN dim_region dr ON dr.region_code = o.region_code
LEFT JOIN dim_sex ds ON ds.sex_code = o.sex_code
JOIN dim_unit du ON du.unit_code = o.unit_code
WHERE t.object_kind = 'table' AND t.parse_status = 'parsed';
COMMENT ON VIEW v_health_observation IS 'All normalized observations from every language edition with trilingual labels and PDF/page/cell lineage.';

CREATE VIEW v_health_canonical AS
SELECT * FROM v_health_observation WHERE is_canonical;
COMMENT ON VIEW v_health_canonical IS 'One preferred source file per publication, excluding duplicate language editions. Not deduplicated across different annual publications.';

CREATE VIEW v_numeric_coverage AS
SELECT f.file_id, f.document_id, f.detected_lang, f.is_canonical,
       count(n.token_index) AS numeric_tokens,
       count(*) FILTER (WHERE n.mapping_status = 'observation') AS observation_tokens,
       count(*) FILTER (WHERE n.mapping_status IN ('table_header', 'table_dimension', 'table_text')) AS classified_table_tokens,
       count(*) FILTER (WHERE n.mapping_status IN ('figure', 'figure_text')) AS figure_tokens,
       count(*) FILTER (WHERE n.mapping_status = 'contents') AS contents_tokens,
       count(*) FILTER (WHERE n.mapping_status IN ('table_unparsed', 'table_unassigned')) AS unparsed_table_tokens,
       count(*) FILTER (WHERE n.mapping_status = 'page_text') AS page_text_tokens
FROM meta_file f
LEFT JOIN raw_numeric_token n USING (file_id)
GROUP BY ALL;
COMMENT ON VIEW v_numeric_coverage IS 'Disposition of every numeric token by source file; unparsed tokens remain available in raw_numeric_token.';

CREATE VIEW v_required_translation AS
WITH required_ids AS (
    SELECT title_text_id AS text_id FROM meta_document
    UNION SELECT description_text_id FROM meta_document
    UNION SELECT t.title_text_id FROM source_table t JOIN meta_file f USING (file_id) WHERE f.is_canonical
    UNION SELECT t.notes_text_id FROM source_table t JOIN meta_file f USING (file_id) WHERE f.is_canonical
    UNION SELECT o.row_label_text_id FROM health_observation o JOIN source_table t USING (table_id)
             JOIN meta_file f ON f.file_id = t.file_id WHERE f.is_canonical
    UNION SELECT o.column_label_text_id FROM health_observation o JOIN source_table t USING (table_id)
             JOIN meta_file f ON f.file_id = t.file_id WHERE f.is_canonical
    UNION SELECT l.text_id FROM raw_pdf_line l JOIN meta_file f USING (file_id)
             JOIN meta_pdf_page p USING (file_id, page_number)
             WHERE f.is_canonical AND p.n_tables = 0
)
SELECT tr.text_id, tr.source_lang, tr.source_text, tr.hy, tr.en, tr.ru, tr.method, tr.reviewed
FROM translation tr JOIN (SELECT DISTINCT text_id FROM required_ids WHERE text_id IS NOT NULL) required USING (text_id);
COMMENT ON VIEW v_required_translation IS 'Texts required for the trilingual canonical database: metadata, canonical analytical labels/notes and meaningful non-table pages. Other editions retain any available translations.';

CREATE VIEW v_translation_coverage AS
SELECT source_lang, count(*) AS texts,
       count(*) FILTER (WHERE hy IS NOT NULL) AS translated_hy,
       count(*) FILTER (WHERE en IS NOT NULL) AS translated_en,
       count(*) FILTER (WHERE ru IS NOT NULL) AS translated_ru,
       count(*) FILTER (WHERE reviewed) AS reviewed
FROM v_required_translation GROUP BY source_lang;
COMMENT ON VIEW v_translation_coverage IS 'Required canonical translation and human-review counts by source language.';

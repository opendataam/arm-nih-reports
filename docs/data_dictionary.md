# Data dictionary

Generated from DuckDB catalog comments by `make docs`; do not edit manually. Localized overviews are in [Armenian](hy/database.md), [English](en/database.md) and [Russian](ru/database.md).

## Metadata and provenance

### `meta_document` (table, 21 rows)

One record per publication card in the NIH statistical yearbooks section.

| column | type | description |
|---|---|---|
| `document_id` | INTEGER |  |
| `family` | VARCHAR |  |
| `title_text_id` | VARCHAR |  |
| `description_text_id` | VARCHAR |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `description_hy` | VARCHAR |  |
| `description_en` | VARCHAR |  |
| `description_ru` | VARCHAR |  |
| `publication_year` | INTEGER |  |
| `reference_year` | INTEGER | Latest publication-level reference year from the web description or PDF front matter; not a substitute for observation-level periods. |
| `period_source` | VARCHAR | webpage when dates came from the publication card, pdf_front_matter when missing years were read from the downloaded PDF. |
| `page_hy` | VARCHAR |  |
| `page_en` | VARCHAR |  |

### `meta_file` (table, 38 rows)

Every linked PDF, including duplicate files and links whose declared and detected languages differ.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `family` | VARCHAR |  |
| `source_lang` | VARCHAR |  |
| `detected_lang` | VARCHAR |  |
| `url` | VARCHAR |  |
| `source_page_url` | VARCHAR |  |
| `original_filename` | VARCHAR |  |
| `ext` | VARCHAR |  |
| `is_official_translation` | BOOLEAN | The website presents this link as an English version; detected_lang records the actual text layer. |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `downloaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `local_path` | VARCHAR |  |
| `page_count` | INTEGER |  |
| `characters` | INTEGER |  |
| `empty_text_pages` | INTEGER |  |
| `extraction_status` | VARCHAR |  |
| `duplicate_of_file_id` | VARCHAR |  |
| `is_canonical` | BOOLEAN | Preferred file for the consolidated analytical view: Armenian when usable, otherwise an English edition with extracted observations. |

### `meta_language` (table, 3 rows)

Languages of the consolidated database: Armenian, English and Russian.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_native` | VARCHAR |  |

### `meta_page` (table, 43 rows)

Archived NIH catalogue and publication HTML pages with checksums.

| column | type | description |
|---|---|---|
| `page_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `site_lang` | VARCHAR |  |
| `url` | VARCHAR |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `sha256` | VARCHAR |  |
| `local_path` | VARCHAR |  |

### `meta_pdf_page` (table, 7,693 rows)

Every PDF page with text, extraction method, reading direction and counts. Coordinates are normalized to the dominant reading direction.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `page_number` | INTEGER |  |
| `width` | DOUBLE |  |
| `height` | DOUBLE |  |
| `rotation` | INTEGER |  |
| `text_direction` | VARCHAR |  |
| `extraction_method` | VARCHAR |  |
| `detected_lang` | VARCHAR |  |
| `text` | VARCHAR |  |
| `n_lines` | INTEGER |  |
| `n_numeric_tokens` | INTEGER |  |
| `n_tables` | INTEGER |  |
| `needs_ocr` | BOOLEAN |  |

### `meta_snapshot` (table, 1 rows)

Catalogue snapshot counts used to verify that the database contains every discovered publication and file.

| column | type | description |
|---|---|---|
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `source_section` | VARCHAR |  |
| `expected_documents` | INTEGER |  |
| `expected_files` | INTEGER |  |

## Detected source structures

### `source_table` (table, 7,746 rows)

Detected tables, figures and contents structures. Only parsed object_kind=table records feed analytical observations.

| column | type | description |
|---|---|---|
| `table_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `page_number` | INTEGER |  |
| `table_index` | INTEGER |  |
| `family` | VARCHAR |  |
| `topic` | VARCHAR |  |
| `object_kind` | VARCHAR |  |
| `table_number` | VARCHAR |  |
| `title_text_id` | VARCHAR |  |
| `title_raw` | VARCHAR |  |
| `notes_text_id` | VARCHAR |  |
| `notes_raw` | VARCHAR |  |
| `page_context_raw` | VARCHAR |  |
| `extraction_method` | VARCHAR | pymupdf_lines for grid/vector tables; geometry_text for coordinate-based reconstruction of unruled or rotated tables. |
| `bbox` | DOUBLE[] |  |
| `n_rows` | INTEGER |  |
| `n_cols` | INTEGER |  |
| `n_numeric_cells` | INTEGER |  |
| `parse_status` | VARCHAR |  |
| `header_end_source_row` | INTEGER |  |

## Lossless extracted content

### `raw_numeric_token` (table, 1,411,209 rows)

Every detected number, year, date and year range, including chart labels, contents and values not safe to normalize.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `page_number` | INTEGER |  |
| `token_index` | INTEGER |  |
| `raw_text` | VARCHAR |  |
| `value` | DOUBLE |  |
| `token_kind` | VARCHAR |  |
| `qualifier` | VARCHAR |  |
| `x0` | DOUBLE |  |
| `y0` | DOUBLE |  |
| `x1` | DOUBLE |  |
| `y1` | DOUBLE |  |
| `table_id` | VARCHAR |  |
| `row_index` | INTEGER |  |
| `col_index` | INTEGER |  |
| `mapping_status` | VARCHAR |  |

### `raw_pdf_line` (table, 1,799,132 rows)

Embedded or OCR text lines with page coordinates. text_id links meaningful prose and labels to the translation memory.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `page_number` | INTEGER |  |
| `line_index` | INTEGER |  |
| `text` | VARCHAR |  |
| `bbox` | DOUBLE[] |  |
| `font_size` | DOUBLE |  |
| `confidence` | DOUBLE |  |
| `text_id` | VARCHAR |  |

### `raw_table_cell` (table, 3,301,079 rows)

Source table cells retained after parsing, including empty/missing markers and header/measure roles.

| column | type | description |
|---|---|---|
| `table_id` | VARCHAR |  |
| `row_index` | INTEGER |  |
| `col_index` | INTEGER |  |
| `text_raw` | VARCHAR |  |
| `value_number` | DOUBLE |  |
| `value_kind` | VARCHAR |  |
| `bbox` | DOUBLE[] |  |
| `is_header` | BOOLEAN |  |
| `is_measure` | BOOLEAN |  |
| `observation_mapped` | BOOLEAN |  |

## Normalized observations

### `health_observation` (table, 1,159,281 rows)

Long-format numeric values from unambiguously parsed tables. Each row maps to exactly one raw_table_cell.

| column | type | description |
|---|---|---|
| `table_id` | VARCHAR |  |
| `row_index` | INTEGER |  |
| `col_index` | INTEGER |  |
| `row_label_text_id` | VARCHAR |  |
| `column_label_text_id` | VARCHAR |  |
| `row_label_raw` | VARCHAR |  |
| `column_label_raw` | VARCHAR |  |
| `row_label_inherited` | BOOLEAN | True when a blank merged source label was filled from the preceding data row. |
| `period_year` | INTEGER | Year explicitly associated with a column, row or single-year table title; NULL when only a multi-year range or no period is known. |
| `period_date` | DATE |  |
| `region_code` | VARCHAR |  |
| `sex_code` | VARCHAR |  |
| `age_group_raw` | VARCHAR |  |
| `unit_code` | VARCHAR |  |
| `value` | DOUBLE |  |
| `qualifier` | VARCHAR | Published comparison sign (<, >, ≤ or ≥), if present; value remains the published numeric boundary. |
| `is_percent` | BOOLEAN |  |

## Expected contents entries

### `expected_table` (table, 5,632 rows)

Table entries read from publication tables of contents; used for coverage warnings, not as proof of successful parsing.

| column | type | description |
|---|---|---|
| `document_id` | INTEGER |  |
| `entry_index` | INTEGER |  |
| `table_number` | VARCHAR |  |
| `title_raw` | VARCHAR |  |
| `printed_page` | INTEGER |  |
| `source_file_id` | VARCHAR |  |
| `source_page_number` | INTEGER |  |

## Dimensions

### `dim_region` (table, 12 rows)

Armenia, Yerevan and the ten marzes, keyed by ISO 3166-2-style codes.

| column | type | description |
|---|---|---|
| `region_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

### `dim_sex` (table, 3 rows)

Total, male and female categories detected in source labels.

| column | type | description |
|---|---|---|
| `sex_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

### `dim_topic` (table, 8 rows)

Broad inferred subject categories for navigation; source titles remain authoritative.

| column | type | description |
|---|---|---|
| `topic_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

### `dim_unit` (table, 7 rows)

Published units inferred from titles and headers. Values are never rescaled. unspecified means no safe unit was detected.

| column | type | description |
|---|---|---|
| `unit_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

## Translations

### `translation` (table, 50,307 rows)

Persistent translation memory for document metadata, narrative lines, titles, notes and analytical labels.

| column | type | description |
|---|---|---|
| `text_id` | VARCHAR |  |
| `source_lang` | VARCHAR |  |
| `source_text` | VARCHAR |  |
| `hy` | VARCHAR |  |
| `en` | VARCHAR |  |
| `ru` | VARCHAR |  |
| `method` | VARCHAR | official_en/official_hy mark a uniquely aligned official bilingual PDF; google_*, googlecloud_* and openai_* mark machine translation; manual_override marks a curated override. reviewed is never inferred automatically. |
| `reviewed` | BOOLEAN |  |

### `translation_official_pair` (table, 6,686 rows)

Uniquely matched official bilingual table labels with numeric-vote counts, conflicts and table-level evidence.

| column | type | description |
|---|---|---|
| `hy_text_id` | VARCHAR |  |
| `en_text_id` | VARCHAR |  |
| `hy` | VARCHAR |  |
| `en` | VARCHAR |  |
| `pair_count` | INTEGER |  |
| `conflict_count` | INTEGER |  |
| `table_id_hy` | VARCHAR |  |
| `table_id_en` | VARCHAR |  |

## Data quality

### `qc_summary` (table, 26 rows)

Quality checks regenerated on every atomic database build.

| column | type | description |
|---|---|---|
| `check_name` | VARCHAR |  |
| `status` | VARCHAR |  |
| `details` | VARCHAR |  |

## Views

### `v_health_canonical` (view, 611,330 rows)

One preferred source file per publication, excluding duplicate language editions. Not deduplicated across different annual publications.

| column | type | description |
|---|---|---|
| `table_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `page_number` | INTEGER |  |
| `table_index` | INTEGER |  |
| `table_number` | VARCHAR |  |
| `family` | VARCHAR |  |
| `topic` | VARCHAR |  |
| `topic_hy` | VARCHAR |  |
| `topic_en` | VARCHAR |  |
| `topic_ru` | VARCHAR |  |
| `table_title_raw` | VARCHAR |  |
| `table_title_hy` | VARCHAR |  |
| `table_title_en` | VARCHAR |  |
| `table_title_ru` | VARCHAR |  |
| `row_index` | INTEGER |  |
| `col_index` | INTEGER |  |
| `row_label_raw` | VARCHAR |  |
| `column_label_raw` | VARCHAR |  |
| `row_label_hy` | VARCHAR |  |
| `row_label_en` | VARCHAR |  |
| `row_label_ru` | VARCHAR |  |
| `column_label_hy` | VARCHAR |  |
| `column_label_en` | VARCHAR |  |
| `column_label_ru` | VARCHAR |  |
| `row_label_inherited` | BOOLEAN |  |
| `period_year` | INTEGER |  |
| `period_date` | DATE |  |
| `region_code` | VARCHAR |  |
| `region_hy` | VARCHAR |  |
| `region_en` | VARCHAR |  |
| `region_ru` | VARCHAR |  |
| `sex_code` | VARCHAR |  |
| `sex_hy` | VARCHAR |  |
| `sex_en` | VARCHAR |  |
| `sex_ru` | VARCHAR |  |
| `age_group_raw` | VARCHAR |  |
| `unit_code` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |
| `value` | DOUBLE |  |
| `qualifier` | VARCHAR |  |
| `is_percent` | BOOLEAN |  |
| `source_cell_text` | VARCHAR |  |
| `source_link_lang` | VARCHAR |  |
| `source_lang` | VARCHAR |  |
| `is_canonical` | BOOLEAN |  |
| `publication_year` | INTEGER |  |
| `document_title_hy` | VARCHAR |  |
| `document_title_en` | VARCHAR |  |
| `document_title_ru` | VARCHAR |  |
| `source_url` | VARCHAR |  |
| `source_local_path` | VARCHAR |  |

### `v_health_observation` (view, 1,159,281 rows)

All normalized observations from every language edition with trilingual labels and PDF/page/cell lineage.

| column | type | description |
|---|---|---|
| `table_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `page_number` | INTEGER |  |
| `table_index` | INTEGER |  |
| `table_number` | VARCHAR |  |
| `family` | VARCHAR |  |
| `topic` | VARCHAR |  |
| `topic_hy` | VARCHAR |  |
| `topic_en` | VARCHAR |  |
| `topic_ru` | VARCHAR |  |
| `table_title_raw` | VARCHAR |  |
| `table_title_hy` | VARCHAR |  |
| `table_title_en` | VARCHAR |  |
| `table_title_ru` | VARCHAR |  |
| `row_index` | INTEGER |  |
| `col_index` | INTEGER |  |
| `row_label_raw` | VARCHAR |  |
| `column_label_raw` | VARCHAR |  |
| `row_label_hy` | VARCHAR |  |
| `row_label_en` | VARCHAR |  |
| `row_label_ru` | VARCHAR |  |
| `column_label_hy` | VARCHAR |  |
| `column_label_en` | VARCHAR |  |
| `column_label_ru` | VARCHAR |  |
| `row_label_inherited` | BOOLEAN |  |
| `period_year` | INTEGER |  |
| `period_date` | DATE |  |
| `region_code` | VARCHAR |  |
| `region_hy` | VARCHAR |  |
| `region_en` | VARCHAR |  |
| `region_ru` | VARCHAR |  |
| `sex_code` | VARCHAR |  |
| `sex_hy` | VARCHAR |  |
| `sex_en` | VARCHAR |  |
| `sex_ru` | VARCHAR |  |
| `age_group_raw` | VARCHAR |  |
| `unit_code` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |
| `value` | DOUBLE |  |
| `qualifier` | VARCHAR |  |
| `is_percent` | BOOLEAN |  |
| `source_cell_text` | VARCHAR |  |
| `source_link_lang` | VARCHAR |  |
| `source_lang` | VARCHAR |  |
| `is_canonical` | BOOLEAN |  |
| `publication_year` | INTEGER |  |
| `document_title_hy` | VARCHAR |  |
| `document_title_en` | VARCHAR |  |
| `document_title_ru` | VARCHAR |  |
| `source_url` | VARCHAR |  |
| `source_local_path` | VARCHAR |  |

### `v_numeric_coverage` (view, 38 rows)

Disposition of every numeric token by source file; unparsed tokens remain available in raw_numeric_token.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `detected_lang` | VARCHAR |  |
| `is_canonical` | BOOLEAN |  |
| `numeric_tokens` | BIGINT |  |
| `observation_tokens` | BIGINT |  |
| `classified_table_tokens` | BIGINT |  |
| `figure_tokens` | BIGINT |  |
| `contents_tokens` | BIGINT |  |
| `unparsed_table_tokens` | BIGINT |  |
| `page_text_tokens` | BIGINT |  |

### `v_required_translation` (view, 22,390 rows)

Texts required for the trilingual canonical database: metadata, canonical analytical labels/notes and meaningful non-table pages. Other editions retain any available translations.

| column | type | description |
|---|---|---|
| `text_id` | VARCHAR |  |
| `source_lang` | VARCHAR |  |
| `source_text` | VARCHAR |  |
| `hy` | VARCHAR |  |
| `en` | VARCHAR |  |
| `ru` | VARCHAR |  |
| `method` | VARCHAR |  |
| `reviewed` | BOOLEAN |  |

### `v_sources` (view, 38 rows)

Complete source inventory with actual languages, checksums, canonical selection and extraction counts.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `family` | VARCHAR |  |
| `publication_year` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `source_lang` | VARCHAR |  |
| `detected_lang` | VARCHAR |  |
| `is_official_translation` | BOOLEAN |  |
| `is_canonical` | BOOLEAN |  |
| `duplicate_of_file_id` | VARCHAR |  |
| `original_filename` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `url` | VARCHAR |  |
| `local_path` | VARCHAR |  |
| `page_count` | INTEGER |  |
| `characters` | INTEGER |  |
| `empty_text_pages` | INTEGER |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `extracted_pages` | BIGINT |  |
| `parsed_tables` | BIGINT |  |
| `observations` | BIGINT |  |

### `v_translation_coverage` (view, 2 rows)

Required canonical translation and human-review counts by source language.

| column | type | description |
|---|---|---|
| `source_lang` | VARCHAR |  |
| `texts` | BIGINT |  |
| `translated_hy` | BIGINT |  |
| `translated_en` | BIGINT |  |
| `translated_ru` | BIGINT |  |
| `reviewed` | BIGINT |  |

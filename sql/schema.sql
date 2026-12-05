CREATE TABLE meta_snapshot (
    fetched_at TIMESTAMPTZ NOT NULL,
    source_section VARCHAR NOT NULL,
    expected_documents INTEGER NOT NULL,
    expected_files INTEGER NOT NULL
);
COMMENT ON TABLE meta_snapshot IS 'Catalogue snapshot counts used to verify that the database contains every discovered publication and file.';

CREATE TABLE meta_language (
    lang VARCHAR PRIMARY KEY,
    name_en VARCHAR NOT NULL,
    name_native VARCHAR NOT NULL
);
COMMENT ON TABLE meta_language IS 'Languages of the consolidated database: Armenian, English and Russian.';

CREATE TABLE meta_page (
    page_id VARCHAR PRIMARY KEY,
    document_id INTEGER,
    site_lang VARCHAR NOT NULL,
    url VARCHAR NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL,
    sha256 VARCHAR NOT NULL,
    local_path VARCHAR NOT NULL
);
COMMENT ON TABLE meta_page IS 'Archived NIH catalogue and publication HTML pages with checksums.';

CREATE TABLE meta_document (
    document_id INTEGER PRIMARY KEY,
    family VARCHAR NOT NULL,
    title_text_id VARCHAR NOT NULL,
    description_text_id VARCHAR,
    title_hy VARCHAR NOT NULL,
    title_en VARCHAR,
    title_ru VARCHAR,
    description_hy VARCHAR,
    description_en VARCHAR,
    description_ru VARCHAR,
    publication_year INTEGER,
    reference_year INTEGER,
    period_source VARCHAR,
    page_hy VARCHAR NOT NULL,
    page_en VARCHAR NOT NULL
);
COMMENT ON TABLE meta_document IS 'One record per publication card in the NIH statistical yearbooks section.';
COMMENT ON COLUMN meta_document.reference_year IS 'Latest publication-level reference year from the web description or PDF front matter; not a substitute for observation-level periods.';
COMMENT ON COLUMN meta_document.period_source IS 'webpage when dates came from the publication card, pdf_front_matter when missing years were read from the downloaded PDF.';

CREATE TABLE meta_file (
    file_id VARCHAR PRIMARY KEY,
    document_id INTEGER NOT NULL,
    family VARCHAR NOT NULL,
    source_lang VARCHAR NOT NULL,
    detected_lang VARCHAR,
    url VARCHAR NOT NULL,
    source_page_url VARCHAR NOT NULL,
    original_filename VARCHAR NOT NULL,
    ext VARCHAR NOT NULL,
    is_official_translation BOOLEAN NOT NULL,
    size_bytes BIGINT NOT NULL,
    sha256 VARCHAR NOT NULL,
    downloaded_at TIMESTAMPTZ NOT NULL,
    local_path VARCHAR NOT NULL,
    page_count INTEGER NOT NULL,
    characters INTEGER NOT NULL,
    empty_text_pages INTEGER NOT NULL,
    extraction_status VARCHAR NOT NULL,
    duplicate_of_file_id VARCHAR,
    is_canonical BOOLEAN NOT NULL DEFAULT FALSE
);
COMMENT ON TABLE meta_file IS 'Every linked PDF, including duplicate files and links whose declared and detected languages differ.';
COMMENT ON COLUMN meta_file.is_official_translation IS 'The website presents this link as an English version; detected_lang records the actual text layer.';
COMMENT ON COLUMN meta_file.is_canonical IS 'Preferred file for the consolidated analytical view: Armenian when usable, otherwise an English edition with extracted observations.';

CREATE TABLE meta_pdf_page (
    file_id VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    width DOUBLE NOT NULL,
    height DOUBLE NOT NULL,
    rotation INTEGER NOT NULL,
    text_direction VARCHAR NOT NULL,
    extraction_method VARCHAR NOT NULL,
    detected_lang VARCHAR NOT NULL,
    text VARCHAR,
    n_lines INTEGER NOT NULL,
    n_numeric_tokens INTEGER NOT NULL,
    n_tables INTEGER NOT NULL,
    needs_ocr BOOLEAN NOT NULL,
    PRIMARY KEY (file_id, page_number)
);
COMMENT ON TABLE meta_pdf_page IS 'Every PDF page with text, extraction method, reading direction and counts. Coordinates are normalized to the dominant reading direction.';

CREATE TABLE raw_pdf_line (
    file_id VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    line_index INTEGER NOT NULL,
    text VARCHAR NOT NULL,
    bbox DOUBLE[] NOT NULL,
    font_size DOUBLE,
    confidence DOUBLE,
    text_id VARCHAR,
    PRIMARY KEY (file_id, page_number, line_index)
);
COMMENT ON TABLE raw_pdf_line IS 'Embedded or OCR text lines with page coordinates. text_id links meaningful prose and labels to the translation memory.';

CREATE TABLE source_table (
    table_id VARCHAR PRIMARY KEY,
    file_id VARCHAR NOT NULL,
    document_id INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    table_index INTEGER NOT NULL,
    family VARCHAR NOT NULL,
    topic VARCHAR NOT NULL,
    object_kind VARCHAR NOT NULL,
    table_number VARCHAR,
    title_text_id VARCHAR,
    title_raw VARCHAR,
    notes_text_id VARCHAR,
    notes_raw VARCHAR,
    page_context_raw VARCHAR,
    extraction_method VARCHAR NOT NULL,
    bbox DOUBLE[] NOT NULL,
    n_rows INTEGER NOT NULL,
    n_cols INTEGER NOT NULL,
    n_numeric_cells INTEGER NOT NULL,
    parse_status VARCHAR NOT NULL,
    header_end_source_row INTEGER
);
COMMENT ON TABLE source_table IS 'Detected tables, figures and contents structures. Only parsed object_kind=table records feed analytical observations.';
COMMENT ON COLUMN source_table.extraction_method IS 'pymupdf_lines for grid/vector tables; geometry_text for coordinate-based reconstruction of unruled or rotated tables.';

CREATE TABLE raw_table_cell (
    table_id VARCHAR NOT NULL,
    row_index INTEGER NOT NULL,
    col_index INTEGER NOT NULL,
    text_raw VARCHAR,
    value_number DOUBLE,
    value_kind VARCHAR NOT NULL,
    bbox DOUBLE[],
    is_header BOOLEAN NOT NULL,
    is_measure BOOLEAN NOT NULL,
    observation_mapped BOOLEAN NOT NULL,
    PRIMARY KEY (table_id, row_index, col_index)
);
COMMENT ON TABLE raw_table_cell IS 'Source table cells retained after parsing, including empty/missing markers and header/measure roles.';

CREATE TABLE health_observation (
    table_id VARCHAR NOT NULL,
    row_index INTEGER NOT NULL,
    col_index INTEGER NOT NULL,
    row_label_text_id VARCHAR,
    column_label_text_id VARCHAR,
    row_label_raw VARCHAR,
    column_label_raw VARCHAR,
    row_label_inherited BOOLEAN NOT NULL,
    period_year INTEGER,
    period_date DATE,
    region_code VARCHAR,
    sex_code VARCHAR,
    age_group_raw VARCHAR,
    unit_code VARCHAR NOT NULL,
    value DOUBLE NOT NULL,
    qualifier VARCHAR,
    is_percent BOOLEAN NOT NULL,
    PRIMARY KEY (table_id, row_index, col_index)
);
COMMENT ON TABLE health_observation IS 'Long-format numeric values from unambiguously parsed tables. Each row maps to exactly one raw_table_cell.';
COMMENT ON COLUMN health_observation.period_year IS 'Year explicitly associated with a column, row or single-year table title; NULL when only a multi-year range or no period is known.';
COMMENT ON COLUMN health_observation.qualifier IS 'Published comparison sign (<, >, ≤ or ≥), if present; value remains the published numeric boundary.';
COMMENT ON COLUMN health_observation.row_label_inherited IS 'True when a blank merged source label was filled from the preceding data row.';

CREATE TABLE raw_numeric_token (
    file_id VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    token_index INTEGER NOT NULL,
    raw_text VARCHAR NOT NULL,
    value DOUBLE,
    token_kind VARCHAR NOT NULL,
    qualifier VARCHAR,
    x0 DOUBLE NOT NULL,
    y0 DOUBLE NOT NULL,
    x1 DOUBLE NOT NULL,
    y1 DOUBLE NOT NULL,
    table_id VARCHAR,
    row_index INTEGER,
    col_index INTEGER,
    mapping_status VARCHAR NOT NULL,
    PRIMARY KEY (file_id, page_number, token_index)
);
COMMENT ON TABLE raw_numeric_token IS 'Every detected number, year, date and year range, including chart labels, contents and values not safe to normalize.';

CREATE TABLE expected_table (
    document_id INTEGER NOT NULL,
    entry_index INTEGER NOT NULL,
    table_number VARCHAR,
    title_raw VARCHAR NOT NULL,
    printed_page INTEGER,
    source_file_id VARCHAR NOT NULL,
    source_page_number INTEGER NOT NULL,
    PRIMARY KEY (source_file_id, entry_index)
);
COMMENT ON TABLE expected_table IS 'Table entries read from publication tables of contents; used for coverage warnings, not as proof of successful parsing.';

CREATE TABLE translation (
    text_id VARCHAR PRIMARY KEY,
    source_lang VARCHAR NOT NULL,
    source_text VARCHAR NOT NULL,
    hy VARCHAR,
    en VARCHAR,
    ru VARCHAR,
    method VARCHAR,
    reviewed BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (source_lang, source_text)
);
COMMENT ON TABLE translation IS 'Persistent translation memory for document metadata, narrative lines, titles, notes and analytical labels.';
COMMENT ON COLUMN translation.method IS 'official_en/official_hy mark a uniquely aligned official bilingual PDF; google_*, googlecloud_* and openai_* mark machine translation; manual_override marks a curated override. reviewed is never inferred automatically.';

CREATE TABLE translation_official_pair (
    hy_text_id VARCHAR NOT NULL,
    en_text_id VARCHAR NOT NULL,
    hy VARCHAR NOT NULL,
    en VARCHAR NOT NULL,
    pair_count INTEGER NOT NULL,
    conflict_count INTEGER NOT NULL,
    table_id_hy VARCHAR NOT NULL,
    table_id_en VARCHAR NOT NULL,
    PRIMARY KEY (hy_text_id, en_text_id)
);
COMMENT ON TABLE translation_official_pair IS 'Uniquely matched official bilingual table labels with numeric-vote counts, conflicts and table-level evidence.';

CREATE TABLE dim_region (
    region_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_region IS 'Armenia, Yerevan and the ten marzes, keyed by ISO 3166-2-style codes.';

CREATE TABLE dim_sex (
    sex_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_sex IS 'Total, male and female categories detected in source labels.';

CREATE TABLE dim_unit (
    unit_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_unit IS 'Published units inferred from titles and headers. Values are never rescaled. unspecified means no safe unit was detected.';

CREATE TABLE dim_topic (
    topic_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_topic IS 'Broad inferred subject categories for navigation; source titles remain authoritative.';

CREATE TABLE qc_summary (
    check_name VARCHAR PRIMARY KEY,
    status VARCHAR NOT NULL,
    details VARCHAR
);
COMMENT ON TABLE qc_summary IS 'Quality checks regenerated on every atomic database build.';

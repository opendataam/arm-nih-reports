# Database

`data/arm_nih_reports.duckdb` is built atomically from the archived NIH PDF files. The canonical source is always the original document; normalized values are an extraction, not a replacement for the publication.

## Main analytical objects

| object | purpose |
|---|---|
| `v_health_canonical` | preferred source file per publication with trilingual labels; the normal starting point |
| `v_health_observation` | all parsed language editions, useful for comparison and auditing |
| `v_sources` | all PDF files, actual/detected languages, checksums, canonical selection and extraction counts |
| `v_numeric_coverage` | disposition of every detected number, including figures and unparsed structures |
| `translation` | persistent hy/en/ru text, translation method and human-review flag |
| `translation_official_pair` | official bilingual label pairs with votes, conflicts and source-table evidence |
| `qc_summary` | build-time quality checks |

One observation represents one unambiguous numeric table cell. It has a table title, raw and translated row/column labels, optional year/date, region, sex, age-group text, unit and value. `qualifier` retains `<`, `>`, `≤` or `≥`. No implicit scaling is performed.

## Provenance and raw data

- `meta_document`, `meta_file`, `meta_page`: publication cards, files and archived HTML.
- `meta_pdf_page`, `raw_pdf_line`: every page and its embedded/OCR text with coordinates.
- `source_table`, `raw_table_cell`: detected tables and their cells, including missing markers.
- `raw_numeric_token`: every detected number, year, date and year range, including numbers not safe to normalize.
- `expected_table`: table-of-contents entries used for coverage warnings.

An observation joins exactly one `raw_table_cell` using `(table_id, row_index, col_index)`. `v_health_observation` adds the PDF page, URL and local path.

## Dimensions

`dim_region` covers Armenia, Yerevan and ten marzes. `dim_sex`, `dim_unit` and `dim_topic` provide stable English, Armenian and Russian names. Topics are inferred for navigation; the source title is authoritative. `unit_code = 'unspecified'` means that no safe unit was detected. A multi-year range alone does not populate `period_year` for every cell.

## Example

```sql
SELECT period_year, region_en, value, unit_en, source_url, page_number
FROM v_health_canonical
WHERE document_id = 184
  AND table_number = '1'
  AND sex_code = 'total'
  AND unit_code = 'thousand_persons'
ORDER BY period_year, region_en;
```

Search all three languages:

```sql
SELECT source_text, hy, en, ru, method, reviewed
FROM translation
WHERE hy ILIKE '%բնակչ%' OR en ILIKE '%population%' OR ru ILIKE '%населени%';
```

See the generated [data dictionary](../data_dictionary.md), [source inventory](inventory.md), [publication list](documents.md) and [quality report](data_quality.md). The executable [notebook](examples.ipynb) contains queries and charts for every major subject family.

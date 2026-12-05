# Armenia NIH health statistical yearbooks

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collector, trilingual [DuckDB](https://duckdb.org/) database and executable documentation for the [Health Analytical Center statistical yearbooks](https://nih.am/am/subdivisions/health_analytical_center?block=statistical_yearbooks) published by Armenia's National Institute of Health (NIH).

The source snapshot contains **21 publications and 38 PDF links**, including separate English editions where available, with **7,693 pages**. The database contains **1,159,281 observations** (611,330 canonical) and **1,411,209 numeric tokens**. The repository follows the provenance, translation-memory and executable-notebook approach used by `arm-tax-stats`, while adding PDF table geometry and OCR.

## Deliverables

- `data/arm_nih_reports.duckdb` — normalized observations, trilingual text, source pages/cells and quality checks;
- `data/raw/` — original publication HTML and PDF files;
- `data/catalog/` — source URLs, publication metadata, file sizes and SHA-256 checksums;
- `data/translations/` — persistent hy/en/ru memory and curated terminology overrides;
- `docs/en`, `docs/hy`, `docs/ru` — documentation and executable `examples.ipynb` in each language;
- `src/`, `sql/`, `scripts/` — maintainable collection, extraction, translation, build and notebook code.

## Build

Python 3.10+ is required. A full refresh also requires Tesseract and network access. `make install` uses `uv` when available.

```bash
make install
make all
make qc
```

For a local rebuild without NIH or translation-service calls, use the existing raw data, OCR/extraction caches and translation memory:

```bash
make extract
make build
make docs
make notebook
make qc
```

The first build discovers required strings. `make align` derives English equivalents from uniquely matched official bilingual tables using their numeric signatures. `make translate` fills only remaining targets through the public Google Translate endpoint; manual entries in `data/translations/overrides.csv` take precedence. Machine output is marked and is not represented as human-reviewed. Authenticated alternatives are `make translate PROVIDER=googlecloud` (requires OAuth Application Default Credentials or `GOOGLE_ACCESS_TOKEN`; API keys are not accepted by the current Cloud Translation API) and `make translate PROVIDER=openai` (requires `OPENAI_API_KEY`); they may use quota or incur cost, and keys are never stored.

## Snapshots and releases

Raw PDFs and the compressed DuckDB snapshot are stored with Git LFS. Run `make snapshot` to export every table/view as verified Parquet, compress DuckDB with ZStandard and create raw/Parquet ZIP packages in `data/release/`. Use `make clean && make decompress` to restore the working database from `data/arm_nih_reports.duckdb.zst`. Published assets are available in [GitHub Releases](https://github.com/opendataam/arm-nih-reports/releases).

## Query

```bash
duckdb data/arm_nih_reports.duckdb -readonly -c "
SELECT period_year, region_en, value, unit_en, source_url, page_number
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '1'
  AND sex_code = 'total' AND unit_code = 'thousand_persons'
ORDER BY period_year, region_en"
```

Use `v_health_canonical` for the consolidated collection and `v_health_observation` for every parsed language edition. Values retain published units. Numbers that cannot safely be assigned to a table indicator remain in `raw_numeric_token` with page coordinates and an explicit mapping status.

## Jupyter notebooks

- [English](docs/en/examples.ipynb)
- [Հայերեն](docs/hy/examples.ipynb)
- [Русский](docs/ru/examples.ipynb)

Each notebook includes real SQL results and charts for demography, life expectancy, mortality, morbidity, maternal and child health, cancer, health workforce and vaccination, plus trilingual search, quality checks and PDF lineage. Run all three with `make notebook`. `make lab` opens the English notebook; use `make lab LANG=ru` or `LANG=hy` for the other languages. `make lab LANG=all` opens the `docs/` directory with all three notebooks.

## Repository layout

```
├── Makefile
├── pyproject.toml
├── src/arm_nih_reports/       catalogue, download, OCR, PDF extraction, normalization, translations, build, docs
├── sql/                      schema, analytical views and quality checks
├── scripts/                  shared trilingual notebook generation and execution
├── data/
│   ├── catalog/              versioned source manifests
│   ├── raw/                  original HTML and PDF snapshot
│   ├── translations/         persistent translation memory and overrides
│   ├── ocr/, extract/        derived caches, ignored by git
│   └── arm_nih_reports.duckdb
└── docs/
    ├── en/, hy/, ru/         localized guides, inventories, quality reports and notebooks
    └── data_dictionary.md    generated table and column reference
```

## Current translation status

**Full machine translation is not complete in this snapshot.** Of 22,390 required canonical texts, English is available for 6,926 Armenian-source strings and Russian for 26; Armenian is available for 1,221 English-source strings and Russian for 18. The database preserves 6,686 official bilingual pairs and 53 curated glossary records. Public Google returned HTTP 429, OpenAI reported `credit_balance_exhausted`, and Google Cloud requires OAuth credentials that are not currently configured. `make qc` therefore fails the required `translation_completeness` check. Notebooks are executed with visible source-label fallback where necessary.

After configuring Google OAuth (Application Default Credentials or `GOOGLE_ACCESS_TOKEN`), resume with:

```bash
make translate PROVIDER=googlecloud
make build && make docs && make notebook && make qc
```

## Important caveats

- Some links labelled “English” contain Armenian or byte-identical PDFs; `source_lang` and `detected_lang` therefore coexist.
- Armenian 2017 and 2018 yearbooks are scans. OCR text and confidence are preserved; English text editions can supply canonical observations.
- Table detection combines vector grids, text geometry and rotation normalization. Figures and ambiguous values remain auditable as raw numeric tokens.
- `topic` is a broad inferred navigation category. Source titles and units remain authoritative.
- No repository code licence has been selected; source-document rights remain with NIH and the original publishers.

Documentation: [sources](docs/en/sources.md) · [publications](docs/en/documents.md) · [files](docs/en/inventory.md) · [database](docs/en/database.md) · [quality](docs/en/data_quality.md) · [maintenance](docs/en/maintenance.md).
